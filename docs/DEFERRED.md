# THAMES Deferred Work

> Formerly `POST_ALPHA_TODOS.md`, renamed 2026-09-30. The old name was created
> on 2026-04-21 while alpha-1 was being packaged and meant "deferred past that
> release." Five releases have since shipped (alpha-1, -2, -2.1, -3, -3.1), so
> the premise of a single unblocking event is gone and the name only ever meant
> "not now." Entries written before the rename may still refer to the old
> filename; dated session summaries deliberately keep it, since they record what
> happened at the time.
>
> The list mixes three kinds of item, which is worth knowing when reading it:
> release hygiene (genuinely "after we ship"), latent bug classes (waiting on
> someone deciding they matter, not on a release), and research directions that
> will outlive beta and 1.0.

This file tracks improvements, fixes, and design decisions that were identified during alpha development but are **deferred until after the alpha release** to avoid scope creep.

Add new items at the bottom with date, short title, context, and proposed fix. Strike-through or remove items only after they're implemented and verified in a release.

---

## Open Items

### Adaptive timestep: near-depletion phase causes kinetics-constraint stall — LANDED 2026-10-14 (Session 81)

**Identified:** 2026-04-21 (Session 41, ccr152-concrete 28-day hydration)

**Symptom.** At late ages (~9 days in a ccr152 concrete mix), the adaptive timestep collapsed to ~0.06 ms per cycle, advancing simulated time by only 36 seconds per 178 cycles. The run would have required weeks of wall-clock time to reach 28 days.

**Root cause.** `Controller.cc::computeKineticsBasedMaxTimestep()` limits the timestep so that no DC's moles change by more than `maxRelativeChange_` (default 5%) per step. For phases near exhaustion (Arcanite at 2 voxels out of 8 million), 5% of a tiny mole count is essentially zero, so the allowed timestep collapses even though the actual kinetic rate is small. The constraint's denominator, not the rate, is the pathology.

**Proposed fix.** Add a volume-fraction (or voxel-count) threshold inside `computeKineticsBasedMaxTimestep`: skip phases whose current volume fraction is below some floor (e.g., `1e-5`, or equivalently < 10 voxels for a 200³ microstructure) when computing the minimum-rate constraint. Preserves the kinetics safety net for normally-populated phases while ignoring near-exhausted ones that distort it.

**Alternative** (more invasive): when a phase drops below N voxels and is monotonically decreasing, dissolve its remainder in a single step and mark it suppressed for the rest of the simulation.

**Recurrence (2026-10-14, Session 81, alpha-4 Windows smoke test).** Sealed cem151 w/c 0.32 at 296 K, Arcanite + Thenardite already Thermodynamic, backend `af0c95f1`. Ran at dt_max = 4 h to 192 h, then the kinetics constraint cut dt to 1.08 h and by a factor of exactly 0.95 = 1 − maxRelativeChange every cycle after ("Kinetics constraint: reducing timestep from 4 to …" in `thames.log`); stuck at 213.65 h (31.8 %) by cycle 423. The limiting phase was **Anhydrite** (Standard), at 4e-13 m³/100 g (~1e-8 mol, sub-voxel) and falling 5 % per cycle: dt is sized to remove 5 % of what remains, so what remains falls 5 % and dt with it, converging on ~214.6 h without reaching it. The cap lifts only when moles fall below the 1e-15 skip (`KineticController.cc:2788`), ~300 more cycles. Each cycle also needed ~18 GEMS retries (`E17IPM` Mass Balance Refinement), ~80 s wall per cycle; not shown to be caused by the Anhydrite tail. The same mix completed on the Mac, so the occurrence depends on the microstructure realization, not the platform. The geometric decay is the signature: any phase whose rate does not fall in proportion to its remaining moles produces it.

**Preferred fix (Session 81): floor the constraint's denominator at one voxel's worth.** At `KineticController.cc:2796`, replace `dt = maxRelativeChange * |moles| / |rate|` with `dt = maxRelativeChange * max(|moles|, molesPerVoxel) / |rate|`. Well-populated phases are unchanged; for the last voxel the cap stops shrinking with the remainder, the next step requests more than is left, and the S62 DC-depletion clamp in `calculateKineticStep` dissolves exactly the remainder through `commitSolidICTransfer` (mass and charge conserved; GEMS re-equilibrates with the released ions). The departure from the kinetics is bounded by one voxel's worth of each phase (~1e-6 of a 100³ system) finishing within one step instead of an asymptotic tail. It also covers the mirror case, a phase precipitating from a trace amount, whose dt the same 5 % rule throttles; a "skip while dissolving" rule would miss that. No threshold to tune and no suppression state. **Units trap:** `molesPerVoxel` must be in the per-100-g normalized frame of `DCMoles_` (S53); derive it from the phase molar volume and the voxel volume in that frame and review the conversion before editing. Add a unit test for the floored constraint. Jeff first chose to ship alpha-4 with a Known Limitation and do this later; when the rerun with Anhydrite on Thermodynamic stalled too (Gypsum and Bassanite at 93.68 h, dt pinned at the 1e-5 h floor), he put the fix into alpha-4.

**Landed (2026-10-14, Session 81, submodule `243c616`).** The arithmetic is in the new header `KineticTimestepLimit.h` (`namespace kinetic_dt`: `molesPerVoxel(N, V_m, ρ_0) = 100 / (N · 1e6 · V_m · ρ_0)` in the per-100-g frame, the same convention as the CNT placement blocks, and `timestepLimit`), called from `computeKineticsBasedMaxTimestep`; the 1e-15 skip is kept. Unit test `src/unit_tests/test_kinetic_timestep_limit.cc` (16 checks, hand-derived values, including the frame identity and the geometric-decay sequence). Both stalled runs, with identical inputs, now complete 672 h with exit 0: the Anhydrite run in 457 cycles (943 s wall, 8 depletion clamps) and the Gypsum/Bassanite run in 439 cycles (496 s, 70 clamps); DOR 0.698 at 672 h in both. Moving the arithmetic from the inline version into the header left all 31 CSVs byte-identical. Release-notes Known Limitation 2 removed for alpha-4 (now Fixed #9).

**Correction: severe slowdowns, not hangs.** The UI's unfixed Gypsum/Bassanite run was in fact left running (the Stop bug below) and finished 672 h on its own: about 900 cycles at the 1e-5 h floor between 93.671 and 93.681 h, then it escaped; 1454 cycles and 950 s in all, against 439 cycles and 496 s fixed. The Anhydrite run would have lifted after about 300 more cycles at about 80 s each (several hours). The same inputs and binary hash (`af0c95f1`) on macOS completed in 444 cycles with no collapse, because Anhydrite bottomed out at 8 voxels there: compiler and math-library floating-point differences make the two platforms' microstructures diverge despite the shared seed. The mechanism has no platform branch and has been seen on macOS (S41); whether it fires depends on the trajectory. DOR at 672 h agrees across all three runs (0.698).

**Still open.** The Anhydrite run needed 3707 GEMS `E17IPM` (Mass Balance Refinement) retries over the run, against 50 for the other; they slow a run but did not stop it. Not shown to be caused by the near-depleted phase.

**Files.** `backend/thames-hydration/src/thameslib/KineticController.cc` (`computeKineticsBasedMaxTimestep`, lines 2742-2822), `Controller.cc` for any integration changes.

**Workarounds used before the fix** (no longer needed from alpha-4 on).
- Suppress Arcanite / Thenardite via the Hydration Products tree before launching a long run (loses explicit sulfate-release tracking but avoids the stall). Not the calcium sulfates (Gypsum, Bassanite, Anhydrite): their dissolution is not fast compared with a simulation cycle early in hydration (Jeff, S81).
- Disable adaptive time stepping and use dense output spacing (hourly) so the fixed timestep stays GEMS-safe.

---

### Micgen exit segfault during freemicgen() cleanup

**Identified:** 2026-03-19 (Session 33)

**Symptom.** After microstructure output is successfully written, `micgen.c` segfaults during `freemicgen()` exit cleanup.

**Impact.** Low — all outputs are written before the crash, so results are intact. However, the non-zero exit code confuses some callers and may alarm alpha testers.

**Proposed fix.** Review `freemicgen()` for use-after-free or double-free patterns. Possibly related to the `static`-allocation fix in Session 33 that changed lifetime semantics.

---

### Windows: UI "stop and delete" may not fully kill thames.exe — LANDED 2026-10-14 (Session 81)

**Identified:** Noted as a known issue in CLAUDE.md (pre-alpha).

**Symptom.** On Windows, clicking "Stop and Delete" in Operations may leave `thames.exe` running as a zombie process.

**Proposed fix.** Use `taskkill /T` (tree-kill) on Windows to terminate child processes, or `psutil.Process.children(recursive=True)` before calling `terminate()`.

**Resolution.** Not a Windows problem and not about child processes: the Operations page never held a handle to the hydration process at all. Fixed on both platforms with the "Operations Monitor Stop marks a hydration run Cancelled but leaves the backend running" entry below. Delete already refuses a Running operation, so Stop-then-Delete is now safe.

---

### UI memory bloat loading 200³ microstructures

**Identified:** Noted as a known issue in CLAUDE.md (pre-alpha).

**Symptom.** Opening a 200³ microstructure in the 3D viewer consumes ~5.9 GB RAM; the manual's "Memory considerations" table (100 MB / 350 MB / 800 MB / 2.7 GB for 100/150/200/300³) underestimates by ~7× for the 200³ case.

**Proposed fix.** Profile the VTK pipeline; likely candidates are redundant per-voxel allocations, uncompressed color/phase arrays, or unreleased copies in the Python-VTK bridge. May want to switch to `vtkImageData` with point-data arrays rather than per-voxel cells.

---

### Reconciler marks live operations CANCELLED when UI is restarted

**LANDED 2026-12-26 (alpha.5).** No PID is stored: `_load_operations_from_database` finds a surviving process by the folder it runs in (`_backend_processes_by_folder`) and follows it by pid. Runs that ended meanwhile are settled from their files (`_finish_without_exit_code`). Rows marked Cancelled by an older version are picked up again if their process is alive, which also covers the secondary fix for that case. Tested with real hydration and micgen runs across restarts on macOS; elastic only by unit test; not yet tried on Windows or in a packaged app.

**Identified:** 2026-04-23 (Windows alpha smoke-test session)

**Symptom.** When the THAMES UI process (`python.exe`) is killed or crashes while a child operation (e.g. `micgen.exe`, `thames.exe`) is still running, the next UI launch flips that operation's DB row from `RUNNING` to `CANCELLED` — even though the child process is alive and continues to write output. The user, seeing "Cancelled," deletes the operation; the DB row is removed but the on-disk operation folder is left behind, and the still-running child process eventually finishes work that nobody is tracking.

**Root cause.** The Session 41 reconciliation in `operations_monitoring_panel.py::_load_operations_from_database` was designed for the case where the UI was killed cleanly *with no surviving children*: any `RUNNING` row with no live process must be stale. The check is "is the original UI-tracked PID alive?" — but child processes spawned by the previous UI process have a different PID and are not tracked across UI restarts. So a live grandchild looks identical to a crashed operation.

**Proposed fix.** Persist the *child* PID (the spawned process, not the UI's own PID) in the operations DB row at launch time, plus enough identification (image name, working dir, start time) to reattach across UI restarts. On startup reconciliation: if any of those identifiers still match a live process, leave the row as `RUNNING` and re-attach the monitor; only flip to `CANCELLED` when no matching process can be found. On Windows use `psutil.process_iter(['pid','name','cwd','create_time'])`; on POSIX, the same `psutil` call is fine.

**Secondary fix.** When the user deletes a `CANCELLED`/`FAILED` operation from the Operations panel, either (a) delete the on-disk folder too, or (b) check `psutil` first and warn if a process with that working directory is still alive. Otherwise live-but-untracked processes silently keep writing to a directory the user thought was gone.

**Workarounds available during alpha.** After UI crash/restart, before deleting any "Cancelled" operation, check Task Manager / `tasklist` for live `micgen.exe`/`thames.exe`. If found, let them finish and treat the result folder as authoritative.

---

### Materials Panel: delete sometimes silently fails for user-created materials

**Identified:** 2026-04-27 (Windows alpha-2 testing)

**Symptom.** A user-created material (`Clinker152`) could not be deleted via the Materials Panel UI. Clicking Delete appeared to do nothing — no error, no prompt, no row removal. The material had no foreign-key references and was not flagged immutable in the database, so direct SQL deletion succeeded immediately.

**Root cause (suspected, not yet confirmed).** The deletion code path in `materials_panel.py` likely guards on `immutable` OR on a `is_clinker`/`has_clinker` heuristic and silently no-ops if a condition is met. `Clinker152` has `is_clinker=0, has_clinker=1` which may trip a stale check. Alternatively the delete handler may dispatch by tag (the `material_tags` table) and silently skip unfamiliar tags.

**Proposed fix.** Walk the delete path: `_delete_material` → `_get_material_type` → tag lookup. Either (a) make the check authoritative via the `immutable` column only, or (b) when a delete is silently refused, raise a visible dialog explaining why. Today the user has no way to tell that a click did nothing.

**Workarounds available during alpha.** Direct SQL on `%LOCALAPPDATA%\THAMES\database\thames.db`:
```sql
DELETE FROM material WHERE name='<material-name>';
```
Always backup the database first.

---

### Load-from-Previous: microstructure-resident phases missing from hydration product tree — CLOSED 2026-12-26

**Closed 2026-12-26.** Fixed by later work: Load from previous now keeps and locks the starting-microstructure phases (alpha-4.2, S87).

**Identified:** 2026-05-11 (mid-day diagnostic on `HY-ccr152-sf15-ws45-01`).

**Symptom.** When the Hydration panel's "Load from previous operation" populates state from a prior op's `_hydration_config.json`, the hydration product tree is missing all phases that were in the original microstructure (Alite, Belite, Aluminate, Ferrite, Anhydrite, Bassanite, Gypsum, Portlandite, …). The list starts at C-S-H. New, non-micro hydration products are loaded correctly.

**Root cause (suspected, not yet confirmed).** The previous-op config replay path likely repopulates the tree directly from `_hydration_config.json`'s phase list, which serializes only the toggled hydration products and treats "microstructure-resident, always selected" phases as implicit. The repopulation skips the implicit-side path. Alternatively the replay path may filter out `is_from_microstructure=True` rows on purpose under the (now obsolete) assumption that they're not user-editable.

**Proposed fix.** When loading from a previous operation, run the same microstructure-scan code used by "New simulation" to seed the tree with micro-resident phases first, then overlay the saved hydration product selections on top. The micro scan reads phases from the `.img` file (or from `_phase_mapping.json` in the op folder, which has the same info).

**Workarounds available during alpha.** Load the microstructure file manually via the file chooser; the tree will populate with both micro phases and the kinetic-product defaults. Then individually re-toggle any non-default selections.

---

### Load-from-Previous: microstructure field not populated, "no microstructure specified" on run — CLOSED 2026-12-26

**Closed 2026-12-26.** Fixed by later work: the microstructure is restored from `microstructure_file` or `input.in` (S58).

**Identified:** 2026-05-11 (mid-day diagnostic on `HY-ccr152-sf15-ws45-01`).

**Symptom.** After "Load from previous operation" repopulates the Hydration panel, clicking Run errors with "did not specify a microstructure" or similar. The microstructure file path widget appears empty even though the previous op's config recorded it.

**Root cause (suspected).** The microstructure path is likely keyed by absolute path in `_hydration_config.json`. If the replay path attempts to set the file-chooser widget by absolute path and the path no longer resolves (or the widget's setter is async/no-op without the file existing in the dialog's last-visited folder), the field silently stays empty. Alternatively, a clear-on-load reset wipes the field after replay.

**Proposed fix.** In the load-from-previous handler, after replaying the config, explicitly set the microstructure path widget from the recorded value AND verify the file exists. If the file is missing, surface a dialog rather than silently leaving the field empty.

**Workarounds available during alpha.** After loading from previous, manually re-select the microstructure file via the file chooser before running.

---

### Suppression toggle for microstructure-resident phases: replace silent allow with confirmation dialog

**Identified:** 2026-05-11 (mid-day patch to `hydration_product_selector.py`).

**Context.** Originally, the hydration product tree's `_checkbox_cell_data_func` made microstructure-resident phases (`is_from_micro=True`) non-activatable and the toggle handler rejected such clicks with a debug log. This was footgun protection (preventing accidental suppression of, say, Alite which would invalidate the cement composition). The protection was relaxed today because it blocked the documented workaround for the near-depletion adaptive-timestep stall (suppressing Arcanite/Thenardite). Current behavior: any phase row is toggleable, with an info log noting that initial voxels will dissolve once and not regrow.

**Risk.** Users can now silently suppress major clinker phases (Alite, Belite, etc.) and the simulation will proceed with the entire cement composition gutted. No dialog, no warning beyond the info log.

**Proposed fix.** For beta, replace the relaxed gate with a confirmation dialog when toggling OFF an `is_from_micro` phase: "{Phase} has {N} voxels in the initial microstructure. Suppressing means these will dissolve once and not re-precipitate. For minor sulfate phases (Arcanite, Thenardite, etc.) this is a documented workaround; for major clinker phases (Alite, Belite, Aluminate, Ferrite) this will invalidate the cement composition. Continue?" Default to Cancel. This keeps the workaround accessible without re-introducing the silent footgun.

**Files.** `src/app/widgets/hydration_product_selector.py` (the `_checkbox_cell_data_func` and `_on_product_toggled` paths).

---

### Kinetic editor: "Thermodynamic" selection silently discarded when phase already has kinetic parameters — CLOSED 2026-12-26

**Closed 2026-12-26.** Fixed by later work (S46 kinetic-editor fixes; pencil kinetics no longer leak, alpha-4.7).

**Identified:** 2026-05-11 (mid-day diagnostic on `HY-ccr152-sf15-ws45-01`). Being addressed in-session.

**Symptom.** User opens the per-phase kinetic editor for Portlandite, switches the model type from "Standard" (the default seeded value) to "Thermodynamic", clicks Apply/OK. The dialog visually shows Thermodynamic selected. But the run's `*_hydration_config.json` saves the full Standard schema (`type: "Standard"` plus `dissolutionRateConst`, `dorexp`, etc.) and the `simparams.json` writer dutifully emits a `kinetic_data` block — so the C++ controller treats Portlandite as kinetically-bounded Standard, not as a Thermodynamic equilibrium phase. This caused a multi-hour stuck-at-cycle-11 stall in the user's ccr152+silica-fume hydration: the kinetics constraint was clipping `dt` to ~1e-5 h whenever GEMS demanded a large Portlandite step.

**Root cause (suspected).** The kinetic-editor dialog populates a "Standard" parameter form when opened (default), the user changes only the radio/dropdown to "Thermodynamic", and on Apply the code reads back the full form (still populated with the seed Standard params) instead of branching on the type and emitting only `{"type": "Thermodynamic"}`. The other Thermodynamic phases in the same config (Arcanite, Thenardite) were probably set on a CLEAN dialog with no prior kinetic params — so the form was empty and the Apply emitted the minimal dict.

**Proposed fix.** In the kinetic-editor's Apply handler, branch on the selected type FIRST:
- `Thermodynamic` → emit `{"type": "Thermodynamic"}` (drop all rate/exp fields).
- `ParrotKilloh` → emit only PK fields (`k1, k2, k3, n1, n3, dorHcoeff, activationEnergy, loi`).
- `Standard` → emit the Standard schema.
- `Pozzolanic` → emit Pozzolanic schema.

The same coercion should happen on `simparams.json` generation (`hydration_input_service.py::generate_simparams`) as a defense-in-depth so a Thermodynamic phase never receives a residual `kinetic_data` block from the saved config.

**Workarounds available during alpha.** After running, manually edit `simparams.json` to delete the `kinetic_data` key from the affected phase's entry under `microstructure.phases[]`. Re-launch the C++ binary directly (`bin/thames -o Result < input.in` from inside the operation directory) — the UI rewrites simparams every relaunch, so the workaround must be applied between simparams write and binary launch.

---

### Known stall pattern: GEMS-Portlandite oscillation in cement+silica-fume systems

**Identified:** 2026-05-11 (root-causing `HY-ccr152-sf15-ws45-01`).

**Symptom.** A binder with cement + silica fume gets stuck at an early cycle (cycle ~11 in a ccr152-sf15 example) with these signatures: dt clipped to ~1e-5 h, `currTime` advancing by < 1e-4 h per cycle, repeated `checkICMoles: IC Ca depleted to -0.5 mol` followed by 0.5-mol Ca injections, and `Lattice::changeMicrostructure` proposing wildly oscillating Portlandite mass between cycles (e.g. 0 → 246k → 104k → +2.2M voxels in three successive cycles). The same cement WITHOUT silica fume runs cleanly to cycle 1000+.

**Root cause.** Silica fume introduces alternative C-S-H formation pathways that change the Ca/Si phase landscape. GEMS finds two near-degenerate solid distributions; on each `recall GEM` (triggered by IC depletion or lattice anormal-end), GEMS flips between them. Portlandite is the proximate beneficiary/victim of each flip. If Portlandite has a Standard kinetic model, the `maxRelativeChange=5%` constraint clips `dt` to absorb the proposed Portlandite step, but doesn't prevent the oscillation — every cycle proposes a different solid distribution. Result: the kinetics constraint locks the simulation while GEMS spins.

**Proposed fix.** Likely two parts:
1. **Backend** (`Controller.cc::computeKineticsBasedMaxTimestep` or related): when consecutive cycles show alternating-sign mole changes for the same secondary product (sign-flip on Portlandite ΔN between cycles), treat the system as oscillating and either let one big step land OR fall through to dt_max with a warning. Detecting the flip is straightforward; deciding the right action is the design question.
2. **Material defaults**: for Portlandite (and similar fast-equilibrium products with the same character — ettringite-AFm, perhaps), the default kinetic model in the materials DB should be "Thermodynamic" rather than "Standard". Standard is appropriate only when the user explicitly wants to model nucleation/dissolution kinetics for that phase.

**Workarounds available during alpha.** Set Portlandite to Thermodynamic in the kinetic editor BEFORE first run (or via direct simparams.json edit — delete the `kinetic_data` block from the Portlandite phase entry). Verified on `HY-ccr152-sf15-ws45-01` to clear the stall: cycle 11 → 19 in ~3 min, dt grew 0.0072 → 0.012 h, zero Ca depletion events, smooth monotonic Portlandite growth. **Note**: this interacts with the kinetic-editor save bug above — even if you select Thermodynamic in the UI, you may need to verify the saved config or apply the manual workaround until the save bug is fixed.

---

### Lattice-trapped phase blocks GEMS at later ages (encapsulated-remnant stall)

**Identified:** 2026-06-04 (root-causing `HY-ccr152-sf15-ws45-04`, cement + 15% silica fume).

**Symptom.** A run that has reached late age (sim time 305.86 h ≈ 12.7 d in this example) and a healthy adaptive timestep (dt grew to 4 h before the cliff) suddenly clips dt to the 1e-5 h floor on every cycle and eventually exits via `GEMS solver exceeded maximum consecutive failures` (50 failures in a row). Wall time was ~4.7 h, total cycles 2719 with 2654 ok / 65 failed (97.6% success rate up to the cliff). `Result/exit_status.json` is written cleanly so the failure is detected, not silent.

The log signature, starting ~80 cycles before termination, is identical on every cycle:

```
DISS_INI for ettr : count_=26  dim_isite=0  numleft=26
WAIT to dissolve 26 voxels ...
anormal end for phases : ettr, numDiff=26
=> recall GEM after (re)setDCLowerLimit
...
Kinetics constraint: reducing timestep from 4.000e+00 to 1.000e-05 h
```

At the cliff cycle (2648 in this run), the recall-GEM-with-locked-DCLowerLimit call itself stops converging; every subsequent retry uses identical state at identical `currTime`, so the 50-failure budget drains with zero progress.

**Root cause.** A small number of voxels of a minor late-age phase (here: 26 voxels of ettringite, 3×10⁻⁶ of the total 8M voxel system) become **inaccessible to the dissolution interface** during the AFt → AFm conversion. `count_=26` says they exist; `dim_isite=0` says none of them have any neighbor a dissolution event can be placed on — they have been encapsulated by the surrounding AFm/CSH phases (here: C4AsH14, monosulf-AlFe, C3AH6) and lost contact with porosity or electrolyte. GEMS still demands ettr → 0 because the equilibrium AFt → AFm conversion is in progress at this age. The system's coping path (recall GEMS with `DCLowerLimit = residual ettr moles`, locking the trapped voxels into the GEMS state) works for ~80 cycles but forces `dt → 1e-5 h` every cycle because the kinetic-constraint detector reads the lattice mismatch as a near-depletion signal. Eventually the locked-state GEMS call itself stops converging and the run exits.

Silica fume appears to be the trigger because the extra CSHQ growth (Sfume → CSHQ) and aggressive AFt → AFm reshuffle bury ettringite remnants from outside-in before they finish dissolving. The companion run without silica fume (`HY-ccr152-ws45`) reached 28 days cleanly. The pattern is not unique to ettringite — any phase whose GEMS-equilibrium goes to zero while small encapsulated remnants survive in the lattice should produce the same signature.

**Proposed fix.** Three options, increasing cost:

1. **Lattice sweep when a phase becomes inaccessible** (cheapest backend fix). In `Lattice::dissolvePhase`, when `dim_isite == 0` AND `count_ > 0` AND the count is below a threshold (e.g. `< 1e-5` of total voxels), sweep the residual voxels directly to electrolyte/void and update the DC moles accordingly. This bypasses the interface system entirely for tiny encapsulated remnants. Risk: charge balance — sweeping requires re-balancing IC moles the same way `checkICMoles` does.
2. **Adaptive-timestep oscillation detector**. Add a counter for "consecutive cycles where `dim_isite=0` triggered a GEM recall for the same phase"; after N (e.g. 20) such cycles, treat the phase as effectively-locked, suppress it from the kinetic-constraint denominator (so dt is no longer clipped), and let the simulation continue with the residual voxels frozen in place.
3. **Pre-run heuristic**: when silica fume volume fraction exceeds a threshold (~5%), default ettr (and possibly other AFt phases) to suppressed in the simparams generator, with a UI note. Cheapest UX path but kills early-age realism — ettringite formation in the first hours is a real and important kinetic event for cement chemistry.

Long-term, (1) + (2) together are the right answer; (3) is a workaround for the UI to surface.

**Files.** `backend/thames-hydration/src/thameslib/Lattice.cc` (`dissolvePhase`, `changeMicrostructure`); `backend/thames-hydration/src/thameslib/Controller.cc` (`computeKineticsBasedMaxTimestep`, the kinetic-constraint clipping path); `backend/thames-hydration/src/thameslib/AdaptiveTimeController.{h,cc}` (oscillation-detector state).

**Workarounds available during alpha.** Add the trapped phase to `suppressed_phases` in simparams (via the Hydration Product Selector — uncheck the phase before launching). For cement + silica-fume systems specifically, uncheck `ettr` so GEMS routes sulfate straight to monosulf-AlFe / C4AsH14 from the start with no AFt → AFm transition. The 26 trapped voxels at 12 days are chemically negligible (3×10⁻⁶ of system volume). Alternative workaround: assign the affected phase a slow Pozzolanic kinetic model so it drains gradually instead of GEMS demanding instantaneous full dissolution at conversion time.

---

### Mix Design auto-save: surface Pydantic ValidationError instead of silently failing

**LANDED 2026-12-26 (alpha.5).** The auto-save raises an error with readable text, Create Mix shows it in a dialog and stops, and the operation folder is created only just before its first file is written (and removed again if it is still empty after a failure). The two related name problems (a used name saved an extra design on every click; `my/mix` was refused although the page said it would be saved as `mymix`) were fixed the same day.

**Identified:** 2026-06-04 (Session 47, root-causing the empty `ccr152-ws45-32` orphan folder).

**Symptom.** User entered a system size of 32 in the Mix Design panel and clicked Generate. The operation folder was created at `~/Library/Application Support/THAMES/operations/ccr152-ws45-32` but stayed empty: no input file, no `micgen` launch, no error dialog, no toast, no status-bar message. From the user's perspective the click did nothing. The only evidence was a buried `❌ Error auto-saving mix design` line in `thames.log` showing a Pydantic `ValidationError` with `Input should be greater than or equal to 50` for `system_size`. (The schema constraint itself was also wrong — a stale `ge=50` on the legacy `system_size` field while the per-axis `system_size_x/y/z` allow `ge=25`. That part was fixed in-session by relaxing `mix_design.py:154` and `:255` to `ge=25, le=400` to match the per-axis bounds.)

**Root cause.** `MixDesignPanel._auto_save_mix_design_before_generation` (around `mix_design_panel.py:5628`) wraps the `MixDesignCreate(**data)` call in a broad `try/except` that logs the traceback and returns `None`. The caller in `_generate_microstructure_input` (or equivalent) checks for `None` and logs `No saved mix design ID - cannot generate input file` — and then **just returns**. No `MessageDialog`, no status update. The empty folder was created earlier in the flow (the `Created mix folder` log line precedes the validation), so the failure also leaves orphan directories that have to be cleaned up via Sync with Filesystem.

This pattern (catch → log → return None → silently abort) is the same shape as Bug 2 from Session 44 (orphan widget calls from a background thread). Both expose the same underlying issue: errors that should be user-visible are being demoted to log noise.

**Proposed fix.** In `_auto_save_mix_design_before_generation`, distinguish `pydantic.ValidationError` from other exceptions. For the ValidationError path:

1. Pretty-format `e.errors()` into a human-readable list (`field` → `msg`).
2. Show a `Gtk.MessageDialog(MessageType.ERROR)` with the list of failing fields, parent set to the panel's toplevel window.
3. Still return `None` so the caller aborts — but the user knows why.

For the unexpected-exception path, keep the current log-and-return behavior but also pop a "An unexpected error occurred — see the log file at ~/Library/Application Support/THAMES/logs/thames.log" dialog. Silent failure is the bigger UX bug than the specific schema rejection.

**Defense in depth.** Also do not create the operation folder until after auto-save succeeds. Current order: create folder → extract data → validate → fail. Better order: extract data → validate → create folder → write input file. Eliminates the empty-orphan-folder side effect entirely.

**Files.** `src/app/windows/panels/mix_design_panel.py` (`_auto_save_mix_design_before_generation` and its caller; also the folder-creation order).

**Workarounds available during alpha.** If a microstructure generation "does nothing," check `~/Library/Application Support/THAMES/logs/thames.log` for a `❌ Error auto-saving mix design` line near the end. The Pydantic message identifies the offending field. On Windows, the log path is `%LOCALAPPDATA%\THAMES\logs\thames.log`.

---

### Dead VCCTL elastic path in the Elastic Moduli panel and services

**Kind:** release hygiene. **Identified:** 2026-11-17 (alpha-4.3 item 4).

alpha-4.3 removed the Elastic page's "Generate Input File" button, its handler and `_create_operation_from_form`, which wrote a VCCTL `elastic_input.txt` that THAMES never uses. The rest of that path is still in the tree and unreachable: `ElasticModuliPanel._launch_vcctl_elastic` runs only when `thames_mode` is off, which never happens in THAMES; it is the last caller of `ElasticModuliService.generate_elastic_input_file` and of `services/elastic_input_generator.py` (including its own copy of `cement_psd.csv` handling). Delete them together, after confirming `thames_mode` has no other meaning.

---

### Mix component "volume_fraction" stored as mass fraction / SG, not a volume fraction

**Kind:** latent bug class. **Identified:** 2026-11-18 (alpha-4.3 item 8c).

Each binder component saved in `mix_design.components` carries `volume_fraction = mass_fraction / specific_gravity` (`mix_design_panel.py:1838`), never normalized: for TestConc01's MyCement it is 0.0629 where the true concrete volume fraction is about 0.138. `mix_service._calculate_volume_fractions` computes normalized values on its own path, and since alpha-4.3 Elastic computes aggregate fractions from masses and SGs, so neither reads it. Remaining readers seen: microstructure metadata (`models/microstructure_operation.py:199`) and mix reload (`mix_design_panel.py:5641`). Trace every reader; then either store the normalized value or rename the field to what it is.

---

### Concrete-scale "what-if" overrides in Elastic Moduli (decided against for alpha-4.3)

**Kind:** research direction. **Discussed:** 2026-11-17.

Idea (Jeff): let the user override aggregate volume fractions, air, aggregate K/G or gradings in the Elastic form to ask concrete-scale what-if questions; the paste microstructure and hydration are unchanged, so no new hydration is needed. alpha-4.3 instead makes every field read-only (values come from the mix) and always includes the ITZ. Issues found before deciding: (1) Concelas sets paste = 1 - fine - coarse - air, so changing air or an aggregate fraction silently changes the paste fraction; (2) overrides can only change aggregates present in the mix; (3) grading overrides need the grading editor, not a file path; (4) "Include ITZ" currently gates the whole Concelas run, so a no-ITZ option needs a Concelas mode with ITZ = paste; (5) **provenance**: results for many different concretes would sit under one hydration folder, hard to sort out later (Jeff's deciding point). If revisited: record only fields that differ from the mix, mark such operations visibly, and consider putting them in their own folder.

---

### Site-saturation gating for heterogeneous CNT (θ < 180°)

**Identified:** 2026-07-23 (Session 51, CNT integration Step 7 correction).

**Context.** The CNT rate calculation currently returns a fractional voxel count whenever `nucleation_.has_value()` and `S > 1`, symmetrically for `StandardKineticModel` and `PozzolanicModel`. This is physically correct for **homogeneous** nucleation (θ = 180°): every electrolyte voxel is a valid site, so the "site saturation" regime (nucleation blocked because sites are scarce) never engages in practice.

For **heterogeneous** nucleation (θ < 180°) — planned for C-S-H, ettringite, and other later phases — nuclei form only on scarce substrate voxels. In that regime the available site count is a genuine physical constraint that must limit the CNT rate, otherwise the model over-produces nuclei at high S.

**Proposed fix.** When heterogeneous CNT is added, extend `computeNucleationVoxels` (both Standard and Pozzolanic paths) to divide by an available-substrate-voxel count and cap the fractional-voxel result when that count is small. Implementation depends on which phase's substrate is being sampled and how substrate voxels are identified; probably a lookup into `Lattice::count_[substrateID]` gated by the `theta_deg` parameter in `NucleationParameters`.

**Files.** `backend/thames-hydration/src/thameslib/StandardKineticModel.cc`, `PozzolanicModel.cc`, possibly `NucleationRate.h/.cc` if the gating math is factored out.

**Not blocking alpha.** No θ<180° phase is enabled by default; homogeneous portlandite nucleation is the only Step-6-configured example.

---

### Refactor Lattice::changeMicrostructure into extracted helpers

**Identified:** 2026-07-24 (Session 51, backend audit sweep).

**Context.** `Lattice::changeMicrostructure` (Lattice.cc:3676–4534, 859 lines in a single function body) is the microstructure-update workhorse called every cycle after GEMS equilibration. Its original author's own `@todo` at Lattice.cc:3720 says "This function is very large; consider breaking it into small pieces for ease of maintenance and readability." First-year grad students consistently get stuck here first — it's the widest single-method complexity in the backend.

The function has clearly-separable responsibilities that can each become a private method. A skim of the current body identifies at least seven blocks:

1. **Bookkeeping / recall accounting** (lines ~3682–3717): argument handling, recall-cycle diff vector cleanup, static call counting, porosity vector refresh from ChemicalSystem.
2. **Load target state from ChemicalSystem** (~3717–3780): reads target volume fractions and phase names, calls `adjustMicrostructureVolumes`, logs before/after volumes.
3. **Compute per-phase target voxel counts** (~3809–3838): converts target volumes to integer voxel counts (`netsites` deltas).
4. **Sulfate-attack transformation branch** (~3839–4132, ~293 lines): huge conditional block that only runs when `simtype == SULFATE_ATTACK` and `time > sulfateAttackTime_`. Handles molar-volume ratios for phase transformations, crystallization-pressure calculations, and post-transformation microstructure updates. Two existing `@todo` markers inside note "Find out why we need to do all of this just because there will eventually be sulfate attack" — a clear signal this block deserves its own function AND its own audit.
5. **Standard normalization branch** (~4133–4193): the `else` for non-sulfate-attack cycles, computes voxel counts from normalized volume fractions.
6. **Partition into dissolve vs grow lists** (~4194–4220): iterates from `FIRST_SOLID`, splits phase IDs into two vectors based on `netsites` sign. An existing `@todo` at line 4224 notes "Consider making the starting index more general."
7. **Grow-list ordering + dissolve/grow execution** (~4220–4285 dissolve, ~4285–end grow): calls `dissolvePhase()` and `growPhase()` in turn, with GEMS-recall bookkeeping if either fails.

**Proposed fix.** Extract each block into a private method with a descriptive name and clear inputs/outputs. Candidate signatures:

```cpp
// bookkeeping / recall accounting
void trackChangeMicrostructureCall(int recalls,
                                   const vector<int> &vectPhIdDiff,
                                   const vector<int> &vectPhNumDiff);

// target-state ingestion
void loadTargetVolumesFromChemSys(vector<double> &vol_next,
                                  vector<string> &phasenames,
                                  int cyc);

// integer voxel-count computation
void computeNetVoxelCounts(const vector<double> &vol_next,
                           vector<int> &netsites);

// sulfate-attack path (large; probably breaks further into 3–4 sub-methods)
int handleSulfateAttackTransformation(double time, int cyc, ...);

// dissolve/grow partitioning
void partitionPhasesByNetChange(const vector<int> &netsites,
                                vector<int> &dissPhaseIDVect,
                                vector<int> &growPhaseIDVect);

// execution (or two methods, one per direction)
int executeDissolutions(vector<int> &dissPhaseIDVect, ...);
int executeGrowths(vector<int> &growPhaseIDVect, ...);
```

`changeMicrostructure` itself then becomes an orchestrator: ~40 lines of numbered calls to the extracted methods, each with a one-line comment saying what stage it represents.

**Constraints and validation.** This is a behavior-preserving refactor. No observable simulation output should change. The verification pattern from the CNT integration (§7 in `docs/CNT_ARCHITECTURE.md`) applies:

- Standalone math tests (already in place) must stay green.
- CNT-off byte-parity: rerun `HY-ccr152-ws45` (Portland) and diff every CSV column against a pre-refactor baseline; expect 100% identity for the first 20 cycles minimum.
- Sulfate-attack path: rerun one archived sulfate-attack config end-to-end (e.g. from the Session-31/32 SA test set) and diff outputs. This is critical because the SA block is the largest extracted piece and the least frequently exercised.

**Suggested sequencing.** Do the extraction in this order to keep each PR reviewable:

1. Extract blocks 1–3 (bookkeeping, target-state ingestion, netsite computation). Small, low-risk. Verify byte-parity.
2. Extract block 6 (partitioning) and blocks 5+7 (normalization + execution). Medium risk; touches the hot path. Verify byte-parity.
3. Extract block 4 (sulfate-attack transformation). Largest and least-familiar block; may require breaking further into sub-methods once the code is isolated. Verify against a real SA config.

**Files.** `backend/thames-hydration/src/thameslib/Lattice.h` (new private method declarations) and `Lattice.cc` (extraction body). No other files touched unless the extracted methods need to become public.

**Why this is worth doing.** Beyond readability, the extracted methods become unit-testable in isolation. The sulfate-attack block in particular carries known design debt (per the existing `@todo` markers) that is invisible while it's buried inside a 859-line function. Extracting it makes the debt actionable.

---

### Backend documentation gaps (systemic)

**Identified:** 2026-07-24 (Session 51, backend audit sweep).

**Context.** A systematic pass through `backend/thames-hydration/src/thameslib/` fixed obvious misleading docstrings (Standard/Pozzolanic model @briefs, `KineticModel` "not used" claim), added rationale to a handful of magic numbers (`stepTimeTHR_`, `elemTimeInterval`, `corPorCSHQ`, `seedRNG`), and added lifecycle notes to `Site::visit_` and cross-references to `docs/CNT_ARCHITECTURE.md`. Larger structural gaps were flagged for later:

1. **`Lattice::changeMicrostructure`** — Refactor tracked as its own dedicated entry below ("Refactor Lattice::changeMicrostructure into extracted helpers").
2. **Phase-ID conventions** are scattered across `global.h` (VOIDID, ELECTROLYTEID, FIRST_SOLID, clinker IDs), `Site.h` (isPorousSolid boundary check), and `Lattice.cc` (many bare integer comparisons). Belongs in a `docs/PHASE_IDS.md` reference document with the ordering convention documented once, cross-referenced from the code.
3. **`Exceptions.h`** — every class here follows the same shape and would benefit from a shared base class; noted in the file docstring.
4. **`RanGen`** — RNG state is process-global via `ran3.cc` statics. Warning added to `ran3.cc` header block; if THAMES is ever parallelized this must be replaced.
5. **`Interface.cc`** — the `Interface` class has hazardous non-owning pointer semantics (constructor takes `Site*` refs whose lifetime it doesn't manage). No fix; noted for a future ownership pass.
6. **`ElasticModel` family** (`ThermalStrain`, `AppliedStrain`) — Voigt-notation index mapping documented once (lines 101-109 in `ElasticModel.h`) but used throughout without reminders; `hasAggregateSlab_` gates ITZ vectors without explanation. Not touched.
7. **`Site.h` position fields** (`inGrowInterfacePos_`, `inDissInterfacePos_`, `inGrowthVectorPos_`, `inDissolutionVectorPos_`) — four fields, subtly different roles, no overview of which is current/stale/updated-when. Not touched.
8. **Legacy commented-out code blocks** — Controller.cc has a large commented-out sulfate-attack path (lines ~1703-1819); Lattice.cc has forward-designed `nucleatePhaseAff` calls commented out at Lattice.cc:1342 and 1701. Not touched (some are intentional design breadcrumbs, some are stale; requires per-block judgment).

**Proposed fix.** Assign each numbered gap above as a stand-alone documentation task. None require code changes to the underlying behavior; each is a targeted comment / docstring / architecture-doc addition. Priority: (1) is highest-value because `Lattice::changeMicrostructure` is where every new grad student will get stuck first.

**Files.** Scattered across `src/thameslib/`. Any doc-only PR should cite this TODO entry so the audit trail is discoverable.

---

### UI support for CNT (nucleation) parameter input

**Identified:** 2026-07-23 (Session 51, CNT integration Step 6).

**Context.** The CNT integration thread added a per-phase `nucleation` sub-block to `kinetic_data` in `simparams.json` (fields `gamma`, `theta`, `A0` — each with `value` / `range` / `provenance` sub-fields per the Session-50 schema decision) plus a top-level `useNucleationKinetics` boolean and `nucleationCapFraction`. The C++ backend fully consumes these; the GTK UI does not yet expose them. Alpha testers who want to enable CNT for a phase have to edit `simparams.json` by hand after the UI generates it.

**Proposed fix.** Extend the Hydration Panel's per-phase kinetic-editor dialog so that when the user selects Standard (or Pozzolanic, once Step 7 lands) as the model type for a phase, an optional "Nucleation" section appears with three parameter widgets (γ, θ, A₀) matching the JSON structure. Add a global switch (checkbox) in the Hydration Panel for `useNucleationKinetics` and a spin-button for `nucleationCapFraction`. Round-trip via the same `simparams_service.py` that already handles suppression state.

**Files.** UI-side: `src/app/windows/panels/thames_hydration_panel.py`, `src/app/widgets/microstructure_phases_editor.py`, `src/app/services/simparams_service.py`, plus preferences persistence.

**Workarounds available during alpha.** Users can hand-edit `simparams.json` in the operation folder before launching a run. Not friendly; documenting the JSON schema in the User Manual would help.

---

### CNT vs. Lattice::changeMicrostructure mass-balance mismatch

**Identified:** 2026-07-24 (SaturatingRateModel Step S4 validation).

**Context.** CNT for Portlandite in `HY-ccr152-ws45-sat-portlandite-cnt` shows the following pattern every cycle once Portlandite SI climbs into the 9–10 range:

1. `computeNucleationVoxels` returns ~1e5 voxels/cycle at S ≈ 10.
2. The adaptive-timestep cap fires and shrinks dt so N_want ≈ N_cap (~92,000 voxels ≈ 1.2 % of lattice).
3. `Lattice::nucleatePhaseRnd` successfully places ~92,000 voxels of Portlandite into random electrolyte sites; `count_[Portlandite]` jumps from ~125 to ~91,800.
4. GEMS runs with `DCLowerLimit == DCUpperLimit == DCMoles_after_placement`, GEMS returns OK.
5. `Lattice::changeMicrostructure` then reports `sites to grow/dissolve: -91,707` for Portlandite — reverting to `newsites: 125`.

Ca-in-solution can only support ~125 voxels of Portlandite; GEMS' `vfrac_next` reflects the mass-balance limit, and `changeMicrostructure` uses vfrac_next rather than DCLowerLimit as its target. Net growth ends up at 2–5 voxels/cycle at SI ~ 10 (stuck), instead of tracking Ca influx smoothly.

The Standard-model Step-6 6b baseline stalled at the same point because Standard's Eq-6 rate law diverges at high S. SaturatingRate replaced that divergent rate law with a saturating one and cleared 6b's dt collapse — the run makes it past the stall — but the CNT+GEMS mass-balance conflict now dominates the throttle. This is orthogonal to the SaturatingRate work.

**Proposed fixes (three, in ascending correctness):**
- **(a) LANDED 2026-07-24 as a guardrail** — CNT cap now accounts for aqueous IC mass availability, not just electrolyte-voxel count. `computeNucleationBasedMaxTimestep` in `KineticController.cc` computes `N_mass_cap = min_over_ICs(aqICMoles[ic] / (vVoxel/vMolar_DC * DCStoich[ic]))` and uses `min(nCap_electrolyte, N_mass_cap)`. Prevents CNT from overshooting when a required IC is legitimately scarce. **Does not resolve the Portlandite-in-Portland-paste symptom.**
- **(b) SUPERSEDED by investigation 2026-07-24** — The earlier framing of Option (b) ("`Lattice::changeMicrostructure` should treat `DCLowerLimit` as a floor") was based on the hypothesis that GEMS was returning `DCMoles` below the placed floor. The investigation entry below disproved that hypothesis: GEMS respects the constraint exactly. The actual root cause is that `microPhaseVolume_[]` is not refreshed from GEMS output for kinetic phases, so `Lattice::changeMicrostructure` reads a stale zero value. The fix now lives in the CNT placement block, not in `changeMicrostructure`. See the next entry.
- **(c)** Split CNT into "just nucleate a seed, let SaturatingRate do the growth". This is the physical model — CNT gives you a critical nucleus, then the phase grows by ion attachment which the rate law handles. Sub-voxel nuclei would need fractional-voxel bookkeeping (deferred to the transport-kinetics thread).

Option (c) is the eventual right answer for the physical model. The next entry (root cause diagnosed 2026-07-24) is the near-term correct fix.

**Files.** `backend/thames-hydration/src/thameslib/KineticController.cc` (mass cap landed at `computeNucleationBasedMaxTimestep` ~line 1853), `backend/thames-hydration/src/thameslib/Lattice.cc` (changeMicrostructure — for option (b)), `backend/thames-hydration/src/thameslib/StandardKineticModel.cc` / `SaturatingRateModel.cc` (if the fractional-voxel path is taken for option (c)).

**Workarounds available now.** For alpha, users who enable CNT on a phase whose supersaturation runs far above the calibration onset should expect throttled growth. Portlandite in Portland pastes is the most affected. SaturatingRate without CNT is well-behaved and recommended.

**Evidence.** `~/tmp/thames-satrate-val/comparison.png`, `~/tmp/thames-satrate-val/saturating_rate_validation.md`.

---

### CNT placement uses wrong scale: physical m³/mol instead of normalized per-100g reference — **FIXED 2026-07-27**

**Identified:** 2026-07-24 during Option-(a) mass-cap follow-up.
**Root cause diagnosed:** 2026-07-24 via two rounds of debug instrumentation — first around `ChemicalSystem::calculateState`'s `GEM_run(true)` (proving GEMS respects the CNT-lock exactly), then inside the CNT placement block (proving the placed-mass values themselves are ~10^7× too small).
**FIXED:** 2026-07-27 via the three-part fix outlined in "Proposed fix" below (rescale + microPhaseMass sync + PozzolanicModel guard). CNT-placed Portlandite voxels now persist through `Lattice::changeMicrostructure` and grow measurably every cycle. Verified against all three gates. **The fix uncovered a downstream calibration issue — see "CNT Portlandite calibration is now way too aggressive" below.**

**Symptom.** CNT places ~92,000 Portlandite voxels each cycle at SI ≈ 10; GEMS accepts and holds the placed `DCMoles` at the locked value (verified: violation < 1e-21 modulo FP round-off); but `Lattice::changeMicrostructure` reads `vfrac_next[Portlandite]` ≈ 6e-6 (corresponding to ~48 voxels), not ~1.15e-2 (92 000 voxels), and dissolves ~91,950 of them. Net growth: ~2–5 voxels/cycle.

**Mechanism (two-part).**

**Part A — scaling bug in CNT placement (present since Session 51, sole failure mode):**
`KineticController.cc:1478–1481` computes:
```cpp
double vVoxel = lattice_->getVolumePerVoxel();       // 1e-18 m³ physical
double vMolar = chemSys_->getDCMolarVolume(dcId);    // 3.31e-5 m³/mol physical
double moles = static_cast<double>(nPlaced) * vVoxel / vMolar;
```
But `DCMoles_[]` in THAMES is stored in the **normalized "per 100 g of total solid" reference frame**, not in physical moles. Verified: startup Alite DCMoles = 0.298 mol matches (68.8 g Alite) / (228 g/mol) = 0.302 mol per 100 g, and `Lattice::normalizePhaseMasses` at `Lattice.cc:815, 834, 857` establishes this convention with the comment "microPhaseMass has units of grams per cm3 of whole microstructure" and the 100/initSolidMass_ scale factor.

For 92,000 voxels of Portlandite the correct normalized DCMolesPlaced is:
```
DCMolesPlaced = nPlaced * 100 / (numSites * vMolar * 1e6 * initSolidMass_)
             ≈ 92000 * 100 / (8e6 * 3.31e-5 * 1e6 * 2.05)
             ≈ 1.7e-2 mol per 100 g solid
```
Session 51's formula gives 2.79e-9 — **six orders of magnitude too small**. Because GEMS respects `DCLowerLimit == DCUpperLimit`, GEMS's returned DCMoles is also six orders of magnitude too small, and `microPhaseVolume_[Portlandite]` (however it is computed downstream) reflects that microscopic amount.

**Part B — kinetic-phase microPhaseVolume_ update (previously suspected as sole cause, now identified as second-order):**
Even if Part A were fixed by rescaling the CNT moles calc, `ChemicalSystem::calculateState` line 2763 zeroes `microPhaseVolume_[i]` only for NON-kinetic phases (`if (!isKinetic_[i])`), and the fill loop at line 2822 is similarly gated. For a kinetic phase like Portlandite in a SaturatingRate-plus-CNT config, `microPhaseVolume_` is not refreshed from GEMS output — it is maintained by `KineticController::updateMicroPhaseMasses(pid, scaledMass, 1)` at `KineticController.cc:1621` inside `updateKineticStep`. But `updateKineticStep` only fires when `numSitesNotAvailable > 0` (recall path), and it uses the KineticModel's own `scaledMass_` field, which for a CNT-controlled bypassed phase is 0.

**Part-A + Part-B together are why the pattern occurs.** Fix Part A alone might not be sufficient — even if DCMoles is correctly ~1.7e-2, `microPhaseVolume_[Portlandite]` still needs an active update path or it stays stale.

**Debug output confirming Part A** (from a debug print inside the CNT placement block, first CNT firing at cyc=10 with 15 voxels):
```
[CNT-FIX-DBG] cyc=10 Portlandite nPlaced=15 moles=4.54e-13 placedMass(g)=3.36e-11
              microPhaseMass=3.36e-11 microPhaseVolume=1.5e-17
```
3.36e-11 g is picograms, not the ~10^-4 g/100g scale that would match Portlandite's target vfrac.

**Debug output confirming Part B** (from `[CNT-DBG PRE-GEM]` / `[CNT-DBG POST-GEM]` around `GEM_run`):
```
[CNT-DBG PRE-GEM]  cyc=11 DC[161]=Portlandite DCMoles=2.79e-9  DCLowerLimit=2.79e-9  DCUpperLimit=2.79e-9
[CNT-DBG POST-GEM] cyc=11 DC[161]=Portlandite DCMoles=2.79e-9  violation=-4e-25
```
GEMS returns exactly what it was told. Bug is not in GEMS.

**Proposed fix (still small, but more involved than initially estimated; ~2–4 hours).**

1. **Rescale the CNT placement's `moles` computation** in `KineticController.cc` to the normalized-per-100g reference the rest of THAMES uses. The formula mirrors `Controller.cc:1296–1300` which does the analogous conversion in the recall path:
   ```cpp
   double vfracPlaced = static_cast<double>(nPlaced) /
                        static_cast<double>(lattice_->getNumSites());
   double microPhaseMassPlacedPerCC = vfracPlaced *
                                       chemSys_->getDCMolarMass(dcId) /
                                       chemSys_->getDCMolarVolume(dcId) /
                                       1.0e6;                              // g/cm³
   double placedMass = microPhaseMassPlacedPerCC * 100.0 /
                        lattice_->getInitSolidMass();                       // g per 100g solid
   double moles = placedMass / chemSys_->getDCMolarMass(dcId);              // mol per 100g solid
   ```
2. **Then** also update KineticModel's `scaledMass_` and `chemSys_->microPhaseMass_` via `updateMicroPhaseMasses` (as I initially proposed), so kinetic phases carry correct per-cycle volume for `changeMicrostructure` regardless of whether the recall path fires.
3. Add `setScaledMass` setter to `KineticModel` base class (all subclasses inherit).
4. Update `scaledMassIni_[midx]` in the CNT block for recall-path baseline consistency.
5. In `PozzolanicModel::calculateKineticStep`, soften the `throw` when `initScaledMass_ == 0 && nucleation_.has_value()` to `DOR = 0.0`. (Currently protected by the zero-mass bypass; that protection disappears once CNT gives the phase nonzero mass.)

**Verification required after fix:**
- CNT-off byte-parity on `HY-ccr152-ws45` — no perturbation of non-CNT paths (dispatch inert without `useNucleationKinetics_`).
- 4b re-run (`HY-ccr152-ws45-sat-portlandite-cnt`) — Portlandite grows past ~120 voxels smoothly, dt no longer collapses at cycle 11, sim reaches at least 24 h in reasonable wall time.
- `test_nucleation_rate` and `test_saturating_rate` still pass.
- Portlandite equilibrium volume fraction converges to the physically expected ~14% (matches Session-46 archive).

**Trace of the failed first attempt** (2026-07-24, reverted):
Only added the Part-B fix (setScaledMass + updateMicroPhaseMasses). Because the mass passed through was still on the Part-A wrong scale (~3e-11 g per placed voxel), microPhaseVolume ended up at ~1.5e-17 m³ per 15 voxels — vfrac ~1.9e-13 → newsites ≈ 1. The fix did what it said (kept microPhaseVolume in sync with what the placement code claimed), but what the placement code claimed was 7 orders of magnitude smaller than physical reality. Both parts must be fixed together.

**Supersedes** the earlier "CNT vs. Lattice::changeMicrostructure mass-balance mismatch" Option (b) proposal. The `changeMicrostructure` code itself is correct — the input volumes are the problem. Option (c) (split CNT into "nucleate seed, let rate law grow") remains the eventual right answer for the physical model but is unnecessary for the immediate throttle.

**Files.**
- `backend/thames-hydration/src/thameslib/KineticController.cc` — CNT placement block ~line 1477 (rescale moles + add microPhaseMass sync)
- `backend/thames-hydration/src/thameslib/KineticModel.h` — add `setScaledMass` setter to the base
- `backend/thames-hydration/src/thameslib/PozzolanicModel.cc` — soft-guard the `initScaledMass_ == 0` throw when `nucleation_.has_value()`
- `backend/thames-hydration/src/thameslib/ChemicalSystem.cc` — reference only (`updateMicroPhaseMasses` already exists and is the correct hook)

**Reference conversions** (for the fix author):
- Physical vVoxel = 1e-18 m³ per voxel = `lattice_->getVolumePerVoxel()`
- Normalized-per-100g volume per voxel = `initialMicrostructureVolume_ / numSites_` ≈ 9.7e-12 m³ (for 200³ Portland paste at w/c=0.45)
- Ratio ≈ 10^7 (this is the missing scale factor in Session 51's CNT placement)

**Evidence.** `~/tmp/thames-satrate-val/HY-ccr152-ws45-sat-portlandite-cnt/thames.log` (with the two rounds of instrumentation, since reverted). Log excerpts embedded above.

---

### CNT growth model needs JMAK-per-voxel — pure-A₀ recalibration is not sufficient

**Identified:** 2026-07-27 while verifying the CNT scaling bug fix above.
**Interim action:** default A₀ lowered from 1×10³⁰ → 1×10²⁵ /(m³·s) in `docs/CNT_ARCHITECTURE.md`, `docs/CNT_DESIGN_DECISIONS.md`, and (as a placeholder) test-config `nucleation` blocks. This gives bounded behavior for alpha testing but does **not** reproduce Session-46 archive trajectories. Full fix requires the code change described in "The required fix (Option c)" below.

**Context.** Session 50's Python prototype at `~/Research/THAMES-Tests-2026/Scripts/NucleationCNT-Prototype.ipynb` calibrated Portlandite CNT to γ = 0.044 J/m², A₀ = 1×10³⁰ /(m³·s), θ = 180°, targeting "~1 voxel/cycle at S = 4.5 onset" and giving ~7×10⁵ voxels/cycle at S = 10 per the prototype's sanity numbers. Those parameters landed in every subsequent test config.

But that calibration was validated against a **broken production pipeline** where the Session-51 CNT placement code contained the ~10⁷× scaling bug (fixed 2026-07-27, entry above). In the pre-fix world, CNT was requesting the correct number of voxels but the placed mass was rolled back to picogram levels by `Lattice::changeMicrostructure`. Net effective placement was ~1–5 voxels/cycle regardless of what CNT nominally requested. The prototype's numbers were consistent with the intent, but the intent never landed in production.

With the fix applied, CNT-placed voxels persist. And at Portland-paste SI (which climbs past 10 within an hour), the prototype-calibrated CNT rate produces ~50–70 k voxels/cycle of Portlandite. Observed 4b re-run at `~/tmp/thames-satrate-val/HY-ccr152-ws45-sat-portlandite-cnt/`:

| cycle | sim t (h) | Portlandite vfrac | notes |
|---|---|---|---|
| 19 | 0.90 | 0.086 (8.6%) | CNT just fired |
| 29 | 0.92 | 0.175 (17.5%) | already above 24 h target |
| 39 | 0.93 | 0.248 (24.8%) | still climbing |
| 49 | 0.94 | 0.308 (30.8%) | grossly unphysical |
| 52 (exit) | 0.94 | 0.324 (32.4%) | — |

Session-46 archive shows ~14% Portlandite at 24 h — physically expected for Portland paste. We're at 32% at 0.94 h with cement DOR only 1.5%. Mass-balance check: 1.5% DOR × 0.68 (Alite fraction) × 0.30 (stoich Portlandite from Alite) = ~1.3% expected Portlandite. Observed 24% by mass — ~18× overshoot.

SI_Portlandite trajectory keeps climbing (4.6 → 10.6 over the observed cycles), so CNT keeps firing at the "S ≥ 10" rate; it's not a positive-feedback bug in the code but a rate-law calibration issue.

**Root cause of the overshoot.** The prototype's simplifying assumption — "each placed voxel implicitly absorbs the post-critical sub-voxel-scale growth" — breaks down at high S. Nature produces critical nuclei of ~1 nm size; a lattice voxel is ~1 µm. The ratio is (1e-9/1e-6)³ = 10⁻⁹. So one nucleation event ≠ one voxel; one voxel ≈ 10⁹ nuclei's worth of Portlandite. At S = 10 the true nucleation rate might be 7×10⁵ events/cycle, which is only ~7×10⁻⁴ voxels-worth if we didn't over-count. The prototype over-counts by a factor of 10⁹.

**Empirical sweep confirming pure-A₀ recalibration is insufficient** (2026-07-27, in `~/tmp/thames-cnt-recal/`):

| A₀ | end sim t (h) | Portlandite vfrac | SI_Port | verdict |
|---|---|---|---|---|
| 1×10³⁰ (Session-50) | 0.94 | 32.4% | 10.5 | 20× over-nucleation |
| 1×10²⁶ | 1.80 | 21.9% | 121 | still overshoots; SR area-catalyzed runaway |
| 1×10²⁴ | 1.97 | 0.40% | 172 | onset delayed, SR too little area, SI runaway |
| 1×10²² | 2.35 | 0.008% | 326 | very slow CNT, SI unphysical |
| 1×10¹⁰ | 1.96 | 0 | 168 | CNT never fires; SR bypassed at zero mass |

**No A₀ in the swept range recovers Session-46's ~14 %-at-24-h trajectory.** Two competing failure modes:

- **A₀ too high (≥ 10²⁶):** CNT places abundant nuclei; SR growth (rate ∝ area ∝ mass) is exponential; cement dissolution keeps SI ≈ 10 as CNT+SR consume Ca; Portlandite overshoots equilibrium volume fraction rapidly.
- **A₀ too low (≤ 10²⁴):** CNT places minimal nuclei; SR has too little area to consume Ca fast enough; SI accumulates unphysically to 100 – 300+; Portlandite grows very slowly regardless.

Middle ground does not exist for this system: SR growth's exponential-in-mass nature means once CNT places any nuclei, growth accelerates to consume Ca as fast as cement dissolves it. Both the initial nucleation rate (CNT) and the growth-to-voxel-scale rate (SR) are compressed into the same "place a voxel" event in the current model. That's the physics limitation, not a calibration knob.

### The required fix — JMAK-per-voxel growth model (design revised 2026-07-28)

The physical model that would reproduce Session-46 trajectories has two independent processes operating at different length scales:

1. **Nucleation** — creates critical nuclei (~1 nm size) at rate J(S) per unit volume of electrolyte per unit time. Discrete events distributed among voxels via Poisson statistics.
2. **Growth** — ion attachment onto existing nuclei, with linear velocity G(S) derived from the SaturatingRate (or Standard) surface-normal rate law. Once nuclei impinge on each other within a voxel, growth stalls locally.

In the current code both are conflated into "place a whole voxel of the phase" at the CNT step. Nature does not: critical nuclei are ~1 nm, a lattice voxel is ~1 μm, and the Poisson math says at low S the events distribute one-per-voxel while at higher S multiple events land in the same voxel and grow-and-impinge internally.

**Revised design (2026-07-28) — Johnson–Mehl–Avrami–Kolmogorov per voxel.**

The user's insight (session ending 2026-07-28) is that this scenario is exactly what JMAK was formulated for: random nucleation + finite-velocity growth + Poisson impingement in a fixed volume. Applying JMAK at the *voxel* scale gives:

- **Between voxels:** CNT places nucleation events into random electrolyte voxels via Poisson. A voxel is "seeded" the first time it gets any nucleus. Multi-event coincidence within a single voxel is negligible at low S/early time, but expected at higher S/late time — JMAK handles both regimes.
- **Within a seeded voxel:** internal Portlandite fraction X(t) evolves per JMAK from 0 to 1, driven by:
  - the accumulating extended volume from nucleation events that landed inside during the voxel's history (each contributes `(4/3)π · [∫G(s)ds]³` per nucleus)
  - **Avrami exponent n** (physically defensible in the range n ∈ [2.5, 4] for non-spherical / possibly fractal growth morphologies inside a 1 μm³ voxel)
- **Aggregate lattice sync:** track total transformed volume across all seeded voxels; when the cumulative transformed voxel-count exceeds the number of Portlandite voxels currently in the lattice, place the next voxel via `nucleatePhaseRnd`.

This decouples growth rate from lattice-face surface area, which was the mismatch that made SR ineffective. Growth velocity G(S) is intrinsic; it does not care about our voxel size.

**Why JMAK beats the earlier "sub-voxel accumulator" proposal.** The earlier proposal assumed one nucleus per voxel and drained whole voxels once fractional mass exceeded 1.0. That does not handle the multi-nucleus-per-voxel regime. JMAK's Poisson-impingement statistics captures exactly this case, plus it is a textbook formalism from metallurgy phase-transformation literature.

**Why JMAK beats surface-area-multiplier.** `surfaceAreaMultiplier` in `kinetic_data` would let us scale up the SR rate to compensate for voxel-scale under-counting of true crystal surface area. It has no physical basis and would need to be tuned per phase and per resolution. JMAK is derived from first principles and treats the voxel scale correctly.

**Design decisions to lock during implementation:**

1. **Generation binning granularity.** Two options: (a) per-voxel state — one `X_i` scalar per seeded voxel; (b) age-generation binning — bin voxels by cycle-of-seeding, evolve one `X_c` per generation. (b) is likely sufficient and lighter on memory (~10⁴ generations vs ~10⁵ voxels). Start with (b).
2. **Growth velocity G(S) mapping.** SaturatingRate gives surface-normal rate as mol/m²/s. Convert to linear velocity via `G = r_SR × v_molar` where r_SR is the surface-normal rate at current S. Handles time-varying S via cumulative integration.
3. **Avrami exponent n.** Start with n = 3 (three-dimensional growth, site-saturated nucleation). Range [2.5, 4] is user-tunable via JSON; n outside that range should trigger a validation error.
4. **Boundary rule at X = 1.** A generation with X = 1 has all its voxels fully transformed. Whole voxels are then present in the lattice; further growth into neighboring electrolyte voxels is handled by the *existing* SR-on-lattice-surface machinery (rate law times lattice face area, which is now genuinely the growth surface between Portlandite and electrolyte).
5. **Time-varying J and G.** Use additivity-rule (Ávramov / Šesták) form: extended volume `Y(t) = ∫ J(τ) · V_electrolyte(τ) · [∫_τ^t G(s) ds]^n · (4π/3) · dτ`, discretized cycle by cycle. `X(t) = 1 − exp(−Y(t))`.
6. **Interaction with CNT-lock and Lattice::changeMicrostructure.** DCLowerLimit set based on total transformed volume (seeded voxels × X + Portlandite voxels in lattice). Existing `updateMicroPhaseMasses` call after placement remains valid.

**Complexity.** ~2–3 days of design + implementation + calibration + verification, considerably more than the sub-voxel accumulator proposal. Not "1 day" — reflects the algebra to derive G from SR, plus generation bookkeeping, plus validation against Session-46 without new tuning knobs.

**Blocks.** Alpha-quality CNT-enabled Portlandite trajectories. Also blocks Alite migration for SaturatingRate (Alite + CNT would exhibit the same runaway with the pre-2026-07-28 model).

**Alignment with transport-kinetics thread** (`docs/transport_kinetics_brainstorm.md`). The sub-voxel state added for JMAK gives us scaffolding for future shell-diffusion work. Two problems, one substrate. See memory `project_transport_kinetics_thread.md`.

**Files (proposed for JMAK implementation):**
- `backend/thames-hydration/src/thameslib/JMAKGrowth.h/.cc` — new, pure-math free functions for JMAK integrand and additivity-rule integration (mirrors `NucleationRate.h/.cc` pattern)
- `backend/thames-hydration/src/thameslib/JMAKParameters.h` — new, POD `{n, ...}` for per-phase Avrami-exponent + any morphology parameters
- `backend/thames-hydration/src/thameslib/KineticController.h/.cc` — generation storage per phase; per-cycle update of `Y_c` and `X_c`; whole-voxel drain to the lattice
- `backend/thames-hydration/src/thameslib/StandardKineticModel.h/.cc`, `PozzolanicModel.h/.cc`, `SaturatingRateModel.h/.cc` — expose `getGrowthVelocity(S)` returning m/s
- `backend/thames-hydration/src/thameslib/KineticData.h` — parse `jmak.n` sub-block
- `~/Research/THAMES-Tests-2026/Scripts/NucleationCNT-Prototype.ipynb` — re-derive expected voxels/cycle with JMAK; validate against Session-46 archive

**Superseded design.** The earlier "sub-voxel CNT accumulator + SR-only growth" proposal from 2026-07-27 (Option c initial framing) is not implemented and will not be pursued. See git log entry for the revert.

**Interim workaround (landed 2026-07-27):** A₀ = 1×10²⁵ /(m³·s) as the recommended default in configs and docs. Bounds CNT rate to a value between the "explosive overshoot" and "SI runaway" failure modes. Does not match Session-46 trajectories but does not exhibit either pathology. Onset shifts from S ≈ 4.6 (Session-50 target) to S ≈ 7. Remains in place until JMAK lands.

**Evidence.** `~/tmp/thames-satrate-val/HY-ccr152-ws45-sat-portlandite-cnt/` (original overshoot) and `~/tmp/thames-cnt-recal/cal-A0-1e{22,24,26,10}/` (parameter sweep). Sub-voxel accumulator attempt (reverted 2026-07-28) reached A₀ = 1e30 + seedScaledMassCutoff = 1.0 in the same 4b config and confirmed SR area shortfall as the root cause — SI accumulated to > 100 even with 100 000-voxel seed because SR rate ∝ voxel-scale surface area is 10× too small to keep pace with cement Ca supply.

---

### Delete unused VCCTL legacy files

**Identified:** 2026-04-14 (Session 40).

**Context.** Session 40 removed VCCTL code paths from the Materials Panel, but several legacy files remain:
- `backend/src/elastic.c` — 3,559-line VCCTL-era file; commented out of the build in `backend/CMakeLists.txt` but still in the repo. Contains undefined macros (`INERTAGG`, `C3S`, `vcctl.h`) and would not compile.
- VCCTL-era service classes (`cement_service.py`, `fly_ash_service.py`, `slag_service.py`, `filler_service.py`, `silica_fume_service.py`, `limestone_service.py`) that are no longer called by the UI.

**Proposed fix.** Verify zero callers remain (grep across Python and C++), then delete. Keep commit history as the audit trail.

---

### Audit remaining Standard/SR-driven phases for GEMS-vs-calibration ln K discrepancies

**Identified:** 2026-07-31 (Session 56, immediately after C3S ln K fix)

**Symptom.** Session 55 uncovered a 26.3 ln-unit gap between GEMS's ln K for C3S dissolution (Babushkin/CemData18, ln K = -24.4 at 298.15 K) and the calibration target from Nicoleau/Bullard 2015 (ln K = -50.7). The fix (constant -65,212 J/mol offset to G°(C3S) in `src/data/gems/thames-dch.dat`) landed on 2026-07-31. Every other Standard-model or SaturatingRate-model phase whose rate law was calibrated against a specific ln K may have a similar Babushkin-heritage discrepancy that was masked by Parrott-Killoh (which doesn't use SI at all).

**Progress (as of 2026-08-06, Session 57 audit).**
- **C3S — CORRECTED 2026-07-31.** Constant −65,211.81 J/mol offset. ln K (298.15 K) = −50.70 (Nicoleau/Bullard 2015 target).
- **C3A — CORRECTED 2026-08-06.** Constant −206,549.59 J/mol offset. ln K (298.15 K) = −48.75 (Ye 2022 target). Enormous discrepancy: original GEMS ln K = +34.57 (unphysical, would require ~45 M Ca²⁺ at equilibrium).
- **Portlandite — NO CORRECTION NEEDED.** log K (298.15 K) = −5.20 (matches CemData18 / Sipos 2006).
- **Anhydrite, Gypsum — NO CORRECTION NEEDED.** log K matches CemData18 to within 0.005 units.
- **Ettringite, Calcite — NO CORRECTION NEEDED.** log K matches published values to within 0.02.
- **C2S — CANNOT BE AUDITED without calibration paper.** GEMS ln K (298.15 K) = −40.14. GEMS ΔH°_rxn (298.15 K) = −13.9 kJ/mol looks anomalously small vs C3S (−109 kJ/mol per formula) — potential Babushkin heritage issue latent, but no direct-measurement source to calibrate against.
- **C4AF — CANNOT BE AUDITED without calibration paper.** GEMS ln K (298.15 K) = −11.76.
- **CSHQ end-members (JenD, JenH, TobD, TobH) — NOT AUDITED.** THAMES treats these thermodynamically (no kinetic model), so GEMS K is by definition the operational K. No calibration mismatch possible unless CemData18 itself is questioned.

**Pattern observed.** Anhydrous clinker phases (C3S, C2S, C3A, C4AF — Babushkin heritage) show large ln K discrepancies vs direct dissolution measurements. Aqueous-in-equilibrium phases (Portlandite, sulfates, ettringite, calcite — measured near ambient) match published Ksp exactly. Hypothesis: the Babushkin heritage issue is systematic to phases whose thermodynamic properties were extrapolated from high-T calorimetric measurements to 298 K via estimated Cp curves.

**Remaining work.**
1. Locate or generate calibration ln K for C2S dissolution (Nicoleau's group has published Belite dissolution kinetics but the equilibrium K extraction is harder because C2S dissolves so slowly).
2. Locate or generate calibration ln K for C4AF dissolution (very few clean experimental studies exist).
3. Neither C2S nor C4AF is blocking anything today because both use ParrotKilloh in production. Corrections needed before migrating either to Standard or SR.

**Files.** `src/data/gems/thames-dch.dat` (C3S at line 682, C3A at line 681, both corrected); backups at `src/data/gems/thames-dch.dat.pre-c3s-lnK-fix-20260731` and `.pre-c3a-lnK-fix-20260806`.

---

### C3A ln K correction: revisit T-varying refinement if extreme-T simulations become important

**Identified:** 2026-08-06 (Session 57, C3A ln K fix analysis)

**Symptom.** The constant −206,549.59 J/mol offset applied to G°(C3A) at all 39 T grid points matches Ye 2022 exactly at 298.15 K, and to within ±0.5 ln units across the calibration data range (10–40 °C). But the correction is not truly T-independent — Ye's four data points imply a required shift that varies from −197.5 kJ/mol at 10 °C to −207.7 kJ/mol at 40 °C (~10 kJ/mol range). The constant-shift residual grows to −3.8 ln units at 10 °C (T[3]=283.15 K).

**Deferred to when.** THAMES simulations run predominantly at 20–40 °C where the constant-shift residual is ≤0.5 ln units — matching Session-56's C3S procedure. Cold-weather (<10 °C) or accelerated-cure (>50 °C) simulations of C3A-bearing systems would need the T-varying correction.

**Why not fixed now.** Ye 2022 Section 3.3 gives three candidate T-dependence models (their Eqs 12–14). Within the 10–40 °C data range they agree with each other to within ~1 ln unit. Outside the data range they diverge dramatically:
- Below 281 K: Eq (12) has a hard domain error (`ln(T + c₁)` with c₁=−280.7).
- Above 40 °C: model spread grows from 1.5 ln units at 40 °C to 22 ln units at 80 °C.
- ΔH° at 298 K: Eq(12)=−111, Eq(13)=−155, Eq(14)=−157 kJ/mol (46 kJ/mol spread — even in the data range, T-dependence is uncertain).

Applying any single model as a T-varying correction across the full 277.15–353.15 K GEMS grid would inherit an arbitrary extrapolation choice from a 4-point fit. The improvement over Option A within the trustworthy range (~0.3 ln unit) is smaller than the disagreement among Ye's three candidate models (~0.8 ln unit).

**When to revisit.** (a) Additional C3A solubility data outside 10–40 °C become available; (b) THAMES sponsors need validation of C3A-bearing systems at cold-cure or steam-cure temperatures; (c) a physically-motivated Cp(T) model can be independently constrained from calorimetric data (avoiding the ill-conditioned fit-of-3-parameters-to-4-points issue).

**Files.** `src/data/gems/thames-dch.dat` line 681 (DC[117]); backup of the Session-57 constant-shift edit at `src/data/gems/thames-dch.dat.pre-c3a-lnK-fix-20260806`.

---

### Audit H0 for Standard/SR-driven phases against calorimetric ΔH°_rxn targets

**Identified:** 2026-07-31 (Session 56, C3S ln K fix follow-up)

**Symptom.** The G0-only edit that fixed ln K for C3S didn't touch H0 arrays. Initial concern: enthalpy-of-hydration tracking (for isothermal microcalorimetry prediction) would still reflect Babushkin's H° values, which might be as off as G° was.

**What we found for C3S**: when compared like-for-like against Bullard 2015 Table 2 (via the definitional identity H₃SiO₄⁻ ≡ HSiO₃⁻ + H₂O with ΔG_spec ≈ 0), Babushkin's H°(C3S) gives ΔH°_rxn = −135.8 kJ/mol vs paper's target −137.0 kJ/mol. **Discrepancy is only 1.2 kJ/mol (~1%)** — within paper precision. No H0(C3S) correction needed. The ln K discrepancy that Session 55 uncovered lived in a reference-state offset in how CemData18 relates its stored G0/H0/S0 triple, not in a physical H° error.

**Deferred task**: apply the same like-for-like ΔH°_rxn comparison to every other Standard/SR-driven phase (Portlandite, ettringite, CSHQ end-members, gypsum, C2S, C3A, C4AF, monosulfates) as part of the broader "Audit remaining Standard/SR-driven phases" TODO above. For each phase, compute ΔH°_rxn from GEMS H0 values and compare to the calibration paper's ΔH°_rxn value (if reported). Where discrepancy > 5 kJ/mol, apply a constant H0 offset to that phase alone (procedure mirrors the G0 correction: locate DC index, edit line, verify).

**Motivation**: Jeff wants isothermal microcalorimetry curves as a validation channel for overall hydration kinetics. That requires both accurate reaction rates (via corrected SI/G0) AND accurate ΔH°_rxn per unit reaction (via H0). C3S is covered; the others need to be checked.

**Files.** `src/data/gems/thames-dch.dat` H0 block (line 764+); DC indices as listed in the sibling TODO entry.

---

### Electrolyte `condition: "fixed"` mechanism only tops up, never removes — LANDED 2026-08-22 (Session 59)

**LANDED status.** Option (1) — symmetric IC transfer — applied to `ChemicalSystem::setElectrolyteComposition` by removing the `if (deltaDCMoles > 0)` gate. Ca11mM bias reduced from 12.05 mM (10% high, S57) to 11.58 mM (5% high). Ca22mM bias reduced from 23.55 mM (7% high) to 23.22 mM (5.5% high). Peak total_Si preserved (Ca22mM: 32.20 μM vs S57 31.9 μM; Ca11mM: 104.6 μM vs S57 85.5 μM — the Ca11mM peak-Si increase is physical, consequence of Ca actually being closer to target 11 mM which shifts the CSHQ equilibrium [Si] up).

**CORRECTED 2026-12-26 (backend 6.0.6): the element transfer should not be there at all.** The remaining 5-6 % was not GEMS re-partitioning, as said below. `GEM_from_MT` builds the composition from `DCMoles_` and then adds `ICMoles_`, so setting the DC to its target and also adding the change to `ICMoles_` counted every correction twice. Confirmed from GEMS's own input dumps, then fixed by dropping the `ICMoles_` part. Total Ca at 72 min: 11.03 mM (was 11.66, target 11.0) and 22.02 mM (was 23.25, target 22.0). Peak Si at 11 mM: 85.8 µM (was 104.7; Garrault 85). The peak had risen from 85.5 to about 105 µM with the August fix, which was put down to chemistry at the time.

**Option (2) attempted and reverted.** Tried DCLowerLimit_ / DCUpperLimit_ pinning around targetDCMoles. Tight bounds (±1e-15 or ±1%) caused GEMS convergence failures in Ca11mM at ~cycle 10 (three interdependent pinned species over-constrain the K equilibrium). Loose bounds (±5%) let GEMS solve but had a fatal side effect: pinning the aqueous Ca+2 DC prevented Alite kinetic dissolution's products from leaving the aqueous phase — Alite DOR collapsed from 0.028% to essentially zero over 1.2 h. Option (2) is not a viable belt-and-suspenders; the correct semantics for `condition: "fixed"` is "external reservoir absorbs/supplies", which the symmetric IC-transfer alone models correctly. The residual ~5% drift is GEMS re-partitioning among Ca-bearing complexes and is within any realistic experimental reservoir-precision envelope.

**Original entry preserved below.**

---

**Identified:** 2026-08-06 (Session 57, Garrault-Nonat 2001 validation setup)

**Symptom.** `ChemicalSystem::setElectrolyteComposition` (called every cycle from `calculateState` and `calculateSI`) is supposed to hold a designated DC's aqueous concentration at a user-specified target. It works asymmetrically: when the current DCMoles is below target, it tops up both `DCMoles_` and `ICMoles_` correctly. But when current > target (a dissolving reactant is generating excess of the fixed species), the code sets `DCMoles_[fixedDCId] = targetDCMoles` without reducing `ICMoles_[i]`. Because DCUpperLimit_ for aqueous DCs stays at 1e6 during GEMS solve, GEMS is free to redistribute the excess IC pool back into aqueous phase, so the final concentration ends up above target.

**Empirical demonstration.** In the Garrault validation setup (Session 57), fixing Ca²⁺ + CaOH⁺ + OH⁻ at 17/5/39 mmol/kgw (target total [Ca] = 22 mM, charge-balanced), the first cycle result was [Ca] total = 23.55 mM (+7% over target). Then stabilized at that value for the rest of the 72-min simulation. Same pattern for 11 mM target → 12.05 mM steady (+10% error). Bias size is proportional to per-cycle Alite dissolution rate.

**Root cause.** Enforcement at `ChemicalSystem.cc:4415-4448`:

```cpp
double deltaDCMoles = targetDCMoles - currentDCMoles;
DCMoles_[DCId] = targetDCMoles;  // Always set to target
if (deltaDCMoles > 0) {           // Only add to ICMoles if depleted
  for (int i = 0; i < numICs_; i++) {
    double stoich = getDCStoich(DCId, i);
    if (stoich != 0.0) ICMoles_[i] += deltaDCMoles * stoich;
  }
}
// No branch for deltaDCMoles < 0: excess Ca remains in ICMoles_
// GEMS then redistributes freely because DCUpperLimit_[fixedDCId] = 1e6
```

Additionally, `parseSolutionComp` has never been exercised for `"condition": "fixed"` in any test config — all existing tests only use `"initial"`. So the incomplete implementation has never had a validation user.

**Proposed fix (two options, non-exclusive):**
1. Add the symmetric removal branch: when `deltaDCMoles < 0`, reduce `ICMoles_[i]` by `|deltaDCMoles| * stoich` (with a guard against driving ICMoles below `IC_FLOOR`).
2. Additionally, constrain GEMS by setting `DCUpperLimit_[fixedDCId] = targetDCMoles + tiny_tolerance` and `DCLowerLimit_[fixedDCId] = targetDCMoles - tiny_tolerance` in `setElectrolyteComposition`. This makes the constraint hard rather than a mere initial guess.

Option (1) alone should suffice for most cases because GEMS's equilibrium solve will honor the reduced IC pool. Option (2) is defensive belt-and-suspenders if IC-only reduction still allows drift due to activity-coefficient effects.

**Impact.** Blocks proper chemostat validation studies (Garrault-Nonat 2001 uses controlled [Ca] experimentally; matching that in THAMES requires a working "fixed" mechanism). Also affects any future sulfate-attack or leaching study that relies on holding aqueous species at fixed concentrations.

**Workaround for validation studies today.** The ~10% bias is tolerable for peak-value comparisons (which is what Session 57 did — peak [Si] validated within 1-10% agreement with Garrault Fig 2). For plateau or long-time trajectory validation, the bias may distort the comparison meaningfully.

**Files.** `backend/thames-hydration/src/thameslib/ChemicalSystem.cc` (setElectrolyteComposition at ~line 4380-4448); tests should add a chemostat validation once fixed.

---

### Adaptive controller ignores `dt_initial`; first cycle sized by first outtime instead

**Identified:** 2026-07-31 (Session 56, pure-C3S sanity test setup)

**Symptom.** Setting `time_parameters.adaptive_stepping.dt_initial = 0.0001` (h) in simparams.json had no effect on the first cycle's timestep. `thames.log` "START NEW CYCLE (ADAPTIVE)" for cycle 1 reported `timestep : 0.24 h` — exactly equal to the first outtime (0.01 days converted to hours). For an SR-driven pure-C3S-in-water test starting from Ω ≈ 1e-14, a 0.24 h first step at rate ≈ k dissolves enough Alite to overshoot Ω to ~500 in a single step, defeating the whole purpose of a small initial dt.

**Root cause (suspected, not yet verified).** The `AdaptiveTimeController` initialization path clips the first-cycle dt to the time-to-first-outtime rather than starting from `dt_initial` and hitting outtimes at cycle boundaries. Alternative: `dt_initial` is only read for a non-adaptive execution path and adaptive mode uses a different initialization.

**Impact.** Silent: user sees no warning that their `dt_initial` was ignored. For any simulation with a large first outtime relative to physically-appropriate initial timesteps (e.g., a fast-transient test starting from far-from-equilibrium initial conditions), the first cycle over-integrates.

**Workaround (current).** Set outtimes[0] to a tiny value (e.g., 1e-7 days ≈ 8.6 ms) to force a small first cycle. Downside: no output at intermediate physical timescales unless you enumerate outtimes densely.

**Proposed fix.** In `AdaptiveTimeController::computeInitialTimestep` (or wherever the first-cycle dt is set): use `min(dt_initial, time_to_first_outtime)` rather than `time_to_first_outtime`. Then clip the FIRST integration step to `dt_initial` and grow via `growth_factor` from cycle 2 onward, hitting each outtime as a "reduce-to-hit" boundary rather than a "grow-to-hit" one.

**Files.** `backend/thames-hydration/src/thameslib/AdaptiveTimeController.{h,cc}`, possibly `Controller.cc` for the first-cycle dispatch.

**Discovered while setting up the pure-C3S sanity validation (Session 56). Not blocking alpha — the workaround is straightforward. But this behavior surprises users and should be either fixed or documented as a design choice.**

---

### Load Operation silently uses the wrong microstructure — SHIP-BLOCKER (LANDED)

**Elevated to ship-blocker 2026-08-21 (per Jeff): scientific-reproducibility bugs are worse than status-display bugs. Any user relying on Load Operation to reproduce a previous run silently gets a hybrid of that run's settings and whichever microstructure happens to be in the other picker. Must fix before shipping alpha-3 to NIST.**

**Fix landed 2026-08-21 (S58):**
- `HydrationInputConfig` gained a `microstructure_file` field (basename only). Populated from `self.selected_microstructure_path.name` at config-build time in `_build_hydration_input_config`. Old configs without the field decode as empty string.
- `_load_from_operation` now calls a new helper `_restore_microstructure_for_loaded_op` which:
  1. Reads `config.microstructure_file` first.
  2. Falls back to parsing line 4 of `<operation_dir>/input.in` for legacy pre-fix configs.
  3. Looks for the resolved basename in the library combo; if not found, checks the operation dir itself and inserts an ephemeral combo entry.
  4. Programmatically fires the combo's `changed` signal so all downstream state (phase mapping load, product selector, refs label) updates.
  5. Returns the resolved Path (or `None` if unlocatable).
- Log message changed from a passive `"Note: Select the desired input microstructure before running."` to a strongly-worded warning that appears ONLY when restoration failed. On success, the log confirms which microstructure was restored.
- **Verify by hand:** create a fresh op with one microstructure, run it. Switch microstructures. Load Operation on the first. Expect: the first microstructure gets reselected and the log confirms it.

**Identified:** 2026-08-21 (Session 58 Phase 4 follow-up, hydration panel exploration)

**Symptom.** In the Hydration Panel, the "Load from previous hydration operation" radio populates all the simulation settings from the chosen operation's `_hydration_config.json` — but **not the microstructure**. Whatever microstructure was in the (now-disabled) "New simulation from microstructure" picker at the moment of switching radios becomes the input for the loaded operation. User has no visual cue this is happening.

**Consequence.** A user thinking they're re-running Operation X can silently be running Operation X's *settings* against Microstructure Y's *voxels*. Results look scientifically meaningful but reflect a hybrid neither user intended. Catastrophic for reproducibility and for anyone using Load Operation for "run a slightly-modified version of this successful run".

**Root cause.**
- `_hydration_config.json` (written by `hydration_input_service._save_hydration_config` at line 684) does NOT include the microstructure filename. It has resolution, temperature, timings, kinetic overrides — everything else — but no `microstructure_file` field. The microstructure identity lives only in `input.in` (line 4 of the operation folder).
- `_load_from_operation` in `thames_hydration_panel.py:1843-1852` reads the config, populates the UI, and logs a text-only warning: `"Note: Select the desired input microstructure before running."` A developer clearly knew about this gap and left a note instead of fixing it. Note is easy to miss.

**Proposed fix.**
1. **Save it.** Extend `HydrationInputConfig` and `_save_hydration_config` to record `microstructure_file` (just the basename — `PLC-test.thames.img`). Bump the config format version so a reader can detect old configs.
2. **Load it.** In `_load_hydration_config` at `thames_hydration_panel.py:1854`, if `config.microstructure_file` is present:
   - Programmatically switch the microstructure radio to "New simulation from microstructure"
   - Set the microstructure picker to the recorded file (if it still exists in the microstructure library)
   - Switch the radio back to "Load from previous hydration operation"
   - Or: expose the microstructure picker while the Load radio is active, pre-populated with the previous op's microstructure and read-only (better UX)
3. **Fallback for legacy configs** (pre-fix): read the operation's `input.in` line 4 to recover the microstructure. Warn if that file is missing.
4. **Warn on mismatch:** if the current microstructure picker's selection differs from the loaded op's microstructure at run time, block launch (or hard-warn) rather than silently proceeding.

**Files.**
- `src/app/services/hydration_input_service.py` (`_save_hydration_config` and the `HydrationInputConfig` dataclass around line 46)
- `src/app/windows/panels/thames_hydration_panel.py` (`_load_hydration_config` at 1854)
- Migration: `_hydration_config.json` schema bump — old configs remain readable, new ones carry the field.

**Discovered during Session 58 Phase 4 exploration of the Hydration Panel. Real footgun for scientific reproducibility — arguably qualifies as ship-blocker if we're planning to ask NIST users to reproduce previous runs. Ask Jeff whether to elevate.**

---

### Windows UI auto-includes glass phases as hydration products — LANDED 2026-08-24 (Session 61 DB migration)

**Resolution.** The "auto-injection" was purely the DB-composition path (ClassF-FlyAsh material_phase rows still held bare glass names post-S59 rename), not a UI-side default. Session 61's migration `20260824_01_glass_phase_am_rename` renames all bare glass phase entries to (am) form; Session 62 verified with a fresh fly-ash hydration that no bare glass names appear in the pipeline. No UI-side fix needed.

**Original entry follows:**



**Identified:** 2026-08-21 (Session 58, Jeff's Zoom with NIST user)

**Symptom.** On the NIST user's Windows machine, when creating a hydration operation the UI silently auto-includes glass phases (specifically CAS2, and reportedly others) as hydration products even though those phases are NOT in the initial microstructure. Jeff's macOS UI does not do this. Jeff has not verified the current behavior on his own Windows box.

**Why this is probably Bug A itself (see docs/NIST-diagnostic.md).** Session 37 renamed five glass phases to include an `(am)` suffix: C2AS, CA2S, CAS, CAS2, K6A2S. If the Windows UI injects one of these as a hydration product using either the bare pre-S37 name OR without ensuring the microstructure actually contains it, the backend receives an unmatchable phase name and `parseMicroPhases` throws `DataException` "Microstructure phase C2AS is not Void but has no GEM pahse data?". This is the exact Bug A failure that trips the NIST user's Hydration-sphere and Hydration-test-2 configs; the surviving Hydration-test-1 has no glass phases.

**Investigation plan.**
1. Launch a fresh hydration op on Windows (Jeff's box), NIST-user's box, and macOS. Diff the resulting `_hydration_config.json` `hydration_products` arrays. Expect the Windows version to contain glass phases (CAS2 at minimum) that the macOS version omits.
2. If confirmed, grep the UI for platform-conditional injection into `hydration_products`. Suspects: `src/app/services/hydration_products_service.py` (default lists), `product_selector.py` (auto-tick logic), or any place that consults `platform.system()` when populating default products.
3. Also check whether `SUGGESTED_PRODUCTS` / `ADDITIONAL_PRODUCTS` in `hydration_products_service` differ from what actually gets ticked.
4. Verify all glass-phase names in current default lists carry the `(am)` suffix from Session 37; strip any bare occurrences.

**Impact.** If confirmed as Bug A's root cause, this collapses a scary-looking backend crash into a simple UI-side default fix. Both Bug A workarounds (unchecking glass phases manually) and any future user hitting the same trap are addressed.

**Cross-platform safety.** Any UI fix must be verified on BOTH platforms (Cross-Platform Safety Protocol per CLAUDE.md).

**Files.**
- `src/app/services/hydration_products_service.py`
- `src/app/windows/panels/thames_hydration_panel.py` (product_selector wiring)
- Any file with platform-conditional product defaults

---

### Results Viewer: pH and DOR cannot be plotted despite being in CSV output — LANDED 2026-10-14 (Session 80)

**LANDED status.** `hydration_results_viewer.py` now uses one module-level `CSV_PLOT_FILES` table for both the Data Plots list and comparison loading (the two hardcoded copies are gone). Added: Degree of Hydration, pH, meniscus-corrected SI, Internal Humidity, Shrinkage, C-S-H Gel, Percolation. Not added: `_SettingTimes.csv` (event table, not a time series), `_GelSpaceRatio.csv`, `_CSratio_solid.csv`; no generic "any CSV" fallback. Older operations simply do not offer the missing files.

**Identified:** 2026-08-21 (Session 58, Phase 4 Test 5)

**Symptom.** The backend writes `<op>_pH.csv` (Time(h),pH) and `<op>_DOR.csv` (Time(h),DOR) into every hydration Result folder. The UI's Results Viewer / plotting dialogs can plot phase volumes, SI, dissolved species, and other timeseries — but there is no menu path to select pH or DOR as the y-axis quantity even though the data are sitting right there.

**Impact.** Users have to open the CSV in an external tool (Excel, matplotlib) to see hydration extent or pH evolution, both of which are common first-check-of-a-run quantities.

**Proposed fix.** Add pH and DOR to the plottable-quantities list in whichever dialog builds the y-axis picker (probably `hydration_results_viewer.py` or `data_plotter.py`). Both are simple two-column CSVs (`Time(h)` + value) — no aggregation logic needed. Should also add a general "any CSV" fallback for `_Enthalpy.csv`, `_GelSpaceRatio.csv`, `_CSratio_solid.csv`, and future single-value timeseries that get added.

**Files.**
- `src/app/windows/dialogs/hydration_results_viewer.py`
- `src/app/windows/dialogs/data_plotter.py`

**Discovered during Test 5 of the Session 58 provenance-patch UI integration testing (Jeff noticed while exercising the plotting UI to validate the new CSV `#` comment header didn't break anything).**

---

### Operations panel: no "Import from folder" workflow

**Identified:** 2026-08-21 (Session 58, Phase 4 Test 4 setup — attempted to import NIST user's operation folder for legacy-compat testing)

**Symptom.** Users have no way to bring an existing operation folder into the UI:
- Copying a folder into `~/Library/Application Support/THAMES/operations/` (or the Windows equivalent) does NOT register it in the operations database.
- "Load Operation" reads `_hydration_config.json` to reconstruct settings for launching a NEW run — it doesn't adopt an existing `Result/` folder.
- "Sync with Filesystem" only offers the destructive path: flags unknown folders as "Orphaned" and asks to delete them from disk.

**Impact.** Real-world scenarios blocked:
- A user cannot share an operation folder with a collaborator who wants to inspect the results in the same UI.
- Diagnostic support cannot ask a user to send their operation folder and then load it locally — the recipient has no path to view it in the UI, only via raw file inspection.
- Testing paths involving pre-existing operations (as in Session 58 Phase 4 Test 4) have no clean setup.

**Proposed fix.**
1. Add a **"Import Operation from Folder"** menu item / button that opens a folder picker and inserts a DB record for the chosen folder. Should read `<op>_hydration_config.json` (or `run_metadata.json` once that's standard) to populate metadata; require that at least one recognized config file is present.
2. Modify **Sync with Filesystem** to offer a non-destructive path for orphan folders: instead of only "delete", give the user a choice — "Delete / Import / Ignore" per folder.

**Files.**
- `src/app/windows/panels/operations_monitoring_panel.py` (Sync-with-Filesystem logic)
- `src/app/services/*` (operations DB CRUD)
- `src/app/windows/main_window.py` (add menu entry if going with a top-level Import item)

**Discovered while trying to import `~/tmp/NIST-thames-operations/operations/Hydration-test-1/` for legacy-compat testing of the run_metadata.json migration. Not blocking alpha, but genuinely limits diagnostic workflows.**

**Extended 2026-12-21 (Jeff): export as well as import, with compatibility guardrails.** Investigate exporting an operation folder from THAMES on one computer and importing it into THAMES on another. Export should bundle what a reader needs to trust the results: the folder itself, `run_metadata.json` (backend version and git hash, DCH sha256, UI version, platform), the mix and material records the operation depends on, and its parent operations (microstructure for a hydration run, hydration for an elastic run). Import should check before registering: backend and UI versions (warn on a different version, refuse a newer schema than the importer understands), GEMS database sha256 against the local one, phase names present in the local database, CRLF line endings in `input.in`/`.lst` files from Windows (S81 pitfall), operation-name collisions (use the `-01`/`-02` scheme from `utils/operation_names.py`), and absolute paths inside config files. Imported operations should be marked as imported, and loading one for a rerun should warn when versions differ.

---

### Preferences dialog: Apply/OK/Cancel semantics are inconsistent after Apply — CLOSED 2026-12-26

**Closed 2026-12-26.** Jeff accepted the current behavior (S58); no change planned.

**Identified:** 2026-08-21 (Session 58, Phase 4 UI integration testing)

**Symptom.** In `Preferences → General` (and any other tab), the button row shows `Cancel | Apply | OK`. Behavior today:
- **Cancel** discards pending changes and closes.
- **Apply** persists changes to `config_manager` + disk but leaves the dialog open.
- **OK** persists changes AND closes.

Sequence that surprises users: change a setting → click Apply (changes now saved) → then click Cancel expecting to undo. Cancel just closes the dialog without undoing the Apply. Users reading "Cancel" as "undo" get a false impression of having reverted.

**Impact.** Low — no data loss, no functional bug — but the mental model is inconsistent. Alpha testers coming from three-button-dialog conventions in mainstream apps (where Cancel-after-Apply DOES undo, or where there is no Apply button) will occasionally think they've reverted a change they haven't.

**Proposed fix (pick one):**
1. **Rename Cancel to Close after any Apply click.** Minimal code; label the button dynamically. Best UX signal.
2. **Actually undo on Cancel.** Snapshot original values in `_load_settings()`; restore them on Cancel-response before closing. More work but matches user expectations.
3. **Remove Apply entirely.** Some apps ship OK/Cancel only. Simplest mental model; loses the "apply and keep tweaking" workflow.

Recommend (1) as smallest change with highest clarity gain.

**Files.** `src/app/windows/dialogs/preferences_dialog.py::run_dialog` (buttons defined in `__init__` at lines 42-44).

**Discovered while testing the new `include_hostname_in_metadata` toggle (Session 58 Phase 4 Test 3). Jeff asked directly whether Apply does anything and what happens if OK is clicked without Apply — those questions are the smell.**

---

### Add total-Si (and total-per-element) convenience columns to Solution.csv — CLOSED 2026-12-26

**Closed 2026-12-26.** Element totals are shown in the Results viewer's Solution Chemistry plots, computed from the DCH `<A>` matrix (alpha-4.7). The CSV itself still has no total columns; reopen if they are needed there.

**Identified:** 2026-08-22 (Session 59, wasted ~30 min bisecting a phantom peak-Si regression)

**Symptom.** `Solution.csv` reports every aqueous DC as its own column (SiO2@, HSiO3-, SiO3-2, CaSiO3@, MgSiO3@, ...). To get "total aqueous Si", the user must sum across ~9 columns. At high [Ca] the CaSiO3@ ion-pair complex holds ~85% of the total dissolved Si, and forgetting to include it makes "peak Si" look 15-20× lower than reality. During Session 59 electrolyte-fixed validation, I mistakenly compared free-Si (SiO2@ + HSiO3- ≈ 4.9 μM) against S57's reported total-Si peak (85.5 μM) and spent significant time chasing a nonexistent regression. The S56 CLAUDE.md entry documenting this hazard exists but was not the first thing consulted.

**Proposed fix.** Add derived per-element total columns to `Solution.csv` — `total_Si(mol/kgw)`, `total_Ca`, `total_Al`, `total_Fe`, `total_C`, `total_S`, `total_Na`, `total_K`, `total_Mg`, `total_Cl` — computed as the sum over all aqueous DCs weighted by each DC's stoichiometry for that element (the same `getDCStoich(dcId, icId)` table the backend already uses). Would also help calorimetry cross-checks, comparisons to PHREEQC output, and Results Viewer plotting.

**Files.** `backend/thames-hydration/src/thameslib/Controller.cc` around the Solution.csv writer; header list and per-row assembly. Backend has full IC↔DC stoich table already.

**Alternative (weaker).** Just add a `total_Si` column initially — that's the one that trips everyone. Extending to the other elements is straightforward once the pattern is in place.

---

### Eliminate hardcoded phase-name strings in ChemicalSystem.cc

**Identified:** 2026-08-22 (Session 59, during glass-phase `(am)` rename work)

**Symptom.** `ChemicalSystem.cc` has large hand-typed blocks (`colorN_["Alite"].colorId = ...`, `elasticModuli_["Calcite"].K = ...`, etc.) that initialize per-phase default color and elastic-moduli data keyed by phase-name string literals. Every time a phase name changes anywhere in the system (rename, `(am)` suffix, capitalization), these hardcoded strings silently drift out of sync with the DCH / data files, and there is no compile-time or startup check that catches the drift.

**Root cause.** Two-layer coupling: phase names are the join key across three independent surfaces (data files, Python UI dicts, C++ hardcoded initializers) with no single source of truth and no validation. The initializer blocks (roughly `ChemicalSystem.cc` lines 3380–3800) are C++ literals frozen at compile time, so any DCH change requires re-editing this file. Also, the `altName` field written by these initializers is written but never read (dead field — confirmed by grep).

**Proposed fix.** Move the color and elastic-moduli defaults out of C++ into a data file (`src/data/phase_defaults.json` or similar) that gets loaded at runtime. Have the Python UI and C++ backend both consume it, with a startup validation pass that walks every key and asserts it corresponds to a real DCH PHNL entry (fails loud on drift). Deprecate the `colorN_` and `elasticModuli_` hardcoded initializer blocks. The `simparams.json` `display_data` and `elastic_data` per-phase entries can then be filled from this shared source rather than re-typed in every service.

**Related.** The Session 59 `(am)` rename touched hardcoded `colorN_["C2AS"]` etc. entries for cosmetic consistency; this to-do addresses the deeper class of bug that made those edits necessary in the first place. Similar hardcoded C++ strings likely exist in `KineticController.cc` and elsewhere — audit alongside.

**Estimated effort.** Medium — ~500 lines of C++ initializer to move + JSON schema definition + startup validator. Discoverable via `grep -n 'colorN_\[\|elasticModuli_\[' backend/thames-hydration/src/thameslib/`.

---

## Format for New Entries

```
### Short title (imperative or descriptive)

**Identified:** YYYY-MM-DD (session / context)

**Symptom.** What the user or developer observes.

**Root cause.** Why it happens, in terms of the code path.

**Proposed fix.** Concrete direction, with named files if known.

**Workarounds available during alpha.** Optional; what alpha testers can do.
```

---

### Phase-rename checklist: whoever renames a GEMS phase must also write a DB migration

**Identified:** 2026-08-24 (Session 61)

**Symptom.** Session 59 renamed the 5 amorphous glass phases (`C2AS`, `CA2S`, `CAS`, `CAS2`, `K6A2S`) to `(am)`-suffixed form in GEMS DCH/DBR files, `simparams_service.py::_get_thamesname`, `ChemicalSystem.cc` hardcoded `colorN_` initializers, and the seed `src/data/database/thames.db`. But it did NOT touch `material_phase` rows in existing users' local `%LOCALAPPDATA%\THAMES\database\thames.db` (or macOS equivalent). Any material composition referencing a bare glass name (only `ClassF-FlyAsh` currently) produced microstructure phases with empty `gemphasename`, and `thames.exe` failed at `ChemicalSystem::parseMicroPhases` with a `DataException` — S59 Bug A resurfacing via a different trigger path (bare name via DB material composition, not UI selection). Session 61 discovered this when hydrating a fly-ash mix on Windows and shipped migration `20260824_01_glass_phase_am_rename` as the immediate fix.

**Root cause.** No checklist / policy exists for "phase renames require matching migration." The migration system in `src/app/database/migrations.py` is only wired for two migrations (`002_add_mix_design_table` from Session 33-vintage, and now `20260824_01_glass_phase_am_rename` from Session 61). Anyone renaming a phase would naturally think about DCH/DBR/code and forget that existing users' DBs also need updating.

**Proposed fix (process, not code).** Add a `docs/CONTRIBUTING.md` section (or a header comment in `simparams_service.py::_get_thamesname` / in the GEMS phase-rename touchpoints) listing the six required files whenever a phase is renamed:

1. `src/data/gems/thames-dch.dat` (DCH phase name)
2. `src/data/gems/thames-dbr.dat` (DBR phase name)
3. `src/data/database/thames.db` seed (SQL `UPDATE material_phase SET gem_phase_name = ...`)
4. `backend/thames-hydration/src/thameslib/ChemicalSystem.cc` (any hardcoded `colorN_["<name>"]` / `elasticModuli_["<name>"]` initializers)
5. `src/app/services/simparams_service.py::_get_thamesname` (any hardcoded mapping)
6. `src/app/database/migrations.py` (new migration for existing users' DBs)

**Proposed fix (code, optional).** Make the migration loop registry-driven instead of a hardcoded `if version not in applied_migrations` per migration in `upgrade_database()`. A `_MIGRATIONS = [("version", _apply_fn), ...]` list at module scope + a single loop would prevent future migrations from being written and then forgotten to wire up.

**Related work.** Session 44 tracked the seed DB in git for the first time; Session 61 added the first data-fix migration since Session 40-vintage schema work.

---

### Ferrite / small-phase late-age hard abort: `keepNumDCMoles < 0` in KineticController — LANDED 2026-08-25 (Session 62)

**Resolution.** Session 62 replaced the `exit(0)` in `KineticController::calculateKineticStep` with a physical-realizability clamp: when the kinetic law requests more DC moles than are available, clamp to `DCMoles_[DCId]` (dissolve exactly what's left) and emit a WARNING to `thames.log`. The `commitSolidICTransfer` call was reordered to run AFTER the clamp so the aqueous IC side receives the clamped (not the over-large) transfer. Verified end-to-end on cem152-fa fly-ash 28-day hydration: 672 h simulation completed in 1956 cycles with 332 clamp warnings, exit_code=0, 100% adaptive-controller success rate. Original abort was at cycle 637; run reached cycle 1956 without a single abort.

**Original entry follows:**



**Identified:** 2026-08-24 (Session 61, `S61-ref-win-flyash` hydration on cem152 + ClassF-FlyAsh)

**Symptom.** Hydration of a Portland-plus-fly-ash mix ran cleanly through 636 cycles / ~13.85 h, then aborted at cycle 637 with:
```
KineticController::calculateKineticStep error for cyc = 637 : keepNumDCMoles < 0  !!!
midx/DCId/DCMoles_/numDCMolesDissolved/keepNumDCMoles : 5 / 185 / 0.000000000000000e+00 / 1.176390650810616e-06 / -1.176390650810616e-06
scaledMass/massDissolved/totMassImpurity/... : 1.297890939254415e-02 / 1.670994699373510e-04 / ...
```

The preceding kinetic-step log shows `Ferrite SI = 6.25e-31` — Ferrite is essentially fully depleted. The kinetic controller (`ParrotKillohModel::calculateKineticStep` for microPhaseId 5) then tries to dissolve `1.18e-6` more moles of Ferrite's associated DC (DCId=185), which would drive `DCMoles_` negative. The error path prints the diagnostic and terminates the process (message `end program`).

**Root cause.** `KineticController::calculateKineticStep` computes a requested dissolution from the kinetic law without a "clamp to remaining moles" step. For any phase whose remaining moles are less than the kinetic law's requested dissolution over one timestep, the check `keepNumDCMoles < 0` fires and the whole hydration aborts. Related in spirit to the S41 near-depletion timestep-stall issue (same class of "small phase near zero" pathology, different symptom: hard abort here vs timestep collapse there).

**Proposed fix.** In `KineticController::calculateKineticStep` (backend/thames-hydration/src/thameslib/KineticController.cc), when `numDCMolesDissolved > DCMoles_` for any DC belonging to a kinetic-controlled phase: clamp `numDCMolesDissolved = DCMoles_` (dissolve exactly the remaining amount, mark the phase as depleted for subsequent cycles) rather than fail. Emit a warning to `thames.log` so the user knows a phase reached exhaustion, and set a flag on that microPhase so `calculateKineticStep` short-circuits it in future cycles.

**Related.** See the S41 "near-depletion phase causes kinetics-constraint stall" item above — same underlying class, different symptom. A single well-designed fix could address both.

---

### run_metadata.json not finalized on KineticController abort path — LANDED 2026-08-25 (Session 62)

**Resolution.** Session 62 addressed both KineticController exit paths in `calculateKineticStep`. The `keepNumDCMoles < 0` path is no longer an abort at all (replaced by the depletion clamp above). The remaining `scaledMass < 0` path (mass/moles bookkeeping inconsistency, kept as a genuine failure signal) now calls `runmeta::finalize(1, "KineticController::calculateKineticStep: scaledMass < 0", diagnostics)` before its `exit(1)` — matching the pattern in thames.cc ChemicalSystem catch blocks. `exit(0)` also flipped to `exit(1)` since this is a real failure. Any future extension of KineticController abort paths should follow the same pattern.

**Original entry follows:**



**Identified:** 2026-08-24 (Session 61, same `S61-ref-win-flyash` run as above)

**Symptom.** After the KineticController's `keepNumDCMoles < 0` abort ran, `Result/run_metadata.json` still showed `"exit_reason": "in_progress"` and `"finished_utc": ""` — the S58 finalize hook never fired for this failure mode. Contrast with the earlier bare-glass-name failure (also Session 61), where the `ChemicalSystem` constructor's DataException correctly finalized the sidecar with `exit_reason = "ChemicalSystem constructor: DataException"`.

**Root cause.** Session 58 added `runmeta::finalize()` catch-blocks around known failure classes (ChemicalSystem construction, Lattice / KineticController / Controller *construction*), plus a generic fallback at the top of `deleteDynAllocMem`. The `KineticController::calculateKineticStep` runtime abort path exits (via `exit(1)` or similar) without going through `deleteDynAllocMem` or a matching catch, so the finalize never runs.

**Proposed fix.** Either (a) wrap the calculateKineticStep abort in an exception the top-level `main` catches and finalizes, or (b) call `runmeta::finalize("KineticController::calculateKineticStep: keepNumDCMoles < 0", exit_code=1)` directly at the abort site before `exit(1)`. Option (b) is smaller-surface and matches the existing pattern in the ChemicalSystem catch blocks.

**Impact.** Alpha testers report failures without a machine-readable exit reason for this class, forcing manual `thames.log` inspection. Easy fix; keep close to whichever session next touches the kinetics-error paths.

---

### Phase connectivity calculator on the Results page returns erroneous results — LANDED 2026-08-27 (Session 64)

**Resolution.** Session 64 reproduced the bug with Jeff's concrete case (`HY-cem151-neat` at 504 h showing 5 vol% Alite and 1.6 vol% Ferrite as "percolated in every direction" — physically impossible; 3D site-percolation threshold on a simple cubic lattice is ~31 vol%). Traced through `pyvista_3d_viewer.py::_python_connectivity_fallback`. Root cause: the periodic-BC merge step was stitching isolated grain cores across the periodic seam (~25 matching (z,y) pairs expected at 5% site fraction on a 100³ box), then the directional-percolation test `left_components ∩ right_components` trivially declared percolation on the merged label. Fix landed the same session (Option 2 after Jeff pushed back on Option 1): two labeling passes per phase — periodic-merged labels for cluster-size statistics (a cluster wrapping the box IS one cluster in an infinite-tiled sample) and non-periodic labels for the directional-percolation test. Replaced the misleading `percolation_ratio` metric with `percolated_fraction = Σ voxels in x/y/z-percolating components / Σ all phase voxels`. Followed up with a full "cluster" vocabulary sweep in the module (renamed dict keys, helper functions, and user-facing strings) plus deletion of `_parse_perc3d_output` (~45 lines of dead code that would have quietly reintroduced the old vocabulary). Jeff verified: "It's working perfectly." Alpha-3 mac + Windows builds carry the fix.

**Original entry follows:**

**Identified:** 2026-08-25 (Session 62, noted verbally by Jeff during NIST-patch shipping)

**Symptom.** The phase connectivity calculator accessible from the Results page appears to return incorrect numbers. Not yet characterized in detail — Jeff will supply a concrete reproducer (which microstructure, which phase(s), what "correct" vs observed values look like) when this item is next picked up.

**Priority.** Not blocking the NIST alpha-2.1 hotfix distribution. Investigation queued for the session after the hotfix is out.

**Where to look first.** The Results page's phase-connectivity plumbing likely goes through one of:
- `src/app/windows/panels/operations_monitoring_panel.py` (results/analysis tabs)
- `src/app/windows/dialogs/hydration_results_viewer.py`
- `src/app/services/*.py` for any connectivity/percolation-related service
- Possibly a native backend call to `bin/thames` in a connectivity submode, or the legacy `backend/bin-linux/perc3d` binary listed in `thames-windows.spec` (not currently used on Windows/macOS builds -- worth confirming which code path actually runs)

**Investigation plan (when picked up).** (1) Reproduce with Jeff's concrete case. (2) Trace the UI call chain from the "calculate connectivity" button/menu to the actual computation. (3) Compare against a known-good reference (Jeff's memory of how VCCTL's percolation numbers look, or an independent hand-calculation on a small microstructure). (4) Fix wherever the arithmetic or the interpretation diverges.

---

### Startup migration wire-up: no test guards the "does upgrade_database() actually get called?" invariant — LANDED 2026-08-25 (Session 63)

**Resolution.** Session 63 wired `MigrationManager.upgrade_database()` into `ServiceContainer.__init__` right after `self.database_service = self.db_service`. Idempotent, wrapped in try/except so a migration failure doesn't black-screen the app; error is logged. Verified by instantiating `ServiceContainer()` from a fresh Python interpreter and observing the six-migration enumeration in the log. This closes the immediate gap but not the class of bug.

**Original entry follows:**



**Identified:** 2026-08-25 (Session 63, discovered during macOS verification of the S61+S62 Windows-hotfix bundle).

**Symptom.** The S61 glass-phase (am) rename migration (`20260824_01_glass_phase_am_rename`) was authored in `src/app/database/migrations.py::MigrationManager.upgrade_database()` and its commit message stated it "runs at app launch." In fact it never ran on any Mac install between 2026-08-24 and 2026-08-25, because `MigrationManager.upgrade_database()` had **zero live callers anywhere in the app** — the only references in the codebase were the definition itself, an `__init__.py` re-export, and the `create_migration_manager` factory. `ServiceContainer.__init__` stored the `db_service` reference but never triggered the migration pass, and `DatabaseService.initialize_database()` only calls `create_all_tables()` + `_initialize_default_data()`, not the migration manager. Result: any pre-existing Mac DB (including Jeff's) kept bare glass names in `material_phase` even after `git pull`. The Windows S62 verification happened to work through a different path (the alpha-2.1 Inno Setup installer replaced the user DB with a post-S59 seed DB).

**Root cause.** The migration-registration path (`if <version> not in applied_migrations: self._apply_<name>()`) is one half of a two-step pattern; the other half (calling `upgrade_database()` at app launch) is written once and then presumed permanent. Nothing in the test suite or in the CI pipeline asserts that the launch path actually reaches `upgrade_database()`. Historical evidence: the DB carried migrations `002_add_mix_design_table` (Aug 2025) and `20250906_001` (Sep 2025), so some caller USED to exist and was later removed without noticing.

**Proposed fix.** (a) Add a smoke test that instantiates `ServiceContainer()` on an empty temp DB, then asserts the DB contains the expected set of applied migrations. Runs in seconds; would have caught this immediately in S61. (b) Optionally, refactor the two-step pattern into a single registry-driven loop as suggested in the "Phase renames require matching DB migration" item above — one `_MIGRATIONS = [...]` list + one `for (version, apply_fn) in _MIGRATIONS` loop, so adding a migration is a one-touch change and forgetting to wire the loop would break every migration at once (very visible), not silently the newest one only.

**Files.** `src/app/services/service_container.py` (wire-up already landed), `tests/` (new startup-migration smoke test), `src/app/database/migrations.py` (optional registry refactor).

**Related.** See the "Phase renames require matching DB migration" LANDED item above — that entry proposed the registry refactor as an optional improvement. Session 63 elevates it: the LANDED wire-up is a point fix, but without either the smoke test or the registry refactor the class of bug is still open (the next author of `upgrade_database` could regress the wire-up unnoticed).

---

### Phantom hydrotalcite name `hydrotalc-pyro` (fictional) referenced in four files

**Identified:** 2026-08-27 (Session 64, during hydration-product defaults baseline capture).

**Symptom.** Four files reference a hydrotalcite key spelled `"hydrotalc-pyro"` (with trailing `o`) that does not exist as either a GEMS phase or a UI key in `HydrationProductsService`. The two real names are `Hydrotalc-pyr` (Mg-Fe pyroaurite, real GEMS phase) and `OH-hydrotalc` / `hydrotalcite` UI key (Mg-Al hydrotalcite, real GEMS phase). Lookups on the fictional name silently return `None` or fall through, producing no crash but also no effect — a maintainability landmine.

**Occurrences.**
- `src/app/windows/dialogs/affinity_editor_dialog.py:86` — appears in an affinity-editor phase list.
- `src/app/services/hydration_input_service.py:672` — appears as a value in a translation dict.
- `src/app/services/simparams_service.py:649` — appears as a key in a name-remap dict.
- `src/app/services/phase_id_mapping_service.py:299` — appears in the default hydration-products list that reserves phase IDs.
- `src/app/services/phase_color_service.py:162` — has a color assigned to it.

**Root cause.** Either a historical typo that got copy-pasted across files before the naming was disciplined, or an older phase name that was later renamed in the GEMS DCH without back-propagation. The genuine S64 baseline fix (removing the `OH-hydrotalc` UI-alias duplicate in `slag`) does not clean these up.

**Proposed fix.** Per-site decision: for each occurrence, either (a) replace `"hydrotalc-pyro"` with `"Hydrotalc-pyr"` (Mg-Fe pyroaurite) if the intent was that phase; (b) replace with `"OH-hydrotalc"` or `"hydrotalcite"` (Mg-Al) if the intent was the Mg-Al form; or (c) delete the reference if it's dead. The color-service entry probably wants (a) since the color is likely for the slag-cement Mg-Fe form. The phase_id_mapping default list wants (b) — the Mg-Al form is the more commonly-forming hydrotalcite in general OPC hydration.

**Impact.** No functional bug today (lookups silently return None); a maintainability landmine that will bite whoever next tries to trace a hydrotalcite-related bug across the codebase. Small effort (~30 min) to sweep and fix all five sites once someone owns it.

**Related.** [[project_hydration_product_defaults_windows_diff]] captured the S64 baseline that surfaced this. The genuine S58 Bug D (UI-alias duplicate `hydrotalcite` + `OH-hydrotalc` in `slag`) was fixed in S64; this phantom-name cleanup is the follow-on hygiene pass.

---

### Hydration panel: microstructure dropdown has no discernible sort order — LANDED 2026-10-14 (Session 80)

**LANDED status.** Alphabetical (case-insensitive by operation folder name, then file name), Jeff's preferred option over the date-prefixed design below.

**Identified:** 2026-08-27 (Session 64, user-reported).

**Symptom.** The starting-microstructure dropdown at the top of the Hydration panel lists available microstructure files in filesystem-directory-entry order (effectively random). Once a user has accumulated many operations, scanning the list to find a specific microstructure becomes tedious.

**Where.** `src/app/windows/panels/thames_hydration_panel.py::_refresh_microstructure_list` (line 1002). Iteration `for op_dir in ops_dir.iterdir()` yields whatever order the OS gives back (inode / directory-entry on most filesystems), and matching microstructure files are appended to `self.microstructure_store` in that order. No sort step applied before display.

**Desired behavior (best).** Sort descending by operation creation date, with the creation date rendered as part of the display string so users can eyeball recency without hovering. Example: `"2026-08-25  cem151-fa-1 / cem151-fa-1.thames.img"`. The date should come from the operation folder's mtime (or the microstructure file's mtime if that is more reliable — mixes are created together with their microstructure so both give the same date), formatted `YYYY-MM-DD` for stable width and unambiguous ordering.

**Acceptable fallback.** Alphabetical sort on the display string. Cheaper to implement; loses the recency signal but at least makes the list scannable.

**Proposed fix (best).** Change `_refresh_microstructure_list` to (a) collect the (display_name, path, mtime) tuples into a list rather than appending directly to the store, (b) sort the list by mtime descending, (c) render each display name with a leading date prefix, (d) append to the store in sorted order. ~15-line edit; no schema or migration impact.

**Proposed fix (fallback).** Collect (display_name, path) tuples, sort by display_name, append. ~5-line edit.

**Impact.** Pure UX improvement; no simulation results change; no data migration needed. Not blocking any release but a real friction point for anyone with more than a dozen operations in their user data directory.

---

### Shell-diffusion long-duration validation run

**Identified:** 2026-09-12 (Session 65, arising from the transport-kinetics discussion).

**Motivation.** The shell-diffusion / transport-correction framework landed in S55 and was empirically shown to throttle at 40% relative reduction at 24 h in a pure-alite paste (S57, post-S56 K correction; not valid, because of the unit errors fixed in backend 6.0.11). The analytical critical shell thickness δ_critical ≈ 200 μm for Alite in a Portland paste with C_bulk[Ca²⁺] ≈ 20 mM predicts that throttling should grow steadily as shells thicken through hydration. But we have never actually watched that emergent behavior develop end-to-end in a long-duration run on a realistic microstructure. Doing so is the natural next validation experiment for the transport thread — and it is the empirical evidence needed to say "diffusion control emerges naturally at [some age] for [these conditions]" instead of the current handwave.

**Setup sketch (needs refinement when picked up).**
- Base microstructure: a realistic Portland cement mix at typical w/c ~ 0.4, generated at whatever resolution keeps single-voxel shells from dominating the early-age result — likely 100³ or higher.
- Two parallel runs: baseline (no `transport` block on any phase) and shell-enabled (a `transport` block on Alite, using the D_eff and limitingDC parameters from the S57 setup as a starting point).
- Duration: 28 d minimum, ideally 90 d, to actually reach the regime where shell diffusion is expected to bite. The current 6-d truncation of the S55 pure-alite runs (all electrolyte voxels consumed by product growth) needs a fix or workaround — probably higher resolution, wetter mix, or a plausible w/c that keeps enough capillary porosity.
- Optional third leg: Alite + Portlandite + CSHQ as SR/JMAK, or the full Portland suite, to check that shell throttle on Alite couples correctly with product growth kinetics.

**Success criteria.**
- Shell-throttled Alite DOR trajectory diverges downward from the baseline over time, with the divergence growing monotonically as the mean C-S-H shell thickness passes the sub-voxel regime.
- Late-age (weeks to months) rate of the shell-throttled run should show a clear diffusion-limited signature — either an approach to `t^(1/2)` scaling in dissolved mass, or a rate ratio (shell / baseline) that trends toward zero.
- No numerical pathologies: adaptive-dt behavior stays smooth, no GEMS convergence failures, provenance sidecar shows clean exit.

**What we learn even if it "fails."**
- If shell throttling stays marginal even at 90 d: either the current D_eff is too high, or the shell-growth geometry from CNT/JMAK is not producing thick-enough shells around Alite, or the microstructure resolution is masking the physics. Each of these is diagnosable and pointer to next-step work.
- If shell throttling collapses dt or breaks convergence: uncovers a numerical-stability class of issues that would bite any production use.

**Refinements that may be worth landing first** (from the transport-kinetics memory):
- **DONE 2027-01-01 (backend 6.0.12):** the shell correction uses each model's full rate law and the number of ions released per mole of solid. For a 1 µm shell on alite the factor is 0.42; the earlier linear form gave 0.10. See docs/SHELL_DIFFUSION.md §3.
- Set `stoich` to 3 for alite. The Session 57 input left it out, so the default of 1 was used.
- Consider runtime selection of the limiting DC when multiple DCs are potentially bottlenecking (currently pinned per-phase in config).

**Impact.** This validation run is the empirical anchor needed before we can honestly answer the Camp A / Camp B question for THAMES ("when does diffusion take over?") or defensibly enable transport for a production phase in a future release. Not urgent, but the natural next step for the transport thread.

**Related.** [[project_transport_kinetics_science_position]] (the corrected S65 memory: framework wired, C_eq is physical post-K-fix, sub-voxel shells at early ages are the practical limit, emergent throttling is what we want); [[project_transport_kinetics_thread]] (long-running research thread; brainstorm at `docs/transport_kinetics_brainstorm.md`).

---

### ThemeManager: GTK CSS parse error at `<data>:309:39 Invalid name of pseudo-class`

**Identified:** 2026-09-16 (Session 66, thames.log inspection during alpha-3 smoke test).

**Symptom.** Every UI launch logs two ERROR lines from `VCCTL.ThemeManager`:

```
Failed to apply theme: gtk-css-provider-error-quark: <data>:309:39 Invalid name of pseudo-class (1)
```

Fires once at initial theme apply and once at a subsequent widget layout re-apply. The theme silently fails to load; the app falls through to the default GTK theme and continues running. No user-visible crash. The ERROR level in the log makes it look like a real failure though, which will alarm a diagnostic tester filing a bug report.

**Root cause (probable, unconfirmed).** GTK's CSS parser is rejecting a pseudo-class at line 309, column 39 of an in-memory CSS blob loaded via `Gtk.CssProvider.load_from_data(...)`. The `<data>` filename token is how GTK labels stylesheets loaded from a byte buffer rather than a file. Candidates for the offending token: (a) a GTK4-only pseudo-class attempted in a GTK3 build (`:checked`, `:root`, `:has(...)`), (b) a typo in the pseudo-class name, (c) a modern selector combinator (`:is`, `:where`) that MSYS2's GTK 3.x doesn't yet support.

**Where.** `src/app/ui/theme_manager.py` — locate the `load_from_data` call and the CSS text it passes. Column 39 of line 309 in that text pinpoints the offender.

**Proposed fix.** Locate the pseudo-class, then either (a) replace with a GTK3-compatible equivalent, (b) delete the rule if it was aspirational, or (c) guard the load behind a GTK version check. Small edit once identified.

**Impact.** Cosmetic today (default theme is applied instead of custom). Confusing to bug reporters because the ERROR level is disproportionate to the real severity. Present in every shipped alpha to date; alpha-3 tester will see it too.

---

### CarbonIconManager: two icons missing — `48-database`, `48-statistics` — CLOSED 2026-12-26

**Closed 2026-12-26.** Log noise only: the custom fallback loads both icons (S87).

**Identified:** 2026-09-16 (Session 66, thames.log inspection during alpha-3 smoke test).

**Symptom.** Every UI launch logs (typically 4x — 2 icons queried by 2 panels):

```
Icon not found: 48-database   (tried all sizes)
Icon not found: 48-statistics (tried all sizes)
```

**Corrected 2026-11-11 (seen again on alpha-4.2 in the tutorial sandbox): the icons are NOT missing on screen.** The callers are the status-bar indicators in `main_window.py::_create_service_indicators` / `_update_service_status` (:716, :728, :744, :758). `icon_utils.load_icon_with_fallback` tries Carbon first (`icons/carbon/<size>/<name>.svg`, which logs the warning on a miss), then the custom mapping, which finds `icons/48-database.svg` and `icons/48-statistics.svg`; both are bundled and load at 16 px (checked headlessly). So the only problem is log noise: the Carbon lookup runs and warns before a fallback that always succeeds.

**Fix.** In `load_icon_with_fallback`, try the custom mapping first when the name is one of its direct `48-*` entries, or have `CarbonIconManager.get_icon_path` log at DEBUG when called from the fallback chain. One-line either way.

**Related, cause not yet found:** the same startup also prints `Gtk-WARNING: Could not find the icon 'missing-image-ltr'. The 'hicolor' theme was not found either`. GTK prints this when some `Gtk.Image` fails to load its own icon and GTK then cannot draw its "broken image" placeholder, because that placeholder lives in the Adwaita theme, which neither the bundle nor Homebrew has (the bundle does ship `share/icons/hicolor` with an `index.theme`). So one widget somewhere shows a blank image. Find it by running from source with `G_DEBUG=fatal-warnings` (crashes at the call, giving a traceback) or by searching for `set_from_icon_name` / `new_from_icon_name` calls with names that are not in `icon_utils`'s mapping.

**Impact.** Cosmetic: two log warnings per launch (status bar icons display correctly), plus one blank image of unknown location. Present in every shipped alpha to date.

---

### Logger prefix mixed VCCTL / THAMES / app — 28 files still use `logging.getLogger('VCCTL.X')`

**Identified:** 2026-09-16 (Session 66, thames.log inspection during alpha-3 smoke test).

**Symptom.** thames.log carries three coexisting logger-prefix conventions: **VCCTL.*** (28 loggers, 95,883 lines in a representative session — dominant), **THAMES.*** (18 loggers, 2,312 lines — correct), and **app.*** (Python module names, 788 lines — also correct). The `VCCTL.X` prefix is a legacy from the pre-rename VCCTL codebase; newer code uses one of the corrected forms. A diagnostic tester or new developer reading thames.log will be confused about why a THAMES application is emitting `VCCTL.MaterialsPanel - INFO - ...` etc.

**Current inventory of VCCTL-prefixed loggers** (from Session-66 log grep):
`VCCTL.AccessibilityManager`, `VCCTL.CarbonIconManager`, `VCCTL.Database`, `VCCTL.ElasticModuliPanel`, `VCCTL.KeyboardManager`, `VCCTL.MainWindow`, `VCCTL.MaterialTable`, `VCCTL.MaterialsPanel`, `VCCTL.MicrostructureService`, `VCCTL.OperationsMonitoringPanel`, `VCCTL.PerformanceMonitor`, `VCCTL.PyVistaViewer`, `VCCTL.ResponsiveLayout`, `VCCTL.ResultsPanel`, `VCCTL.ThemeManager`, `VCCTL.UIPolish`, plus the bare `VCCTL` root logger.

**Proposed fix.** Mechanical sweep across ~28 source files. Two subtly different steps:
1. **Replace `logging.getLogger('VCCTL.X')` → `logging.getLogger('THAMES.X')`** at every call site. Trivially script-able with `sed`.
2. **Replace the bare `VCCTL` root logger init** (probably in `src/app/application.py` or `src/main.py`) with `THAMES` and confirm downstream `getLogger('THAMES.X')` calls attach to it correctly.

**Better long-term:** switch all `getLogger('THAMES.X')` calls to the Pythonic `getLogger(__name__)` pattern (already in use for the `app.*` loggers). Gives free file-path traceability and eliminates all string-typed logger names as a maintenance surface.

**Impact.** Cosmetic — only visible in log files. Not user-facing in the UI. Not a shipping blocker; has been present in every alpha. Worth doing before beta so the log output looks consistent and doesn't confuse first-time developers.

---

### Default kinetic type for soluble sulfates (Arcanite, Thenardite) should be Thermodynamic, not Standard — DONE 2026-12-26

**Identified:** 2026-09-16 (Session 66, alpha-3 smoke test on cem151-fa-1 hydration).

**Symptom that motivates the change.** With the alpha-2/-3 default of Standard kinetics for both Arcanite (K₂SO₄) and Thenardite (Na₂SO₄), long runs where these phases fully deplete late produce two coupled symptoms: (1) the DC-depletion clamp (S62) fires hundreds of times, keeping the run alive but throttling `dt` via `computeKineticsBasedMaxTimestep`'s 5%-max-relative-change gate on the remaining tiny mole count, and (2) `dt` collapses to the 1e-5 h floor and progresses through hours of simulated time at a walking pace. The cem151-fa-1 smoke test stalled around cycle 10200 (524 h simulated) with all 856 clamp warnings pointing at Arcanite. Switching Arcanite + Thenardite to Thermodynamic via the pencil-edit dialog let the same simulation complete the full 28 d in ~2 min wall time on the same hardware.

**Physical rationale.** Alkali sulfates (K₂SO₄, Na₂SO₄) are highly soluble and equilibrate with cement pore fluid on a timescale far shorter than THAMES's typical cycle-length dt. Applying kinetic control (via `dm/dt = k · A · f(SI)`) to a phase whose true dissolution timescale is milliseconds is arguably the wrong model choice; Thermodynamic dispatch (GEMS decides the equilibrium amount each cycle, no kinetic rate law) matches the physics better. There is no experimental K₂SO₄ or Na₂SO₄ dissolution-rate paper being violated by this simplification because the reaction is not actually rate-limited at cement-paste conditions.

**Ksp values in CemData18 already look correct** — the S57 K audit confirmed Anhydrite, Gypsum, Portlandite, Ettringite, and Calcite all match published values within 0.005 log units, and the Babushkin-heritage discrepancy is systematic only to anhydrous clinker phases. Arcanite and Thenardite are in the "aqueous-in-equilibrium" family so Thermodynamic dispatch will use physically-correct equilibrium constants.

**Proposed fix.** Change the default kinetic type for both Arcanite and Thenardite from Standard to Thermodynamic in `config/kinetic_defaults.json` (or wherever the seed defaults live for the pencil-edit dialog). Existing user overrides in `%LOCALAPPDATA%\THAMES\` / `~/Library/Application Support/THAMES\` `kinetic_defaults.json` should be preserved — the change is to the seeded default, not a forced migration.

**Not a shipping blocker for alpha-3** — the alpha-3 release-notes Known Limitation #2 already documents the pencil-edit workaround so testers who hit the collapse have a clear recovery path. The default change is a beta-cycle polish item.

**Also worth doing at the same time.** Audit the rest of the default kinetic-type assignments for other phases whose true dissolution timescale is much shorter than dt (candidates: other alkali salts). If any of them behave the same way when they deplete, they belong on Thermodynamic dispatch too. The calcium sulfates (Gypsum, Bassanite, Anhydrite) are excluded: their dissolution is not fast compared with a simulation cycle early in hydration, so they stay kinetic (Jeff, S81). Their late-age depletion stall is addressed by the voxel-floor fix in the "near-depletion phase causes kinetics-constraint stall" entry instead.

**Open question (S81): does the default change misrepresent occluded alkali sulfates?** Jeff is not fully comfortable with Thermodynamic control even for Arcanite and Thenardite. In a real microstructure, alkali-sulfate grains can be occluded within another solid phase and cannot dissolve until hydration exposes them to pore fluid. Under Kinetic control, the lattice respects that, because only sites in contact with water dissolve. Thermodynamic dispatch hands the whole amount to GEMS at once, so occluded grains dissolve immediately, releasing alkalis and sulfate earlier than they could physically. Two things to settle before changing the default: (1) how much of the alkali sulfate is typically occluded in a realistic starting microstructure, and whether early release of it measurably changes pore-solution pH, sulfate balance or AFt/AFm timing; (2) whether the voxel-floor fix alone removes the late-age stall that motivated this entry. If it does, the main reason to change the default disappears and Standard kinetics can stay, keeping the occlusion behavior.

**Update (S81): the voxel floor has landed (`243c616`), so question (2) can now be tested.** Both S81 verification runs had Arcanite and Thenardite on Thermodynamic already, so they do not answer it. Rerun the S66 case (cem151-fa-1, 28 d) with Arcanite and Thenardite on Standard and check that it completes without the late-age collapse. Alpha-4's release notes no longer recommend the Thermodynamic workaround.

**DONE (2026-12-26, alpha.5).** Both S81 questions were tested with backend 6.0.3 on four pastes, 28 d, Standard against Thermodynamic: cem151 + fly ash (the S66 case, 50^3), cem151 w/c 0.443 saturated, cem151 w/c 0.32 sealed, and MyDemoPaste (cement152) sealed.
- **(2) Stall.** Gone. All four Standard runs completed (525-676 cycles, smallest step after 24 h 0.02 h), so the stall is no longer a reason for the change.
- **(1) Occlusion.** 17-56 % of the Arcanite starts with no path to water, but Thermodynamic does **not** release it at once. When the lattice cannot dissolve the voxels GEMS asks for, `Controller::doCycle` sets a DC lower limit and reruns GEMS, so K2SO4 moles track the Arcanite voxels throughout (fly-ash paste: 48 % of it still solid at 0.1 h, 20 % at 24 h).
- **What differs.** Standard dissolves exposed Arcanite over hours instead of minutes. At 0.1 h, dissolved K is 6.7-29 mM (Standard) against 41-180 mM (Thermodynamic). DOR at 1 h is 11-20 % lower (relative) with Thermodynamic; from 72 h on, DOR agrees within 0.002. Setting times shift by up to 0.28 h, inside the known seed noise (0.46 h).

`KineticDefaultsService.ALKALI_SULFATE_STANDARD` keeps the old rate constants as the starting values if a user switches back to Standard. Gypsum, Bassanite and Anhydrite are unchanged.

**Files.** Wherever the alpha-2/-3 default kinetic types are seeded (likely `config/kinetic_defaults.json` or a Python literal in `src/app/services/kinetic_preferences_service.py`). Confirm the pencil-edit dialog reads-then-writes the same file so users can override on either side.

---

### macOS .app version drift — Info.plist strings should source from APP_VERSION

**Identified:** 2026-09-16 (Session 67, macOS alpha-3 build).

**Symptom.** The `thames-windows.spec` BUNDLE block hard-codes the `.app` Info.plist version strings:
```python
'CFBundleVersion': '1.0.0-alpha.2',
'CFBundleShortVersionString': '1.0.0-alpha.2',
```
Both strings are stale on every release because they're literal — bumping `src/app/resources/app_info.py::APP_VERSION` does not touch the spec, so testers who Get Info on the `.app` see a version that lags. Caught in Session 67 as I was about to build the alpha-3 mac artifact against a spec that still said "alpha.2". Fixed for alpha-3 with a manual two-string edit, same as some prior release must have done.

**Proposed fix.** Import `APP_VERSION` from `src/app/resources/app_info.py` at the top of the spec and use it directly:
```python
import sys
sys.path.insert(0, 'src')
from app.resources.app_info import APP_VERSION
# ...
'CFBundleVersion': APP_VERSION,
'CFBundleShortVersionString': APP_VERSION,
```
Spec files are just Python; PyInstaller executes them in-process, so path manipulation is safe.

**Cross-platform check.** The BUNDLE block is inside `if IS_MACOS:` so the change only affects macOS builds. The `import` at file top is unconditional, but `app_info.py` is pure Python with zero platform-specific behavior — safe on Windows and Linux too.

**Impact.** Prevents the ~one-drift-per-release manual edit and the risk of shipping an `.app` whose Info.plist reports the wrong version. Not urgent (each release currently catches it during build); nice cleanup.

---

### pyinstaller must live inside thames-env, not Homebrew — document + enforce

**Identified:** 2026-09-16 (Session 67, macOS alpha-3 build).

**Symptom.** `/opt/homebrew/bin/pyinstaller` runs against Homebrew's own isolated Python (`/opt/homebrew/Cellar/pyinstaller/*/libexec/bin/python`), which does NOT see THAMES's runtime dependencies (PIL, scipy, matplotlib, pyvista, gi, etc.). Running it against the spec file produces a bundle that lacks all those packages — the harfbuzz post-hook then errors out because there is no `PIL/__dot__dylibs/libharfbuzz.0.dylib` to swap. Session 67 lost ~5 minutes of build time to this before spotting the shebang on `/opt/homebrew/bin/pyinstaller`.

**Workaround (used in S67).** Install pyinstaller into the project venv:
```bash
source thames-env/bin/activate
pip install pyinstaller
pyinstaller --clean --noconfirm thames-windows.spec
```

**Proposed fix.**
1. Add `pyinstaller` to `requirements.txt` (or split into `requirements-runtime.txt` + `requirements-build.txt` — pyinstaller is only needed for packaging).
2. Update `build-macos.sh` and `build-windows.sh` to explicitly invoke `thames-env/bin/pyinstaller` (or `python -m PyInstaller` after activation) rather than relying on PATH lookup that might resolve to Homebrew.
3. Add a `README-BUILD.md` section noting that a bare `/opt/homebrew/bin/pyinstaller` will silently produce a broken bundle.

**Impact.** Prevents a recurring build gotcha that isn't obvious from PyInstaller's output (it doesn't warn "the Python I'm using has no PIL"; it just quietly proceeds and produces a broken bundle). Not shipping-blocker; build-environment hygiene.


---

### Kelvin RH: make pore-solution surface tension γ a simulation parameter (for SRA mixes)

**Identified:** 2026-09-18 (Session 69, self-desiccation RH→rate fix).

**Context.** `KineticController::updateRelativeHumidity` computes the Kelvin RH of a sealed paste as `exp(-4 γ Vm / (d R T))` with γ hard-coded at 0.072 J/m² (pure water at ~24 °C). For inorganic pore solution this is fine: simple electrolytes *raise* γ (Weissenborn & Pugh 1996, J. Colloid Interface Sci. 184:550), by roughly +1 mN/m at I ≈ 0.5, and together with the 20 °C value (0.0728) the Kelvin exponent is only ~2–3 % larger than assumed — RH at the h0 meniscus (~6 nm) moves 0.700 → ~0.694. Not worth correcting.

**Where it matters.** Shrinkage-reducing admixtures (amphiphilic glycol ethers) lower γ sharply even at low dosage, plateauing at 10–15 % SRA (Rajabipour, Sant & Weiss 2008, CCR 38:606, measured in 0.35 M KOH + 0.05 M NaOH synthetic pore solution). THAMES has no admixture chemistry, so Kelvin RH in an SRA mix would be substantially underestimated (a meniscus at a given d reports too low an RH), throttling hydration too hard.

**Proposed fix.** Optional top-level simparams value `pore_solution_surface_tension` in the `{value, range, provenance}` pattern, default 0.072 J/m², read by KineticController and substituted into the Kelvin coefficient `4 γ Vm / R`. UI exposure only once a user needs it. Optionally also a T-dependence for pure-water γ (≈ −0.16 mN/m/K).

**Related, larger Kelvin approximation.** Zero contact angle and no adsorbed film (t-layer ~0.3–1 nm) — in few-nm pores the film occupies a significant part of the radius and the Kelvin RH is overestimated. Revisit if sealed-run RH is ever compared quantitatively against RH-sensor data.

**Impact.** Not blocking. Only matters for SRA-bearing mixes or quantitative RH validation.

---

### Solid→aqueous IC transfer: derive oxidation state per solid instead of a fixed element→ion table (needed soon) — RESOLVED BY DESIGN 2026-12-28 (backend 6.0.9)

**Resolved.** The element-to-ion table no longer exists. GEMS takes the elements and charge from the solid's own formula, so its oxidation state is kept. Not yet tested with a sulfide or an Fe(II) solid; do that before relying on it. Original entry below.

**Identified:** 2026-09-20 (Session 70, water-balance fix in `commitSolidICTransfer`). Jeff: "will definitely be needed in the near future."

**Context.** `KineticController::commitSolidICTransfer` (and the IC-floor recovery in `ChemicalSystem::checkICMoles`, `ChemicalSystem.h` ~3160, which must stay in sync via `icNameToAqDCName`) moves each element of a dissolving/precipitating kinetic solid into solution as ONE fixed stand-in ion, then balances charge with OH-/H+ and (since S70 step A) O/H with H2O@. The table is element-keyed, not phase-keyed, so it is general in form — but it hard-codes one oxidation state per element: Ca+2, K+, Na+, Mg+2, Al+3, Cl-, SiO2@ (Si IV), SO4-2 (S VI), Fe+3 (Fe III, since S70 step A2; was Fe+2, which broke C4AF), HCO3- (C IV), N2@ (N 0).

**Correct today** for every kinetic solid THAMES uses (clinker, sulfates, silica fume, `C2AS(am)`/`CAS(am)`/`CA2S(am)`/`K6A2S(am)` glasses). **Wrong** for any kinetic solid whose element is in a different oxidation state:
- sulfide S(−II): real GGBFS (1–2 % sulfide; THAMES slag glasses currently carry no S at all), troilite, pyrrhotite;
- Fe(II)/Fe(0): siderite, wüstite, olivine/pyroxene iron, magnetite (mixed), lunar regolith metal and ilmenite;
- C(0): graphite / unburned fly-ash carbon, organics;
- N(III)/N(V): calcium nitrite/nitrate admixtures.
Ti and P are not ICs in the current database (lunar regolith would need them too).

**Symptom of a mismatch:** the S70 H-imbalance warning in `commitSolidICTransfer` ("H imbalance … after water balance for <DC>") — a wrong oxidation state always leaves residual H after the water balance. That is how the C4AF Fe(II)/Fe(III) bug surfaced.

**Proposed fix.** Per kinetic solid, derive each element's oxidation state from the DC formula (GEMS formulas can carry explicit valences, e.g. `Fe|3|`; otherwise infer from charge neutrality with O = −2, H = +1 and the fixed-valence elements), then pick an aqueous stand-in of matching valence from a per-element list (e.g. Fe: Fe+2 / Fe+3; S: HS- / SO4-2; C: HCO3- / CH4@ or reject; N: N2@ / NO3- / NO2-). Resolve once at model construction and cache per DC. Fail loudly (DataException) if no matching-valence aqueous species exists in the database. Apply the same resolution in `checkICMoles` so the two stay consistent.

**Prerequisite for:** sulfide-bearing slag, any kinetic Fe(II) or carbon phase, and the lunar-regolith / ISRU thread.

---

### UI log grows without bound: 249 MB from per-second and per-keystroke INFO logging — DONE 2026-12-26

**Identified:** 2026-09-23 (Session 71, while diagnosing the Mix Design aggregate trap).

**Symptom.** `~/Library/Application Support/THAMES/logs/thames.log` (and the `%LOCALAPPDATA%\THAMES\logs\` equivalent) reached **249,375,836 bytes** on Jeff's Mac. Grepping it for a diagnostic takes seconds, and every session appends to the same file forever.

**Measured contributors in that one file:**
- **945,672** `STEP_DEBUG` lines — `operations_monitoring_panel.py:3100` and `:3102` log the current step at INFO on *every* detail-pane refresh, which runs about once per second per selected operation, indefinitely, even for operations that finished weeks ago ("Process completed" repeated once a second).
- **17,484** `Monitoring loop iteration N: X total operations, Y running` lines — `operations_monitoring_panel.py:1563`, INFO, once per polling cycle regardless of whether anything changed.
- **23** per-keystroke/per-action DEBUG-style INFO sites in `mix_design_panel.py` (`DEBUG: UI Row`, `COMPONENT DEBUG`, `WATER DEBUG`, `🚨 DEBUG`, `🔍 DEBUG`), which fire on every spin-button change — typing one aggregate mass writes several lines, and the real-time validation path multiplies that.

**Root cause of the unbounded part.** `src/app/application.py:70` installs a plain `logging.FileHandler(log_file, mode='a')` at `level=logging.INFO`. There is no rotation and no size cap, so the file is append-only across all sessions for the life of the installation.

**Proposed fix.**
1. Swap `FileHandler` for `logging.handlers.RotatingFileHandler` (e.g. `maxBytes=10*1024*1024, backupCount=3`). One line, immediately bounds the damage on both platforms.
2. Demote the high-frequency lines to `DEBUG`: the two `STEP_DEBUG` sites, the monitoring-loop iteration line, and the `mix_design_panel.py` per-keystroke sites. They were added for specific past investigations and have no diagnostic value at INFO.
3. Only log a step/progress change when it actually changes (the JSON progress reader already does this via `progress_changed or step_changed`; the display path does not).
4. Consider a user-visible "Open log folder" / "Clear log" action in Help, since testers currently have no way to reset a bloated log.

**Impact.** Not a correctness issue, but it slows crash diagnosis (the thing these logs exist for), wastes disk on tester machines, and made the Session 71 emergency diagnosis slower than it needed to be. Item 1 alone is a one-line change worth taking early.

**DONE.** Rotation (10 MB, 3 backups) and the per-poll lines were fixed in alpha-4.2 (`0d2b00bb`); the log then grew about 1 MB in seven weeks. 2026-12-26 (alpha.5): `app/utils/log_files.py` trims logs left over from before rotation (Jeff's `thames.log.1` was 378 MB) at startup, and the last three per-edit Mix Design lines are DEBUG. Item 4 is covered by Export Logs (alpha-4.4). Not covered: the backend's own `thames.log` in each operation folder, about 10 MB for a normal 28 d run and up to 280 MB for old stalled runs.

### Autogenous shrinkage from a fixed-volume RVE

**Raised by Jeff, 2026-09-25**, out of the invasion-percolation discussion. THAMES holds the box volume fixed because the voxel count is fixed. A real sealed paste contracts as it self-desiccates, and that contraction is autogenous shrinkage — one of the quantities a sponsor interested in water distribution is most likely to ask for. The question is whether it can be *computed* even though the lattice cannot shrink.

It probably can, because shrinkage is a derived quantity, not a geometric one. The standard route is Biot-Bishop poromechanics:

    eps_lin = (S * sigma_cap / 3) * (1/K - 1/K_s)

where `sigma_cap = -(RT/V_m) ln(RH)` is the tension in the pore liquid (THAMES already computes the Kelvin RH that gives it), `S` is the saturation fraction of the pore space (already tracked, and now separately for voxel-scale and sub-voxel pores), `K` is the drained bulk modulus of the paste and `K_s` that of its solid skeleton. Both moduli are already available: the elastic module computes effective moduli from the microstructure, and Concelas extends that to the composite.

So every input exists. The work is to assemble them per output time and write a shrinkage column or CSV. Points needing thought:

- **Which RH.** The tension should use the Kelvin RH of the meniscus, not the internal RH that folds in water activity; the dissolved-ion contribution to activity does not pull on the solid skeleton the same way. Worth deriving carefully rather than assuming.
- **Saturation weighting.** Bishop's `S` is the obvious first choice but is known to be crude below about 0.8; the pore-size-resolved saturation THAMES now tracks could support something better.
- **Creep.** Measured autogenous shrinkage includes substantial viscoelastic relaxation, so an elastic prediction will underestimate at late ages. Say so rather than fitting it away.
- **Validation.** Autogenous shrinkage data are plentiful for Portland pastes across w/c, which makes this unusually well anchored compared with most of what has been added lately.

Related: the same tension, applied to an isolated pore cluster that has depercolated, is what a real paste uses to accommodate water it can no longer reach. THAMES instead empties that cluster, which is flagged as a convenience in `Lattice::selectSitesToEmpty`. If shrinkage is ever computed, revisit whether unreachable pockets should stay full.

### Pore sizes between 100 nm and 1 um are not represented at all

**Filed 2026-09-28, after measuring.** This entry originally proposed replacing
the single `>=1000` capillary bin with a distance-transform histogram. That was
investigated and is NOT worth doing; what follows is what the measurement
showed and what the real limitation is.

The pore size distribution has sub-voxel bins running up to 100 nm, then one
bin holding every voxel-scale pore, labeled `>=1000` for a 1 um lattice.
Between 100 nm and 1000 nm there is nothing. When the meniscus crosses that
decade the Kelvin humidity steps from 0.9979 to 0.9793 and the capillary
tension jumps by a factor of ten, 0.287 to 2.87 MPa, which is what makes the
autogenous strain curve discontinuous. Real pastes have a great deal of
porosity in that decade.

**The distance transform cannot fix this.** Measured on the sealed cem151-neat
reference, an EDT-derived capillary distribution spans 1000 nm to about 5 um
at t = 0 and 8 um at 28 d, with a median of exactly 1000 nm at every age: at
1 um voxels the finest resolvable capillary pore IS 1000 nm, so the real
distribution extends upward from the lump, not downward. Consequences:

- The whole capillary range implies tensions of 0.025 to 0.287 MPa, against
  3 to 10 MPa from gel pores. It cannot move autogenous shrinkage.
- The lump already uses 0.287 MPa, the finest and therefore highest-tension
  end of what it represents, so resolving it would only lower the tension.
- By 28 d, 92 % of capillary volume sits exactly at the 1000 nm floor and the
  lump is nearly exact. The approximation is worst at t = 0, at 47 % above
  1000 nm, and improves with age.
- Kinetics would not notice: with h0 = 0.70 the rate factor moves from 0.9930
  to 0.9988 across the entire capillary range.

Cost, for completeness: `calculatePoreSizeDistribution` runs on every fresh
step in sealed mode through `updateRelativeHumidity`, not only at output
times, so a per-call EDT would add roughly 260 s to a 500 s run, about 50 %,
unless the transform is cached and shared with `selectSitesToEmpty`.

**Partly mitigated 2026-09-28** by `Lattice::CAPILLARY_BRIDGE_SHARE`, option 1
below in its cheapest form: a modest share of voxel-scale porosity, 15 % by
default, is treated as lying log-uniformly over 100 nm to 1 um, and since
draining takes the coarse pores first the meniscus enters that range only once
the capillary system is 85 % empty. On the sealed reference the meniscus then
walks 783, 552, 417, 243, 183, 123 nm over 272 to 308 h with the tension
climbing 0.37 to 2.34 MPa, in place of sitting at 1000 nm and 0.287 MPa for
40 h and then jumping a decade in one step. It fires on exactly one window
because a sealed run has exactly one transition from capillary-dominated to
gel-dominated drainage, and it lands on the one already noted in S72, where
electrolyte exhausts between 304 and 308 h.

The share affects the meniscus position ONLY. Pore volumes and saturation were
deliberately left alone: `emptySubVoxelPorosity` walks the master distribution
from the largest bin down without checking pore scale, so volume placed in the
bridge bins would be drained twice, once by voxel conversion and once there.
The constant is uncalibrated; the header says how to calibrate it.

What remains open is the size distribution itself, since the share and its
log-uniform shape are assumptions rather than measurements.

**The actual limitation is resolution.** Representing 100 to 1000 nm porosity
explicitly needs voxels around 0.1 um, which is 10^9 voxels for the same
100 um box. Not feasible. The alternatives, in rough order of promise:

1. Treat the 100 nm to 1 um decade as sub-voxel porosity carried by a phase,
   the way gel porosity already is, with a size distribution fitted to
   mercury intrusion or nitrogen sorption data for that range. This keeps the
   lattice resolution and puts the missing pores where the model can already
   represent them.
2. Interpolate the Kelvin humidity across the gap when the meniscus is inside
   it, which removes the visible discontinuity without pretending to know the
   distribution. Cheap, honest, but cosmetic.
3. Accept the gap and document it wherever capillary tension is reported,
   which is what the `Shrinkage.csv` header does now.

Worth settling before autogenous shrinkage is taken seriously, since capillary
tension is the entire driving force.

### micgen outside the UI silently mislabels phases; `_input.txt` is not a reproduction recipe

**Found 2026-09-30** while generating a w/c 0.32 microstructure from the command
line to match a UI-generated one.

micgen writes the phase ids it is given. The UI feeds it 2 (split into 2-7 by
the clinker distribution step), then 9, 10, 11 — leaving **a gap at id 8**,
which is micgen's `AGGSLAB` slot (`backend/src/include/thamesaux.h:109`),
unused in a neat paste. THAMES requires contiguous ids (S55), so after micgen
exits the UI closes the gap by calling
`mix_design_panel.py::_remap_phase_ids_to_sequential` (line 4070), with
`_remap_phase_colors` (4128) and
`phase_id_mapping_service.py::_remap_phase_mapping` (619) updating the two JSON
sidecars to match.

Two consequences:

1. **Running micgen directly produces a mislabeled microstructure, silently.**
   The raw image keeps the gap, so every phase above it sits one id too high.
   Against the simparams table that turns Anhydrite/Bassanite/Gypsum into
   Bassanite/Gypsum/**Portlandite** — inventing 0.6 vol% of a hydration product
   in the starting microstructure. Nothing is misplaced; the voxel counts are
   correct to the requested volume fractions. Only the labels are wrong, and
   nothing warns.
2. **`<op>_input.txt` cannot reproduce its own operation.** Replaying it through
   micgen gives a different image from the one in the folder, because a
   mandatory step lives only in the UI. Anyone regenerating a microstructure
   from an archived operation, or reporting a bug with the input file attached,
   hits this.

Candidate fixes, spanning layers:

- **(a)** Make micgen emit contiguous ids itself; the UI remap then becomes an
  idempotent no-op. Cleanest for outside users, but changes micgen's output
  contract and `micgen.c` builds on both platforms, so the Cross-Platform
  Safety Protocol applies.
- **(b)** Move the remap out of `mix_design_panel.py` into something both paths
  call — a `--remap` flag on micgen, or a small shared tool. One
  implementation, no UI-only dependency.
- **(c)** Have micgen refuse to write a gapped image, naming the missing id.
  Fixes nothing on its own but converts a silent mislabeling into a loud
  failure.

(a) plus (c) is probably right; (b) has the advantage of a single shared
implementation.

Separately, whichever fix lands, `_input.txt` should either be a complete
recipe or say in a header comment that it is a record of one step and names the
post-processing the UI applies.

### Gel water is accounted for but not made available: low-w/c runs stall at the timestep floor

**Found 2026-09-30** running a sealed w/c 0.32 paste (below the Powers limit,
so it cannot fully hydrate) to see the self-desiccation machinery work harder
than it does at w/c 0.443.

The run reached DOR 0.570 at 84.9 h and stopped with
`Lattice::changeMicrostructure - Ran out of water`, while **69.5 % of total
pore volume still held water** — internal RH 0.888, Kelvin 0.936, and the
rate throttle still at (0.936 - 0.70)/0.30 = 0.79, i.e. the model believed
reaction should proceed at 79 % of full rate at the instant it declared the
water gone. Voxel-scale electrolyte was zero; everything left was in gel and
interhydrate pores.

Part of that was a genuine bug, now fixed: `emptySubVoxelPorosity` and
`fillSubVoxelPorosity` overwrote their return value instead of accumulating
it, so the caller was told only the last bin's contribution and concluded the
system was dry. With that fixed the run no longer stops — **but the adaptive
timestep collapses to the 1e-5 h floor instead**, with
`Kinetics constraint: reducing timestep from 4.0 to 1.0e-05 h` and DOR frozen
at 0.57002 while wall clock burns. The failure moved, it did not go away.

**The modeling question, which is Jeff's to settle.** Gel water IS
thermodynamically available — Powers' "hydration stops when capillary water is
gone" is the right first-order picture but too sharp. Drawing on gel water
requires driving RH down, which throttles the reaction, which is self-limiting;
experimentally hydration effectively ceases below RH about 0.80 (Powers; Patel
1988; Killoh 1989, the source of the current h0 = 0.70). So the physical
behavior wanted is an asymptotic stall, not a stop and not a grind.

Nothing in the current chain supplies that limit. The kinetic models keep
requesting dissolution, the water is nominally present in the sub-voxel
reservoir, and `computeKineticsBasedMaxTimestep` responds to the impossible
demand by shrinking dt without bound. Candidates:

- Raise `h0` toward 0.80 for the affected models, so the throttle actually
  bites where experiment says reaction ceases. Cheapest, but h0 = 0.70 came
  from a Patel-1988 fit and should not be moved casually.
- Make availability depend on pore size rather than on total saturation: water
  in pores below some diameter is present but not offerable, so the reservoir
  the kinetics can draw on goes to zero smoothly as the meniscus retreats.
- Give the timestep controller a floor condition that recognises
  supply-limited stall and terminates gracefully with a reason, rather than
  grinding. Needed regardless of which of the above lands.

Note this interacts with the meniscus water-activity correction (Step 2, on
hold): that correction makes water-consuming reactions LESS favorable as RH
falls, which is itself part of the missing self-limiting feedback. Worth
settling both together.

### Dead state mutation in emptySubVoxelPorosity / fillSubVoxelPorosity

**Found 2026-09-30**, prompted by Jeff asking why a transient value is written
at all.

Both functions (`Lattice.cc:3612` and `3658`) do two things: compute how much
water the sub-voxel pores can release or absorb (the return value, which the
caller acts on) and mutate `masterPoreSizeDist_[i].volfracsat` to match. The
mutation is dead. Every consumer recomputes first —
`writePoreSizeDistribution` is immediately preceded by
`calculatePoreSizeDistribution` at both call sites (`Controller.cc:2132/2133`
and `2585/2586`), and `KineticController.cc:1540` recomputes before reading
Kelvin RH — and the recompute re-derives `volfracsat` from the total water
volume, smallest bin first.

Deleting the mutation would remove, at no behavioral cost:

- a divide by `volfrac` with no zero guard, which would write NaN into
  `volfracsat` for an empty bin (a defensive guard was added 2026-09-30, but
  the cleaner fix is not to write at all);
- an ordering inconsistency: `fillSubVoxelPorosity` iterates from the largest
  bin down, filling coarse pores first, which contradicts both its caller's
  comment ("Start with the smallest unsaturated sub-voxel pores") and the
  physics. Unobservable today only because the state is discarded.

Each bin is visited once, so no mutated value is re-read even within the loop;
removal is provably behavior-preserving.

### DCH temperature grid: 298.15 K is not a grid point, and making it one breaks GEMS

**Status (2026-10-12): RESOLVED in S75.** The "AIA failure" was not GEMS
rejecting grid-point data: it was the `strainenergy` out-of-bounds read in
`thames.cc`, which runs only on a grid-point hit (fixed in submodule
`5190772`). The DCH was then rebuilt with 298.15 K exactly on the grid (still
2 K spacing, 278.15–354.15 K) and installed on 2026-09-30; the meniscus
correction now applies. The text below is the original diagnosis, kept as a
record. See `docs/session75_summary.md`.

**Found 2026-09-30** while implementing the meniscus correction to G0(H2O@).

`src/data/gems/thames-dch.dat` has 39 temperature points spanning 277.15 to
353.15 K at **2 K spacing**, with `Ttol = 1` K and `mLook = 0` (interpolation
mode). Runs happen at 298.15 K, taken from the DBR's `<TK>`, not from
simparams. 298.15 sits **exactly 1.0 K from both neighbours** (297.15 and
299.15) and `check_grid_T` uses a strict `< Ttol`, so neither matches: reads
fall through to Lagrange interpolation.

That is fine for reading, and arguably more accurate. It is fatal for writing:
`TNode::Set_DC_G0` requires a real grid slot and refuses otherwise. **So the
meniscus correction cannot be applied at the temperature everybody runs at.**
It fails loudly — `ChemicalSystem::applyMeniscusWaterCorrection` warns once and
skips — rather than silently doing nothing.

**Two routes to make 298.15 resolve were tried and BOTH break GEMS at
construction**, with `nodeStatus_ = 4`, "Failed result with auto initial
approx":

1. Setting the DBR `<TK>` to 297.15, an exact grid point.
2. Widening `Ttol` to 1.5 so 298.15 snaps to the 297.15 point.

An unmodified sealed run on the same binary is fine, so this is not the new
code. The common factor is that GEMS takes thermodynamic data **directly from
a grid point instead of interpolating**. Note that route 1 is fully
self-consistent — T and G0 both at 297.15 — and still fails, so it is not a
mismatch between the temperature and the data. The G0 rows for C3S, C3A, H2O@
and Portlandite were checked across all 39 points and are smooth, with no
anomaly at index 10; the data is not corrupt.

**Why this matters for the obvious fix.** Rebuilding the DCH at 1 K spacing
would put 298.15 exactly on the grid — which is the configuration that fails
above. So a rebuild may not merely fail to help; it may break the database.
**Understand the AIA failure before rebuilding.**

Also note `check_grid_T` returns the FIRST point within tolerance, not the
nearest, so with 1 K spacing and `Ttol = 1` a temperature of 298.0 would still
snap to 297.15. Any rebuild should tighten `Ttol` to about 0.5 K at the same
time.

**If a rebuild does go ahead, it must re-apply two hand edits or silently
revert them:** G0(C3S) −65,211.81 J/mol (S56) and G0(C3A) −206,549.59 J/mol
(S57), each a constant offset across all T points. Both are grid-independent,
so they transfer to any spacing unchanged. The pre-edit backups still exist
(`thames-dch.dat.pre-c3s-lnK-fix-20260731`, `.pre-c3a-lnK-fix-20260806`,
`.pre-glass-am-rename-20260822`), so the exact deltas can be re-derived rather
than trusted to memory. Key the edits on DC **names**, not indices, since a
rebuild need not preserve ordering. Verify afterwards by recomputing ln K at
298.15 K: C3S = −50.70, C3A = −48.75, with Portlandite log Ksp = −5.2004 as an
untouched control.

Separately: THAMES currently runs at 298.15 K while GEMS serves interpolated
data, which is correct. But if `Ttol` were ever loosened, reads would snap to
297.15 and the run would silently use 1 K-cold thermodynamics.

### strainenergy is written by DC index but read with the G0 stride

**Found 2026-09-30**, alongside the sizing bug fixed the same day.

`ElasticModel.cc:845` writes `strainenergy[DCId] = ...`, one entry per
dependent component. GEMS reads it as

    jj = xCH * gridTP();                 // xCH * nTp * nPp
    G0 = CSD->G0[jj + xTP] + strainenergy[jj + xTP];

in `TNode::DC_G0` and again in `ipm_simplex.cpp`. The two conventions are
incompatible. A value written for C3S (DC 115) is read as DC 2 at temperature
slot 37 — wrong species, wrong temperature.

The sizing has been fixed so the array is no longer read out of bounds, which
removes the undefined behaviour. **The index mismatch remains**, which means
the crystallization-pressure coupling in the sulfate-attack path has most
likely never applied strain energy to the species it was computed for. It is
invisible in ordinary runs twice over: `strainenergy` stays all zeros unless
sulfate attack is active, and the reading branch only executes when the
temperature resolves to a lookup grid point, which 298.15 K does not on the
current 2 K grid.

Fixing it means deciding the intended semantics. Strain energy is a property
of a phase and should not depend on temperature, so the natural form is to
broadcast each DC's value across all its temperature slots:

    for (t = 0; t < nTp * nPp; ++t)
      strainenergy[DCId * nTp * nPp + t] = value;

That is a small change in `ElasticModel.cc`, but it alters the sulfate-attack
path, which has no test fixture here — so it wants a sulfate-attack case to
validate against before being taken.

**Updated 2026-09-30, after the rebuilt DCH was installed.** Two things above
are now wrong in the direction of complacency:

- The rebuilt grid puts 298.15 K *exactly* on a lookup point. The branch that
  reads `strainenergy` therefore executes on **every** run from now on, instead
  of falling through to Lagrange interpolation. One of the two reasons this was
  invisible is gone; only "stays all zeros unless sulfate attack is active" is
  left holding it up.
- `ElasticModel.cc:825-826` calls `strainenergy.resize(numDCs_, 0.0)`, which
  **undoes the sizing fix on the shared global**. Any GEMS evaluation that
  happens after `getAvgStrainengy()` is back to reading off the end. Callers are
  `ThermalStrain.cc:2764` and `AppliedStrain.cc:959`, so the exposure is the
  elastic and sulfate-attack paths, not hydration — the hydration smoke fixture
  passes clean on the new DCH.

**Updated 2027-01-01 (backend 6.0.13).** The energy itself was also wrong: the
loops in `AppliedStrain::stress` and `ThermalStrain::stress` used `=` instead of
`+=`, so only the last of 36 terms was kept. Fixed in both. One question is left
for the sulfate-attack path: `ThermalStrain::stress` computes the energy from the
total strain, but where a crystal expands, the elastic energy should use the
total strain minus the expansion strain (`eigen_`), as the stresses there already
do. Settle it with the index mismatch above.

So the proper implementation needs to settle three things together, not just
the index arithmetic: who owns the vector's shape (one writer, sized once from
`nDC * nTp * nPp`), what the broadcast semantics are, and whether
`ElasticModel` should be writing to a process-global at all rather than handing
a value to `ChemicalSystem`.

---

### Material dialog shows and exports a PSD that micgen does not use

**Kind:** Latent bug class.

**Identified:** 2026-10-01 (MSMSE-109162 revision work in `~/Research/THAMES-Tests-2026`)

**Symptom.** Exporting a material's PSD from the Materials dialog can produce a
table that does not match the particle sizes micgen actually places. For
`portlandite-real` (material 47, `psd_data` id 121), the exported table is a
14-point distribution peaking at 20 µm. The microstructures generated from that
material (`Portlandite-ws100`, Jan 2026; regenerated byte-identically
2026-10-01) were built from a Rosin–Rammler curve that is far coarser, with
about 9.5 % of the mass at 40 µm versus 3.6 % in the exported table. Nothing in
the dialog tells the user which of the two micgen will use.

**Root cause.** The `psd_data` row stores both representations:
`psd_custom_points`, and `psd_mode` with its parameters (here `rosin_rammler`,
`psd_d50 = 25`, `psd_n = 2`, `psd_dmax = 40`). Both were written at material
creation (2026-01-28).
- `MicgenInputService._psd_to_dict` (`src/app/services/micgen_input_service.py:674`)
  dispatches on `psd_mode` and ignores the custom points unless the mode is `custom`.
- `MaterialDialog`'s PSD loader (`src/app/windows/dialogs/material_dialog.py:1695–1735`)
  fills the table from `psd_custom_points` whenever they exist, labels them
  "Experimental particle size distribution data", and leaves the mode combo alone.
- `PSDService.export_to_csv` (`src/app/services/psd_service.py:557`) exports that table.

**Related naming issue in the same path.** `_discretize_rosin_rammler` evaluates
`R = 1 − exp(−(d/d50)^n)`, so the parameter stored as `psd_d50` is the
characteristic size (63.2 % passing), not the median. For n = 2 the true median
is `d50 · (ln 2)^(1/n)` ≈ 0.83 · d50 (≈ 20.8 µm here). Either rename the field
in the UI, or convert a true d50 before use.

**Proposed fix.** Make one representation authoritative, and make the dialog
show and export exactly what micgen will receive:
1. When the mode is not `custom`, show the discretized curve from
   `_psd_to_dict` (after integer-voxel consolidation, which is what reaches
   micgen) in the table and the export, and either clear `psd_custom_points` or
   label them as inactive.
2. When the user edits table points, the mode already switches to `custom`
   (`material_dialog.py:1907`, `:1960`). Keep that behavior.
3. Add a one-line "micgen will use: <mode> (<parameters>)" label to the PSD tab.

**Workaround.** To see the PSD micgen actually used, read the size classes in
the operation's `<name>_input.txt` rather than the Materials-dialog export.

---

### Every operation folder gets a cement_psd.csv, using a generic default when the mix has no cement

**Kind:** Latent bug class (low impact).

**Identified:** 2026-10-01 (same session)

**Symptom.** Since the 2026-09-23 fix that made `cement_psd.csv` actually get
written, it appears in every microstructure operation folder. For a mix with no
clinker-bearing material (e.g. a portlandite-only suspension), it contains a
hard-coded "typical portland cement" PSD from 1 to 90 µm. Next to a portlandite
microstructure this is misleading to anyone inspecting the folder.

**Root cause.** `MixDesignPanel._create_cement_psd_file`
(`src/app/windows/panels/mix_design_panel.py:3284`) falls back to
`_generate_default_cement_psd()` (`:3322`) when `_get_clinker_psd_from_ui()`
returns nothing, and writes the file unconditionally. Its only consumers are the
Effective Moduli panel (Concelas `cement_psd_path`) and the ITZ viewer
(median particle size = ITZ width). Both concern cement-containing concrete or
mortar.

**Proposed fix.** Skip writing the file when the mix has no clinker-bearing
material, and let the two consumers keep their existing "file missing" fallback,
which already logs a warning. If a file must exist, give it a comment line or a
name that marks it as a default, not data.

---

### Image header stores resolution with two decimals; the UI resolution field allows only two

**Kind:** Latent bug class.

**Identified:** 2026-10-01 (same session)

**Symptom.** A microstructure generated at a resolution that is not exact in two
decimals, such as ⅓ µm, has `#THAMES:Image_Resolution: 0.33` in its header. The
UI's resolution spinner (`mix_design_panel.py:4218`,
`Gtk.SpinButton.new_with_range(0.01, 100.0, 0.01)`) cannot even request 1/3, so
⅓ µm in a 100 µm box cannot be built through the UI at all. Either 0.33 µm in a
99 µm box or 0.36 µm in a 100.08 µm box has to be used instead.

**Root cause.** `write_imgheader()` (`backend/src/thamesauxlib/write_imgheader.c:40`)
uses `%4.2f`. The THAMES backend reads the value with full precision
(`Lattice.cc`, the `testres` read just before `setResolution`) and derives
`areaPerFace_` and `volumePerVoxel_` from it. Specific surface area therefore
scales as 1/λ, and any header rounding is a direct systematic error in every
rate that uses lattice surface area: 1 % for 0.3333 written as 0.33. When the
UI value is itself two decimals (the only case possible today), micgen and the
header agree and there is no error. The bug bites when an image is produced
outside the UI, or once the spinner allows more digits.

**Proposed fix.** Write the header with `%.9g` or a similar format, and allow at
least 4 decimals in the spinner. The backend reader needs no change.

---

### micgen particle-capacity overflow above ~21.5 M voxels; UI allows 27 M

**LANDED 2026-12-26 (alpha.5).** Option 1: `Npartc = Syspix` in `getsystemsize()`, `NPARTC` deleted, and the vector is `calloc`'d so unassigned slots are NULL. `Burnt` and `Maxburning` do not overflow within `MAXSIZE` (400 per side). The UI limit of 27 M voxels is now within micgen's own. Still open: showing micgen's error line in the UI failure message.

**Kind:** Latent bug class. It blocks fine-resolution microstructures.

**Identified:** 2026-10-01 (same session)

**Symptom.** micgen fails at 300³ (27 M voxels, which the UI accepts) with
`Could not allocate space for particlepointervector.` in `micgen.log`. The UI
reports "genmic execution failed - no output files created" but gives no cause,
and leaves the operation folder behind. 278³ (21.5 M) works.

**Root cause.** `micgen.c:1023–1028` scales the particle-pointer capacity with
system size: `Npartc = NPARTC * Isizemag`, where `NPARTC` = 100,000,000
(`micgen.c:98`) and `Isizemag` = round(voxels / 100³). `Npartc` is a 32-bit
`int` (`micgen.c:289`). At `Isizemag` ≥ 22 the product exceeds 2³¹ − 1 and goes
negative, and `malloc` in `particlepointervector()` (`micgen.c:4590`) fails.
The UI limit is a separate hard-coded `max_voxels = 27_000_000`
(`mix_design_panel.py:4542`).

**Proposed fix.** The capacity itself is the real problem. 10⁸ particle slots
per 100³ voxels is many orders of magnitude more than any microstructure
places: a dilute 100³ portlandite suspension has about 30 particles, and a
cement paste has thousands to tens of thousands. Options, cheapest first:
1. Compute `Npartc` in `size_t` and cap it, e.g. `min(NPARTC * Isizemag, <bound>)`.
   The natural bound is the total voxel count: every particle occupies at least
   one voxel, so no microstructure can place more particles than that.
   Note that `Burnt` and `Maxburning` (`:1029–1030`) scale the same way and
   should get the same treatment.
2. Size the vector from the PSD: the expected particle count follows from
   solid volume and the size classes, plus a safety factor.
3. Grow the vector on demand.

Whatever is chosen, make the UI's `max_voxels` agree with micgen's actual limit,
and surface the micgen log's error line in the UI failure dialog.

**Workaround.** Keep generated systems at or below 278³ (`Isizemag` ≤ 21).

---

### Microstructure images written early and mislabeled when output times are less than a minute apart

**Kind:** Latent bug class. It affected published Fig. 9 of the MSMSE-109162 manuscript.

**Identified:** 2026-10-02 (MSMSE revision work in `~/Research/THAMES-Tests-2026`)

**Symptom.** In a carbonation run with outputs every second for 57 s, the image labeled `…00m30s…img` contains the microstructure at 3.0 s. Every image is about 10× too early, and the image series covers only the first ~6 s. The time-series CSVs, written every cycle, are correct.

**Root cause.** `Controller::doCycle` writes an image when `currTime >= outputImageTime_[i]` **or** `|currTime − outputImageTime_[i]| < thrTimeToWriteLattice`, with `thrTimeToWriteLattice = 0.0167` h (~1 min; `Controller.cc:1159` at HEAD, `:619` at c6f84fb). In the second case the file is labeled with the output time, not the current time. With sub-minute output spacing, every cycle is "within a minute" of the next output time, so each cycle writes the next image. Pore-size-distribution files follow the same trigger. Runs with outputs ≥ 1 min apart (all cement runs) are unaffected.

**Proposed fix.** Drop the proximity clause, or make the tolerance tiny (the MSMSE frozen build uses 1e-9 h, verified to leave all time-series CSVs byte-identical). The adaptive controller already clips steps so that output times are hit exactly (`Controller.cc` "Ensure we hit output times exactly"). If a tolerance is kept for safety, make it relative to the output spacing, not absolute.

**Status:** FIXED 2026-10-02 in submodule `2110309` (tolerance set to 1e-9 h, as in the MSMSE frozen build; an absolute rounding tolerance rather than none, because `lastGoodTime_ + (outTime − lastGoodTime_)` can land one ulp short of `outTime`).

---

### Use a smoothed, resolution-independent surface area in the rate laws

**Kind:** Research direction.

**Identified:** 2026-10-03 (MSMSE-109162 revision, `~/Research/THAMES-Tests-2026`)

**Symptom.** The surface area that enters every surface-controlled rate law is the count of voxel faces a phase shares with electrolyte. The dissolution rule removes voxels at random, so it roughens surfaces on the scale of one voxel, and the face count includes all of that roughness. When the voxel size is reduced, the surfaces roughen more finely and the counted area keeps growing, so absolute rates do not converge. In the fixed-composition portlandite carbonation runs, the counted area at a given fraction dissolved grew by up to 39 % as the voxel size went from 1 to 1/3 µm on the same particle geometry.

**What the tests showed.** The portlandite indicator was smoothed with a Gaussian of fixed physical width ℓ, and the area was measured from the smoothed field. On the subdivided microstructures (identical geometry, voxels of 1, 1/2, and 1/3 µm), the smoothed area with ℓ = 1 µm agreed to within about 1–2 % at every stage of dissolution, from the start to 30 % remaining. The face count over the same runs grew by 34–39 %. Two forms of the smoothed area were compared:
- the area of the 0.5 contour of the smoothed field, found by marching cubes;
- the sum of the magnitude of the gradient of the smoothed field over all voxels.

The gradient form held up better late in dissolution, because small fragments fade out gradually instead of vanishing when they drop below the 0.5 contour. It is also the cheaper of the two, so it is the form to implement.

**Proposed direction.**
1. Replace the face count in the rate laws with the gradient form, computed from the phase indicator smoothed at a declared physical length ℓ. ℓ should be held fixed in micrometers, not in voxels; a default of ℓ = 1 µm suits the usual 1 µm voxels.
2. Weight the gradient by the local fraction of neighboring non-solid material that is electrolyte, so that surface covered by other solids does not count. This weighting was tested and behaves as expected: it equals the total area when nothing coats the surface and falls as a coating forms.
3. The smoothing is separable (one pass per axis) and each voxel change affects the smoothed field only within about three ℓ, so the area can be updated locally as voxels change, much as the face counts are now.

**Open questions.**
- Particles of the same phase closer than about 2ℓ merge in the smoothed field, and the area between them is lost. This did not arise in dilute suspensions but should be checked in a dense paste.
- Particles only a voxel or two across contribute little smoothed area, so a phase made mostly of such particles would dissolve too slowly. See the entry on a hybrid treatment of fine particles.
- Rate constants measured in the laboratory are normalized to BET or geometric area. Rates computed with a smoothed area are per unit area at scale ℓ, and that difference needs to be stated and, where possible, calibrated.

**Files.** Test script `~/Research/THAMES-Tests-2026/Scripts/smoothed_area.py`; results `~/Research/THAMES-Tests-2026/Data/Processed/smoothed_area.csv`; explanatory note with worked examples `~/Research/THAMES-Tests-2026/Notes/GaussianSmoothing/GaussianSmoothing.pdf`; literature summary `~/Research/THAMES-Tests-2026/Manuscript/Revision1/LiteratureCheck-2026-10-02.md`.

---

### Make coating coverage and surface roughening independent of the voxel size

**Kind:** Research direction.

**Identified:** 2026-10-03 (MSMSE-109162 revision)

**Symptom.** A precipitate placed on a dissolving surface is at least one voxel thick, so a given volume of precipitate covers an area that grows in proportion to 1/λ as the voxel size λ decreases. In the portlandite carbonation runs with heterogeneous nucleation of calcite, the portlandite area still exposed to electrolyte at half dissolution fell by 6 % at 1/2 µm and by 10 % at 1/3 µm, relative to 1 µm, on identical geometry. A smoothed area (previous entry) does not remove this effect, because the coverage itself differs, not only its measurement. The same lack of a physical length scale lets the dissolution rule roughen surfaces at whatever voxel size is used.

**Proposed direction.** Two changes to the rules, either of which would give these processes a physical length scale:
1. **Partial occupancy.** Allow a voxel to hold fractions of more than one material, and move the interface by amounts set by the local rate rather than by adding or removing whole voxels. A coating could then be thinner than one voxel. The pore-scale reactive-transport codes that converge in the benchmark of Molins et al. (2021) work this way. This is the larger change.
2. **A curvature term in site selection.** Weight dissolution and growth sites by local curvature through a Gibbs–Thomson term with a physical interfacial energy, evaluated over a physical radius rather than the fixed 18-neighbor stencil. This builds on the local-porosity curvature estimate already used for dissolution (Bullard et al. 1995) and would give roughening a physical scale. It does not by itself make coatings thinner than a voxel.

**Effect on published results.** Comparisons between simulations at the same voxel size remain robust. In the carbonation example, the ratio of times to dissolve half of the portlandite with and without heterogeneous nucleation levels off near 1.5 as the voxel size is reduced. The ratio at earlier times, which is most sensitive to coating coverage, has not yet leveled off.

**Files.** As for the previous entry; run inputs and outputs in `~/Research/THAMES-Tests-2026/Data/Revision1Runs/`.

---

### Treat fine particles separately from the lattice in broad particle size distributions

**Kind:** Research direction.

**Identified:** 2026-10-03 (MSMSE-109162 revision)

**Symptom.** A representative volume must be at least about three times the size of the largest particles, but the smallest particles need the finest voxels. For a cement with particles up to 40–60 µm, resolving 1 µm particles with four voxels across would take about 4 × 10⁸ voxels, roughly 300 GB at the measured 0.78 kB per voxel. At the usual 1 µm voxels, particles of 1–3 µm are only one to three voxels across. Yet in a typical cement these small particles carry a large share of the surface area, and therefore of the early dissolution rate. With a smoothed area (first entry), they contribute almost nothing, and a 2 µm particle disappears entirely when ℓ = 1 µm.

**Proposed direction.** Track particles below a cutoff size, perhaps two or three voxels, as a population of size classes instead of placing them on the lattice. Each class would have an analytical surface area (a sphere, or a shape factor) and would shrink as it dissolves. Because the electrolyte in THAMES has the same composition everywhere, the dissolution rate of a fine particle does not depend on where it is, so this population can exchange mass with the same speciation calculation as the lattice phases without any spatial bookkeeping. Particles above the cutoff would stay on the lattice and use the smoothed area.

**Costs and open questions.**
- Fine particles would no longer act as places where products can form, or as solid that fills space. Either could be added back approximately, for example by placing a single voxel when a fine particle is consumed, or accepted as a stated limitation.
- The cutoff size and its relation to ℓ need to be chosen so that no particle is counted twice or missed.
- This is the principled version of what the constant area multiplier now does approximately.

**Files.** Discussion recorded in the MSMSE revision session; see the project memory in `~/.claude/projects/-Users-jwbullard-Research-THAMES-Tests-2026-Manuscript/memory/`.

---

### A GEMS failure in `calculateSI` ends the run, though the main solve retries — FIXED 2026-12-26 for ordinary runs (backend 6.0.5)

**Kind:** Latent bug class.

**Identified:** 2026-10-03 (C-S-H densification generality tests, limestone cement with fixed CO₃²⁻)

**Symptom.** A run dies with `GEM Exception Thrown ... ChemicalSystem::calculateSI - GEM_run failed result with auto initial approx (AIA) - ERR_GEM_AIA`. The same GEMS failure inside the main solve is caught and retried with a smaller step, so a run can survive hundreds of failures there and then die on the first one that happens to land in `calculateSI`. Seen in `~/tmp/thames-ls-test-v2/co3-on` (33 h, 679 AIA messages) and `co3-off` (58 h, 1066), with densification on and off alike.

**Proposed fix.** Treat a `calculateSI` failure like a main-solve failure: retry, or skip the SI update for that step and keep the previous values, with a logged warning. It should not throw out of `doCycle`.

**FIXED (backend 6.0.5) for ordinary runs, by removing the second solve.** Correction to the symptom above: `calculateSI` did retry, raising a floor on every dissolved element tenfold each time (from 1e-8 to 1e-3 mol), and gave up only after that. That floor was a bug in itself. Dissolved Al and Fe are usually far below 1e-8 mol, so the second solve added some in nearly every cycle, and the SI of any phase containing them came out too large: ettringite 1e4 to 1e13 at early ages when its true value was about 1, OH-hydrotalcite 3e12 at 28 days. The error reached the SI output files and any Standard, Saturating Rate, Pozzolanic or nucleation rate for such a phase. SI now comes from the main solve, which matches a hand calculation for kinetically controlled portlandite up to SI 3,000 and for ettringite held at SI 5.

Runs with fixed or attack concentrations still need the second solve, because the reservoir refills the solution after the main solve; without it the 11 mM Ca Garrault run fell to 1.4 mM Ca and ran away. There it now starts with no floor, and raises one only if GEMS fails. It can still end a run after the last retry: the sealed `co3-off` paste, which holds Na⁺ and CO₃²⁻ fixed, now stops at 53 h (65.7 h in October). See "Fixed CO₃²⁻ in a sealed paste" below. When GEMS needs the floor, the SI of phases with scarce elements is too large for that cycle.

The second solve was also hiding a charge error: raising the starting concentrations to the 1e-5 mol minimum left -1e-5 mol of net charge with the default K⁺/SO₄²⁻ solution. `setInitialElectrolyteComposition` now balances it with H⁺ or OH⁻.

Before and after, four pastes (24 h to 28 d): degree of reaction within 0.0032 at every age, phase volumes within 0.7 vol%, and all final values within 0.001. The two fixed-Ca runs give identical CSV files.

---

### GEMS exceptions record only "Backend died before completion" — FIXED 2026-12-26 (backend 6.0.5)

**Kind:** Latent bug class (provenance).

**Identified:** 2026-10-03 (same runs)

**Symptom.** When the `calculateSI` exception above ends a run, `run_metadata.json` says `exit_code 1`, `"Backend died before completion"`, `"No specific error reason recorded"`. The reason is only in `run.stderr`. Same class as the S74 ("no more water") and S76 ("no room to place hydration products") gaps.

**Proposed fix.** Call `runmeta::finalize(1, "GEMS failed in <function>: <code>", ...)` in the handler that catches the `GEMException`, as the ChemicalSystem-constructor handlers already do.

**FIXED (backend 6.0.5).** `Controller::calculateState` no longer calls `exit(1)`; the exception reaches `main()`, which records "GEMS could not solve the chemistry" and the function and GEMS message. Checked with a forced failure.

---

### Fixed CO₃²⁻ in a sealed paste may be an ill-posed boundary condition

**Kind:** Research direction.

**Identified:** 2026-10-03 (same runs)

**Symptom.** Holding CO₃²⁻ at 5 mM and Na⁺ at 10 mM (`"condition": "fixed"`, as in the CarbPort runs) in a sealed limestone-cement paste makes GEMS fail hundreds of times per simulated day, with or without C-S-H densification, until a failure kills the run. The same condition works for the saturated, portlandite-only CarbPort systems.

**Update 2026-12-26 (backend 6.0.6).** Fixed concentrations were being corrected twice. With that fixed, one sealed w/c 0.32 limestone run (densification off) no longer dies of a GEMS failure: it passes the 53 h where it stopped before and ends at 133 h because no room is left for products. Carbonate is still not held: against 5 mM it reads about 1e-16 at 10 h and about 2 mM from 24 h on. The boundary-condition question below stands.

**Why it matters.** `fixed` models an external reservoir that supplies or absorbs the species without limit. In a sealed paste there is no such reservoir, and the carbonate supply competes with the paste's own sulfate and aluminate chemistry. A real CO₂-ingress or carbonation test of hydrated paste (needed, among other things, to exercise the C-S-H gel-envelope shrink branch under sustained decalcification) has to be designed deliberately: saturated or open boundary, a defensible CO₂ activity, and probably a gradient rather than a uniform fixed concentration.

**Workaround.** None needed for hydration runs. The envelope shrink branch is covered by `unit_tests/test_gel_densification.cc`.

---

### Sealed runs with C-S-H densification never register capillary depercolation — CLOSED 2026-12-26

**Closed 2026-12-26.** Overtaken by backend 6.0.3: capillary percolation counts ELECTROLYTE only, and sealed pastes now depercolate (13.2 h at w/c 0.32, 31.8 h at 0.45; S94).

**Kind:** Latent bug class (output and definition).

**Identified:** 2026-10-02 (C-S-H densification, step 2)

**Symptom.** In sealed w/c 0.32 and 0.443 runs with densification on, capillary porosity (VOID + ELECTROLYTE) loses spanning in x and z by about 12 h but keeps spanning in one axis through the growing void cluster, so `CapillaryDepercolation` never appears in `_SettingTimes.csv`. Without densification the same sealed runs reported it (19.7 h at w/c 0.32, 372 h at w/c 0.443). Saturated runs are unaffected: VOID is zero until the switch, and depercolation fires earlier with densification (21 h vs 49 h at w/c 0.443).

**Why it matters.** In a sealed run the output is informational only; the saturated-to-sealed switch never needs it. But whether an empty, gas-filled cluster should count as "capillary" for transport depercolation is a definition question. It carries no liquid, so it cannot conduct ions, yet the S72 decision counts VOID + ELECTROLYTE.

**Options.** Count only ELECTROLYTE in sealed mode; or report liquid and total capillary connectivity separately.

---

### `_CSH.csv` reports Ca/Si = 1 at t = 0

**Kind:** Latent bug class (cosmetic).

**Identified:** 2026-10-01

**Symptom.** Before the first equilibration the CSHQ phase holds no Ca or Si. Both are floored at 1e-16 before dividing (`Controller.cc`, the `_CSH.csv` row writer), so the first row reads `Ca/Si = 1`. The gel-property columns beside it are correctly left empty.

**Proposed fix.** Leave the Ca/Si cell empty when either amount is at the floor, as the gel columns do.

---

### Editing a material's phases can leave it permanently unsaveable — LANDED 2026-12-26

**Resolution.** `MaterialService.create()`/`update()` now take the phases and clinker data too, check the new set, and store everything in one transaction (`DatabaseService.get_transaction()`). Cause of the stuck state: the dialog accepted totals within 0.01, the service only within 0.001, so a total between the two was stored and then blocked every later save. Both now use `PHASE_FRACTION_TOLERANCE = 0.001`. A likely cause of the stale Belite value: with the list sorted by Mass Fraction, an edit changed a different phase (fixed). New **Normalize** button in the phase list. Tests: `tests/test_material_save.py`.

**Kind:** Bug (data integrity; user-blocking).

**Identified:** 2026-10-06 (building `cement168-TableII`, material 60, for the MSMSE-109162 revision in `~/Research/THAMES-Tests-2026`)

**Symptom.** The material dialog showed "✓ Total: 1.0000", yet every Save failed with "Material validation failed: Total phase fraction must equal 1.0 (got 0.997571)". The stored `material_phase` rows held the values from an earlier save attempt, except Belite, which still had the 0.165171 copied from `cement168`. Those rows summed to 0.997571. Re-entering the values in the dialog could not fix it.

**Root cause.** The edit path in `ThamesMaterialDialog` is not atomic, and it validates the old state before it writes the new one.
- `thames_material_dialog.py:773` calls `MaterialService.update()`, and `update()` runs `_validate_material()` on the phases **currently stored in the database** (`material_service.py:298`). If those rows don't sum to 1, the save aborts here, before the dialog's phases are written. Once a bad set is stored, no edit can get past this check.
- The phase replacement that follows (`thames_material_dialog.py:780–796`) runs `remove_phase` and `add_phase(..., validate_total=False)` once per phase, each in its own session, and only then calls `validate_material()`. When that final check fails, the new rows are already committed. That is how a partial or inconsistent set reached the database in the first place. Why Belite missed the update is not established; a cell edit not committed to `PhaseCompositionEditor.phases` is a candidate.

**Proposed fix.**
1. Do the metadata update, the phase removal, the phase additions and the total check in **one** session or transaction. Roll back everything if the final total fails.
2. In that combined path, validate the **new** phase set, not the stored one. `update()` should skip phase validation when the caller is replacing the phases.
3. Optional: after a failed save, reload the stored phases into the dialog, so the user sees what was actually stored.

**Workaround.** Fix the stored rows directly, then Save again in the dialog. Back up `thames.db` first.
```
UPDATE material_phase SET mass_fraction = ... WHERE material_id = <id> AND gem_phase_name = ...;
```
Alternatively, delete the material and recreate it. `create()` adds all the phases in one session before validating (`material_service.py:221–233`).

---

### Mix Design: raise decimal entries from three to four places

**Kind:** UI precision (low impact; requested by Jeff).

**Identified:** 2026-10-06 (CCRL 168 paste with corundum internal standard, MSMSE-109162 revision)

**Symptom.** Mass entries on the Mix Design page take only three decimals. The paste needed cement : corundum = 1 : 0.133, which as solid mass fractions is 0.8826 : 0.1174. It had to be entered as 0.883 : 0.117, giving a ratio of 0.1325 instead of 0.1330 (0.4 % low). That error is negligible here but avoidable.

**Where.** In `src/app/windows/panels/mix_design_panel.py`, each of these spinners sets three digits and, where shown, a step of 0.001:
- component mass: `Gtk.SpinButton.new_with_range(0.0, 10000.0, 0.001)` with `set_digits(3)` (around line 618);
- `wb_ratio_spin` (324);
- `water_content_spin` (338);
- `fine_agg_mass_spin` (4273);
- `coarse_agg_mass_spin` (4326);
- `micro_air_content_spin` (4389).

**Proposed fix.**
- Use `set_digits(4)` and a 0.0001 step for **every** decimal entry on the page.
- Check that the mix-design save and load paths, and the micgen input writer, do not round back to three places. Grep for `:.3f` and `round(..., 3)` along those paths.
- The resolution field (two decimals) is a separate entry: "Image header stores resolution with two decimals; the UI resolution field allows only two".

---

### Hydration page: a phase's Kinetics label does not match its stored model after leaving the page — CLOSED 2026-12-26

**Closed 2026-12-26.** Fixed by later work: `_display_kinetic_type()` in `hydration_product_selector.py` (alpha-4.2).

**Kind:** UI display bug (cosmetic, but misleading).

**Identified:** 2026-10-06 by Jeff (CCRL 168 operations)

**Symptom.** Jeff changed Arcanite's kinetic model in the phase table, entered and saved the kinetic parameters, then left the Hydration page and came back. The Kinetics column showed a different model from the one he had saved. Opening the pencil editor showed the saved model with all the parameters he had entered, so the stored data are correct and only the label is stale. A user who trusts the label may think the change was lost, or may "fix" a phase that is already set correctly.

**Where to look.** The phase table is `src/app/widgets/microstructure_phases_editor.py`.
- `_edit_phase_kinetics` (line 220) updates `phase_data[...]['kinetics']` when the editor closes.
- `set_kinetic_overrides` (line 388) restores the saved overrides when the page is rebuilt.
- The likely cause is that the label column is filled from the phase defaults, or before the overrides are applied, and is not refreshed afterward. The fix is to derive the label from the same data the pencil editor reads, every time the row is drawn or reloaded.

**Proposed fix.** Make the Kinetics label a function of the stored kinetics, through a cell-data function or a refresh at the end of `set_kinetic_overrides`. Add a test: set an override, rebuild the page, and assert the label.

---

### Hydration page: final time silently capped at 365 when the unit is hours — LANDED 2026-10-16 (Session 83)

**Kind:** UI bug (can corrupt a run setup without warning).

**Identified:** 2026-10-06 by Jeff (setting up a 28 d heat-of-hydration run)

**Symptom.** With the final-time unit set to hours, typing 672 reverts to 365.0 as soon as the field loses focus. Nothing warns that the value changed. Entering 28 d works. A user who doesn't notice the reversion gets a 365 h (15.2 d) run instead of 28 d.

**Root cause.** `src/app/windows/panels/thames_hydration_panel.py:439` creates the field as `Gtk.SpinButton.new_with_range(0.1, 365, 0.1)`. That range was sized for the default unit, days. `_on_final_time_unit_changed` (line 1109) only syncs the spacing unit and the preview; it never rescales the range. The cap of 365 therefore applies in every unit: 365 s, 365 min, 365 h or 365 d.

**Proposed fix.** On a unit change, set the range to the equivalent of the intended maximum in that unit (for example 365 d = 8760 h = 525 600 min = 31 536 000 s), and convert the current value rather than keeping the same number. The adaptive time-step spinners in the same file (lines 1075–1095) already do a per-unit `set_range`; follow that pattern.

**Resolution.** `_on_final_time_unit_changed` now sets the range to 365 d expressed in the chosen unit (31 536 000 s, 525 600 min, 8 760 h, 365 d). Unlike the proposal, the entered number is kept, not converted: converting would break the common flow of typing a value and then choosing its unit (672 typed in days, then hours, would become 16 128 h). Load Operation sets the unit before the value, so it is unaffected. Remaining edge: switching to a coarser unit clamps a number that exceeds 365 d in that unit (672 h then days gives 365 d). Tested headlessly against real GTK widgets.

---

### GEMS ignores the simulation temperature: it always runs at the DBR's 298.15 K

**Status (2026-10-12): FIXED in submodule `57c6484`.** `parseDoc` reads `environment.temperature` and rejects values outside 278.15–354.15 K; GEMS, the lattice and the `.report` now use it. Also fixed in the same commit: GEMS snapped any T within `Ttol` = 1 K of a grid point to that point's data (now `Ttol` = 0.01 K in code, so off-grid T is interpolated), and the meniscus correction now applies at any temperature. Verified at 296.15, 297.15, 298.15 (byte-identical) and 313.15 K. Runs made before this fix at T ≠ 298.15 K (e.g. the CCRL 168 runs at 296.15 K) used 298.15 K thermodynamics.

**Kind:** Bug (wrong physics for any run not at 25 °C; silent).

**Identified:** 2026-10-06 (CCRL 168 runs at 23 °C for the MSMSE-109162 revision). It was verified in both c6f84fb (the June code) and HEAD (e6312b6).

**Symptom.** A run with `"temperature": 296.15` in `simparams.json` reports "Simulation performed at: T = 298.15K" in its `.report` file. Every GEMS equilibration in it is done at 298.15 K. The full 2 K temperature grid in `thames-dch.dat` (277.15–353.15 K) is never used except to interpolate at 298.15. Jeff built that grid precisely so that GEMS could run at other temperatures.

**Root cause.** The simparams temperature never reaches `ChemicalSystem`.
- `ChemicalSystem` sets `T_ = 298.0` in its constructor (`ChemicalSystem.cc:54`). It then calls `node_->GEM_restore_MT(nodeHandle_, nodeStatus_, T_, P_, ...)` (line 387 at HEAD), which **reads** T back from the DBR file's `<TK>`. Every later `GEM_from_MT(..., T_, P_, ...)` passes that value back to GEMS.
- `ChemicalSystem::setTemperature` (`ChemicalSystem.h:5911`) has **no callers** in either version.
- The UI copies one fixed `thames-dbr.dat` into every operation (`hydration_input_service.py::_copy_gems_files`, around line 977). That file has `<TK> 298.15`, and nothing writes the run temperature into it.
- `KineticController` reads `environment.temperature` from simparams (line 277 at HEAD) and passes it to the kinetic models through `kineticData.temperature`. So Parrot–Killoh, Standard and Pozzolanic rates **are** Arrhenius-scaled to the requested temperature, relative to `reftemperature`.
- `Controller` then sets the lattice temperature from `chemSys_->getTemperature()` (`Controller.cc:484`), i.e. 298.15. Anything that reads the lattice temperature therefore also uses 298.15 K: the kinetic-model constructors before `kineticData` overrides them, and the Kelvin-equation RH.

**Net effect.** Kinetic rates use the requested T, while solubilities, speciation, phase assemblage, the lattice temperature and the reported temperature use 298.15 K. A 23 °C run is off by 2 K in its thermodynamics. A 40 °C or 5 °C run would be badly wrong, with nothing to warn the user.

**Proposed fix.**
1. After `GEM_restore_MT` and before the first `GEM_from_MT`, call `chemSys_->setTemperature(T_simparams)` (or set `T_` directly), so GEMS, the lattice and the report all use the requested temperature.
2. Validate that T lies inside the DCH grid (277.15–353.15 K) and fail loudly otherwise.
3. Alternatively, or as well, have the UI write `<TK>` into the operation's copy of `thames-dbr.dat`, so the files and simparams agree.
4. Test at several temperatures, on and off grid points (296.15, 297.15, 313.15 K). The grid-point AIA failures noted in "DCH temperature grid: 298.15 K is not a grid point, and making it one breaks GEMS" above turned out to be the `strainenergy` out-of-bounds read, fixed in S75, so grid points are no longer a known hazard. Note that the meniscus correction to G0(H2O@) can be applied only when T is a grid point (278.15–354.15 K at 2 K spacing, so 296.15 is one and 297.15 is not); off-grid it warns and skips.
5. After the fix, check that the `.report` line and the per-phase heat and enthalpy outputs use the run temperature.

**Consequence for past runs.** Every run so far, including the published paper runs (all at 298.15 K), is unaffected **only** because it was meant to be at 25 °C. The CCRL 168 comparison runs (23 °C) have kinetics at 23 °C and thermodynamics at 25 °C, a caveat to state in the manuscript.

---

### Operations Monitor Stop marks a hydration run Cancelled but leaves the backend running — LANDED 2026-10-14 (Session 81; items 1–2)

**Kind:** Bug (orphaned processes; misleading status).

**Identified:** 2026-10-06 (CCRL 168 operations)

**Symptom.** Jeff stopped eight `HY-C168-*` hydration operations from the Operations Monitor shortly after they started. The monitor listed them as Cancelled or Completed, with durations of 13–31 s. In fact every backend kept running:
- seven ran to their full end time (168 h or 672 h of simulated time, about 8 min each) and wrote complete results;
- the 200³ run (`HY-C168-ws045-L200`) was still running 80 minutes later at 99 % CPU and 8 GB (PID 52208, the app's `Frameworks/bin/thames`), until it was killed by hand.

The panel footer reported "0 active operations" the whole time. A user can't tell that the run is still consuming the machine, or that the "cancelled" folder will go on to fill with results.

**Likely cause** (read from code, not traced at runtime):
- `OperationsMonitoringPanel._stop_operation` (`operations_monitoring_panel.py:3782`) calls `operation.terminate_process()`, which acts only on `operation.process` or `operation.pid`.
- Those handles are set when the monitor launches a process itself (`operations_monitoring_panel.py:3976–3977`, e.g. micgen).
- THAMES hydration runs are launched by `THAMESExecutionService.start_simulation` (`thames_execution_service.py`), and the monitor's `Operation` for them apparently carries no process handle or PID.
- `terminate_process()` therefore returns False, and the `else` branch marks the operation CANCELLED anyway ("process may have already ended") and persists that to the database.
- The working path, `THAMESExecutionService.cancel_simulation` (line 500), is called only from the Hydration panel's own Cancel button (`thames_hydration_panel.py:1803`), never from the monitor.

**Proposed fix.**
1. Route the monitor's Stop for hydration operations through `THAMESExecutionService.cancel_simulation(operation_name)`, or store the Popen handle and PID on the monitor's `Operation` when the execution service starts a run.
2. Never set CANCELLED unless termination was confirmed. If no handle exists, fall back to finding the process by its working directory (psutil `cwd` matches the operation folder) and terminate that.
3. Count running backends found that way in "active operations".
4. On app start, flag any `thames` process whose working directory is a CANCELLED operation's folder.

**Landed (2026-10-14, Session 81), items 1 and 2.** Jeff reproduced it on Windows (Task Manager showed `thames.exe` running after Stop showed Cancelled). `_stop_operation` now (a) calls `THAMESExecutionService.cancel_simulation` for hydration operations the service is tracking, (b) still calls `operation.terminate_process()` for operations with a handle or PID (micgen), (c) finds any remaining `thames`/`micgen` process whose working directory is the operation folder (new `_find_backend_processes`, psutil `cwd`; covers runs launched before a UI restart) and terminates it, killing after 5 s, and (d) sets CANCELLED and writes the database only when no such process remains; otherwise the operation stays Running and the message bar names the PID. Python only, no platform branches. Tested on Windows against a real `thames.exe`: no handle and no service record (the reported case) → process killed, then Cancelled; service-owned → `cancel_simulation` called; process that survives → stays Running, no DB write.

**Still open:** items 3 and 4 (count such processes as active operations; flag them at app start), and the UTC start-time display.

**Related, minor.** The monitor shows start times in UTC (`datetime.utcnow()`), so 11:19 CDT appears as 16:19. It also logs a `STEP_DEBUG` INFO line every second for each cancelled operation (see "UI log grows without bound").

---

### Sealed runs gain water in the alpha-3 builds (fixed in the current code)

**Status (2026-10-12): fixed in the current code; still present in the released alpha-3 and alpha-3.1 builds.** The "HEAD" below is the UI's backend, `f7959659` (the alpha-3 build of 2026-09-16), not the current submodule. The water gain is the S55 aqueous↔solid transfer (`94bd4b0`, `commitSolidICTransfer`), which balanced charge but not O and H, so it created about 3 H₂O per C₃S dissolved. S70 fixed it in submodule `0343374` (step A: O and H balanced with H2O@). Checked on the current code (`2110309`/`e6312b6`): two sealed 672 h runs (`cem151-w32-neat`, `cem151-w32-0p1LS`) hold H and O constant to four decimals. No bisect is needed.

**What remains:** (a) the released alpha-3 and alpha-3.1 binaries still create water in every sealed run, and anyone using them (NIST, ERDC) gets inflated hydrate water and `_Enthalpy.csv`; the next release fixes it, and the alpha-3/3.1 release notes should say so meanwhile. (b) The per-cycle mass-balance assertion proposed below is still worth adding.

**Kind:** Bug (mass balance; regression introduced in S55, fixed in S70).

**Identified:** 2026-10-06, by comparing the same CCRL 168 inputs (`HY-C168-ws045-m01`, `"saturated": 0`) run with HEAD (UI build f7959659) and with the frozen c6f84fb.

**Symptom.** The `_icmoles.csv` totals for H and O should be constant in a sealed run. In c6f84fb they are, to four decimals, through 168 h. In HEAD they rise from the first steps onward:

| t (h) | H, HEAD | O, HEAD | H, c6f84fb |
|---|---|---|---|
| 0 | 5.1673 | 4.8897 | 5.1673 |
| 9 | 5.4632 | 5.0371 | 5.1673 |
| 48 | 6.0676 | 5.3360 | (constant) |
| 168 | 6.5500 | 5.5737 | 5.1673 |

All values are mol per 100 g of solids. ΔH = 2ΔO, so pure water is being added: 0.69 mol (12 g) per 100 g of solids by 7 d, in a run that should be closed. Ca, Si, Al, S and the other elements are conserved in both.

**Effect.**
- Clinker consumption is almost unchanged (C3S at 7 d: 0.1320 HEAD vs 0.1321 c6f84fb).
- The hydrate masses shift: monosulfate is 0.136 vs 0.145, ettringite 0.021 vs 0.027 at 72 h.
- The pore solution never desiccates as it should.
- `_Enthalpy.csv` is badly inflated (see the next entry).

**Where to look.** Some commit between c6f84fb and e6312b6 adds water to the electrolyte in sealed mode. Candidates to bisect first:
- 94bd4b0, "Enforce mass balance: transfer IC content aqueous↔solid on kinetic changes";
- the C-S-H gel-water and densification commits;
- the Kelvin/meniscus G0(H2O@) shift (5190772).

Run `HY-C168-ws045-m01` for 9 h at each step and check `_icmoles.csv` H. That takes about 2 min per run.

**Proposed fix.** Find the source, and add a mass-balance assertion. In sealed mode, the H and O totals must not change by more than a tolerance between cycles. Report it in `exit_status.json` diagnostics.

---

### `_Enthalpy.csv` is not a usable heat of hydration

**Kind:** Bug (output); two separate problems.

**Identified:** 2026-10-06 (CCRL 168 heat vs ASTM C186, MSMSE-109162 revision).

**(1) Water that enters the system is counted as heat.** `Controller` writes Σᵢ H0ᵢ nᵢ over all DCs (`getDCEnthalpy`, `Controller.cc` near the `_Enthalpy.csv` writer). Water that enters the system adds its formation enthalpy (−285.8 kJ/mol) to that sum, and the drop in the sum reads as heat released.
- In alpha-3 sealed runs, which gain water (previous entry; fixed in the current code), the heat at 7 d is about 2600 J/g of cement, against 339 ± 23 measured.
- Saturated runs take up water by design, so they are inflated the same way. The published `HY-ccr152-ws45` (saturated) implies about 1440 J/g at 7 d.

**(2) A drifting offset even when water is conserved.** In c6f84fb sealed runs (H and O constant), `_Enthalpy.csv` still disagrees with Σ Δnᵢ H0ᵢ. That second sum is computed from the run's own `_dcmoles.csv` and the H0 grid in its `thames-dch.dat`, interpolated to 298.15 K, with DCs matched by position.
- The difference is −17.4 kJ per 100 g of solids at t = 0 and grows to −26.6 kJ at 168 h.
- At 7 d, `_Enthalpy.csv` gives 418 J/g (w/s 0.45) and 460 J/g (w/c 0.40). The Hess-law sum gives 316 and 346 J/g. The latter matches C186 (339 ± 23) and a hand estimate from the degrees of reaction (about 300).
- The formula in `getDCEnthalpy` (`DCH0_[i] * DCMoles_[i]`) is the same as the check. So THAMES must be using different `DCH0_` values, or different `DCMoles_`, from what `_dcmoles.csv` reports.
- Suspects:
  - `DCH0_` evaluated at a different T or P than GEMS uses (constructor before `GEM_restore_MT`, or a P-unit mismatch in `DC_H0(i, P_, T_)`);
  - `_Enthalpy.csv` written at a different point in the cycle from `_dcmoles.csv`;
  - DCs whose THAMES-side moles differ from the GEMS node's.
- A regression of the offset on Δnᵢ was too ill-conditioned to say which. Next step: dump `DCH0_` once and compare it with the DCH grid, and write Σ H0 n alongside `_dcmoles.csv` at the same call site.

**Proposed fix.** Report heat as −Σ Δnᵢ H0ᵢ(T) over a closed system, relative to t = 0. For open or saturated systems, subtract the enthalpy of water (and any other species) supplied from outside, so the output is the heat of reaction. State the units per gram of cement in the header. The analysis script `~/Research/THAMES-Tests-2026/Scripts/analyze_rev1_c168.py` implements the Hess-law version from the existing outputs.

---

### c6f84fb ends a sealed run when the electrolyte voxels run out

**Kind:** Limitation (June code and alpha-3); partly addressed in the current code (see Status below).

**Identified:** 2026-10-06 (`HY-C168-ws040-m01`/`-m02`, w/c 0.40, sealed, 28 d requested).

**Symptom.** Both runs stopped at 544 h with exit 0 and "STOP Program", and no `exit_status.json`. The voxel census at the stop shows Electrolyte = 0 and Void = 3281. There is no GEMS failure; `Controller::doCycle` stops the program once no electrolyte voxels remain. The 28 d comparison with C186 heat therefore had to use 544 h.

**The alpha-3 build does the same.** The UI copies of the same operations (backend `f7959659`, the alpha-3 build, not the current code) also ended early, at 652 h and 664 h. They ended with "STOP Program", Electrolyte = 0 and Void = 0, and wrote no `exit_status.json`. With Void = 0, every pore had been filled with solids. They lasted longer than c6f84fb partly because that build imports water into sealed runs (see "Sealed runs gain water in the alpha-3 builds"). The Operations Monitor showed both as Completed.

**Status in the current code (2026-10-12).** Partly addressed. `exit_status.json` was replaced by `run_metadata.json` (S58). A stop for lack of water records `success: true` and "Simulation ended early: no more water in system" (S74), and a stop for lack of room records "Simulation ended early: no room to place hydration products" (S76). With C-S-H densification (S77, `e6312b6`), sealed w/c 0.32 and 10 % limestone pastes now run the full 672 h instead of stopping. Still open: the Operations Monitor should show an early stop as such, not as Completed.

**Proposed fix.**
- In sealed mode, running out of liquid-filled porosity should not end the run silently. Either continue, with hydration slowed by low RH (desiccation), or stop and say so.
- Any early stop must write `exit_status.json` with `success: false` (or a distinct status), the reason ("electrolyte exhausted") and the time reached.
- The UI should then show the operation as stopped early, not Completed.

---

### `checkICMoles` creates mass: each IC-floor trigger adds about 1e-5 mol of the element

**FIXED 2026-12-27 (backend 6.0.8).** `checkICMoles` now adds only the shortfall, as the neutral oxide, through `ICMoles_` alone, and tops up an element held in a kinetic phase only to `ICTHRESH`. In a saturated cement168 paste (28 d) the extra Mg went from 6.1e-5 mol to 0. Still open from the list below: the element-balance check per cycle and the Inert kinetic type. Not explained: with Ca+2 and OH- fixed, portlandite at 28 d is 7.9 vol% instead of 8.4, and the limestone paste with fixed carbonate has more failed GEMS attempts (332 instead of 101 by 132 h, where both stop). Peak dissolved Si in the 11 mM Garrault run is 71 instead of 80 uM (measured 85): about half of the difference was MgSiO3@ formed from the extra Mg, in a paste that has no Mg; the rest is less CaSiO3@, with the peak one time step later. The remaining traces are still about 4 uM of that peak.

**Found 2026-10-07** in the MSMSE revision mass audit (c6f84fb; the code is unchanged in this respect at HEAD unless fixed since).

**Symptom.** In saturated cement168 pastes (`Data/Revision1Runs/C168sat` in THAMES-Tests-2026), total Mg in `_icmoles.csv` is flat until about 80 h, then rises in steps of 1e-5 mol to +0.13 % (N = 100) and up to +0.16 % by 28 d. The extra Mg ends up in periclase, which grows. All other major elements (Al, Ca, Fe, K, S, Si) are constant to the 5 printed digits. Silica-fume pastes show no drift over 72 d.

**Mechanism.**
1. Periclase is a Standard kinetic phase meant to be inert (lowest UI rate constant). The pore solution becomes supersaturated in periclase (SI about 1.2 at 14 h, 2.3 at 668 h), so `StandardKineticModel` (around lines 213–216) grows it and drains aqueous Mg.
2. `ChemicalSystem::checkICMoles` (`ChemicalSystem.h` around 3104–3231; `IC_FLOOR = 1e-5` in `global.h:275`) counts the Mg available without the moles pinned in kinetic phases. When that falls below the floor it adds the deficit as Mg+2 to `DCMoles_` **and** sets `ICMoles_[Mg] = IC_FLOOR` (line 3186). GEMS sees both, so every trigger adds about 1e-5 mol of Mg that came from nowhere.
3. In the silica-fume paste the pH is lower, periclase stays undersaturated and the floor never fires.

The same path fires for any element whose unpinned amount drops below 1e-5 mol. It fired at t = 0 for Cl, Na and N, and C sitting at exactly 2e-5 is consistent with the double count. Charge balance adds H/O alongside.

**Fix.**
- Drop the `ICMoles_[i] = IC_FLOOR` assignment when DC moles are added, or make the floor a lower bound on the aqueous species rather than an addition.
- Count moles pinned in kinetic phases as available, so a supersaturated "inert" phase cannot drain an element to the floor.
- Add an element-balance check per cycle (relative change of each IC above a tolerance → log a warning). There is none now.
- Related: an **Inert** kinetic type for stand-in or unreactive phases (periclase here; quartz as a corundum stand-in) that never exchanges mass, instead of a Standard model with a tiny rate constant. The Standard model also grows a supersaturated phase, so "a vanishingly small rate" is not inert.

### Adaptive time step: `recordFailure` is passed the failure count, not the GEMS error code

**Found 2026-10-07** (c6f84fb). `Controller.cc:710` calls `adaptiveTimeController_->recordFailure(timesGEMFailed_loc)`. `AdaptiveTimeController::recordFailure(int gemsErrorCode)` (`AdaptiveTimeController.cc:47`) classifies its argument as a GEMS status code to choose how much to cut dt. It receives the number of consecutive failures instead, so the cut depends on how many times the step has failed (most failures ×0.25, the 4th and 8th ×0.5, the 9th ×0.1) rather than on the kind of failure. This affects only efficiency, not correctness: a rejected step is always retried at a smaller dt. **Fix:** pass the GEMS status of the failed solve. **Still present in the current code** (checked 2026-10-12 at `e6312b6`: `Controller.cc:1270`).

### Research direction: restore a strong curvature bias in dissolution-site selection

**Kind:** Research direction (microstructure fidelity).

**Identified:** 2026-10-06, from comparing THAMES 7 d CCRL 168 paste with the SEM of Bullard et al., J. Mater. Res. 26 (2011) 609, Fig. 7. Scripts and data are in `~/Research/THAMES-Tests-2026` (`Scripts/compare_sem_c168.py`, `Scripts/median_diagnostic_c168.py`, `Data/Processed/rev1_c168_*`).

**Observation.** At 7 d the simulated microstructure is speckled at the voxel scale, and the unhydrated clinker is fragmented.

| Clinker at 7 d | THAMES | SEM |
|---|---|---|
| Correlation decay length (normalized two-point correlation to 1/e) | 1.9 µm | 10.2 µm |
| Isolated clinker pixels in 2D slices | 19 % | 0.2 % |

In 3D, 12 % of the remaining clinker volume is in one-voxel clusters (4.7 % at t = 0).

A median (majority) filter separates measurement effects from model effects:
- **Pores.** The gap closes. With a 5×5 or 3×3×3 filter, THAMES pores go from 0.227 to 0.066–0.080 and their decay length from 0.78 to 2.4–3.0 µm; the SEM has 0.061 and 2.7 µm. The pore difference is mostly resolution and image processing.
- **Clinker.** The gap does not close. Filtering removes 35–48 % of the THAMES clinker volume but raises its decay length only to 5–6.5 µm. The same filter leaves the SEM clinker essentially unchanged (0.098 to 0.096; 10.2 to 10.7 µm).

So THAMES leaves ragged, fragmented remnant grains where real grains dissolve as compact cores.

**History.**
- **2017 (8ed71c6) to March 2024.** `Lattice::dissolvePhase` worked through the dissolution sites from the end of each interface's list, which was ordered by weighted mean curvature (`wmc`): `for (i = isite.size() - 1; ...)`, with the comparator `cmp` in `Interface.cc`. That made a strong, nearly deterministic bias toward the most exposed (highest-curvature) sites.
- **April 2024.** Commits 8379d74 ("diss0 - compute probability for dissolution based on the local environment") and 623b97e ("add wmc probability for dissolution", F. Nita) replaced the ordered sweep with a random pick weighted by `wmc`. In c6f84fb and HEAD this is `probRNG += wmcInt / sumWmcInt` in `Lattice::dissolvePhase`.
- **Jeff's description of the original scheme (2026-10-06).** Sort the phase's dissolution sites by `wmc` in descending order, apply a slight random shuffle to the sorted list for noise, then remove sites from the top. **The sort of these long lists was the cost** that led to the change.
- **The bias is now weak and linear in `wmc`.** For a solid voxel next to pure electrolyte, a flat-face site has 5 porous NN+NNN neighbors, an edge 9 and a corner 12, so the most exposed sites are favored by at most a factor of about 2.4. Jeff recalls that the change was made for efficiency.

**Why the current rule fragments grains.**
1. Selection proportional to `wmc` is only weakly selective, so particles are eroded almost uniformly over their surface, roughening and eventually breaking up.
2. `wmc` is a porosity-weighted count over the 18-site NN+NNN shell (`Site::calcWmc`; neighbor porosity from `microPhasePorosityInt_`). A clinker fragment surrounded by C-S-H (porosity below 1) has a lower `wmc` than one surrounded by electrolyte. Encapsulated fragments are therefore *less* likely to dissolve, so they persist.
3. The stencil spans about 3 voxels, so the curvature estimate is noisy and has no length scale beyond λ (cf. the R1.3 resolution discussion).
4. **Cost:** every pick is a linear cumulative scan over the whole dissolution vector, O(N) per voxel. That may be the efficiency problem that motivated the change; the ordered sweep was O(1) per pick.

**Options.**
- **(a) A tunable bias, p ∝ exp(β·wmc).** β = 0 is uniform selection, and β → ∞ recovers the 2017 ordered sweep. Calibrate β against SEM statistics (the clinker decay length, the fraction of isolated pixels) rather than by eye.
- **(b) Keep the strong bias without sorting.** `wmcInt` is a bounded integer: the sum of integer porosities over the site and its 18 NN+NNN neighbors, so at most 19 × the integer porosity scale of `microPhasePorosityInt_`. A comparison sort is therefore never needed; an array of buckets over that range is enough.
  - **Bucket queue:** keep each phase's dissolution sites in buckets indexed by `wmcInt`. When a neighbor changes a site's `wmc`, move it between buckets in O(1), with each site storing its position (swap-with-last removal).
  - **"Sort descending, shuffle slightly, take from the top"** then becomes: take sites from the highest non-empty bucket, choosing uniformly within it. The within-bucket random choice *is* the shuffle noise. Extra cross-bucket noise (the old partial shuffle) can be added by sometimes drawing from the next bucket down, or by option (a)'s weights.
  - **Cost:** O(1) amortized per removal instead of O(N log N) per sort. The current code's O(N) cumulative scan per pick also goes away.
  - Alternatives if buckets prove awkward: a counting sort (O(N + levels)) once per call instead of `std::sort`, or a partial selection of only the k sites needed this step (`std::nth_element`, O(N)).
- **(b′) An efficient sampler.** `wmc` is a bounded integer, so keep sites in buckets by `wmcInt` and pick a bucket with weight count × exp(β·wmc), then a uniform site within it. That is O(number of wmc levels) per pick, and an update is an O(1) bucket move when a neighbor changes. This removes the efficiency objection for any β, including the old deterministic limit.
- **(c) A better curvature estimate.** Use a larger stencil, or the Gaussian-smoothed indicator already used for the smoothed surface area (see "Use a smoothed, resolution-independent surface area in the rate laws"). This gives the bias a physical length scale independent of λ. Related: the Gibbs–Thomson (curvature) term in site selection, option 2 in `Manuscript/Revision1/LiteratureCheck-2026-10-02.md` of the THAMES-Tests-2026 project.
- **(d) The porosity weighting.** Decide deliberately whether a solid neighbor such as C-S-H should lower a site's exposure. Physically, C-S-H gel is permeable to the solution, so it arguably should count like electrolyte for dissolution.

**Acceptance test.** Rerun `HY-C168-ws045-m01` at 1 µm and compare with Fig. 7 after the same 3×3 median filter. Target: clinker decay length about 10 µm and isolated-pixel fraction about 0.2 %, without breaking the clinker kinetics, which Parrot–Killoh controls in aggregate and which should be unaffected. Also check that the surface-area-driven examples (gypsum, portlandite carbonation) change only within their stated uncertainty.

### Port the sum-tree (Fenwick) site selection to HEAD: removes the N⁶ cost per cycle

**Status (2026-10-12): DONE in submodule `dbc9751`.** Audited all 20 mutation sites at HEAD (none new since c6f84fb); exact mode byte-identical to the unpatched binary at C168 N = 32, 50, 100 and sealed w/c 0.32 (672 h, densification on); self-check clean over ~6 M draws. Pure mode is now the only mode (exact-mode fallback and the old scan deleted); it was also byte-identical at N = 100 and sealed w/c 0.32. `THAMES_SUMTREE_CHECK` kept (bit 2 now recomputes picks by an exact integer prefix scan). Timing (C168, 672 h): N = 100 538 → 285 s; N = 200 completes in 31 min. The worktree `~/Code/THAMES/worktrees/c6f84fb-sumtree` is no longer needed. Remaining after this: the lattice backup/restore and full candidate-vector rebuilds (see "What dominates after the fix" below).

**Kind:** Performance fix, ready to port. Jeff wants this in THAMES (2026-10-09).

**Identified:** 2026-10-09, for MSMSE-109162 revision (reviewer R1.5). Work is in `~/Research/THAMES-Tests-2026`.

**Problem.** Each weighted random pick of a site to grow or dissolve is a linear cumulative scan over the whole candidate vector:
`probRNG += w[i] / sum; if (rng <= probRNG) break;`
- The scan length (interface sites) grows as N³, and so does the number of picks per cycle. The cost per cycle therefore grows as N⁶.
- Locations at HEAD e6312b6, in `src/thameslib/Lattice.cc`:
  - `growPhase`: around line 1801, over `growthVector[].affinityInt` / `affSumDbl`;
  - `dissolvePhase`: around line 3121, over `dissolutionVector[].wmcInt` / `sumWmcDbl`;
  - `transformPhase`: same pattern (called around line 4563).
- **Measured in c6f84fb** (CCRL 168 paste, Apple M2 Max, 3 runs per size):

  | N | 32 | 50 | 100 | 150 | 200 |
  |---|---|---|---|---|---|
  | ms/cycle | 28 | 51 | 563 | 4330 | 25290 |

  - Local slopes rise to 6.1.
  - A fit of a + bN³ + cN⁶ puts the N⁶ share at 63 % at N=100 and 94 % at N=200.
  - The profiler puts 89–98 % of the time in growPhase/dissolvePhase, and under 2 % in GEMS.

**Fix (done and verified on c6f84fb).**
- **Patch:** `~/Research/THAMES-Tests-2026/Scripts/thames-c6f84fb-sumtree/sumtree.patch`.
  - It adds a header-only `src/thameslib/SumTree.h`, a Fenwick tree over int64 weights with an O(log n) weighted descent.
  - In Lattice.cc, the tree mirrors each local candidate vector everywhere that vector changes:
    - `rebuild()`: initial build, the nucleation rebuild, the `needUpdate` rebuild when a phase's numLeft reaches 0, and the dissolvePhase rebuild;
    - `push()`: appends;
    - `swapRemove()`: swap-with-last-and-pop removals;
    - `set()`: neighbor weight changes (affinity in growPhase, wmc in dissolvePhase).
  - The callRNG() sequence and the uniform pick when the weight sum is 0 are unchanged.
  - transformPhase's O(n)-per-draw sanity loop became the equivalent O(1) product.
- **Full write-up:** `~/Research/THAMES-Tests-2026/Scripts/thames-c6f84fb-sumtree/README.md`. It covers the design, the environment switches, the verification and the profile.
- **Built tree:** the worktree is at `~/Code/THAMES/worktrees/c6f84fb-sumtree` (detached at c6f84fb, uncommitted; build dir inside). Remove it with `git worktree remove` once the port is done.
- **Results on c6f84fb:**
  - Output is byte-identical at N = 32–200.
  - ms/cycle: 28, 46, 262, 948, 2345.
  - Speedup: 1.0, 1.1, 2.1, 4.6 and 10.8× (N=200 went from 5.5 h to 31 min).
  - The slope is now about 3.2.
  - Peak memory is essentially unchanged (the tree needs at most about 0.15 GB at N=200).

**Exact vs pure mode. Decide this when porting.**
- **Exact mode (the patch default).** The original scan adds up w_i/S in floating point, so a draw within rounding error of a boundary can land on either side. Exact mode detects such draws using a rigorous error bound (derived in SumTree.h) and lets the original scan, kept verbatim, decide.
  - Fallback rate: 1e-5 at N=100, 2e-4 at N=150 and 1e-3 at N=200, costing 2–5 % at N=200.
  - The rate grows roughly as n², so exact mode slows down again well beyond N=200.
- **Pure mode** (`THAMES_SUMTREE_EXACT=0`) never falls back. It samples the same distribution in exact integer arithmetic.
  - Trajectories diverge from the old code after the first near-tie (about cycle 20 at N=150).
  - The results then differ from the old code by no more than the spread between realizations, as an independent replicate would (at most 2.4 SD at N=150, 1.3 SD at N=200).
- **Recommended for HEAD.**
  1. Use exact mode once, to prove that the port is identical to HEAD-without-patch.
  2. Then make pure mode the default, or delete the fallback and the scan entirely. Pure mode is simpler, faster, and arguably *more* correct, since it uses exact integer prefix sums.

**Porting steps.**
1. `git apply --check` of sumtree.patch against HEAD e6312b6 succeeded on 2026-10-09 (the patch touches only Lattice.cc and the new SumTree.h). A clean textual apply does **not** prove the port is correct: Lattice.cc changed a lot after c6f84fb (about 940 lines changed, including the C-S-H densification work).
2. Audit HEAD for any code that changes `growthVector` / `dissolutionVector` (or the weights `affinityInt` / `wmcInt` of their entries) between draws, and has no matching tree update. Each such place needs `push` / `swapRemove` / `set` / `rebuild`. Do this especially for new code added after c6f84fb.
   - Run with `THAMES_SUMTREE_CHECK=1` (per-draw tree-vs-vector check; aborts on a mismatch) at N=32 and 50 on a C168 paste and on a sealed / densification case. This catches any place that was missed.
3. Byte-identity regression: build HEAD with and without the patch (exact mode), run the same inputs with the same seed, and `cmp` all Result CSVs and .img files. Do this at N=32–100 and on one transformPhase case. The C168 runs never exercise transformPhase, so that path is untested beyond compiling and a unit test.
4. Switch to pure mode and keep or drop the debug switches. Add the unit test from the worktree to the test suite, if there is one.
5. Time it at N=100 and N=200 to confirm.

**What dominates after the fix (N=200 profile).**
- About 24 % goes to growPhase/dissolvePhase self time. This is the exact-mode fallback plus full candidate-vector rebuilds (the `setInGrowthVectorPos(-1)` loops and `Isite` vector copies, once per phase that meets its quota).
- The per-cycle lattice backup/restore in `Controller::doCycle` (RestoreSite/Interface copies, malloc/free) is large.
- GEMS is about 7 %.
- Next targets: incremental instead of full rebuilds, and cheaper backup/restore.

**Related.** "Research direction: restore a strong curvature bias in dissolution-site selection" (above). Its option (b′) bucket sampler is an alternative data structure for `wmc`-biased dissolution. The Fenwick tree already supports any integer weights, including exp(β·wmc) quantized.

---

### `transformPhase` has no runnable test case: the sulfate-attack fixture is stale

**Kind:** Latent bug class (test coverage).

**Identified:** 2026-10-12 (sum-tree port)

**Symptom.** `tests/sa_portcem-298K-sat-wc45` (the only input that reaches `Lattice::transformPhase`, through simtype 4) carries an old 92-phase, 180-DC GEMS database. On the current code it stops at the first cycle with "Could not find GEMPhaseIdLookup_ match to Electrolyte". So `transformPhase`, which the sum-tree port changed, is covered only by compilation and `unit_tests/test_sum_tree.cc`, and the sulfate-attack path as a whole may not have run on current code for some time.

**Proposed fix.** Regenerate the fixture with the current database and phase names (for example from a UI-built CCRL 140 paste), confirm that simtype 4 runs, and add it to the regression set. Run it once with `THAMES_SUMTREE_CHECK=3`.

---

### Setting times carry about ±0.3 h of random-seed noise at 100³

**Kind:** Research direction (calibration method).

**Identified:** 2026-10-13 (gel densification step 4b testing)

**Symptom.** The same code and inputs with two random seeds (`seedRNG` is hardcoded at `thames.cc:139`; -25943 vs -31337) give initial set 1.99 vs 1.84 h (w/c 0.443 sealed), 0.95 vs 1.41 h (w/c 0.32 + 10 % limestone, sealed), 1.43 vs 1.20 h (w/c 0.32 sealed), and final set differing by up to 0.2 h. 28-day DOR agrees to four decimals. Any one-line code change that alters the draw sequence moves setting times by the same amount, so a single-run comparison cannot show whether a change affects setting.

**Why it matters.** `FINAL_SET_CONNECTED_FRACTION = 0.80` (`Controller.h:231`) is provisional and wants Vicat calibration. A fit to one realization per mix would fit noise.

**Proposed approach.** Calibrate and compare setting times as a mean over several seeds (or at 200³, which the sum tree now makes affordable), and report the spread. Consider making the seed an input (simparams.json, default -25943) so replicas need no rebuild.

---

### Capillary-depercolation time is erratic in sealed runs

**Kind:** Latent bug class (output reliability).

**Identified:** 2026-10-13 (gel densification step 4b testing)

**Symptom.** `_SettingTimes.csv` reports `CapillaryDepercolation` for some sealed runs and not others with the same inputs: w/c 0.32 + 10 % limestone gives 23.1 h (reference build), absent (step 4b, seed -25943), and 16.6 h (step 4b, seed -31337); w/c 0.32 gives absent, 12.5 h and 14.8 h. The event is the first assessment at which no direction spans (`Controller.cc:1028-1031`), and capillary = VOID + ELECTROLYTE. In sealed paste the ramified VOID invasion cluster keeps that set near its percolation threshold, so the first-crossing time depends on one realization.

**Why it matters.** In sealed mode the event only sets a flag and an output row; it changes no physics. In saturated mode it switches the run to sealed, so the same sensitivity could move that switch (not seen in the saturated cases tested: 21.3 vs 21.5 h).

**Proposed fix.** Decide what the event means in sealed mode (perhaps omit it there, or report electrolyte-only depercolation), and for saturated mode consider requiring loss of spanning on consecutive assessments before switching.

---

### Windows-authored `input.in` fails on macOS/Linux (CRLF kept on every path read from stdin) — LANDED 2026-10-16 (Session 83)

**Kind:** Latent bug class (cross-platform input handling).

**Identified:** 2026-10-14 (Session 80; Jeff copied two failed Windows hydration operations to macOS for diagnosis)

**Symptom.** Running `bin/thames -o Result < input.in` on macOS with a Windows `input.in` (CRLF) stops at once with `ChemicalSystem constructor: FileException`; stdout shows `ChemicalSystem::isInputFormatJSON ... thames-dat.lst, Problem: Could not open`. `getline(cin, buff)` on POSIX keeps the trailing `\r`, so the backend looks for `thames-dat.lst\r`. Converting only `thames-dat.lst` to LF does not help; converting `input.in` does (verified on scratch copies). Windows itself is unaffected (text-mode stdin strips the CR), so this only bites when Windows operations are moved to macOS/Linux for diagnosis, which is exactly when it is least welcome.

**Where.** `backend/thames-hydration/src/thames.cc`: the `getline(cin, buff)` reads of the GEM input list (`:174`), simparams file (`:257`), microstructure file (`:316`), and output root name (`:706`) use `buff` as-is. S58 added `rstrip()` (`src/thameslib/RunMetadata.cc:172`), but it is applied only inside RunMetadata's own DCH-name extraction, so the sidecar gets the right file while the simulation does not.

**Proposed fix.** Apply the same trailing-whitespace/CR strip to `buff` after each `getline(cin, buff)` in `thames.cc` (move `rstrip` to a shared utility rather than calling into RunMetadata). The output root name matters too: a stray `\r` would end up inside every output file name. Workaround until then: `sed -i '' $'s/\r$//' input.in` before running.

**Resolution.** New static `readInputLine` in `thames.cc` replaces `getline(cin, buff)` at the four filename reads (GEM input list, simparams, microstructure, output root); it drops a trailing `\r` only, not other whitespace, so no filename changes meaning. The line-174 read that discards the rest of the simtype line is unchanged. `RunMetadata`'s `rstrip` stays; it is now redundant on these paths but harmless. Verified on the AliteCa11mM smoke fixture: LF, CRLF `input.in`, and CRLF `input.in` + CRLF `thames-dat.lst` all exit 0 with 71 identical outputs (CSV data byte-identical, no CR in any file name). GEMS3K reads a CRLF `.lst` without trouble.

---

### A stopped run's `run_metadata.json` stays `in_progress` — LANDED 2026-10-16 (Session 83)

**Kind:** Latent bug class (provenance).

**Identified:** 2026-10-14 (Session 80, alpha-4 macOS UI check of the S81 Stop fix)

**Symptom.** Jeff stopped `HydrationOf-alpha4-again` from the Operations page after 230 cycles. The backend process was gone and the operation showed Cancelled, but `Result/run_metadata.json` still read `"exit_reason": "in_progress"`, `"finished_utc": ""`, `"success": false`. Read on its own, a user-stopped run is indistinguishable from a crash or a hard kill.

**Where.** `src/app/windows/panels/operations_monitoring_panel.py::_stop_operation` (S81 `3f5c9433`) terminates the backend, then kills it after 5 s. `runmeta::finalize` never runs, and nothing on the UI side writes the outcome.

**Proposed fix.** In the UI, once `_stop_operation` has confirmed no backend process remains, rewrite the sidecar's `run` block: `exit_reason: "Cancelled by user"`, `finished_utc` now, `success: false`, `exit_code` null or a reserved value, keeping every other field. This works on both platforms. A backend SIGTERM handler alone would not: it misses the kill fallback and Windows, where terminate is a hard kill. Only rewrite a sidecar that still says `in_progress`, so a run that finished between the click and the kill keeps its own record.

**Resolution.** New `_record_stop_in_run_metadata` in `operations_monitoring_panel.py`, called from `_stop_operation` for hydration operations after no backend process remains and after the status is set to Cancelled (so the monitor loop never sees a finalized sidecar on a Running operation). It rewrites only a sidecar still reading `in_progress`: `exit_reason: "Stopped by user"`, `finished_utc` now, `exit_code: null` (no backend exit code exists), `success: false`; all other blocks unchanged; written atomically via a temp file and `os.replace`. Tested headlessly on a copied sidecar (rewrite, other blocks preserved, second call a no-op). Remains Known Limitation 13 for alpha-4.

---

### Hydration page "Resolution (μm/voxel)" field does nothing — LANDED 2026-10-15 (Session 82)

**Kind:** Release hygiene (misleading UI).

**Identified:** 2026-10-14 (Session 80; Jeff's observation, confirmed in code)

**Symptom.** The Hydration page offers a Resolution spin button (0.1–10 μm/voxel, default 1.0) whose tooltip says it "should match the resolution used when generating the microstructure". The value is never used by the simulation: the backend takes the resolution from the image header (`#THAMES:Image_Resolution:`, read at `Lattice.cc:161-163`). A user who changes the field expects it to matter, and it silently doesn't.

**Where.** `thames_hydration_panel.py:366-378` (widget), `:1539` (copied into `HydrationInputConfig`), `:1613` (logged), `:1965` (restored by Load Operation); `hydration_input_service.py:63, 112, 135` (field, `to_dict`, `from_dict`). It reaches `<op>_hydration_config.json` only; not `input.in` or `simparams.json`. Concelas reads resolution from the backend's own output, not from this field.

**Proposed fix.** Delete the widget and the `HydrationInputConfig.resolution` field. Keep `from_dict` tolerant of the key in old `_hydration_config.json` files (it already uses `.get`). If seeing the resolution is useful, show the image header value as a read-only label when a microstructure is chosen.

**Resolution.** Removed: the spin button and its three uses in `thames_hydration_panel.py` (config, log line, Load Operation restore) and the `resolution` field with its `to_dict`/`from_dict` entries in `hydration_input_service.py`. Old `_hydration_config.json` files that still carry the key load unchanged (`from_dict` ignores it); verified on an existing operation. Done before recording tutorial videos so the field never appears on camera in later releases. Remains Known Limitation 14 for alpha-4.

---

### Bump the backend version after alpha-4, and on every release that ships backend changes — LANDED 2026-10-15 (Session 82)

**Kind:** Release hygiene.

**Identified:** 2026-10-14 (Session 80, alpha-4 tagging)

**Symptom.** `THAMES_HYDRATION_VERSION` in `backend/thames-hydration/CMakeLists.txt:5-8` has been 5.2(.0) since `abfeee6` (2025-11-27) and was never bumped. As a result, every backend from then through alpha-4 reports `"version": "5.2.0"` in `run_metadata.json`, including the alpha-3 backend `f7959659` and the alpha-4 backend `243c6165`, although results differ between them. Only `git_hash` tells them apart. The existing backend tags were `v5.0.0`, `v5.0.1` and `v5.1.0` (May–June 2025). `v5.2.0` was created at `243c616` in S80 to match what the shipped binary reports.

**Proposed fix.** Make the first backend commit after alpha-4 a version bump: 5.3.0, or 6.0.0 to reflect the scale of change since 5.1.0 (mass balance, water creation, ln K corrections, temperature, densification, percolation, new outputs). Then bump it on every UI release that ships backend changes, and tag the submodule `vX.Y.Z` together with the super-repo's `v1.0.0-alpha.N`. Add the bump to the release checklist next to `app_info.py`, the spec CFBundle strings and the `.iss`.

**Resolution.** Submodule `c380cb6` bumps to 6.0.0, chosen over 5.3.0 because results change materially from 5.1. Image headers now take `THAMES_VERSION_STRING` from `version.h`; the separate `VERSIONBUGFIX` in `global.h` and the unused `VERSION`/`VERSION_MAJOR`/`VERSION_MINOR` macros are deleted, so the patch number has one source. The standing practice still applies: bump on every release that ships backend changes, and tag the submodule alongside the super-repo.

---

### `pre-session-sync.sh` and `post-session-sync.sh` are CRLF and do not run on macOS — LANDED 2026-10-16 (Session 83)

**Kind:** Release hygiene (developer tooling).

**Identified:** 2026-10-14 (Session 80, continued; first Mac sync after S81)

**Symptom.** `./pre-session-sync.sh` on macOS fails at once with `bad interpreter: /bin/bash^M: no such file or directory`. Both sync scripts are stored in the index with CRLF line endings (`git ls-files --eol`: `i/crlf w/crlf`), apparently since they were first committed (`e07c01b6`). The OS-switching procedure in CLAUDE.md therefore cannot run on the Mac, and Mac sessions have been doing the steps by hand (backup branch, `git pull --rebase`, `git submodule update`). `build-macos.sh` and `build-windows.sh` are LF and run on both platforms, so MSYS2 bash is happy with LF.

**Proposed fix.** Convert both scripts to LF and add a `.gitattributes` rule `*.sh text eol=lf`, so no checkout or `core.autocrlf` setting reintroduces CRs. That rule currently holds only the LFS line. Check on Windows afterwards that both scripts still run under MSYS2. Separately, `post-session-sync.sh` runs `git add -A`, which would commit untracked work such as Jeff's private `docs/gel_densification.*`. Consider staging tracked changes only (`git add -u`) and listing the untracked files for a decision.

**Resolution.** Both scripts converted to LF; `.gitattributes` gains `/*.sh text eol=lf`. The rule is anchored to the repo root on purpose: an unanchored `*.sh` would also match 53 vendored CRLF scripts under `backend/src/zlib/` and mark them all modified. `bash -n` passes on both. Still to confirm: a real run of each on macOS and under MSYS2 on Windows. The `git add -A` in `post-session-sync.sh` is unchanged (not yet decided).

---

### Read-only material banner still says "migrated from VCCTL"

**Kind:** Release hygiene (user-facing wording).

**Identified:** 2026-10-23 (Jeff, Materials page)

**Symptom.** Double-clicking a built-in material opens it read-only with an orange banner whose second line reads "This material was migrated from VCCTL and cannot be modified." THAMES should not refer to VCCTL in user-facing text.

**Where.** `src/app/windows/dialogs/thames_material_dialog.py:588-589`, the Pango markup for the banner.

**Proposed fix.** Change the second line to "This material is part of the built-in database that ships with THAMES" (Jeff's wording). One string; check the file's line endings before editing. While there, `material_dialog.py` (the older VCCTL-era dialog, with read-only messages at ~686 and ~3377) may hold similar wording if it is still reachable; delete it if it is not.

---

### Materials page: a new tag never appears in the "Filter by Tag" dropdown

**Kind:** Latent bug class (UI state not refreshed after a write).

**Identified:** 2026-10-23 (Jeff, Materials page)

**Symptom.** Editing a material (e.g. a cement) and giving it a tag that did not exist before (e.g. `custom`) saves the tag, but the tag never appears in the "Filter by Tag" dropdown. Leaving the Materials page and coming back does not help; only restarting THAMES would.

**Root cause.** The dropdown is filled once, when the Materials panel is built (`src/app/windows/panels/materials_panel.py:215-229`), from `MaterialService.get_all_tags()` (`material_service.py:630`), which reads the `Tag` table live. Nothing refills the combo after a save, and switching pages reuses the existing panel instead of rebuilding it.

**Proposed fix.** Move the population into a `_refresh_tag_filter()` helper that clears the combo, re-adds "All Tags" plus `get_all_tags()`, and restores the previous selection if that tag still exists (otherwise "All Tags"). Call it after every material save, duplicate, import and delete, and when the Materials page is shown. Block the `changed` handler while repopulating so the filter does not fire spuriously. The same pattern may apply to any other filter combos built once at panel construction; check the panel for siblings.

---

### Read-only material dialog: Description field is not disabled

**Kind:** Release hygiene (UI consistency).

**Identified:** 2026-10-23 (Jeff, Materials page)

**Symptom.** Opening a built-in (immutable) material, every field is greyed out except Description, which still looks editable.

**Root cause.** `src/app/windows/dialogs/thames_material_dialog.py:598-605`: the other widgets get `set_sensitive(False)`, but the description `TextView` only gets `set_editable(False)` (line 605), which blocks typing but leaves it looking enabled with a visible cursor. The view is also built with `editable=not self.is_immutable` (line 357).

**Proposed fix.** Use `set_sensitive(False)` on the description `TextView` like its siblings. Make it insensitive on the `TextView` only, not its `ScrolledWindow`, so a long description can still be scrolled and read.

---

### Materials page: PSD shows "Log-Normal" but displays the Rosin-Rammler parameters

**Kind:** Latent bug class (GTK3 Stack set before its children are shown).

**LANDED 2026-12-09 (alpha.4.7, Jeff-tested).** `UnifiedPSDWidget._sync_stack_to_mode` re-applies the combo's mode when the stack is mapped.

**Identified:** 2026-10-23 (Jeff, Materials page)

**Symptom.** Expanding the Particle Size Distribution section of the material dialog shows "Log-Normal" in the type dropdown, but the parameter fields shown are the Rosin-Rammler ones. The displayed parameters should match the selected type.

**Root cause (likely; from reading the code, not yet confirmed by a run).** The dialog creates the widget as `UnifiedPSDWidget('generic')` (`thames_material_dialog.py:145`). Its constructor calls `_setup_default_parameters()` (`src/app/widgets/unified_psd_widget.py:400`), whose generic branch selects `log_normal` in the combo and calls `parameter_stack.set_visible_child_name("log_normal")` (lines 425-430). That happens before any stack child has been shown, and GTK3 ignores a request to show a child that is not yet visible. When the dialog is later shown, the stack displays its first-added child, `rosin_rammler` (added first at line 130). `load_from_material_data` (line 812 onward) makes the same paired calls, so a saved material's PSD may show the wrong panel too.

**Proposed fix.** Show the stack's children (`box.show_all()`) before `add_named`, or set the visible child after the widget is realized (connect to `map` or use `GLib.idle_add`). Simplest robust version: in `_on_mode_changed` and wherever the mode is set, set the visible child from the combo's active id, and call that once more when the widget is first mapped, so the combo is the single source of truth. Check all four types (Rosin-Rammler, Log-Normal, Fuller, Custom) for a new material and for a saved one of each type.

---

### Limestone mix stops at 5 h: GEMS E06IPM when SO4_CO3_AFt forms while Gypsum and Bassanite are kinetic

**Kind:** Latent bug class (GEMS failure on a default product set).

**Identified:** 2026-10-30 (Jeff, tutorial sandbox, operation `HydrationOf-MyPaste-Thermo`, alpha-4.1 backend `6e49f9a7`)

**Symptom.** A saturated 28 d run of a limestone paste (`MyPaste`, 4.8 vol% Calcite, 298.15 K; Arcanite, Bassanite and Gypsum Standard, Calcite Thermodynamic) stopped at 4.998 h with `exit_reason` "GEMS solver exceeded maximum consecutive failures". `ipmlog.txt` shows `E06IPM: IPM Main Descent`. dt fell to the 1e-5 h floor and GEMS still failed, 50 times running. Every call is already AIA (`ChemicalSystem.cc`, `calculateState`), so a fresh start does not rescue it.

**Tests.** Copies of the operation, same backend, 672 h target:

| Change | Result |
|---|---|
| `SO4_CO3_AFt` removed | Completed, 508 cycles, DOR 0.797 |
| Arcanite, Bassanite, Gypsum all Thermodynamic | Completed, 180 cycles, DOR 0.797 |
| Calcite Standard, placeholder k = 1e-8 | Completed, 494 cycles, DOR 0.797 |
| Arcanite alone Thermodynamic | Failed, 5.06 h |
| `ettr` removed | Failed, 4.82 h |
| `ettr-AlFe` removed | Failed, 4.81 h |
| Calcite Standard, Jeff's k and diffusion constants = 1e-6 | Unfinished at this writing (110 h, cycle 1670); past the failure point |

**Reading (best explanation, not proven).** Not Arcanite (fully gone by 4 h) and not competition among the AFt phases. The failure needs `SO4_CO3_AFt` forming, drawing on freely available Calcite, while Gypsum and Bassanite amounts are held by kinetics, so GEMS cannot adjust them. With slow Calcite, `SO4_CO3_AFt` forms only well after Gypsum is gone. With sulfates thermodynamic, the same phase forms without trouble. Same class as the S46 silica-fume stall.

**Why it matters.** The Limestone product list includes `SO4_CO3_AFt`, so a new user with a limestone mix can hit this with default choices. The stop reads as a solver failure and gives no hint of the cause.

**Workarounds.** Uncheck `SO4_CO3_AFt`: bulk results at 28 d are nearly unchanged, at the cost of carbonate in AFt (8-9 mol% carbonate end-member when kept). Or set Gypsum and Bassanite Thermodynamic.

**Update 2026-12-26 (alpha.5).** `SO4_CO3_AFt` is no longer in the default Limestone list (Jeff), and is now called "Carbonate ettringite (SO4-CO3 AFt)" (end members `ettr03_ss` and `tricarb03`; no Si). The GEMS failure itself is not fixed and still occurs if the phase is checked by hand.

**Proposed fix.** Options, to be weighed: drop `SO4_CO3_AFt` from the default Limestone list (see the Cement Type item in `docs/UI-Issues.md`); make the sulfates Thermodynamic by default (the S66 question); or find out why GEMS has no feasible path with those phases locked, for example by relaxing the kinetic DC bounds on a repeated E06IPM. Also name the likely cause in the failure message.

---

### Kinetic precipitation is capped by a single stand-in ion, not the element's total in solution — FIXED 2026-12-28 (backend 6.0.9 and 6.0.10)

**Fixed.** The table of stand-in ions and `commitSolidICTransfer` are gone. The kinetics sets only the limits on each solid, and GEMS moves the elements. `ChemicalSystem::solveWithEquilibriumStops` solves with the full kinetic amounts and, if a phase passed equilibrium, solves again and lets GEMS choose that phase's amount. If GEMS chooses an amount outside the range allowed by the kinetics, the phase is held at the nearer end. Limestone paste, 28 d: 431-491 cycles for calcite rates from 0.5 to 5 times the default, no GEMS failures. The amounts at the ages compared agree with calcite set to Thermodynamic, but 6.0.9 still had a sawtooth between those ages (see the next entry). Original entry below.

**Kind:** Latent bug class (mass-balance bookkeeping; a blocker for kinetic Al-, Si- or Fe-bearing products such as JMAK-CSHQ).

**Identified:** 2026-10-30 (Jeff's question, from `HydrationOf-MyPaste-Thermo`, Calcite Standard at k = 0.2 umol/m2/s, backend `6e49f9a7`). Introduced by the S55 mass-balance fix, `94bd4b0`.

**Symptom.** The run took 16,831 cycles and over an hour, against about 500 cycles and a few minutes for comparable runs. Nearly every step was capped by the kinetics limit, down to about 0.001 h. `thames.log` has 16,717 `Standard/mass-cap: Calcite` lines, median `availableScale` 5e-5.

**Root cause.** This is THAMES, not GEMS3K; GEMS speciates correctly. `icNameToAqDCName` (`KineticController.cc:1306`) maps each element to one fixed aqueous species, and `solidICAvailabilityScale` (:1322) limits precipitation by the moles of that species alone. Carbon's stand-in is `HCO3-`. At 67.4 h the solution held CO3-2 1.76e-3, Mg(CO3)@ 8.9e-4, Ca(CO3)@ 7.8e-5 and HCO3- only 4.8e-7 mol, so about 2.7e-3 mol of dissolved carbon was treated as 4.8e-7 mol, more than 5,000x too little. Dissolution is unaffected: GEMS works from the bulk composition and re-speciates.

The timestep limit makes it worse. `computeKineticsBasedMaxTimestep` uses the uncapped rate (about 3.4 mol/h at SI 610), so dt stays near 0.001 h while each step moves only what the cap allows. This is the cause of the wall time.

**Not only carbon.** At pH > 12 the same table is a poor fit for Al (`Al+3`; really AlO2- type species), Fe (`Fe+3`; hydroxy complexes) and Si (`SiO2@`; charged silicates and CaSiO3@, the S56 finding). `Ca+2` is reasonable, with CaOH+ comparable. It has stayed hidden because few phases precipitate through this path. This is the same error as the S59 total-Si accounting: one species taken for the whole element.

**Proposed fix.** Compute availability from the element's total in the aqueous phase, summed over all aqueous DCs as moles x stoichiometry (the calculation proposed for the `Solution.csv` total-element columns). `commitSolidICTransfer` must change too, since it cannot subtract more than the stand-in holds: draw down the aqueous species in proportion, or work on the bulk composition directly and let GEMS re-speciate. The map must stay in sync with `ChemicalSystem::checkICMoles`, so check that as well. Make the timestep limit use the rate actually applied after the cap. Regression: rerun this case and confirm a saturated cement paste is byte-identical if no phase precipitates kinetically.

---

### Kinetic dissolution overshoots a small aqueous pool: sawtooth in AFm and AFt — FIXED 2026-12-28 (backend 6.0.10)

**Fixed** in two parts. Backend 6.0.9 stops a phase at equilibrium (entry above), which removed the overshoot but not the sawtooth. A phase that starts a step at equilibrium has a rate of zero, so calcite could not dissolve in that step while the aluminates used up the carbonate, and then dissolved too much in the next one. Monocarboaluminate went back and forth by up to 1.5 vol% per step.

Backend 6.0.10 fixes this. If a phase starts a step with a saturation index within 0.01 of 1 (`AT_EQUILIBRIUM`), `solveWithEquilibriumStops` extends its range to the amount that the rate law gives for the saturation index after the first solve. Checked at every time step for 28 d: the sealed (w/c 0.32) and saturated limestone pastes follow the same pastes with calcite set to Thermodynamic. Other pastes (sealed, fly ash, cement 168, fixed Ca and OH) agree with 6.0.9 within round-off.

- **Do not extend the range for every phase.** That always uses the faster of two rates. In the paste with fixed Ca and OH, sulfate then ran out at 6.6 h instead of 7.8 h.
- **Compare step by step, not at a few ages.** The first check compared a few ages only and missed the sawtooth.
- **Not covered:** the Pozzolanic rate law, which keeps the rate from the start of the step.

Original entry below.

**Kind:** Latent bug class (explicit stepping of a stiff solid-solution coupling).

**Identified:** 2026-10-30 (Jeff, from the Phase Volumes plot of `HydrationOf-MyPaste-Thermo`; same run as the entry above)

**Symptom.** With Calcite on Standard kinetics, Calcite falls in stairs, with `C4AcH11` stepping up, `monosulf-AlFe` dropping and `ettr` rising at the same moments (about 19 large events, e.g. 97, 150 and 227 h). The curves are an artifact. Final DOR is close to the clean runs (0.7967 vs 0.7973), but the AFm, AFt and Calcite trajectories after about 1 d should not be interpreted.

**Root cause.** The timestep limit caps a step at 5 % of the solid (`maxRelativeChange`), which says nothing about the aqueous pool, and the rate uses SI from the start of the step. At 63.9 h, with SI 0.57 and CO3-2 at 3.8e-6 mol, one 3.49 h step dissolved 4.9 % of the Calcite, about 0.004 mol. CO3-2 rose about 470x and SI(Calcite) reached 610. GEMS put the carbonate into monocarboaluminate, displacing sulfate from monosulfate into ettringite. SI then relaxes over about 10 h; as it falls below 1, dt regrows and the next overshoot follows. Excursions shrink as the system ages.

**Evidence that it is rate-dependent.** k = 0.2 umol/m2/s gives the stairs (largest monosulfate drop 0.0096). k = 0.01 umol/m2/s completes in 494 cycles with a largest drop of 0.0015. Calcite Thermodynamic with `SO4_CO3_AFt` removed completes in 508 cycles with no monosulfate drop.

**Proposed fix (needs a design decision).** Add a step limit based on the aqueous pool of the limiting element, so that one kinetic step cannot change it by more than a set factor, or cap the step where SI would cross 1 (a linearized estimate of dSI/dn). Alternative: iterate the kinetic step implicitly with GEMS, at more cost. Fixing the stand-in cap above lets SI relax much faster but does not remove the overshoot, so do that first and then re-measure. The same coupling should exist for any Standard phase with a sparingly soluble ion.

**Workaround.** Calcite Thermodynamic with `SO4_CO3_AFt` unchecked, or a much lower Calcite rate constant.

---

### Startup migration errors never reach `thames.log` — DONE 2026-12-26

**Kind:** Latent bug class (silent failure).

**Identified:** 2026-11-18 (Session 88, alpha-4.3 bundle test)

**Symptom.** `ServiceContainer.__init__` (`src/app/services/service_container.py:65-73`) runs `upgrade_database()` and logs any exception with `self.logger.error`, but the container is built before the file handler for `thames.log` is configured, so the message goes only to the console. In the packaged app nobody sees the console. This is how the `migration_scripts` mkdir failure (fixed in alpha-4.3, `563d949a`) stopped every migration in every packaged release since alpha-3 without a trace.

**Proposed fix.** Configure file logging before the container is built, or hold the error and log it (and show a warning dialog) once logging and the main window exist. Add the startup smoke test proposed in the S63 "Startup migration wire-up" entry, run against the **bundle**, not only from source: launch with a scratch HOME on an old seed database and assert the expected migration rows.

**DONE (alpha.5).** `main.py` calls `app.utils.log_files.setup_logging()` before importing the application, and `ServiceContainer` logs the traceback. `tests/test_startup_logging.py` launches the real `main.py` on a scratch user folder with a forced failure (from source; before the fix nothing was logged). Still open: a warning dialog, since users rarely read the log, and the same check on the **packaged** app at each release.

---

### Delete the four VCCTL cements with no PSD data (if none is found)

**Kind:** Release hygiene (alpha.5 candidate).

**Identified:** 2026-11-19 (Jeff)

`dh`, `cementhoc` (`clinkerhoc`), `cementotc` (`clinkerotc`) and `cementrci` (`clinkerrci`) have no measured PSD in THAMES or in VCCTL (alpha-4.3 Known Limitation 15) and use a default 15 um median. Jeff is searching his archives; if nothing turns up, he is fine deleting them. Doing that for every user needs an idempotent migration plus the same change in the seed DB, a decision for mixes and operations that reference them (keep the operations, which hold their own files; block or warn on mixes), and removing them from the immutable-materials list in `CLAUDE.md`. If the data are found, add them to `src/app/database/vcctl_psd_data.py` and `docs/reference_data/vcctl_psd/` in a new migration instead.

---

### Concrete-scale properties by explicit mesostructure and FE, instead of effective-medium theory

**Kind:** Research direction (long-term; Jeff wants to think carefully about the ITZ scale problem and whether it is worth doing before any work starts).

**Identified:** 2026-11-19 (Jeff)

**Idea.** Today the concrete scale is effective-medium theory: Concelas for elastic moduli and, once ported, `conctransport()` in `backend/src/transport.c` for the formation factor. Neither instantiates the concrete. Proposed two-step multiscale route: (1) paste and ITZ properties by finite elements, as now (paste-scale FE plus the layer-by-layer ITZ analysis, `ITZModuli.csv` / `ITZConductivity.dat`); (2) build a 3D concrete or mortar structure with `backend/src/genaggpack.c` (added 2026-11-19 from VCCTL; random parking of fine and coarse aggregate, real shapes from spherical-harmonic shape sets), homogenize the paste into a continuum, give the ITZ its computed properties, and run a second FE calculation (elastic and/or conductivity) on that structure.

**Why.** Effective-medium theory treats each coated grain as if it sat alone in an averaged matrix, so it cannot represent ITZ percolation (Garboczi-Bentz hard-core/soft-shell work shows ITZ shells percolate at ordinary aggregate contents), overlapping ITZs between close grains, or shape and packing effects. The payoff is probably much larger for transport (ITZ several times more conductive, percolating fast path) than for elasticity (ITZ contrast ~2-3x; Garboczi-Berryman differential EMT reportedly agrees well with FE for concrete moduli). So transport first, and use it to measure how far Concelas is off before building an elastic version.

**The ITZ scale problem (the core question).** The ITZ is ~10-20 um thick; resolving it needs ~5-10 um voxels. Concrete (19 mm max aggregate, box ~75-100 mm): ~13,000 voxels per side, ~2e12 voxels. Mortar (4.75 mm sand, box ~15-20 mm): ~2,500 per side, ~2e10. Garboczi-type voxel CG solvers are comfortable up to ~1e8 on a workstation. Options, likely combined:
- **Thin-layer ITZ at coarse resolution.** `genaggpack.c` already does the geometric part: `additz()` (~line 1341) turns every pore voxel in the 26-neighborhood of an aggregate voxel into ITZ (phase 2), so the shell is one voxel thick at whatever resolution (mm/voxel) is chosen, and `connect()` (~line 2795) burns pores, aggregate or ITZ to test connectivity. At 50-100 um voxels that shell is 3-10x too thick, so its property must be rescaled to keep the real conductance along the surface and resistance across it, which is anisotropic and oriented to the surface; the current solvers support per-phase x/y/z values only, not per-voxel orientation.
- **Nested scales:** paste -> mortar (fine aggregate in paste) -> concrete (coarse aggregate in homogenized mortar). Fine aggregate carries most ITZ area, so mortar is where percolation matters; the coarse step may be adequate with EMT.
- **Size cutoff:** grains too small to resolve go into the matrix by EMT (hybrid).

**Suggested order (if pursued).** (1) Port `transport.c` at paste scale with its EMT concrete step (UI-Issues, Diffusive Transport page). (2) Mortar-scale FE prototype with a thin-layer ITZ, compared with EMT for transport and moduli. (3) Decide whether concrete needs FE at all.

**Also to weigh.** Memory for 1e9 voxels (elastic: 3 dof per node, several CG vectors, ~100 GB; scalar transport about a third); `genaggpack.c` is VCCTL C with stdin prompts, VCCTL phase ids and fixed array limits (`NPARTC`, `MAXSIZECLASSES`, `MAXTRIES`), needing the same adaptation as `elastic.c` and `transport.c`; ITZ property inputs would come from the paste-scale ITZ layer analysis; aggregate-paste debonding and microcracking are outside this scheme.

**Air voids (Jeff, 2026-11-19).** `genaggpack.c` places no air (grep finds none). The aggregate scale is the right one for air, so when the Mix Design air fraction is non-zero, park spherical air voids at random alongside the aggregate, with a realistic size distribution. Points to settle: entrained air (bubbles ~10 um to ~1 mm, often described log-normally or from ASTM C457 chord lengths) versus entrapped air (>~1 mm); entrained bubbles are below the coarse voxel size, so they meet the same resolution problem as the ITZ (resolve only at the mortar scale, or homogenize the small ones into the matrix); air is sigma = 0 and stiffness 0 when dry, but voids can partly fill with water under saturation; whether air voids carry an ITZ-like rim. Bonus: an explicit air-void structure gives the Powers spacing factor directly, a freeze-thaw durability measure. Today Concelas takes air as an EMT phase (`air_volume_fraction`).

### Replace Parrot-Killoh with per-phase, solution-coupled kinetics for the clinker phases

**Kind:** Research direction (long-term goal of THAMES; Jeff, 2026-12-01).

**Identified:** 2026-12-01 (Jeff), while finding that the pozzolan rule `KineticController::setPozzEffectOnPK` halves every clinker PK rate in fly ash pastes.

**Goal.** Free the clinker phases (alite, belite, aluminate, ferrite) from the empirical Parrot-Killoh (PK) model and give each its own rate law tied to the pore solution, e.g. `SaturatingRateModel` (r = k A [1 - exp(-(-B ln Omega)^n)], Arrhenius). Jeff's proposed first step: calibrate a SaturatingRate parameter set per clinker phase so that each reproduces that phase's PK DOR curve.

**Why it is worth doing.** PK knows nothing about solution chemistry, so it cannot respond to anything that acts through the pore solution: aluminate from SCMs, Ca uptake, sulfate balance, alkalis, admixtures, carbonation, leaching, fixed-concentration experiments. Every such effect has to be bolted on as an empirical multiplier (`pfk`, `rhFactor`, the w/c-based `critDOR`), which is exactly how the fly ash artifact arose. A rate law with Omega in it gives those effects a mechanistic home (an aluminate-poisoning term would sit inside the alite rate law). Groundwork exists: SaturatingRate (S52), corrected ln K for C3S (S56) and C3A (S57), the Garrault-Nonat validation of alite dissolution at fixed [Ca] (S57), the shell-diffusion correction (S55, S65).

**Prerequisites and risks (assessment 2026-12-01).**
1. **In a paste, the alite rate after the induction period is not set by alite's own Omega.** It is set by how fast C-S-H (and portlandite) nucleate and grow and so pull the solution down. With CSHQ under thermodynamic control, Omega(alite) stays pinned by CSHQ + CH equilibrium; S57 showed alite at 0.2 % DOR at 24 h in that setting, ~100x slower than experiment. So a per-phase dissolution law can only reproduce the acceleration period once **product growth kinetics** exist (JMAK/CNT for CSHQ and portlandite, S54-S57). Calibrating SaturatingRate to PK before that would force k, B, n to absorb the missing product kinetics, giving parameters with no physical meaning that break as soon as product kinetics are added.
2. **Calibrating to PK inherits PK's limits.** PK is itself a fit (Parrot & Killoh 1984, specific cements, Blaine-based). As a regression target it is useful ("does the new model behave like the old one on a plain paste?"); as a calibration target for truth it is not. Better targets: controlled-solution dissolution data for k (Garrault-type, Nicoleau, Juilland), and per-phase QXRD DOR plus isothermal calorimetry for pastes.
3. **The problem is coupled and under-determined.** The four phases share one solution, so their Omega trajectories depend on each other and on the product model; fitting each phase separately to its own PK curve is not well posed (k, B, n, A and the product kinetics trade off).
4. **Surface area.** PK scales with Blaine; SaturatingRate multiplies by the lattice surface area, which at 1 um voxels undercounts the fine fraction. Calibrated k would absorb resolution-dependent area errors (see the research directions on smoothed area and fine-particle populations, 2026-10-03).
5. **Late-age control.** PK's diffusion term and `critDOR` produce the late slowdown. Alite stays far from saturation, so SaturatingRate alone would keep dissolving at ~k A until space or water runs out. The shell-diffusion correction (`TransportCorrection`, wired but not enabled; docs/SHELL_DIFFUSION.md) and/or product coverage of clinker surfaces must be validated first (DEFERRED: shell-diffusion long-duration validation run).
6. **Aluminate is different.** C3A hydration in the presence of sulfate is controlled by sulfate adsorption on its surface and by gypsum depletion (the aluminate/sulfate peak), not by Omega(C3A). A plain SaturatingRate law will miss that; it needs a sulfate-dependent term.
7. **Missing thermodynamic data.** ln K for C2S and C4AF is unaudited (S57: no calibration data found), so SaturatingRate for belite and ferrite is not yet trustworthy.
8. **Cost and robustness.** Every rate then depends on GEMS SI each step; expect more dt control and GEMS-failure work (S55-S62 history).

**Suggested order (if pursued).** (a) Keep PK as the default; offer SaturatingRate per clinker phase as an option. (b) Product kinetics first: JMAK-CSHQ and portlandite. (c) Alite first (best data: Garrault-Nonat, Nicoleau, Bullard 2015), checked against PK and calorimetry on a plain paste; then belite (needs ln K audit and probably the diffusion term), then ferrite, then aluminate with a sulfate term. (d) Turn on and validate the shell-diffusion correction for late age. (e) Then SCM effects as solution-chemistry terms (e.g. [Al]-dependent alite rate) instead of `pfk`. Literature notes on SCM mechanisms: `ResearchNotes/PozzolanEffectsOnClinkerHydration/` (untracked) and the report `Reports/PozzolanEffectsOnClinkerHydration.md`.

### Pozzolanic glass rate law: user constants barely matter; zero-order "diffusion" term; provisional fly-ash calibration

**Kind:** Latent bug class (affects every Pozzolanic phase: fly ash glasses, silica fume, quartz).

**Identified:** 2026-12-01, calibrating fly ash after alpha-4.5 (CAS2(am) reacted 87 % by 28 d and consumed all portlandite in ~2 d; literature: ~10-20 % at 28 d, portlandite drop visible only after ~1 week).

**What the code does** (`PozzolanicModel.cc` ~l.245-398). rate = min(dissrate, diffrate):
- `dissrate = (k_diss + Langmuir terms for Ca, Na, K) x a_OH^ohexp x area x a_w^2 x (1 - LOI) x SiO2 x (1 - Omega)`. The Ca/Na/K terms (k = 0.00144 / 0.002286 / 0.002016 mol m-2 h-1, "from Dove and Crerar", Ca's "a guess") are for quartz near neutral pH and, at pH 13, are ~10^3 x the user's constant, so scaling `dissolutionRateConst` by 30x changed nothing.
- `diffrate = k_diff x (1 - Omega^(1/n)) / 1 um` (a `@todo` doubts its units): mol per 100 g of ALL solid per hour, with no area and no dependence on remaining glass, i.e. zero-order. The glass loses a fixed number of moles per hour until gone, so the reacted fraction is linear in time and scales inversely with replacement level.
- Inputs are per second, converted to per hour when they are read (`KineticController::parseKineticDataForPozzolanic`).
- **2027-01-01 (backend 6.0.12):** `diffusionRateConstLate` was never used and is gone. `diffusionRateConstEarly` was never used by the Standard model and is gone there. It stays in the Pozzolanic model, labeled "Diff. limit" in the editors, because it is the only thing that slows the glass: without it, CA2S(am) and CAS2(am) are 95 and 93 % reacted in 1 day. Delete it with the proper fix below.

**Provisional fix (alpha-4.6 candidate, UI defaults only).** `diffusionRateConstEarly/Late` for CA2S(am), CAS2(am), CAS(am): 8.33e-7 -> 2.0e-9 (factor ~0.0024), calibrated on 20 % ClassF-FlyAsh, w/b 0.446, saturated, 25 C, with the Stage 0 + w/c-fixed backend: glass reacted 0.6 % (1 d), 3.9 % (7 d), 7.9 % (14 d), 15.8 % (28 d); CAS2(am) 11.7 %, CA2S(am) 24.1 % at 28 d; portlandite 0.085 vs 0.139 plain (0.111 by dilution alone); hydrogarnet 3 % (was 11 %); clinker DOR unchanged. Valid only near this replacement level; linear in time.

**Comparison with Aughenbaugh et al. 2013** (Mater. Struct. 46:869, LEGS Class F ash, dilute suspensions w/s 5, SEM-MSIA per glass class, single measurements, read from figures). Usable result: about 16 % of the glass reacted by 28 d in late-age pore solution (pH 13.5), consistent with the 15 % target. Per-class results: C-A-S 1 (47 % of ash) ~3 % at 28 d; C-A-S 3 (26 %) ~23 %, decelerating to near steady state by 28 d; lime-rich C-A-S 2 and N/K-A-S mostly dissolved. **Do not map the classes onto THAMES glass phases.** The Table 2 class compositions do not mass-balance with the bulk ash: weighted by phase mass they give ~29 % CaO, ~13 % SiO2 and ~35 % Al2O3 against bulk 9.9 / 55.1 / 20.4 %, so they are semi-quantitative classification centroids, not compositions. C-A-S 1 is most likely the ash's main Si-rich, weakly modified glass; its low reactivity then agrees with network-chemistry expectations (an earlier reading of it as gehlenite-like, implying THAMES's C2AS(am) > CA2S(am) ranking is backwards, was withdrawn 2026-12-01). The authors themselves call the C-A-S 1 vs C-A-S 3 ordering anomalous (suggested cause: particle size).

**Expected ranking from glass structure (Jeff, 2026-12-01).** With Ca first charge-balancing AlO4 tetrahedra, NBO/T = 2(CaO - Al2O3)/(Si + Al) (moles): CAS2 (anorthite) 0, fully polymerized; CA2S 0 but peraluminous (excess Al in 5/6-fold coordination or O triclusters, often more reactive than NBO/T suggests); C2AS 0.67, depolymerized like slag glass. So as glasses: C2AS fastest, CAS2 slowest, CA2S between or near C2AS. Distinguish a true C2AS glass from crystalline melilite/gehlenite (common in Ca-rich ashes and slags, nearly inert). The current defaults (C2AS 1.39e-6 > CA2S = CAS2) agree in sign for C2AS but put CA2S equal to CAS2; per-glass constants should follow this ranking once the rate law is fixed. Measured kinetics in pastes and suspensions are not linear in time, unlike the current zero-order term.

**Proper fix (needs design).** Remove or gate the quartz alkali terms at high pH; make the slow term depend on remaining glass and area (or delete it until it has a basis); calibrate an area- and OH-dependent dissolution constant per glass against paste data (Durdzinski 2015/2017, Deschner 2012) and against Aughenbaugh-type suspension data; give each glass its own constant (C2AS-like slowest, CA2S-like faster, alkali and lime-rich glasses fastest); revisit the ClassF-FlyAsh composition. Check silica fume and quartz behavior after the change. Literature: `ResearchNotes/PozzolanEffectsOnClinkerHydration/`, `Reports/PozzolanEffectsOnClinkerHydration.md`.

### A characterized Class F fly ash (LEGS, Chancey 2010 / Aughenbaugh 2013) as a shipped material

**Kind:** Research direction (do together with the Pozzolanic rate-law fix above; Jeff, 2026-12-01).

**Source data.** Limestone Electric Generating Station (Jewett, TX) Class F ash. Bulk oxides (Aughenbaugh et al. 2013, Mater. Struct. 46:869, Table 1): SiO2 55.11, Al2O3 20.42, Fe2O3 8.18, MgO 2.72, SO3 0.54, CaO 9.90, Na2Oeq 0.46; median particle size 14 um; density 2.39 g/cm3. Crystalline phases by Rietveld QXRD (Chancey et al. 2010, Cem. Concr. Res. 40:146, `~/Documents/Papers/Chancey/Chancey_2010_Comprehensive_phase.pdf`): quartz 16.4, mullite 3.6, maghemite 2.1, periclase 0.36, amorphous 77.3 %. Glass classes by SEM-MSIA (% of ash): C-A-S 1 46.9, C-A-S 3 26.0, C-A-S 2 4.0, K-A-S 1.7, N-A-S 0.2.

**The data are internally inconsistent.** The MSIA class compositions, weighted by abundance, give ~13 % SiO2 and ~29 % CaO in the glass; bulk minus XRD crystals requires per 100 g ash: SiO2 37.7, Al2O3 17.8, CaO 9.9, Fe2O3 6.1, MgO 2.4 in the glass (~50 % SiO2, CaO:Al2O3 ~1:1 molar). Trust the bulk chemistry; the MSIA compositions likely undercount Si.

**Two reconstructions (per 100 g ash).**
1. Mass balance only: CAS2(am) ~49, Silica-amorph ~17, Quartz 16.4, Mullite 3.6, iron oxide ~8 (2.1 crystalline maghemite, entered as hematite since GEMS has no maghemite; ~6.1 in the glass), MgO ~2.7 (0.36 periclase; ~2.4 in the glass), minor alkalis and SO3.
2. Hybrid honoring the MSIA heterogeneity: same totals, but part of the CAS2(am) re-split, since CA2S + C2AS + 4 SiO2 = 3 CAS2 has identical bulk chemistry, into equal moles of CA2S(am) + C2AS(am) + silica glass, sized from the C-A-S 3 vs C-A-S 1 abundances (a judgment call). Under the NBO/T ranking (C2AS fastest, CAS2 slowest) this split reacts much faster than option 1, so the choice matters once per-glass rates are meaningful.

**Iron and magnesium in the glass.** Use the existing per-phase impurity mechanism (`KineticController.cc` ~2042-2074: K2O, Na2O, MgO as Per, SO3 released with dissolved mass). MgO works today (raise the glass phases' MgO coefficient). Fe2O3 needs a fifth impurity (code `@todo` "Allow any other component to be an impurity"), released as Fe(III) consistent with `commitSolidICTransfer`. Impurities change only what enters solution, not the phase's SI or rate.

**Plan.** Add as a NEW material (e.g. "LEGS Class F fly ash (Chancey 2010)", provenance in the description), not by changing ClassF-FlyAsh (a migration would overwrite user edits and Ep 10 uses ClassF-FlyAsh). Do it after the rate-law fix; with the current zero-order term the composition barely affects the kinetics. Validate against Aughenbaugh's ~16 % glass reacted at 28 d (late-age pore solution) and against paste data.

### SCM effects on clinker kinetics, Stage 1: early delay (time shift) and filler/nucleation acceleration

**Kind:** Research direction (near-term, within Parrot-Killoh; Jeff and Claude, 2026-12-01).

**Context.** alpha-4.6 removed the constant pozzolan multiplier on clinker rates (it stretched the whole curve in time). The literature (report `Reports/PozzolanEffectsOnClinkerHydration.md`, notes `ResearchNotes/PozzolanEffectsOnClinkerHydration/`) shows two effects THAMES now lacks:
- **Early delay.** Fly ash shifts the main silicate heat peak later with peak height per g clinker nearly unchanged: Class F ~+1.3 h mean at 20 % (7 ashes, -0.15 to +2.3 h, Tanikella & Olek 2017), Langan 2002 +1.7-2.0 h at 20 %, Deschner 2012 +3.5 h at 50 % vs 0 h for quartz of matched fineness; Class C larger and more variable (+0.6 to +5.6 h at 20 %, r = 0.14 with CaO). The delay grows with temperature and w/b. Mechanism unsettled (Al poisoning, strong only at pH <= 12; Ca uptake by ash surfaces; sulfate imbalance). Setting is delayed too.
- **Filler acceleration.** Extra surface accelerates C-S-H nucleation sub-linearly: doubling total surface with quartz raises the acceleration slope ~20 % (quartz ~1/5 as effective per area as clinker); fly ash and slag behave like quartz; limestone more effective; saturation at 2.5-4x area multiplier (Berodier & Scrivener 2014; Oey 2013; Kumar 2017).

**Proposed design.** (a) Optional per-SCM delay Delta-t applied as a time shift of the clinker PK clock (hold clinker at the start of its curve for Delta-t, then release onto the unchanged curve), never as a rate scale; default 0, provenance recorded; starting values ~0.07 h per % replacement (Class F), ~0.11 h per % (Class C). (b) A sub-linear filler term on the nucleation-growth branch only (K1), area efficiency ~0.2 relative to clinker, saturating at 2.5-4x. (c) Check that dilution is neither double-counted nor missed.

**Why not yet (decided 2026-12-01).** No measured property predicts Delta-t (ash-to-ash scatter ~ mean), the mechanism is unsettled, and a 1-2 h shift is invisible in 28-d DOR plots; shipped as alpha-4.6 Known Limitation 19 instead.

### SCM effects, Stage 2: shared-state chemistry (space competition, sulfate sorption on C-S-H, pore-solution diagnostics)

**Kind:** Research direction (Claude, 2026-12-01, from the literature report).

1. **Space competition.** Verify that pozzolanic products and clinker products compete for the same capillary space in the lattice (literature: at later ages clinker, slag and fly ash reactions are all limited by the lack of water-filled capillary pores).
2. **Sulfate sorption on C-S-H.** The filler effect raises sulfate demand through sulfate adsorbed on C-S-H, not through SCM alumina (Zunino & Scrivener, abstracts). CemData18's CSHQ holds no sulfate, so THAMES likely predicts sulfate depletion too late in blends; needs adsorption coefficients.
3. **Pore-solution diagnostics.** Output dissolved Al, pH and SO4 over the first 24 h for blended pastes. If pH stays > 13 in THAMES pastes, the dissolution-poisoning form of aluminum retardation is unlikely to matter and any Al term should act on C-S-H nucleation instead.
4. **Glass dissolution terms.** Add Ca/(Al+Si) (or NBO/T) and aqueous-Al dependence to the glass rate law (see the Pozzolanic rate-law entry).

### Parrot-Killoh is blind to water and space at late ages

**Kind:** Latent limitation of the clinker kinetic model (Claude, 2026-12-01).

From ~7 d on, every clinker phase in plain, limestone and fly-ash pastes is limited by the PK shell term K3(1 - D)^N3, which depends only on the phase's own D; w/c enters only through f(w/c) <= 1, which can penalize low-w/c pastes but never reward high ones. Evidence (alpha-4.6 backend, Ep 10 pastes at 28 d): alite 0.844 and C3A 0.848 in all three pastes; blends gain only ~1 point (from belite/ferrite escaping f(w/c)), whereas the literature reports clinker DOH in blends 5-15 points above plain paste (Berodier; Narmluk & Nawa 2011). THAMES tracks space and water explicitly in the lattice, but the PK rate does not see them until water runs out. Options: make the shell term depend on water-filled capillary porosity or effective w/c; or move to solution-coupled per-phase kinetics (entry above). Shipped as alpha-4.6 Known Limitation 20. Analysis script and data: `~/Research/ParrotKillohLimits/`.

### Silica fume is not usable in THAMES

**Kind:** Latent bug class / missing physics (Claude, 2026-12-01; shipped as alpha-4.6 Known Limitation 21).

1. **Kinetics.** Sfume uses the broken Pozzolanic rate law (entry above): the zero-order slow term sets the rate. Default constants (dissolution 1e-9, diffusion 1e-9 per s) give an estimated ~1 % reacted by 28 d (inferred from the S55 run `~/tmp/thames-mb-portland-sf15`, 15 % SF, hand-set constant 4e-8: 1.4 % at 1 d, 4 % at 3 d, 10 % at 7 d, 41 % at 28 d, linear). Literature: ~5 % in the first hours, then fast once pH rises at ~12-16 h; 20-80 % by 2 d or later; ~16 % SF consumes nearly all portlandite.
2. **No early acceleration of clinker.** Real SF accelerates early alite hydration (Thomas 2009: 24-h C3S DOH 0.32 -> 0.55 at 10 %; ~30 % more nucleation sites in a model fit cited by Lothenbach). THAMES has no such term (the removed `pfk` rule could only slow clinker).
3. **Sub-voxel particles.** SF particles (~0.1-0.2 um) are far below the 1 um voxel; micgen places voxel-sized lumps, so surface area and pore filling are badly wrong. Needs a sub-voxel representation (e.g., a dispersed nucleant/reactant carried by pore or C-S-H voxels) or a calibrated `surfaceAreaMultiplier`.
4. **What already works.** GEMS can represent SF's chemistry (low Ca/Si C-S-H, alkali uptake, portlandite consumption) once SF actually reacts.
No shipped material contains SF; users who build one are exposed.

### Provenance of THAMES's Parrot-Killoh constants

**Kind:** Release hygiene / documentation (Claude, 2026-12-01).

THAMES defaults (`kinetic_defaults_service.py`): alite 1.5/0.7/0.05/1.1/3.3, H 2.0; belite 0.5/1.0/0.02/0.7/5.0, H 1.55; C3A 1.0/0.85/0.04/1.0/3.2, H 1.8; C4AF 0.37/0.7/0.02/0.4/3.7, H 1.65 (K1/N1/K2/K3/N3). Parrot & Killoh 1984 Table 1: belite K2 0.006, K3 0.2; C4AF K2 0.015; single critical coefficient 1.333 for all phases. Lothenbach et al. 2008 (CCR 38:848): belite K2 0.02, K3 0.7 (adapted), H 1.8/1.35/1.6/1.45. THAMES's H values are each exactly 0.2 above Lothenbach's, and its ferrite K2 (0.02) matches neither source. Find the origin (later Lothenbach paper? deliberate change?) and document it, with references, in the code and user manual. Also: the PK timestep-estimate functions (`ParrotKillohModel.cc` ~l.393, ~452) do not apply the w/c factor (conservative, harmless).

### "Load from previous" keeps out-of-date kinetic parameters silently — DONE 2026-12-26

**Kind:** Release hygiene / UX (Claude, 2026-12-01).

A saved hydration config stores the full kinetic parameters of every phase (`kinetic_overrides`), so reloading a run made before alpha-4.6 brings back the old glass constants (8.33e-7) without warning. alpha-4.6 notes tell users to click Reset to Defaults per glass phase. Better: on load, compare each phase's saved parameters with the current defaults and flag (or offer to update) those that differ and were never edited by the user; this needs the config to record which values were user edits.

**DONE (alpha.5).** After a load, `THAMESHydrationPanel._apply_run_kinetics` reads what each phase really used from the run's `simparams.json` (the config leaves out phases that were Thermodynamic by default, so CAS2(am) runs from before alpha-4.5 silently got today's Pozzolanic model), and `KineticPreferencesService.compare_run` lists the differences for the dialog. New configs store `kinetic_defaults_at_run`, so deliberate edits are not questioned unless the default has changed. Runs from before alpha-5 have no such record and are asked about every difference (70 of Jeff's 76). Not covered: affinities.

### Journal paper: limits of Parrot-Killoh outside plain portland cement

**Kind:** Research direction (Jeff, 2026-12-01).

Working folder `~/Research/ParrotKillohLimits/` (`Manuscript/Findings.md`, run data from three code states, analysis script). Findings: (A) a constant multiplier on PK rates rescales time rather than delaying; (B) late-age PK is blind to water and space; (C) the f(w/c) implementation error (phase vs total DOR; even-power base), fixed in 6.0.2; (D) the unsourced THAMES pozzolanic factor as a case study. Parrot & Killoh themselves list "blended pulverised fuel ash" as outside their model's scope. Next: novelty check, systematic numerical experiments (w/c, replacement level, filler vs SCM), comparison with measured per-phase clinker DOH and calorimetry.

### Unknown phase/DC names exit without a recorded reason (and not at all with warnings off)

**Kind:** Latent bug class (Claude, 2026-12-01).

`ChemicalSystem::getDCId` (`ChemicalSystem.h` ~l.1817) and `getGEMPhaseId` (~l.1864) call `exit(1)` on a name that is not in the GEMS database, without `runmeta::finalize`, so `run_metadata.json` stays at `exit_reason: "in_progress"` with no reason (the UI shows Failed from the exit code, but the Logs tab and Export Logs carry no explanation). Worse, `getGEMPhaseId` exits only `if (warning_)`; with warnings suppressed (`-s`, the Hydration page's suppress-warnings option) it returns `numGEMPhases_ + 9999` and the caller indexes past the end of its arrays. Found re-running the Session 55 silica-fume inputs, which still use the pre-2026-08-22 bare glass names (`C2AS` instead of `C2AS(am)`): "Could not find GEMPhaseIdLookup_ match to C2AS / exit the program". Fix: throw a `DataException` (caught where `runmeta::finalize` records it, as the ChemicalSystem constructor catches already do), in both functions and regardless of `warning_`; consider an up-front check of every phase name in simparams.json against the DCH with one clear message listing all unknown names.

### Saved kinetic defaults silently override changed built-in defaults — DONE 2026-12-26

**Kind:** Release hygiene / latent bug class (found in the alpha-4.6 Windows smoke test, 2026-12-01; alpha-4.6 Known Limitation 22).

`KineticDefaultsService.get_kinetics_for_phase` and `get_kinetic_type` read the user's `preferences/kinetic_defaults.json` before the built-in defaults, and **Reset to Defaults** in the kinetics editor calls the same lookup. So when a release changes a calibrated built-in default (alpha-4.6: fly-ash glass diffusion constants 8.33e-7 -> 2.0e-9), anyone who ever saved a value for that phase keeps the old one with no warning, and Reset to Defaults restores the old one too. Jeff's Windows machine had a file from 2026-08-24 with CA2S(am) at 8.33e-7 and CAS2(am)/Quartz at other values; the first 4.6 fly-ash smoke test used them (CA2S(am) gone by ~40 h). Fix: version the saved defaults (store the app version and the built-in value each entry overrode); on load, when a built-in default has changed since the entry was saved, tell the user and offer to keep or replace it; give Reset to Defaults a "built-in" option distinct from "my saved defaults". Related: the "Load from previous" entry above (saved operation configs carry stale constants the same way).

**DONE (alpha.5).** `kinetic_defaults.json` (version 2) records the built-in default each saved entry replaced (`builtin_when_saved`). `KineticPreferencesService.find_outdated` compares it with today's at startup and after an import, and `ChangedKineticDefaultsDialog` asks per phase. Entries saved before alpha-5 have no record; they are checked against the list of built-ins that changed through alpha-4.7 (`get_former_builtin_params`; do not extend it). Reset to Defaults uses the built-in values in both dialogs. Fixed on the way: Reset in the pencil dialog returned type None and unscaled rate constants (1e6 too large) when the model type did not change, in every release since 2025-12; LOI capped at 1 though it is a percent. Tests: `tests/test_saved_kinetic_defaults.py`.

**Remaining.** (1) "Load from previous": done, see the entry above. (2) Saved affinity defaults (`affinity_preferences_service.py`) have the same problem as the kinetic ones had. (3) **Edit Kinetics...** on the Hydration page saves a permanent default, while the pencil dialog changes only the current run; nothing in the UI says so.

### Temperature does not affect C-S-H gel density or interhydrate porosity (no "crossover effect")

**Kind:** Missing physics / research direction (Jeff and Claude, 2026-12-03; came up planning tutorial Ep 11, temperature effects).

Temperature enters THAMES in three places only: Arrhenius scaling of the kinetic rates (`KineticController.cc` ~l.278, 349), GEMS equilibrium and standard molar volumes at the run temperature (`ChemicalSystem.cc` ~l.964–981, 2341), and the Kelvin RH/capillary tension (`Controller.cc` ~l.813, `ChemicalSystem.cc` ~l.4610). The C-S-H gel porosity does not depend on it. `densifiedGelPorosity` (`GelDensificationParameters.h` ~l.106, called from `ChemicalSystem::calcMicroPhasePorosity` ~l.2473) takes psi, the GEMS solid density, the water density and fixed constants (a 0.901, b 0.411, rhoSolid 2.604, regime boundaries 0.942 / 0.426), all fitted at room temperature (Konigsberger 2016; Allen 2007). The CSHQ pore-size distribution is a fixed input from the UI. So temperature reaches the gel structure only indirectly, through small changes in GEMS molar volumes and C-S-H composition.

**Consequence.** A paste cured hotter hydrates faster but builds the same gel, so THAMES cannot reproduce the crossover effect: high early-age temperature gives denser C-S-H around the clinker, coarser and more connected capillary porosity, and lower later-age hydration and strength (Verbeck & Helmuth 1968; Kjellsen and co-workers; Gallucci, Zhang & Scrivener 2013, CCR, on temperature and C-S-H density). The Parrot–Killoh shell term K3(1 − D)^N3 is also blind to it (see "Parrot-Killoh is blind to water and space at late ages" above). Results at 40 °C and above should be read as rate effects plus equilibrium phase changes (e.g., ettringite → monosulfate, carboaluminate stability, hydrogarnet), not as microstructure predictions.

**Options.** (1) Make the gel-density target temperature-dependent: a T-dependent a, b or rhoSolid fitted to C-S-H density vs curing temperature data. (2) Couple the PK shell term (or its successor) to the local gel density, so denser inner product slows late-age clinker reaction. (3) At minimum, add a Known Limitation and say it in the user manual's temperature section. Related: there is no time-varying temperature in the live UI (single isothermal **Temperature (°C)**); the old `TemperatureProfileDialog` in `windows/panels/hydration_panel.py` and the `temperature_profiles` table are unused, and the backend reads one scalar `environment.temperature`. A steam-curing cycle therefore can't be simulated yet, which is where the crossover effect matters most.

### Phase elastic moduli: the UI table and the backend's built-in table disagree

**Kind:** Latent bug class (Jeff and Claude, 2026-12-21).

Default moduli live in two places: `src/app/services/elastic_defaults_service.py` (`HAECKER_DEFAULTS` plus category fallbacks), which the UI writes into `simparams.json` as `elastic_data` for every phase, and the hard-coded table in `ChemicalSystem::initElasticModuliMap` (`ChemicalSystem.cc` ~l.3464). JSON values replace the built-in ones (`ChemicalSystem.cc` ~l.3788), so UI runs use the UI table; the built-in table matters only for a run without `elastic_data` (headless or hand-written `simparams.json`). The two disagree on K/G (GPa): Gypsum 44.8/17.2 (UI) vs 42.5/15.7 (backend), Bassanite 53.0/24.1 vs 52.4/24.2, Anhydrite 59.3/31.4 vs 54.9/29.3, AFm and AFmc 40.1/16.0 vs 40.0/16.0. The backend table also stores E and nu that do not follow from its own K and G (Gypsum E 45.7 vs 41.9; AFm/AFmc nu 0.234 vs 0.324). Fix: one source of truth (the UI table, or a shared data file both read), check which values Haecker et al. 2005 Table 1 actually gives, and compute E and nu from K and G instead of storing them. Many phases have no value of their own and use a category value; hydrates such as ettringite, hydrogarnet, Friedel's salt and hydrotalcite reuse the C-S-H values (14.9/9.0). Tables of the UI values: `docs/elastic_moduli_defaults.tex/.pdf` (untracked).

### Make phase elastic moduli visible and editable in the UI

**Kind:** Feature / research direction (Jeff, 2026-12-21).

Per-phase K and G are written into `simparams.json` without the user seeing them. Expose them (for example as a table on the Elastic page or in Preferences, like the kinetic defaults), editable, with a Reset to Defaults. Provenance matters: record edited values in the operation's config and `run_metadata.json`, and avoid the trap in the "Saved kinetic defaults silently override changed built-in defaults" entry (saved user values silently shadowing updated built-ins). Do this after the two tables above are reconciled.

### Materials page: calculated mass-fraction sum is wrong — LANDED 2026-12-26

**Resolution.** Same fix as "Editing a material's phases can leave it permanently unsaveable". Candidate 2 was also real: a value typed into a cell was discarded if the user clicked elsewhere without pressing Enter; it is now kept. Blocked saves no longer leave a PSD record, and an edit updates the material's own PSD record instead of adding one. Orphan PSD records from earlier versions are left in place.

**Kind:** Latent bug (Jeff, 2026-12-21).

**Symptom (Jeff).** In the material dialog, saving a material whose phase mass fractions sum to a value sufficiently far from 1.0 is blocked with an error, as it should be. But after closing the error and editing the fractions so they sum to 1.0, Save is still blocked and reports the **same** sum, as if the edits were not seen.

**Code path.** Save -> `ThamesMaterialDialog.run` (`thames_material_dialog.py` ~l.651; on failure it calls `self.run()` again) -> `_save_material` (~l.664) -> `phase_editor.is_valid_composition()` (`widgets/phase_composition_editor.py` ~l.625, tolerance 0.01), which sums `self.phases`. `self.phases` is updated only by `_on_fraction_edited` (~l.345), the `edited` handler of the mass-fraction cell renderer.

**Candidates to check first (not yet reproduced).**
1. The edit never reaches `self.phases`: `_on_fraction_edited` updates the store row but finds the internal entry by name and stops at the first match, so a phase listed twice (or a store name that differs from the stored `phase_name`) leaves the sum unchanged. Compare the on-screen Total label with the error: if the label shows 1.0 and the error shows the old sum, the store and `self.phases` have diverged.
2. The edit is never committed: a value typed into the cell and left without Enter or Tab may not fire `edited` before Save is clicked.
3. A different check fires: for clinker materials, `_save_material` (~l.709) also requires the clinker **surface** fractions (the `clinker_spinners`) to sum to 1.0, with a similar message ("Clinker surface fractions must sum to 1.0 (currently ...)"). Editing phase mass fractions does not change that sum. Note the exact error text when reproducing.

**Side bug on the same path.** `_save_material` creates a PSD record (`create_psd_data`, ~l.681) before validating the phase composition, so every blocked save leaves an orphan PSD row in the database. Validate everything before writing anything.

### Write the "Phase Data" results to a markdown file

**Kind:** Feature (Jeff, 2026-12-21).

The **Phase Data** button in the 3D microstructure viewer on the Results page (`src/app/visualization/pyvista_3d_viewer.py` ~l.575) shows calculated phase data only on screen. Also write it as a markdown file in the operation folder (one per microstructure image viewed, named with the image time), so the numbers can be kept, compared and cited.

### Optional LD/HD classification of C-S-H by gel density

**Kind:** Research direction (Jeff, 2026-12-21).

Eventually allow an optional threshold that classifies C-S-H voxels into low-density (LD) and high-density (HD) C-S-H by gel density (Jennings-model categories), for output and visualization, and possibly for mechanics (separate LD/HD moduli). Ties into the gel densification (Königsberger psi), the inner/outer-product and option-B work in memory `project_late_age_csh_pore_physics.md`; decide there whether the classification is only reported or affects physics.

### Output the centroid of each particle in the initial microstructure

**Kind:** Feature (Jeff, 2026-12-21).

Write a file listing each particle in an initial microstructure: particle id (as in the `.pimg` image), phase, and centroid. Under periodic boundaries a particle can wrap around the box, so compute the centroid with periodic unwrapping (for example the circular-mean method), not a plain average of voxel coordinates. Voxel count (volume) per particle is cheap to add at the same time. micgen knows the particles while placing them; computing from `.pimg` after the fact also works for existing microstructures.

### Status-bar link to GitHub; "Check for Updates" in the menu — LANDED 2026-12-26

**Resolution.** Status-bar link "THAMES on GitHub"; Help > Check for Updates (`src/app/utils/update_check.py`, tests in `tests/test_update_check.py`). Uses `certifi` in addition to the system certificates, because the packaged macOS app looks for them under `/opt/homebrew`. **Still to check at the alpha.5 build:** Check for Updates in the packaged app on both platforms.

**Kind:** Feature, UI only (Jeff, 2026-12-23). Small; can go before the other items.

1. **Status-bar link.** `src/app/windows/main_window.py` ~l.373 hard-codes a `Gtk.LinkButton` to `https://www.tamu.edu/`. Point it at the THAMES GitHub page instead, using `app_info.APP_WEBSITE` (already `https://github.com/jwbullard/THAMES`) rather than another literal. Decide whether to keep the Texas A&M credit elsewhere (About dialog already has it via `ORG_NAME`/`ORG_WEBSITE`).
2. **Check for Updates.** Add an item to the hamburger menu's Help submenu (`_create_app_menu`, ~l.268–295, e.g. just above "About THAMES"). On click, query the GitHub releases API in a background thread (results back through `GLib.idle_add`, per the S44 threading rule), compare with `app_info.APP_VERSION`, and show a dialog: up to date, or newer version X with a button that opens its release page in the browser. No automatic download or install.
   - **Every release so far is a prerelease**, and `GET /repos/jwbullard/THAMES/releases/latest` ignores prereleases and drafts. Use `GET /repos/jwbullard/THAMES/releases` and take the newest non-draft entry.
   - **Version comparison needs its own parser.** Tags look like `v1.0.0-alpha.4.7`, `v1.0.0-alpha.3.1`, `v1.0.0-alpha.4`; `packaging.version` does not accept `alpha.4.7`. Compare `(major, minor, patch, stage rank, then the numeric parts)` with alpha < beta < rc < final, so `alpha.4.10` > `alpha.4.9` and `alpha.4` < `alpha.4.1`.
   - **Manual check only** to start (no check at launch): no network traffic the user did not ask for, nothing sent but the request itself (generic User-Agent, no hostname or user data). Handle offline, timeout and rate-limit (60 unauthenticated requests/hour) with a plain message, not a traceback.
   - Works the same on macOS and Windows (pure Python, `urllib`); check the bundled app has SSL certificates (PyInstaller sometimes needs `certifi`).

---

### Database rollback does nothing, except when saving a material

**Kind:** Latent bug class (data integrity).

**Identified:** 2026-12-26 (material save fix).

**Symptom.** `DatabaseService.get_session()` calls `rollback()` when an operation fails, but whatever was already flushed stays in the database. Confirmed on a scratch copy: an UPDATE followed by an exception was still there afterwards.

**Cause.** `database/config.py` opens SQLite with `isolation_level: None` (autocommit) and nothing issues `BEGIN`. All sessions also share one connection (`StaticPool`), so simply adding `BEGIN` to `get_session()` is unsafe: a nested session would fail, and closing any other session, even a read-only one in another thread, would roll back the open work.

**Fix so far.** `DatabaseService.get_transaction()` opens its own connection with an explicit transaction. Only `MaterialService.create()` and `update()` use it.

**Remaining.** Move the other multi-step writes to `get_transaction()` (mix designs, operations, gradings, composite and clinker materials, migrations), checking each for nested sessions.

---

### Fully buried phases get a surface area of 1 m2/100 g in the kinetic models — FIXED 2026-12-26 (backend 6.0.4)

**Kind:** Latent bug class (backend).

**Identified:** 2026-12-26 (alkali-sulfate default change).

**Symptom.** `StandardKineticModel.cc:201,502` and `SaturatingRateModel.cc:135,343` replace a surface area below 1e-9 with `area = 1.0`. A phase whose remaining voxels are all buried has zero exposed area, so it is given a large one: Arcanite *starts* at 0.13-0.64 m2/100 g in four test pastes. The rate should be zero. The likely effects are unwanted dissolution requests and DC-depletion clamp warnings (78 for Arcanite in the fly-ash run on Standard); how much, if at all, it changes results has not been measured.

**Affects** Gypsum, Bassanite, Anhydrite and any phase set to Standard or Saturating Rate, late in their dissolution.

**Proposed fix.** Return zero rate when the phase has mass but no exposed area. The fallback also lets an absent phase precipitate from zero area, so keep that case separate. Check `PozzolanicModel.cc:280,615` too.

**FIXED (backend 6.0.4).** `KineticArea.h` (`kinetic_area::effectiveArea`, unit test `test_kinetic_area.cc`) returns 0 for a phase that has voxels but no exposed area, and the nominal area only for a phase with no voxels. `PozzolanicModel` never had the fallback. Also fixed: `Lattice::calcSurfaceArea(s)` added to the previous total instead of starting from zero (relative error about one voxel face per 100 g, 6e-5 to 6e-4).

**Measured (28 d).** Five pastes: DOR within 0.002, pH within 0.004, phase volume fractions within 0.002. Fly-ash paste with Arcanite on Standard, four seeds: DC-depletion clamps averaged 80 before and 33 after; the small-timestep stretches after 30 h (333-490 steps before, 3-599 after) are not gone. They come from one or two exposed voxels that are dissolved and then restored, and depend on the seed.

---

### Nominal area for a phase with no voxels: keep 1 m2/100 g until CNT replaces it

**Kind:** Model refinement (backend); waits on CNT.

**Identified:** 2026-12-26.

**Context.** `NOMINAL_AREA = 1.0` in `KineticArea.h` dates from `92e7efc` (2026-01-01), with no recorded rationale. It equals the surface of about 275 isolated voxels in a 50^3 box and 2,200 in a 100^3 box. It acts for one step only: `Lattice::changeMicrostructure` uses `ceil`, so any positive amount becomes a whole voxel, whose own area applies from then on.

**Measured.** Portlandite on Standard in the 50^3 fly-ash paste. With 1 m2 (and identically with 10) the first step is limited by available ions, not by the rate law: 67 voxels at once, and the solution swings to undersaturated (SI 0.51). With six voxel faces (0.00364) one voxel forms, at the same time (0.50 h), and the volume fraction at 1-24 h is closer to the Thermodynamic run (24 h: 0.0536 with 1 m2, 0.0551 with one voxel, 0.0559 Thermodynamic). Values 8 and 64 times smaller (standing in for 100^3 and 200^3 boxes) behave the same to 6 h.

**Decision (Jeff, 2026-12-26).** Keep 1 m2 per 100 g of initial solid. Neither value is well founded, but one voxel's area (`6 * oneFaceAreaPerHundredGramSolid_`) changes with the size of the system and 1 m2 does not. Remove the nominal area once classical nucleation works and is on for every kinetic phase that can precipitate.

---

### Old `test_*.py` scripts in the repository root write to the shipped seed database

**Kind:** Release hygiene.

**Identified:** 2026-12-26

Running pytest without naming `tests/` also collects the old scripts in the repository root. One of them (`test_materials_ui.py`) creates a "Test Portland Cement" material in `src/data/database/thames.db`, the seed database that ships with THAMES, and leaves it there. Set `testpaths = tests` for pytest, and delete the old scripts or move the useful ones to `tests/` with a temporary database.

### Sulfate attack and leaching: the clock runs backward with adaptive time steps

**Kind.** Latent bug class. Found 2026-12-27 (backend 6.0.7). Fix this before the charge error below.

**Symptom.** With adaptive time steps on (the default), simulated time jumps back when the attack begins: from 6.0 h to 0.068 h in a leaching run of the 100^3 cement paste, and then about 60 more times. Results after the attack begins are not usable.

**Cause.** In the attack branch of `Controller::doCycle` (`Controller.cc:1545`) the next time is `time_[i - 1]`, from the list made at the start of the run. Adaptive steps do not follow that list, so the position `i` points to a much earlier time. With adaptive steps off, the clock ran correctly up to the attack; the attack itself was not reached in the time allowed.

**Fix tried in a scratch copy.** Step from `lastGoodTime_`, limited by the kinetic time step, the next output time and `endAttackTime_`, and stop at `endAttackTime_`. Three short runs then kept a correct clock, and a sulfate attack run finished. A GEMS failure during the attack still ends the run, because that branch does not retry with a smaller step.

**Reach.** The interface always writes simulation type 2 (hydration), so only a hand-edited `input.in` (type 3 or 4) is affected.

**Warning in place.** The backend prints a warning for types 3 and 4 and records it in `run_metadata.json` (`run.warning`). When this fault and the charge error below are both fixed, remove it from `thames.cc`, and update the alpha-5 Known Limitation and User Manual section 6.3.

---

### Sulfate attack and leaching: solutions are reset without balancing the charge

**Kind.** Latent bug class. Found 2026-12-27 while fixing fixed concentrations (backend 6.0.7).

**Where.** The attack branch of `ChemicalSystem::setElectrolyteComposition` sets each attack species to its concentration every cycle, before and after the main solve, and does not balance the charge this adds. GEMS makes up the charge with HS-, O2@ or OH-.

**Measured (scratch copy with the clock corrected; attacks of 2.4 h on a young cement paste).** "Balanced" means `balanceFixedReset` applied to the attack species, and no reset before the solve.

| Run | Current | Balanced |
|---|---|---|
| Sulfate attack, 0.1 M Na2SO4: HS- after 2.4 h | 0.06 M | 3e-5 M |
| Same: K+ | stays at 0.6 M | falls to 0.08 M |
| Leaching, same solution: HS- after 2.4 h | 0.05 M | 3e-5 M |
| Leaching, nearly pure water, start of attack | O2@ 0.02 M, OH- about 1e-12 M | no O2@, OH- 0.03 M |

The solids differed little in this short time: with 0.1 M Na2SO4 leaching, ettr-AlFe went from 5.03 to 5.12 vol% when balanced and did not grow otherwise. Not tested: mature pastes, long exposures.

**Fix.** Make `balanceFixedReset` general and call it from the attack branch; drop the reset before the solve.

**Also decide.** Kinetic reactions stop when the attack begins, by design, so a paste cannot hydrate during an attack.

---

### Quartz, mullite and fly ash glasses can grow from solution

**Kind.** Latent bug class. Found 2026-12-28 (backend 6.0.8) while redesigning how kinetic phases exchange elements with the solution.

**Symptom.** The Pozzolanic model lets a phase grow whenever its saturation index is above 1 (`PozzolanicModel.cc:349-388`). In a fly ash cement paste (cem151-fa-1, saturated, 25 C) the saturation index of quartz reached 4.07 at 0.22 h, and that of CA2S(am) reached 7.3 at 2.6 h. Both phases grew: quartz from 0.2472 to 0.2480 vol%, and CA2S(am) from 0.7416 to 0.7456 vol%.

**Why it is wrong.** Quartz barely precipitates at room temperature, and a glass cannot form again from solution. The amounts are small here, but nothing limits them in pastes that stay supersaturated longer.

**Proposed fix.** Let these phases dissolve but never grow: a rate of zero when the saturation index is 1 or more. Check silica fume at the same time, because it uses the same model. Fly ash results will change slightly. Best done together with the Pozzolanic rate law entry above ("Pozzolanic glass rate law: user constants barely matter").

**Related.** Until 6.0.8 the impurities in `impurity_data` were also taken up when a phase grew, and the MgO came out of periclase. Fixed in 6.0.9: `impurity_data` describes the original powder only (Jeff, 2026-12-28).

---

### Partition coefficients (Rd) are ignored by the backend

**Kind.** Latent bug class, and a design decision. Found 2026-12-28 (backend 6.0.8).

**Symptom.** The interface writes `Rd` partition coefficients to `simparams.json` (CSHQ: K 0.42, Na 0.42), and the C-S-H dialog (`csh_config_dialog.py`) and the phase dialog (`phase_config_dialog.py`) let the user edit them. The backend never reads them, so changing them has no effect and gives no warning.

**Cause.** The code that reads and stores `Rd` is commented out (`ChemicalSystem.cc:1415-1429` and `:1957-1976`). Submodule commit `590df15` (2025-05-13) did this; its message does not mention it.

**What happens instead.** C-S-H takes up alkalis through the KSiOH and NaSiOH end members of the CSHQ solid solution, which GEMS solves. No other phase takes up impurities by partitioning.

**Rule to follow (Jeff, 2026-12-28).** Keep initial impurities and impurity uptake separate for every phase. `impurity_data` describes the original powder only. Uptake during growth is set by partition coefficients, and a phase without them takes up no impurities.

**Decided (Jeff, 2026-12-28).**
- Remove the K and Na `Rd` values from the CSHQ entry. They date from when the thermodynamic database had no alkali end members for C-S-H; KSiOH and NaSiOH now do this, and using both would count alkali uptake twice.
- Keep `Rd` in the code. It could still be useful for other precipitating phases.

**Still open.**
- Whether to use `Rd` in CSHQ for aluminate uptake.
- For any phase that uses `Rd`: how to take the element out of the solution consistently with the GEMS solve, and how to give it back when the phase dissolves.

**Until the backend reads `Rd`.** Do not offer `Rd` fields in the two dialogs without saying that they have no effect.

---

### Saturating Rate model runs 3600 times too slowly: seconds used as hours — FIXED 2026-12-30 (backend 6.0.11)

**Fixed.** The constant is converted to per hour when it is read. The same review found two more unit errors, both in options that no default phase uses:

- **Per hour used as per second.** The Standard and Pozzolanic models passed their constants per hour to the shell-diffusion factor and to the JMAK growth velocity, which need them per second. Both were 3600 times too high.
- **Shell concentration.** All three models gave the shell factor concentrations in mol per kg of water, but it needs mol/m3. The Damkohler number Da came out 1000 times too large, so the shell slowed reactions far too much. This affects the 40 % shell slowdown reported in Session 57.

**What the repeated runs show** (alite with the Session 57 inputs):

- **The Garrault and Nonat comparison did not test the alite rate.** At 22 mM Ca, dissolved Si is 0.031 mM with the old rate and with one 3600 times faster. C-S-H, in equilibrium with the solution, sets it.
- **Alite paste, w/c 0.45, no shell:** alite reacted at 14 h goes from 0.4 % to 96 %, and the run stops there because no space is left. It now starts too fast, because C-S-H forms without delay.
- **The 11 mM Ca run cannot be used with the corrected rate.** The input is a paste with w/c 0.45, not a dilute suspension. Fixed concentrations are applied once per step, and the solution drifts far from them in between.

**Still to do:** repeat the portlandite runs (S52), and set up the Garrault experiment as a dilute suspension.

Original entry below.

**Kind.** Latent bug class. Found 2026-12-28, present since the model was added (S52, `0754968`). No default phase uses this model.

**The bug.** `rateConstant` is documented in mol/m2/s (`SaturatingRateParameters.h:14`, `docs/SATURATING_RATE.md:111`). `KineticController::parseSaturatingRateSubBlock` stores it unchanged, and `SaturatingRateModel::calculateKineticStep` multiplies the rate by the time step in hours. The Standard model converts its constant when it is read (`dissolutionRateConst *= S_PER_H`). `getGrowthVelocity`, used by JMAK, correctly treats the same constant as per second, so the two uses of it disagree.

**Evidence.** With `rateConstant` 1e-6 mol/m2/s, calcite in a sealed limestone paste does not dissolve noticeably in 28 d. The Standard model at 2e-7 mol/m2/s dissolves over a third of it.

**Results to check again after a fix.** Every run with this model: portlandite (S52), pure alite (S55-S57), and the comparison with Garrault and Nonat (S57). Their agreement with experiment was obtained with rates 3600 times lower than intended.

**Fix.** Convert when the block is read, as for the Standard model, and divide by 3600 where JMAK needs m/s. Then repeat the runs above.

---

### JMAK nucleation: the uptake cap, not the nucleation rate, sets how much forms

**Kind.** Latent bug class, for the CNT/JMAK work. No production phase nucleates yet. Found 2026-12-28 (backend 6.0.9 in development).

- **Requests are far too large.** In a 100^3 paste with nucleating portlandite, JMAK asks for about 2 x 10^9 voxels per step. The cap `MAX_KINETIC_UPTAKE` (0.5, chosen by judgment) then decides the amount: portlandite at 4 h is 1.02, 1.22 and 1.48 vol% for 0.25, 0.5 and 0.9.
- **Carbonation test crawls.** Portlandite now converts to calcite by about 0.03 h (before 6.0.9 it stalled at 7 calcite voxels), and then the time step stays tiny.
- **Classical nucleation:** voxels cut by the cap are not carried over to later steps. JMAK does try again.

---

### MgO released by clinker becomes periclase when periclase is kinetic

**Kind.** Latent bug class. Found 2026-12-28.

Clinker MgO is released into the Periclase component (`impurityDCID_[2]` in `KineticController.cc`). If periclase has a kinetic model, the released MgO stays there as solid periclase: in cement 168 paste it grew from 1.41 to 1.66 vol% in 28 d. **Proposed fix.** Release the MgO to the solution.

---

### Hydration page: "Load from previous" list looks unordered because it shows no dates — FIXED 2026-12-30

**Fixed.** Each name now has its creation date beside it, newest first. The date comes from the database, or from the configuration file for a run without a record. The blocked selection handler is fixed too. Original entry below.

**Kind.** Release hygiene (user experience, alpha.5). Reported by Jeff 2026-12-30.

**Symptom.** The list of previous hydration operations seems to be in no rational order. Jeff wants descending creation date or alphabetical by name.

**Cause.** The list is already newest first: `_refresh_load_operation_list` (`thames_hydration_panel.py:1844`) sorts by the time the configuration file was last modified. In Jeff's 80 operations that matches the creation times in the database. But the list shows only names, so the order cannot be seen, and sweeps run in parallel (`m04`, `m03`, `m02`, `m05`, `m01`) look shuffled. The microstructure list on the same page is alphabetical, which adds to the confusion.

**Proposed fix.** Keep newest first and show the creation date beside each name, for example `HY-w32LS-610    2026-12-30 10:08`. Alternative: alphabetical, to match the microstructure list. Take the date from the database, since copying an operation folder can change file times; use the file time for an operation with no database record.

**Fix at the same time.** If the operations folder does not exist, the function returns while the selection handler is still blocked, so later choices in the list would do nothing.

---

### Shell diffusion has no effect on glass

**Kind.** Research direction, with the Pozzolanic glass rate law. Found 2027-01-01 (backend 6.0.12).

**Problem.** The shell correction limits the ion's concentration at the surface to C_eq, which it gets from the phase's saturation index as if only that ion could rise. For CA2S(am) the index falls to about 1e-15, so C_eq is up to 1e14 mol/m3 and diffusion never limits the rate. With D_eff 1e-16 m2/s, 1000 times lower than for alite, the glass reacted at almost the same rate as without a shell.

**Proposed fix.** Limit C_eq to the concentration at which portlandite or C-S-H would precipitate under the shell. Not tested. The surface rate of glass also needs fixing first (see "Pozzolanic glass rate law").

---

### Eleven UI tests fail on `main`

**Kind.** Release hygiene (alpha.5). Found 2027-01-01, in addition to the 3 already known in `tests/test_hydration_products_service.py`.

- `tests/test_kinetic_defaults_service.py`: 4 tests (hemihydrate and sulfate names)
- `tests/test_hydration_integration.py`: 4 tests
- `tests/test_simparams_service.py`: `test_thamesname_mapping`
- `tests/test_hydration_ui_components.py`: `test_suggested_products_for_slag` and `test_all_products_have_gems_name_match`

They fail the same way before and after backend 6.0.12. Check each one: it may be outdated, or it may show a real fault.

---

### Delete old interface code that nothing opens

**Kind.** Release hygiene. Found 2027-01-01 while removing the controls that did nothing.

These files come from VCCTL and no page or menu opens them. Check each one before deleting it.

- `windows/panels/`: `hydration_panel.py`, `aggregate_panel.py`, `microstructure_panel.py`, `file_management_panel.py`
- `windows/dialogs/file_operations_dialog.py` and `services/file_operations_service.py`. Import Data used the dialog; now only `file_management_panel.py` and `utils/integration_tests.py` use them.
- `main_window.py`: `_initialize_complex_widgets`, `_create_placeholder_tabs`, `_create_microstructure_tab`, `_create_file_management_tab`
- `widgets/file_browser.py`, `carbon_icon_browser.py`, `microstructure_phases_editor.py`, `utils/operation_handlers.py`, and the `.vcctl_backup`, `.vcctl_original` and `.backup_save_removal` copies

---

### Mix Design: "Scale to 1 kg binder" button

**Kind.** Interface improvement, not a fix. Asked for by Jeff 2027-01-01, after the Normalize button, which did nothing, was removed. Not for alpha.5.

**What it would do.** Multiply every mass in the mix by the same factor, so that the powder components sum to 1 kg. For example, 3 kg cement + 1 kg fly ash + 1.6 kg water becomes 0.75 + 0.25 + 0.40. The replacement levels and the w/b ratio can then be read directly, and mixes are easier to compare.

**Points to get right.**

- Scale the water and both aggregate masses by the same factor as the powders. The proportions, and so the simulation, must not change.
- While the masses are being set, switch off the automatic water and w/b calculation (`auto_calculate_enabled` in `mix_design_panel.py`), so that it does not change the water partway through.
- The mass fields hold a fixed number of decimals, so scaling rounds small components. Check that a component of a few tenths of a percent keeps its fraction.
- Do nothing, and say why, when the powder mass is zero.

---

### Mass fractions are used as volume fractions when a microstructure is made

**Kind.** Latent bug class. Found 2027-01-01 while testing Add from Material. From reading the code and from one generated paste; the effect on hydration results has not been measured.

`micgen_input_service.py` uses each phase's **mass** fraction in its material as if it were the **volume** fraction, in two places:

- `_aggregate_phases_by_name`: phase volume = material volume x phase mass fraction. This sets the volume of every phase in a material with more than one phase. Light phases get too little. Gypsum (2.3 g/cm3) in a cement of 3.15 would get only about 73 % of its proper volume, and so of its mass, which would leave the paste short of sulfate.
- `_get_clinker_phase_fractions`: the clinker proportions for the DISTRIB step (`micgen.c` about line 4861). With GEMS densities, ferrite is about 19 % too high (relative) in cement133, belite 6 % too high, aluminate 4 % too low.

**Fix.** Use volume = mass fraction x material density / phase density, with densities from the GEMS database. This changes every multi-phase material's microstructure, and so its hydration results, including sulfate-dependent ones. Measure the effect on one or two standard pastes first, and state the change in the release notes.

---

### Allow a cement and separate clinker phases in the same mix

**Kind.** Improvement. Found 2027-01-01. Create Mix refuses this combination now.

micgen's DISTRIB step divides **every** alite voxel in the paste into the clinker phases, and counts all voxels of the other clinker phases, so pure alite or belite particles beside a cement would be changed too. Allowing it means telling the two kinds of particle apart, for example by giving the separate ones temporary phase IDs until DISTRIB has finished.

---

### A hydration run that fails at startup does not say why

**Kind.** Latent bug class. Found 2027-01-01 when the CaSiMix hydration failed.

If the backend stops while it is building the lattice, or with an out-of-range array access or a data error, the Operations page shows only "Process exited with code 1". The reason is in `<operation>_stderr.log`, but `run_metadata.json` stays at `in_progress`. In `thames.cc`, the `EOBException` and `DataException` handlers (about lines 368 and 798) print the error without calling `runmeta::finalize`, as the GEMS handler does.

**Fix.** Call `runmeta::finalize(1, ...)` with the exception's details in those handlers (backend change, so a new backend version). The UI then shows the reason without further changes.
