# Session 94 (Dec 9, 2026): alpha-4.7 — backend 6.0.3, UI items 1–10, mac side of the release

Goal (from the 2026-12-09 handoff): fix the two backend bugs found in the Ep 12 dry run, plus the alpha.4.7 UI items, and ship alpha-4.7 so Jeff can record Ep 12.

## Backend 6.0.3 (submodule `1f985de`, pushed; not yet tagged)

- **Capillary percolation on water-filled pores only** (`Lattice::assessCapillaryPercolation`). It counted VOID + ELECTROLYTE. In sealed curing the emptied voxels form one permanent cluster (no product grows into VOID), so sealed pastes never depercolated and 0.45 sealed re-percolated at ~472 h. `Percolation.h` and `test_percolation.cc` comments updated.
- **Imbibed-water counter commits on acceptance.** `cumulativeWaterImbibed_` was incremented on every `calculateState` call, including lattice retries (`Controller.cc:1767` loop, which restores `DCMoles_` from `iniLattice` and recalls) and GEMS retries. Now `waterImbibedTrial_` (assigned per call, reset at entry) + `waterImbibedCommitted_`, committed by `commitWaterImbibed()` next to `commitCSHEnvelope()` (`Controller.cc:1222`, top of the next iteration); the getter returns committed + trial because `writeShrinkage` runs before the commit.
- **Acceptance** (four Ep 12 MyPaste runs, 90 d, re-run from the sandbox `input.in`): exit 0, cycle counts identical, DOR max diff 0; only Shrinkage (saturated) or Percolation + SettingTimes (sealed) CSVs differ.

| Run | Depercolation old → new | Chem. shrinkage 90 d (mL/g) old → new | per unit DOR |
|---|---|---|---|
| 0.32 saturated | 13.15 h | 0.0591 → 0.0514 | 0.0676 |
| 0.32 sealed | never → 13.17 h | 0.0515 | 0.0678 |
| 0.45 saturated | 35.86 h | 0.0826 → 0.0563 | 0.0663 |
| 0.45 sealed | never → 31.82 h | 0.0562 | 0.0662 |

## UI (super-repo `12f53365`, `70674c24`, pushed)

1. `C3(AF)S0.84H` → "Siliceous hydrogarnet (Al-Fe)", Aluminate hydrates; stays on Pozzolanic list; default affinity Ferrite 0° (was Alite/Belite 30°) — Jeff's decisions. Changes fly-ash results slightly.
2. Pencil kinetics leak: `kinetic_configurations` was never cleared. Microstructure change resets to defaults; Load from previous uses `replace_kinetic_configurations`; `_loading_operation` flag stops the microstructure restore (which fires after the config load) from resetting. Jeff-tested.
3. Adaptive dt units saved (`dt_initial_unit`, `dt_max_unit`) and restored unit-first (the unit handler resets the value). Jeff: fields persist until changed or a run with different values is loaded — wanted.
4. Materials: "Estimate from PSD" SSA (6000/SG · Σ w/d, d in µm) + m²/kg label. **Jeff's correction:** Blaine is usually *lower* than the sphere estimate (air permeability through a powder bed), not 1.5–2× higher; tooltip and notes fixed.
5. PSD panel re-synced to the combo on `map` (DEFERRED entry LANDED).
6. Data Plots: fixed color slot per variable for the viewer lifetime; qualitative maps indexed by slot.
7. Solution Chemistry: "Total X" columns from the run's DCH `<A>` matrix (`utils/solution_element_totals.py`); works for old runs; charge balance ≤5e-6 mol/kg; "Nit" shown as N.
10. **Page-wide tooltips** (raised this session): `ui/accessibility_manager.py` set each page's description as a tooltip on the whole panel; GTK shows an ancestor's tooltip wherever a child has none. No tooltips on containers now. Also `utils/tooltip_tightening.py` (label/check/radio tooltips only over natural size + 6 px), applied to all panels from `main_window.py`. My first attempt addressed only the second cause and did not fix Jeff's symptom. Jeff-tested.

Version 1.0.0-alpha.4.7 (`app_info.py`, `.iss`, spec CFBundle). `release-notes-alpha-4.7.md` Jeff-edited (fix 2 wording corrected: retries come from GEMS failures *and* lattice placement retries — these runs had zero GEMS failures).

## Release state

- Draft prerelease `v1.0.0-alpha.4.7` (address it by tag name in `gh`; `--target` needs a branch or full SHA) with mac zip 673,986,299 bytes, sha256 `506c85cc…`; bundle checked (backend 6.0.3 `1f985ded`, byte-identical outputs to the dev binary on 0.45 sealed; new modules in PYZ). Installed in `~/Applications` (replaced 4.5; 4.6 was never installed).
- `known-limitations-from-alpha-4.7.md` (repo root, untracked): block for the alpha-4 … 4.6 pages; Jeff reviewed and approved. Date placeholder 2026-12-XX → publish date.
- Windows build in progress (Jeff).

## Next

1. Windows: finish build, smoke test (About 4.7, a short hydration, no page-wide tooltip), copy installer to the Mac.
2. Mac: upload installer, fill its size in the notes, publish, tag backend `v6.0.3` at `1f985de`, append the KL block to the alpha-4 … 4.6 pages.
3. Jeff re-runs the four Ep 12 pastes in 4.7 and records Ep 12.

## Left uncommitted on purpose

`config/config.yml`, `config/preferences.yml` (local state), Jeff's gel-densification docs, `known-limitations-from-alpha-4.7.md`.

## Continued 2026-12-10: alpha-4.7 PUBLISHED

- Pre-session sync on the Mac (backup branch `backup-before-sync-20261210-135719`; pulled Jeff's Windows commit `cb0664b9` with `--autostash` to keep the local config edits; submodule unchanged at `1f985de`).
- Windows installer `THAMES-1.0.0-alpha.4.7-win64-setup.exe` (623,602,302 bytes, sha256 `28b11880…`) uploaded; draft body refreshed from `release-notes-alpha-4.7.md`.
- **Published 2026-12-10T19:59Z** as a prerelease: https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.4.7 (tag at `cb0664b9`).
- Backend tagged `v6.0.3` (annotated) at `1f985de` and pushed.
- Known Limitations block (dated 2026-12-10) appended before "### Crash Diagnostics" on the alpha-4, 4.1, 4.2, 4.3, 4.4, 4.5 and 4.6 pages; each verified (block once, still a published prerelease). The draft file `known-limitations-from-alpha-4.7.md` was then deleted.
- Jeff's gel-densification explainer (`.tex/.pdf`, figures, figure script) moved to `~/Teaching/Tutorials/Powers-Brownyard/`. `docs/gel_meniscus_code_map.{md,pdf}` stays (working reference for the pore-physics thread).
- New alpha.5 item from the Windows smoke test (in `docs/UI-Issues.md`): Hydration microstructure list goes stale until refresh.

**Next:** Jeff re-runs the four Ep 12 pastes in 4.7 and records Ep 12. Still uncommitted on purpose: `config/config.yml`, `config/preferences.yml`, `docs/gel_meniscus_code_map.*`.
