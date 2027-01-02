# THAMES Project - Claude Context

## Project Overview

THAMES is a GTK-based application for advanced cement hydration simulation, using the THAMES-Hydration C++ simulator. Based on VCCTL v10.0.0; hydration engine is THAMES-Hydration (C++). Started November 2025.

## Key Differences from VCCTL

- **Hydration Simulator**: VCCTL uses disrealnew.c (C); THAMES uses THAMES-Hydration (C++)
- **Materials**: VCCTL uses per-type tables; THAMES uses a unified `material` table with tag-based classification and GEMS phase composition
- **Thermodynamics**: THAMES integrates GEMS3K (100 phases, 198 DCs, 277-353K temperature range)

## Repo layout (critical)

- `backend/thames-hydration/` is a **git submodule** (`github.com/jwbullard/THAMES-Hydration.git`). All active C++ hydration work lives here. Workflow: edit in submodule, push submodule first, then commit the pointer bump in the super-repo.
- `backend/src/` at the top level (NOT a submodule) is legacy VCCTL C — different subsystem.
- `src/app/` is the Python/GTK UI.

---

## Development History (compressed)

### Sessions 1-32 (Nov 2025 – Feb 2026): Foundation → Alpha groundwork
Repo setup + GEMS3K integration + tag-based materials architecture (S1-2). DB schema, VCCTL cement migration, PSD system, clinker fraction editor (S3-5). Phase ID mapping (0=VOID, 1=ELECTROLYTE, 2-7=Clinker, 8=AGGREGATE, 9+=Other), MicgenInputService (S6-7). Phase color service, Results Viewer (S8). Hydration Panel UI + kinetic editors (S9-10). Progress tracking, kinetic prefs, multi-select plots (S11-12). Elastic moduli UI, `bin/` standardization (S13-14). Unified voxel ordering X-fastest (S15). Multi-temperature GEMS DB 277-353K, 82 hydration products (S16). Elastic viz + 3D axes + Homebrew pinning (S17-18). Windows dev env (MSYS2 Python 3.12, PyGObject) + Unicode fixes (S19). Windows C++ build, ImageMagick→libpng, particle shapes (S20). Clang on Windows, `long int`→`long long int`, LFS (S21). W/B up to 10000 (S22). Adaptive time stepping: AdaptiveTimeController class, GEMS convergence accessors, kinetics-based initial dt, model-aware params, unified defaults (dt_initial=0.001h, dt_max=4h, growth=1.5), IC depletion recovery, exit_status.json + UI alerts (S23-30). User Manual + screenshots + config UI (S31-32).

### Sessions 33-40 (Mar-Apr 2026): Windows crash debug, feature polish
S33: micgen Windows stack overflow (stack-allocated 1.7 MB `line[]` → `static`); `-Wl,--stack,8388608`. **Windows working dir must be `C:\Users\jwbullard\Desktop\foo\THAMES`, NOT `C:\Users\jwbullard\THAMES`.** S34: suppressed_phases feature (UI unchecked → simparams.json → `addSuppressedDC` → `initDCUpperLimit` skips). S35: fixed `time_[]` overwrite with cycle times using `initialLastTime` (3 locations); macOS ad-hoc codesign in CMakeLists. S36: `time_[lastGoodI]` bounds check; kinetics floor `stepTimeTHR_=1e-5 h`; false FINAL-TIME termination requires `initialLastTime - lastGoodTime_ < 1e-6`. S37: `MAX_LATTICE_RETRIES=50`; UI polling race fix; 5 glass phases needed `(am)` suffix (C2AS, CA2S, CAS, CAS2, K6A2S). S38: **critical** — GEMS-failure recovery path bypassed kinetics timestep constraint; fix: apply `computeKineticsBasedMaxTimestep` on failure path. S39: `build-windows.sh`/`build-macos.sh`; micgen `numchunk=total/100` divide-by-zero for <100 particles; Load Operation feature. S40: 5 more VCCTL materials migrated; VCCTL removal from Materials Panel; aggregate.tar.gz (185 MB) copied; `build-macos.sh` linker race fix.

### Sessions 41-45 (Apr-May 2026): Alpha packaging + cross-platform release
S41: **Concelas** Python port (multi-scale concrete moduli from VCCTL `elastic.c:2942-3559`) → `concelas_service.py` + `concelas_runner.py`; post-completion hook after `thames -s 5`. Effective Moduli Viewer (Binder / Concrete / ITZ). Stop/cancel persistence bug fix (DB write on both paths + startup reconciliation). Help menu overhaul: `documentation_viewer.py` renders `docs/USER_MANUAL.md` to HTML via python-markdown. About dialog `&` escape. **Version `1.0.0-alpha.1`**; tag `v1.0.0-alpha.1`. `docs/ALPHA_RELEASE_PREPARATION.md` created. `docs/POST_ALPHA_TODOS.md` seeded. S42: Windows smoke test → Mix Design aggregate gating, Elastic Moduli defensive lock when no aggregate, hydration pencil-icon single-click handler, spec-file VCCTL-legacy path cleanup, Inno Setup script at `installer/thames-windows.iss`, PyInstaller GI hook needs `PATH="/c/msys64/mingw64/bin:$PATH"`, Python `zipfile` (not `tar -a -cf`), LICENSE→LICENSE.md, README rewrite. Distribution artifacts built for `v1.0.0-alpha.2`. S43: second cleanup pass — 5 partial-VCCTL cements deleted, `cement16XXX`→`clinker16XXX` rename (11 materials), SG recalc from GEMS `thames-dch.dat` (32 of 37 updated), ma157 clinker-extension backfill, `_copy_clinker_extension_data` rewritten as raw SQL, Materials Panel checkbox toggle handler + cursor preservation, per-panel info-icon anchors, `POZZOLANIC_DEFAULTS['Aggregate']` at 1e-12 mol/m²/s, app icon swap, operations wipe pre-release. S44: **Sandbox validation** found 3 crash bugs — Bug 1 empty seed DB (created `src/data/database/thames.db` 2.8 MB); Bug 2 heap corruption from BG-thread GTK calls (deleted 4 orphan statements in `_update_operation_in_database`; added `src/app/utils/thread_safety.py::assert_main_thread`); Bug 3 aggregate shape combos not refreshed post-tarball-extraction. Permanent diagnostic infra: `faulthandler` to `%LOCALAPPDATA%\THAMES\logs\thames-crash.log`, FileHandler for `thames.log`. Sandbox 3D viewer needs GPU → documented, not fixed. S45: **first public cross-platform release** — `thames-windows.spec` IS_MACOS branch fixed (VCCTL legacy executable paths → `bin/thames`, `bin/micgen`, `bin/libpng16.16.dylib`); Homebrew libpng bundling into `.app` with `install_name_tool`; **harfbuzz crisis** — replace PIL's minimal `libharfbuzz.0.dylib` with Homebrew's for CoreText support (permanent post-BUNDLE block in spec); `src/app/resources/icon.icns` created; `thames-macos.spec` deleted (canonical is `thames-windows.spec`). `dist/THAMES-1.0.0-alpha.2-macOS.zip` via `ditto -c -k --keepParent --rsrc`. Release URL: https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.2.

### Sessions 46-49 (May-Jun 2026): Diagnostics, bug hunt, brainstorms
S46 (May 11-12): 3D viewer color-button silent crash (dev mode only) — GLib abort from missing `org.gtk.Settings.ColorChooser` schema in Ghostty's XDG_DATA_DIRS; fixed in `src/main.py` (dev mode + macOS → set `GSETTINGS_SCHEMA_DIR`). Bundled `.app` unaffected. Kinetic-editor save bug: Hydration panel's kinetic dialog never persisted to `kinetic_defaults.json` (Preferences did); fix in `thames_hydration_panel.py::_on_configure_kinetics` calls `set_user_default` in both OK branches. **Cement+silica-fume cycle-11 stall** diagnosed as GEMS-degenerate landscape oscillation; workaround `Portlandite→Thermodynamic` cleared it. See `docs/session46_summary.md`. S47 (Jun 4): Mix Design 32³ silent-failure — stale legacy `system_size: int = Field(ge=50, le=500)` in `src/app/models/mix_design.py` while per-axis fields allow `ge=25`; fixed to `ge=25, le=400`. Silent-failure UX added to POST_ALPHA_TODOS. `release-notes-alpha-3.md` workflow started; amended published alpha-2 release notes via `gh release edit`. ThamesRender scoped as separate project at `~/Code/ThamesRender/`. S48 (Jun 7): THAMES architecture triangle SVG (dark + light) for slides — `docs/scripts/build_triangle_svgs.py`. Affinity Designer quirks baked into builder: tspan superscripts broken → use matplotlib PNG; CSS `font-family` ignored → inline attribute per `<text>`; CSS `fill` unreliable → inline `fill=`. S49 (Jun 12): Transport-controlled kinetics brainstorm — the well-mixed-electrolyte compromise. Full verbatim conversation `docs/transport_kinetics_brainstorm.md`. Recommended sequence (endorsed): trap detector (later abandoned — wmc mechanism already handles it), per-phase shell δ + series resistance, effective-area sanity check, HydratiCA as validation oracle.

### Session 50 (Jul 20): Classical Nucleation Theory design + Python prototype
New multi-session thread targeting `StandardKineticModel` and `PozzolanicModel` (PK excluded — Avrami-Cottrell absorbs nucleation). Committed 8-step plan and calibrated portlandite defaults (γ=0.044 J/m², A₀=1e30 /(m³·s), θ=180° homogeneous, V_m=33.08 cm³/mol from CemData18). Prototype at `~/Research/THAMES-Tests-2026/Scripts/NucleationCNT-Prototype.ipynb`. Design decisions: anonymous scalar accumulator per phase + batched simultaneous placement; NOT per-voxel fractional occupancy; uniform-random placement over electrolyte for portlandite; **CNT drives adaptive dt (Option C, shrink-and-retry, NOT silent cap)**; every parameter as `{value, range, provenance}` JSON. Full narrative: `docs/session50_summary.md`.

### Sessions 51-54 (Jul 23-28): CNT integration → SaturatingRateModel → JMAK
**S51** (submodule `53e0ee2`): CNT rate calc + placement + adaptive-dt cap in Standard + Pozzolanic; four virtuals `computeNucleationVoxels/hasNucleation/accumulateNucleation/drainNucleationInteger`. CNT-off byte-parity preserved. **S52** (submodule `0754968`): `SaturatingRateModel` — Bullard 2015 CCR Eq. 2 / Han 2025 CEJ Eq. 7. `r = k(1 − exp[−(−B ln Ω)^n])` saturates at k. Asymmetric dissolution/precipitation blocks. Portlandite calibration k=4.05e-4, B=0.74, n=1.9. `docs/SATURATING_RATE.md`. **S53** (submodule `7f7c6d8`): CNT scaling fix — two independent bugs. (A) CNT placement used physical `vVoxel/vMolar` for moles but THAMES stores DCMoles/microPhaseMass/scaledMass in a **per-100-g-solid normalized frame** (`Lattice::normalizePhaseMasses`) — off by ~10⁷×. (B) `ChemicalSystem::calculateState` skips `GEMPhaseVolume→microPhaseVolume` fill for kinetic phases; CNT-only zero-mass phases had stale `microPhaseVolume_=0`, causing all placed voxels to dissolve same cycle. Plus PozzolanicModel throw-to-DOR-zero guard for `initScaledMass_=0`. **S54** (submodules `22c65a7`, `9a2d2a9`, `d743756`, `9c3cc3c`): pivot to **JMAK-per-voxel** as the correct sub-voxel model. Pure-math free functions in `namespace jmak` (`src/thameslib/JMAKGrowth.{h,cc}`); Cohort→Generation rename; `getNucleationRate(S)` + `getGrowthVelocity(S)` virtuals added to `KineticModel` with defaults 0; overrides in Standard/Pozzolanic/SaturatingRate. `JMAKParameters` optional in `KineticData` (n ∈ [2.5, 4], α default 4π/3). Per-phase JMAK state in `KineticController`. Dispatched from CNT block: `if (jmakEnabled_) updateJMAKPhase() else classical`. Backward compatible. `docs/jmak_moment_decomposition.tex` derives moment identity for time-varying J and G. All gates pass. **Not yet turned on for any production phase.**

### Session 55 (Jul 29-30): Mass-balance fix, transport-kinetics 3-phase plan, pure-alite validation
Three-headed session. Full narrative: `docs/session55_summary.md`.

- **Mass-balance fix** (submodule `94bd4b0`, super-repo `f1d2609b`). Symptom: HEN carbonation produced 995,932 voxels of Calcite from 374 voxels of Portlandite (200× stoichiometric excess). Root cause: JMAK/CNT precipitation and Standard/SR dissolve+precipitate paths wrote only to `DCMoles_[solid]` and locked GEMS via `setDCLowerLimit/setDCUpperLimit`; the aqueous IC counterpart was never adjusted, so GEMS "reconciled" by inflating bulk composition ("phantom Ca"). Fix in `KineticController`: (1) `solidICAvailabilityScale(DCId, moles_wanted)` dry-cap in [0,1]; (2) `commitSolidICTransfer(DCId, delta)` atomic aqueous↔solid transfer with H⁺/OH⁻ charge compensation; (3) every kinetic path routed through it with fail-loud overdraft. **Session-46 silica-fume cycle-11 oscillation is fully resolved by mass balance alone** — SI(Portlandite) bounded ~1% around 1.0. Session-47 encapsulated-remnant NOT resolved (it's a shell-diffusion problem — trapped ettringite has `wmc_ > 0` because surrounding C4AsH14 is porous, so it IS in `dissolutionSites_`).

- **Transport-kinetics 3-phase plan implemented end-to-end** (plan `~/.claude/plans/effervescent-forging-diffie.md`, submodule commits `43dd74c`/`5fbb4b6`/`0185cf8`/`1bdf5d5`, super-repo pointer bumps `37142c57`/`2e4cdc20`/(none)/`863a579d`).
  - **Phase 1** (`43dd74c`): per-site shell thickness δ from lattice topology using **ball-centroid outward-normal method** (Bullard's suggestion, tunable `r` default 2.5 voxels). New `TransportStats.h/.cc` POD types + `aggregateShellDistribution` (equal-frequency K-bin histogram, default K=5) + `Lattice::estimateOutwardNormal`, `walkToElectrolyte`, `computeShellStats`. Unit tests `test_transport_stats` (6 groups).
  - **Phase 2** (`5fbb4b6`): optional `transport` sub-block in `kinetic_data` JSON with `{value, range, provenance}` pattern (matches nucleation). `TransportParameters.h`, `TransportCorrection.h/.cc` skeleton, `KineticController::parseTransportBlock`, `KineticData.h` optional, `ChemicalSystem::getDCIdOrMinusOne` for graceful DC lookup.
  - **Phase 3a** (`0185cf8`): `TransportCorrection.cc` fleshed out — `solveSurfaceConcentrationLinear` (closed form), `solveSurfaceConcentration` (Brent 60-iter, 1e-8 rel tol), `shellCorrectionFactor` (per-bin `Da = k·δ/(D_eff·C_eq)`, factor = `Σ siteFraction/(1+Da)` normalized; **zero-δ bins contribute 1.0** — no diffusion resistance when a site touches electrolyte directly). Unit tests `test_transport_correction` (8 groups).
  - **Phase 3b** (`1bdf5d5`): shell correction wired into `StandardKineticModel::calculateKineticStep` (line 214), `SaturatingRateModel::calculateKineticStep` (line 128), `PozzolanicModel::calculateKineticStep` (line 307) as `area *= shellCorr` gated on `transport_.has_value() && limitingDCId_ >= 0`.
  - Byte-parity preserved on CNT-off `HY-ccr152-ws45` 17/17 CSVs first 11 cycles when `transport` block absent.

- **Pure-alite paste test system** (Jeff built two 100³ microstructures: `AlitePaste-w45` w/c=0.45, `AliteSphere` single 50-voxel-Ø sphere). Alite as SaturatingRate with Han-2025 params (k=1.253e-4, B=0.0475, n=3.73, Ea=41570 J/mol, dissolvedUnits=4); CSHQ + Portlandite Thermodynamic. Shell variant adds transport block `D_eff=1e-13 m²/s` (Jeff-confirmed Ca²⁺ through mature C-S-H), `limitingDC="Ca+2"`. **First-launch bug**: **phase IDs must be contiguous 0..N-1**; I gave CSHQ id=9 and Portlandite id=10 → array-index crash. Renumbered 3 and 4.
  - **1-day results**: Alite DOR 23.46% (baseline) vs 23.50% (shell) — 139 voxels of 415,957 = 0.04 pp delta. Effectively no throttle. Two root causes: (1) **Geometric** — mean CSHQ shell thickness at 24 h ≈ 0.82 voxels; distribution dominated by δ=0 bins. Jeff's insight: "If the mean shell thickness is less than 1 voxel... there is basically no shell." (2) **Mathematical** — `C_eq = C_bulk / S^(1/stoich)` collapses for far-from-equilibrium phases (Alite S≈1e-14 → derived C_eq ≈ C_bulk × 1e14 → Da ≈ 1e-9 → factor ≈ 1). The physically-correct C_eq for the transport half-cell should come from a **reference sink phase** (Portlandite for Ca²⁺; ettringite/AFm for SO₄²⁻; calcite for CO₃²⁻), not from the reactant phase's own SI.
  - **28-day shell run** terminated at t=148 h (6.17 d) — all Electrolyte voxels consumed by product growth. Final Alite DOR 78.7%, CSHQ 70.9% vol frac, Portlandite 20.3% vol frac. Baseline-28d comparison: shell delta at 6.17 d = +281 Alite / −0.07 pp DOR — direction correct, magnitude still tiny (0.07% relative).

- **C3S ln K inconsistency between GEMS and SR calibration** (BLOCKER for further shell work). GEMS CemData18 gives **ln K = −24.4** for `C3S + 5 H₂O → 3 Ca²⁺ + H₄SiO₄ + 6 OH⁻`; Perry/Nicoleau/Nonat calibration gives **ln K = −50.7**. Δ = 26.3 (~11 orders of magnitude in K). PK masked this because it doesn't use SI; Standard/SR now expose it. Two fix paths: (1) rescale SR params to match GEMS's ln K, or (2) override G°(C3S) in DCH file (+65.2 kJ/mol) so ln K = −50.7. **Must resolve before pushing on C_eq design question.** Same audit needed on every other Standard/SR phase (Portlandite, ettringite, CSHQ products, gypsum, ...).

- **Priority-2 mass-balance rerun** (silica-fume Portland 200³ 28-d, `~/tmp/thames-mb-portland-sf15`) completed successfully — 25,030 cycles, dt_final=4.0h, only 4 IC depletion events (vs 20+ in first 4 min of Session-46's failing run). CSHQ 66.4% vol, Portlandite 5.2%, Sfume unreacted 5.1%. Confirms mass-balance fix works end-to-end.

### Session 56 (Jul 31, 2026): C3S ln K correction in DCH, calorimetry preserved
Single-focus session resolving S55's BLOCKER on C3S ln K. Also compressed CLAUDE.md at session start (89k → 22k chars). Full narrative: `docs/session56_summary.md`.

- **Analytical framing**: pure B/n rescaling of SR params (Jeff's initial preference — keep k as infinite-dilution measured) is mathematically incompatible with matching Bullard 2015 Figure 1 when ln K shifts by Δ ≠ 0. The SR law's `r = 0 at Ω = 1` anchors the zero-rate crossing at whatever K the database provides — no (B, n) choice can shift it. Approximate fit possible with n ≈ 9.8 (vs paper's 3.73), but the shape change is a numerical artifact with no physical interpretation.
- **DCH edit** (`src/data/gems/thames-dch.dat`, DC index 118, file line 682): uniform **−65,211.81 J/mol** offset applied to G°(C3S) at all 39 T grid points. ln K at 298.15 K now **−50.70** exactly (was −24.39). SI(C3S) throughout THAMES shifts by factor exp(26.3) ≈ 2.65e11. Only line 682 differs vs backup; CRLF line endings preserved; backup at `src/data/gems/thames-dch.dat.pre-c3s-lnK-fix-20260731` (gitignored). **Sign to remember**: G° decreases (mineral more stable) to make ln K more negative — got this wrong once in an explanatory paragraph; verified via direct computation.
- **Calorimetry preserved (unexpected)**: Jeff flagged that microcalorimetry validation needs accurate ΔH°_rxn. Direct check: paper ΔH°_rxn(H3SiO4⁻ form) = −137 kJ/mol vs GEMS translated (HSiO3⁻ form) = **−135.8 kJ/mol**. 1.2 kJ/mol discrepancy = within paper precision. Babushkin's H°(C3S) was already correct. The ln K discrepancy is a **reference-state offset in CemData18's G0/H0/S0 storage** (G0 and H0−T·S0 differ by +131 kJ/mol constant across species — a GEMS convention, not physical error). No H0 correction needed; calorimetric prediction dq/dt = ΔH°_rxn · dξ/dt now correct (uses G0 → SI → rate = corrected; uses H0 = Babushkin ≈ correct).
- **Portlandite K spot-check**: log Ksp = −5.2004 (GEMS) vs CemData18 target −5.20 (exact), Sipos 2006 −5.19, Duchesne & Reardon 1995 −5.29. ΔH°_rxn = −18.4 kJ/mol matches Sipos calorimetric ~-18. **No correction needed.** Hypothesis: Babushkin heritage issue is specific to anhydrous clinker phases (C3S, C2S, C3A, C4AF); aqueous-in-equilibrium phases (Portlandite, gypsum, ettringite) measured near ambient are fine.
- **JMAK-Portlandite sanity (running at session end)** at `~/tmp/thames-satrate-val/HY-ccr152-ws45-sat-portlandite-cnt/sanity-3h/`, finaltime = 3 d. At t=3.07 h, SI_Portlandite = 13.3 and **declining** (was 13.6 at 2.81 h). Prior 4b run (Jul 28) hit 1632 and climbing at same t. **Session-55 mass-balance fix has cured the SI runaway.** Will finish overnight; compare vs Session-46 ~14% Portlandite target at 24 h in Session 57.
- **Pure-C3S sanity v2** at `~/tmp/thames-pureC3S-sanity-v2/`: all product phases suppressed → Alite dissolves via SR into pool that accumulates ions. SI trajectory grew smoothly 3.6e-13 → 0.078 over 12 h, no overshoot, rate slowing asymptotically as Ω→1. Confirms corrected K produces physically sensible driving forces. First attempt (v1) blew up to Ω=505 in a single step because `dt_initial=0.0001 h` was silently ignored — v2 workaround: outtimes[0] = 1e-7 days forces tiny first cycle.
- **POST_ALPHA_TODOS additions (3)**: (1) audit remaining Standard/SR phases (C2S, C3A, C4AF, ettringite, gypsum, CSHQ end-members) for ln K discrepancies using the C3S procedure; (2) audit H0 for calorimetric ΔH°_rxn targets across same phase list; (3) `dt_initial` parameter is silently ignored by AdaptiveTimeController — first cycle sized by first outtime — workaround with tiny outtimes[0].
- **Discovery worth remembering**: at high Ca+Si concentrations most Si goes into the CaSiO3@ ion-pair complex, not free SiO2@ or HSiO3⁻. GEMS accounts for this properly. But "free silica" concentrations in Solution.csv can be misleading — sum all Si-bearing DCs (AlHSiO3+2, AlSiO5-3, CaSiO3@, MgSiO3@, HSiO3−, SiO2@, SiO3²⁻) for total aqueous Si.

### Session 57 (Aug 6, 2026): C3A ln K correction (Ye 2022), pure-alite rerun, Garrault validation
Continuation of ln K audit thread + deep validation work establishing pure-C3S semi-quantitative credibility. Full narrative: `docs/session57_summary.md`. Commit `e1128b48`.

- **JMAK-Portlandite sanity from S56 completed cleanly overnight**: 72 h in 6227 cycles, SI(Port) peaked at 11 and decayed to 1.2 (vs pre-mass-balance-fix 1632 climbing). Portlandite 5.05% total vol at 24 h vs S46 target ~14% (under-hit but no runaway). **Mass-balance fix from S55 fully cured the SI runaway.**
- **K audit of remaining Standard/SR phases.** Anhydrite, Gypsum, Portlandite, Ettringite, Calcite all match published Ksp within 0.005 log units — **no corrections needed.** Pattern confirmed: Babushkin heritage discrepancy is systematic only to anhydrous clinker phases (C3S, C2S, C3A, C4AF). C2S and C4AF audits inconclusive — need calibration papers not yet available.
- **C3A ln K correction** using Ye et al. 2022 CCR (Jeff coauthor) as calibration source. Reaction `C3A + 2H2O → 3Ca²⁺ + 2AlO2⁻ + 4OH⁻`; Ye reports experimental ln K at 4 temperatures (283-313 K). GEMS gave +34.57 (unphysical — would need 45 M Ca²⁺ at equilibrium); Ye's ln K at 298 K = −48.75. Discrepancy 83 ln units (36 orders of magnitude in K). Applied constant offset **−206,549.59 J/mol** to G°(C3A), DC[117]/line 681. Backup at `src/data/gems/thames-dch.dat.pre-c3a-lnK-fix-20260806`. Option A (constant shift) chosen over T-varying because Ye's three candidate T-dependence models diverge by 22 ln units above 40 °C and one has hard domain error below 281 K. Practical impact today: none (C3A uses PK in production; correction is prerequisite for future SR migration).
- **Sign verification.** Explicitly re-derived Portlandite log K = −5.2004 from same formula/sign convention → matches CemData18 exactly. Confirms C3A +34.57 is genuinely what CemData18 gives (not a sign flip Jeff worried about).
- **Pure-alite paste rerun** at `~/tmp/thames-alite-baseline` and `~/tmp/thames-alite-shell` with corrected DCH. **SI(Alite) shifted exactly by exp(26.3)** (2.669e11 measured vs 2.652e11 theoretical, 0.6% error). But: Alite DOR at 24 h dropped from 23.23% (pre-fix) to 0.197% (post-fix) — **118× slower**. Shell throttle now shows 40% relative reduction (vs pre-fix's noise-level 0.13%). Pre-fix rate happened to match experiment BY ACCIDENT (unphysical SI=1e-14 → SR at 99% of k always). Post-fix rate is physically correct SR response for a paste held at CH+CSHQ saturation.
- **JMAK-CH pure-alite test — worse, exposed bootstrap deadlock.** Turned Portlandite on with JMAK+CNT (same params validated in S56 sanity). Portlandite NEVER nucleated; SI(Port) plateaued at 4.12 (below CNT threshold ~10). Without CH buffer, [Ca] climbed 16 → 27 mM → SI(Alite) rose → dissolution slowed further. **Pure-alite is structurally hard for THAMES:** single Ca source can't drive SI(Port) high enough to trigger CNT nucleation, but the Ca supply from Alite dissolution itself is throttled by SI(Alite). Chicken-and-egg deadlock.
- **Garrault-Nonat 2001 validation** (Jeff's proposal to sidestep the deadlock). Paper `~/Documents/Papers/Garrault/Garrault_2001_Hydrated_layer.pdf` reports controlled-[Ca] pure-C3S dissolution: peak [Si] = 85 μM at 11 mM Ca(OH)2, 35 μM at 22 mM. Set up `~/tmp/thames-alite-Ca22mM` and `~/tmp/thames-alite-Ca11mM` using `electrolyte_conditions` with `"condition": "fixed"` for Ca²⁺, CaOH⁺, OH⁻ (Jeff's split 17/5 for 22 mM; proportional 8.5/2.5 for 11 mM; charge balanced). **Peak [Si] MATCHES: 85.5 vs 85 μM at 11 mM (1% agreement), 31.9 vs 35 μM at 22 mM (10% agreement).** Direct fingerprint of the SR + corrected-K dissolution rate. **THAMES's pure-C3S credibility is now established.**
- **CSHQ [Si] decay NOT captured.** Garrault shows [Si] drops from peak to plateau (85 → 45 at 11 mM, 35 → 20 at 22 mM) over 5-30 min. THAMES stays flat at peak. CSHQ was Thermodynamic — GEMS's CSHQ K at imposed [Ca] gives equilibrium [Si] near maximum-supersaturation curve, not solubility curve. **This is exactly what a JMAK-CSHQ implementation would fix** (analogous to JMAK-Portlandite from S54).
- **`electrolyte_conditions` "fixed" mechanism has a bias bug (POST_ALPHA_TODOS entry added).** In `ChemicalSystem::setElectrolyteComposition` (line 4415-4448), the code sets `DCMoles_[fixedDCId] = target` but only tops up `ICMoles_` when target > current — never reduces when target < current. Result: when a reactant dissolves and pushes concentration above target, GEMS is free to redistribute the un-removed IC pool back into aqueous phase. Observed ~10% bias (Ca22mM held at 23.55 instead of 22; Ca11mM at 12.05 instead of 11). Never exposed before because no test config uses `"condition": "fixed"`. Fix: add symmetric IC-reduction branch, optionally also constrain DCUpperLimit_.

### Session 58 (Aug 21, 2026): NIST-user diagnostic → provenance infrastructure + F1/F2 fixes
Full narrative: `docs/session58_summary.md`. Commits: submodule `0d2013b` + `2da613a`, super-repo `868e9cba` + `ab706fad`. Nothing pushed.

- **NIST diagnostic thread** opened after Jeff received a NIST user's operations folder (`~/tmp/NIST-thames-operations/operations/`). Set up `docs/NIST-diagnostic.md`. Four bugs identified from log-only inspection: **A** parseMicroPhases fatal on `C2AS(am)` glass-phase configs (Hydration-sphere and -test-2 fail, PLC-based -test-1 succeeds); **B** `cp`/`mv`/`mkdir -p` shell-outs in `backend/thames-hydration/src/thames.cc` (9 sites) unrecognized on Windows cmd.exe; **C** no `exit_status.json` in any Result folder; **D** duplicate `Hydrotalc-pyr` + `hydrotalcite` in configs.
- **Bug B drafted (NOT applied).** `scratchpad/thames-cc-portability.patch` — replaces shell-outs with `std::filesystem` (C++17 already enabled). Three helpers (`copyFileInto`, `moveFileInto`, `ensureDir`) preserve `FileException` error path. Also flags an ifstream-close-before-rename sequencing fix needed on Windows. Awaits Jeff's one-more-look.
- **Provenance-sidecar infrastructure landed end-to-end** — the big scope of the session. Motivation: Bug C plus the direct NIST-diagnostic pain of "did you build these with the same THAMES?" Eight design decisions made with Jeff (revised item 6 from coexist to replace on merits). New backend files: `RunMetadata.h`/`.cc` (~280 lines), vendored `picosha2.h` (MIT SHA-256), `version.h.in` (CMake-generated identity). Modified: `CMakeLists.txt` (git rev-parse + build date via `configure_file`), `thames.h`/`.cc` (init + finalize hooks on hydration and elastic paths), `Controller.{h,cc}` (removed `writeExitStatus`; 15 CSV writers get `runmeta::csvCommentLine()`). Result: `Result/run_metadata.json` sidecar per operation + one-line `#`-comment header on every CSV. `exit_status.json` fully replaced (per decision 6b).
- **UI plumbing:** `hydration_input_service.py` injects `ui_context` block into `simparams.json` at operation launch (UI version, python version, platform.system/release/machine, hostname, operation_name). `user_config.py` gains `include_hostname_in_metadata` (default True). Preferences dialog gains hostname toggle in General tab. `operations_monitoring_panel.py` reads `run_metadata.json` instead of `exit_status.json`. 17 CSV consumers (12 files) hardened: 3 pandas gain `comment='#'`, 14 `csv.reader`/`DictReader` gain a skip-`#` generator idiom.
- **Regression proof (Phase 3).** Ca11mM smoke fixture, 27 s wall. **29/29 CSVs byte-identical to Session 57 baseline** after accounting for the new `#` header. DCH sha256 (`553987f3…`) exactly matched `shasum -a 256`. Zero simulation-output regressions.
- **Compiler/flags identity added (schema_version 1 → 2, second commit).** New `"build"` block records `compiler_id`, `compiler_version`, `cxx_flags` (verbatim `CMAKE_CXX_FLAGS`), `cmake_version`, `build_type`. Required moving `configure_file` in CMakeLists to run AFTER compiler branches, and mirroring `add_compile_options` into `CMAKE_CXX_FLAGS` on Clang so the flag string is captured (Clang branch previously left it empty).
- **F1 — early-crash provenance (SHIP-BLOCKER for NIST diagnostic value).** `runmeta::initialize` was called AFTER `prepOutputFolder`, but `ChemicalSystem` construction (where Bug A throws) happens much earlier. Bug-A-class crashes left zero provenance. Fix: moved initialize to fire right after `simParamName` capture, BEFORE `ChemicalSystem`. Added specific `runmeta::finalize` calls in each ChemicalSystem catch block with reasons like `"ChemicalSystem constructor: DataException"`. Made finalize idempotent (first-call-wins). Added generic fallback finalize at top of `deleteDynAllocMem`. **CRLF fix:** `extractDchName` now `rstrip`s trailing whitespace on all path arguments — `getline(cin, ...)` on POSIX keeps `\r` from Windows-authored `input.in` files, so paths like `"thames-dat.lst\r"` don't exist. Verified with Bug-A trigger (UI-selected glass phase): sidecar correctly populated with specific reason, DCH sha256, build identity.
- **F2 — Running → Pending on backend crash (SHIP-BLOCKER, fixed).** Root cause: two `status_mapping` dicts in `operations_monitoring_panel.py` (lines 5623 and 5853) were missing `'ERROR'`. `hydration_executor_service` writes DB status `"ERROR"` on crash (per `models/operation.py:25` documented alias for FAILED); reader's mapping fell through to `PENDING` default; polling loop overwrote in-memory RUNNING with PENDING; `_validate_operations_data` zeroed the progress. Result was "Pending 0%" indefinitely on any real crash. Fix: added `'ERROR': OperationStatus.FAILED` to both dicts, swapped silent fallback for logged warning.
- **Microstructure-restoration ship-blocker (elevated + fixed same session).** Load Operation populated all sim settings but silently kept whatever microstructure was in the (now-disabled) picker — scientific-reproducibility footgun. Fix: `HydrationInputConfig.microstructure_file` field added; new `_restore_microstructure_for_loaded_op` helper reads the field first, falls back to parsing line 4 of `input.in` for legacy configs, looks up basename in library combo then in operation folder itself, programmatically fires `changed` signal so downstream state updates. Strong warning on failure, confirmation on success. Jeff-verified.
- **Late-session Bug A root-cause candidate.** Jeff's Zoom with NIST user surfaced that **Windows UI auto-includes glass phases (CAS2 and others) as hydration products even when not in the initial microstructure**; macOS UI does not. Almost certainly Bug A itself: Session 37 added `(am)` suffix to five glass phases; if Windows UI injects without the suffix or without checking the microstructure, backend receives an unmatchable name → `parseMicroPhases` throws exactly the observed error. Logged in NIST-diagnostic.md and POST_ALPHA_TODOS with concrete investigation plan.
- **Phase 4 UI integration tests:** Test 1 (happy path) PASS, Test 2 (failure banner) PASS after F1+F2, Test 3 (hostname toggle) PASS after fixing my `get_config_manager` bug (I called a nonexistent function; correct is `get_service_container().config_manager`), Test 4 (legacy op) READ-VERIFIED (surfaced the no-import-workflow gap), Test 5 (CSV consumers) PASS (surfaced pH/DOR-not-plottable gap).
- **POST_ALPHA_TODOS additions (5):** Windows glass-phase auto-inject (Bug A candidate); Preferences Apply/OK/Cancel UX (Jeff OK'd as-is); no "Import operation from folder" workflow; pH/DOR not plottable; microstructure ship-blocker (LANDED same session).
- **Ship-blockers still open before NIST alpha-3 distribution:** (1) Bug B application, (2) Windows glass-phase auto-inject investigation. Both fixable in a single follow-on session.
- **venv rot side quest:** `thames-env` mixed 3.11/3.14 with 3.11 site-packages only — nuked and rebuilt against Python 3.14. Added missing `psutil` to `requirements.txt` (was only in `thames-windows.spec:93` hidden imports).

### Session 59 (Aug 22, 2026): NIST alpha-3 ship-blockers closed (Bug A + Bug B + electrolyte-fixed)

Three fixes landed for the NIST alpha-3 push. Full narrative: `docs/session59_summary.md`. Nothing yet committed at time of wrap-up doc.

- **Bug B application (LANDED).** S58 draft patch from `scratchpad/thames-cc-portability.patch` applied to `backend/thames-hydration/src/thames.{cc,h}`. Replaced 9 shell-out sites (`mv -f` ×2, `cp -f` ×6, `mkdir -p` ×1) with `std::filesystem` helpers `moveFileInto` / `copyFileInto` / `ensureDir`. `<filesystem>` added to `thames.h`. C++17 already enabled → no linker flag needed on macOS/Linux/Windows-MSVC/MinGW. Preserves the existing `FileException` error path. Also deleted dead `string buff = ""` / `int resCallSystem` locals in `deleteDynAllocMem` that fell out of use after the shell-outs. Verified on macOS via the Ca11mM smoke fixture (27 s, exit 0, all copies + move landed correctly). Windows validation deferred to Jeff's next Windows session.

- **Bug A (parseMicroPhases glass-phase crash) LANDED via DCH-rename path.** Diagnosed as UI–DCH naming mismatch: S37 added `(am)` suffix to the 5 glass phases in the UI dicts but never propagated to the DCH's PHNL/DCNL or the DB's `material_phase` rows. `build_gemphase_data("C2AS(am)") → get_phase("C2AS(am)")` returned None because DCH held bare `"C2AS"` → simparams.json entry lacked `gemphase_data` → backend `parseMicroPhases` threw. Not Windows-specific — the crash fires on any platform with any config putting `(am)`-suffixed glass phases into `hydration_products`. Windows-only was just the trigger (UI auto-inject Jeff observed on his Zoom call). Full analysis in `docs/NIST-diagnostic.md`. **Fix direction chosen: edit the DCH, not the UI.** Jeff clarified he already maintains a private fork of CemData18 (added several glass phases himself originally), so the "don't fork CemData18" concern was moot. Aligning DCH with the UI's convention keeps a single naming convention flowing unmodified end-to-end — no `.replace("(am)", "")` kludges. Rename scope: DCH PHNL+DCNL (20 subs), DBR (10 subs), DB `material_phase` for ClassF-FlyAsh (2 rows), `simparams_service.py::_get_thamesname` (deleted 5 mappings), `ChemicalSystem.cc::colorN_["..."]` hardcoded initializers (18 live + 15 commented-out subs). Backups saved as `*.pre-glass-am-rename-20260822` and gitignored. **Two local user microstructures** (`OPC-FA-30`, `HY-OPC-FA-30`) had bare glass names in `_phase_mapping.json` — moved to scratchpad; will need regeneration on demand. **Byte-parity verified:** 26/29 CSVs identical to pre-rename baseline; 3 that differ do so ONLY in glass-phase column-header names. Zero simulation-data regression. **POST_ALPHA filed:** "Eliminate hardcoded phase-name strings in ChemicalSystem.cc" — the `colorN_` / `elasticModuli_` initializer blocks are the deeper class of fragility that made this fix necessary.

- **Windows glass-phase auto-inject: downgraded, not gone.** Bug A crash closed by the rename. But the underlying Windows-only bug (UI auto-adds glass phases the user didn't select) is now a cross-platform reproducibility bug: Windows simparams.json ≠ macOS simparams.json for identical UI inputs; different phase-ID assignments; different `suppressed_phases` lists. SI(glass) in Portland pore solution is very low so user-visible physics divergence is unlikely but not proven zero. Still needs fixing before beta or any cross-platform validation study. Investigation deferred to next Windows-access session.

- **Fix C (electrolyte-fixed bias) LANDED.** S57-diagnosed asymmetric IC-transfer in `ChemicalSystem::setElectrolyteComposition`. Removed the `if (deltaDCMoles > 0)` gate at ChemicalSystem.cc:4431 — both directions of transfer now work. Ca11mM bias 12.05 → 11.58 mM (10% high → 5% high), Ca22mM bias 23.55 → 23.22 mM (7% high → 5.5% high). Peak total_Si preserved (Ca22mM 32.20 vs S57 31.9 μM; Ca11mM 104.6 vs S57 85.5 μM — the Ca11mM increase is physically consistent with Ca being closer to target 11 mM shifting CSHQ-eq [Si] up). **DC-bounds pinning attempted at ±1e-15, ±1%, ±5% and REVERTED.** Tight bounds cause GEMS convergence failure (three interdependent pinned Ca species over-constrain the K equilibrium); loose bounds (±5%) let GEMS solve but Alite dissolution collapsed to ~0% DOR because pinning aqueous Ca+2 blocks kinetic dissolution products from leaving the aqueous phase. The correct semantics for `condition: "fixed"` is "external reservoir absorbs/supplies", which the symmetric IC-transfer alone models correctly.

- **Personal-lesson diversion: phantom peak-Si "regression".** Spent ~30 min bisecting a nonexistent regression. Reported Ca11mM peak = 4.9 μM after Fix C vs S57's 85.5 μM. Bisected submodule all the way back to S57's own `1bdf5d5` — same 4.9 μM. Then realized I was summing only free-Si species (`SiO2@ + HSiO3-`). Adding `CaSiO3@` (72 μM at high [Ca]) + `MgSiO3@` (7.8 μM) — which S56 CLAUDE.md warned about explicitly — recovered peak = 85.48 μM matching S57. Zero physics regression ever existed. **POST_ALPHA filed:** add derived per-element total columns (`total_Si`, `total_Ca`, etc.) to `Solution.csv` computed as `Σ DCMoles × getDCStoich(dcId, icId)`. Also written up as `~/.claude/projects/-Users-jwbullard-Code-THAMES/memory/reference_total_si_accounting.md`.

- **Ship-blocker status for NIST alpha-3:** Bug A CLOSED, Bug B CLOSED, Fix C LANDED. Nothing else blocks the alpha-3 push from a code standpoint. **Residual verifications:** Windows validation of Bug B + Bug A fixes; Windows glass-phase auto-inject investigation.

### Sessions 60-62 (Aug 23-25, 2026): Windows-hotfix cycle for NIST tester

Three sessions across Mac and Windows. Full narrative lives in the memories `project_nist_patch_state.md`, `project_alpha2_macos_followup.md`, and the commit range `53abf4dc..238389b5`.

- **S60 (Aug 23, mac).** Two docs authored: `docs/CNT_DIAGNOSTIC_PLAN.md` (portlandite zero-placement investigation, deferred until Windows work clears) and `docs/session61_windows_prep.md` (OS-switch friction reducer). Two mac reference `simparams.json` files committed under `docs/reference_data/` for the glass-phase auto-inject diff (`mac_reference_today.json` primary, `mac_simparams_reference.json` secondary pre-S59 corroboration). New scope-discipline memory `feedback_thames_scope_discipline.md` capturing THAMES's four-way moat, three go-to problem sets, HydratiCA correction, and mission-creep guardrails.

- **S61 (Aug 24, Windows).** Three ship-blockers landed for the NIST alpha-3 push. (i) Submodule `fbf392b`: `-lws2_32` link for MinGW's `gethostname` — without it, the entire Windows C++ backend fails to link. (ii) Superproject `60f8de26`: micgen.c triple-fix (double-free-of-globals NULLs, particle pointer-array bounds using actual Npart not NPARTC, fclose-before-freemicgen write ordering) + `build-windows.sh` bundling of the full MSYS2 runtime DLL closure (libwinpthread, libgcc_s_seh, libstdc++, zlib1). All three micgen bugs are cross-platform latent — masked on macOS by the more permissive allocator/stdio. (iii) Superproject `7a9ba095`: migration `20260824_01_glass_phase_am_rename` for `material_phase.gem_phase_name` — S59's phase rename in DCH/DBR/seed-DB/C++ never wrote a migration for existing users' local DBs, so any material composition with bare glass names produced empty `gemphasename` → S59 Bug A resurfacing. **The migration was written into `MigrationManager.upgrade_database()` but not verified to actually be called at startup — that gap surfaced in S63 (see below).** Three POST_ALPHA entries added: phase-rename checklist, ferrite/small-phase abort (superseded by S62), run_metadata.json not finalized on kinetics abort path (superseded by S62).

- **S62 (Aug 25, Windows).** Three more fixes + hotfix ship. (i) Submodule `6f40f4a`: `KineticController::calculateKineticStep` DC-depletion clamp — was `exit(0)` when `keepNumDCMoles < 0`; now clamps `numDCMolesDissolved` to `DCMoles_[DCId]` and continues with a WARNING. `commitSolidICTransfer` reordered to run AFTER the clamp so aqueous side receives clamped transfer. Second exit path (`scaledMass < 0`, kept as genuine failure signal) now calls `runmeta::finalize(1, "...", diag)` before `exit(1)` — matching the S58 ChemicalSystem-catch pattern. (ii) Superproject `f21c773d`: zero-content correlation-file skip. Two-layer fix: UI's `_correlation_blob_is_degenerate` in `micgen_input_service.py` detects all-zero BLOBs (e.g. `cement151.k2o` for the K2O-free cement151) and skips writing so micgen's existing missing-file handler kicks in; micgen.c `rand3d` also gained a `fabs(sdiff) < 1e-12` guard returning error code 4 instead of segfaulting. Same class as S39 divide-by-zero; latent on macOS too. (iii) Superproject `54e02b71` + `238389b5`: bump to `1.0.0-alpha.2.1` for NIST hotfix installer + rename installer filename to include version. **Distribution status:** `THAMES-1.0.0-alpha.2.1-win64-setup.exe` (599 MB) uploaded as additional asset to the alpha-2 GH release page (tag unchanged); AppId matches alpha-2's GUID so testers upgrade in place preserving data. Two end-to-end verifications on Windows: cem152-fa direct-thames path (672 h, 1956 cycles, 332 clamp warnings, exit 0) and cem151-fa-1 full-UI flow (672 h, 2363 cycles, 71 clamp warnings, exit 0). POST_ALPHA: phase connectivity calculator returns erroneous results (Jeff-observed, deferred).

### Session 63 (Aug 25, 2026): mac verification of the S61+S62 fix bundle + dead migration wire-up found and fixed

Single-focus mac session. Full narrative: `docs/session63_summary.md`. Commit `fbb87b60`.

- **Verification of all six fix-bundle items on macOS.** Rebuilt `bin/thames` + `bin/micgen` from freshly-synced submodule (`6f40f4a`). Static reads confirmed clamp region, `rand3d` `sdiff` guard, migration function, and zero-BLOB skip logic all present. Dynamic tests via Jeff's UI: Step 4 (cem151-fa-1 microstructure gen) completed with `cement151.k2o` absent from op folder and the exact S62 skip-message text in `thames.log`; Step 5 (HY-cem151-fa1-1 hydration, 672 h) completed in 4589 cycles / 2.0 min wall clock with 216 DC-depletion clamp warnings and provenance sidecar showing `exit_code=0`, `success: true`, matching submodule `git_hash: 6f40f4ac`, DCH sha256 confirming the C3S/C3A/glass-corrected DCH. Cycle count higher than Windows's 2363 (double-precision arithmetic ordering + adaptive stepper making different micro-decisions), same 100% success rate — not a regression. **All six fixes verified working on Mac.**

- **Dead migration wire-up discovered and fixed.** DB inspection showed `20260824_01_glass_phase_am_rename` was NOT applied on Jeff's Mac DB (latest applied still `20250906_001` from Sep 2025), and `material_phase` still held bare `CA2S` + `CAS2` for ClassF-FlyAsh. Grep confirmed the cause: `MigrationManager.upgrade_database()` has **zero live callers anywhere in the app** — the only references are the definition itself, an `__init__.py` re-export, and the `create_migration_manager` factory. Neither `ServiceContainer.__init__` nor `DatabaseService.initialize_database()` invoked the migration manager. The S61 commit message claimed the migration "runs at app launch" but this claim was false in the current codebase. The Windows S62 verification worked either through a fresh install (installer wrote post-S59 seed DB with (am) names already) or via some other path — but any Windows NIST tester upgrading in-place (installer preserves data) still has the latent Bug A. **Track 1** (manual SQL) unblocked today's mac test by applying the rename + inserting the migration row into Jeff's DB. **Track 2** (`fbb87b60`): added a `create_migration_manager(self.db_service).upgrade_database()` call to `ServiceContainer.__init__` immediately after `self.database_service = self.db_service`; wrapped in try/except so migration failure logs an error but keeps the app launchable. Verified by running `python -c "from app.services.service_container import ServiceContainer; ServiceContainer()"` from a fresh interpreter — six-migration enumeration appears in the log, glass-phase entry recognized as already applied.

- **POST_ALPHA class-of-bug entry added (`fbb87b60`).** "Startup migration wire-up: no test guards the 'does `upgrade_database()` actually get called?' invariant." Proposes (a) a startup smoke test that instantiates `ServiceContainer()` on an empty temp DB and asserts expected migrations reach it, and (b) the registry-driven migration loop already suggested in S61's "Phase renames require matching DB migration" item. The point fix is LANDED but the class of bug remains open until one of those lands. Cross-references the LANDED S61 item.

- **Mac hotfix decision: DEFERRED to alpha-3.** Distributed `THAMES-1.0.0-alpha.2-macOS.zip` (S45, May 2026) is now stale enough that six severe or moderate bugs latent in it (fly-ash abort, cement151 SIGSEGV, ClassF-FlyAsh Bug A, Mix Design 32³ silent-failure, silica-fume oscillation, kinetic-editor save no-op) would need addressing. Jeff confirmed no known mac tester currently on alpha-2. Alpha-3 will bundle S46-S63's substantive work across both platforms.

- **NIST tester Windows implication (open).** With Track 2 landed, any Windows NIST tester who took the source-rebuild distribution path picks up the wire-up fix on next `git pull`. Testers who took the installer path may have latent bare glass names in their DB (in-place upgrade preserves data). If they report Bug A on a ClassF-FlyAsh mix, respond with the manual SQL snippet — smallest surface, no repackage needed. Otherwise the fix silently reaches them via alpha-3.

### Session 64 (Aug 27, 2026): Mac-doable pre-alpha-3 sweep + alpha-3 release-notes draft extended

Multi-thread mac session closing residual pre-alpha-3 items and drafting the release notes. Full narrative: `docs/session64_summary.md`. Single wrap-up commit; nothing pushed at start of session-summary write.

- **Orphan-aggregate dialog fixed end-to-end.** S62 memory framed this as Mac-only aggregate_phase_id injection; that was wrong. Actual bug: `mix_design_panel.py:490-506` auto-selected the last alphabetical fine and coarse aggregate on panel load, so every new mix silently persisted `fine_aggregate_name=MA114F-3-fine` / `coarse_aggregate_name=MA99BC-5-coarse` with mass=0, and Create Mix fired the orphan warning dialog. Cross-platform bug (pure Python UI, no platform guards). Three landed pieces: (i) source fix — combos default to `""` placeholder; concrete-mix users make one dropdown click, Portland-only users are not harassed; (ii) dead-code deletion — Jeff pointed out that combo enable-state is coupled to non-zero mass and reverts to placeholder when mass drops to 0, so the ~46-line orphan-warning dialog block at 2110-2156 became unreachable — deleted; (iii) idempotent DB migration `20260827_01_clear_orphan_aggregate_names` in `MigrationManager` (wired into `upgrade_database` via the S63 wire-up path). Verified three ways: applied cleanly via `ServiceContainer()` on live DB (already-clean → no-op marker landed), applied against pre-cleanup backup (90 fine + 118 coarse orphans → 0+0, 31 intentional-concrete mixes untouched), re-run is a no-op. Windows testers upgrading in place pick this up automatically. Jeff live-verified the source fix.

- **Phase-connectivity calculator fixed + full "cluster" vocabulary sweep in the module.** Jeff reported the connectivity dialog on `HY-cem151-neat` at 504 h showing 5 vol% Alite and 1.6 vol% Ferrite as "percolated in every direction" — physically impossible (3D percolation threshold ~31 vol%). Root cause in `pyvista_3d_viewer.py::_python_connectivity_fallback`: the periodic-BC merge step was stitching isolated grain cores across the periodic seam (~25 matching (z,y) pairs expected at 5% site fraction on a 100³ box), and the directional-percolation test `left_components ∩ right_components` then trivially declared percolation on the merged label. Fix (Option 2 after Jeff pushed back on Option 1): two labeling passes per phase — **periodic-merged labels** for cluster-size statistics (a cluster wrapping the box IS one cluster in an infinite-tiled sample) and **non-periodic labels** for the directional-percolation test. Replaced the misleading `percolation_ratio` metric (actually largest-component / total, a fragmentation measure) with `percolated_fraction = Σ voxels in x/y/z-percolating components / Σ all phase voxels`. Range [0.0, 1.0]. 0.0 for the Alite/Ferrite cases; matches physical intuition. Jeff verified: "It's working perfectly." **Extended per Jeff's follow-up** to a militant "cluster" vocabulary sweep — "component" collides with `mix_design.components` elsewhere in THAMES: renamed dict keys (`total_components → num_clusters`, `component_volumes → cluster_volumes`, `largest_component_volume → largest_cluster_volume`, `percolating_components → percolating_clusters`, `component_id → cluster_id`), helper functions (`_union_components → _union_clusters`, `_find_root_component → _find_root_cluster`), user-facing display ("Number of Clusters:", "Largest Cluster Volume:", "Cluster 1: ...", "Five largest clusters"), plus a leading terminology block in the docstring. Also deleted `_parse_perc3d_output` (~45 lines of dead code that would have quietly reintroduced the old vocabulary). Net file diff: 47 lines shorter.

- **Hydration-product defaults baseline captured + S58 Bug D re-scoped and fixed.** Enumerated `get_suggested_products_for_cement_type` for all 5 cement types by driving `HydrationProductsService` from a fresh interpreter; saved as `docs/reference_data/mac_hydration_product_defaults_baseline.json` with git-hash + python-version provenance for the eventual Windows diff. Confirmed no platform conditionals in the code (`grep -nE "sys\.platform|platform\."` on `hydration_products_service.py` and `hydration_product_selector.py`); both dicts are pure Python literals, so any Windows diff points to a different code path / stale local state / or the S62 note was really about the microstructure phase list not the hydration-product defaults. **Re-scoped S58 Bug D**: the S58 note framed `Hydrotalc-pyr` + `hydrotalcite` in `blended`/`slag` as a duplicate — wrong, those are chemically distinct phases (Mg-Fe pyroaurite vs Mg-Al hydrotalcite). The **real** duplicate was `hydrotalcite` + `OH-hydrotalc` in the `slag` list, both mapping to `gems_name="OH-hydrotalc"`. Fixed by deleting the `"OH-hydrotalc"` UI entry from `ADDITIONAL_PRODUCTS`; the `"hydrotalcite"` entry in `SUGGESTED_PRODUCTS` survives and covers both slag + blended. `slag` count 7 → 6; combined 82 → 81; zero duplicates post-fix. Baseline JSON regenerated with corrected framing.

- **Alpha-3 release notes draft extended.** Working draft at `release-notes-alpha-3.md` went from 3 numbered entries (S47 Mix Design 32³ + S56 C3S + S57 C3A) to 32 across four sections covering S46-S64 substantive work. Preamble notes that Windows testers upgrading from alpha-2.1 have most of the Fixed items already; Mac testers still on alpha-2 receive everything at once. Crash Diagnostics + Reporting Bugs updated to reference `run_metadata.json` and version `1.0.0-alpha.3`. Draft is ready for Jeff's review pass.

- **POST_ALPHA entries filed:** (i) Phantom `hydrotalc-pyro` naming (with trailing `o`) across 5 files — appears in Python + C++ but does not exist as a GEMS phase or UI key; lookups silently return None; per-site remediation guidance included. (ii) Hydration panel starting-microstructure dropdown lacks sort order — code pointer at `thames_hydration_panel.py:1002`; root cause named (`ops_dir.iterdir()` gives filesystem-order); "best" fix (descending by mtime with `YYYY-MM-DD` prefix) vs "acceptable" fallback (alphabetical, ~5-line edit).

- **Windows follow-ups (next session):** (i) verify aggregate-combo placeholder-default behaves identically on Windows — pure Python, no reason to expect divergence; DB migration applies automatically via the S63 wire-up. (ii) verify connectivity calculator fix on Windows with equivalent 21-d microstructure. (iii) run the enumeration snippet on Windows and diff against `docs/reference_data/mac_hydration_product_defaults_baseline.json`; if identical, the S62 note was really about the microstructure phase list — pivot to the Windows glass-phase auto-inject investigation (still open S59 residual).

### Session 65 (Sep 12, 2026): alpha-3 release-notes review + shell-diffusion physics deep-dive + transport code-doc cleanup + reference doc

Multi-thread mac session ~2 weeks after S64. Full narrative: `docs/session65_summary.md`. Two commits: submodule `f795965` (transport code-doc cleanup, pushed) + super-repo wrap-up (this session).

- **Alpha-3 release-notes review + transport-kinetics wording softened.** Jeff read `release-notes-alpha-3.md` and flagged the transport-kinetics entry as overstated: he didn't realize the framework was actually wired per-phase. Confirmed by grep against the code (`transport_.has_value()` gate in three kinetic models). Then Jeff explained the long-standing controversy in cement science about when diffusion-controlled kinetics matters (Camp A: at or before the main heat-flow peak, 12 h or less; Camp B: JMAK space-filling dominates the peak, diffusion doesn't matter for a day or more). His position: THAMES stays neutral — diffusion should throttle naturally when shells thicken, not via a hand-coded time gate. Softened the release-notes entry to "Transport-controlled kinetics — framework wired, not enabled for production," naming both scientific camps neutrally.

- **C_eq physics deep-dive — with a mid-session self-correction.** Reminded Jeff of the "C_eq issue" as I understood it: `C_eq = C_bulk / S^(1/stoich)` giving ~10¹⁴ mol/m³ for Alite and preventing throttling. Jeff pushed back with three sharp clarifying questions: (i) Damköhler reference (provided: 1936 original, Levenspiel, Steefel-Lasaga, Lichtner, Bullard 2007, Nicoleau-Nonat 2016); (ii) whether the sink-phase interpretation was right (yes, but GEMS already computes C_bulk with sink-phase buffering by construction, so "sink-derived C_eq" was just the reactant equilibrium concentration by another name); (iii) whether C_surf → C_eq in the diffusion-controlled limit was the whole point (yes, exactly — confirmed by reading `TransportCorrection.h` more carefully). Then Jeff asked: what does C_eq for Alite come out as with the current K? Direct computation gave `[Ca²⁺] ≈ 4.6 mM` in pure water — completely physical. **My 10¹⁴ mol/m³ figure was based on the pre-S56 K value where S(Alite) ≈ 10⁻¹⁴; post-K-fix S(Alite) ≈ 10⁻³ and C_eq comes out in mM–hundreds-of-mM range.** The framework is physically correct; I was carrying stale pre-K-fix numbers. Corrected the transport-kinetics memory (`project_transport_kinetics_science_position.md`) to explicitly flag the earlier claim as WRONG.

- **Transport code-doc cleanup (submodule `f795965`, pushed).** Assessment before Jeff's approval: B/B+ for file-level headers (well-annotated Doxygen), C for surrounding ecosystem (stale "Phase 1/2/3" labels scattered across 8 files, `solveSurfaceConcentration` looked live but was never called, SR/Pozz call sites pointed at Standard's derivation which didn't exist). Landed: 100% of stale Phase-N labels removed across `TransportStats.h`, `TransportCorrection.{h,cc}`, `TransportParameters.h`, `{Standard,SaturatingRate,Pozzolanic}KineticModel.{h,cc}`, and `KineticController.{h,cc}`. Rewrote `TransportCorrection.h` file-level docstring to state current status per function. Added full `factor = 1/(1+Da)` derivation math to `shellCorrectionFactor`'s docstring, to `StandardKineticModel.cc`'s call-site block, and to the new reference doc. Added C_eq / K-correction caveat that will prevent future readers from re-litigating the confusion I got stuck in. Added dilute-solution assumption caveat on `TransportParameters::stoich`. Marked `solveSurfaceConcentration` as NOT CURRENTLY WIRED. Fixed SR/Pozz call-site pointers to point at Standard's real derivation. Comment/docstring only; zero behavior changes. 12 files, 194 insertions, 93 deletions.

- **New reference doc `docs/SHELL_DIFFUSION.md`** matching the pattern of `docs/SATURATING_RATE.md` and `docs/CNT_ARCHITECTURE.md`. Seven sections: file responsibilities, JSON schema, derivation, C_eq / K-correction caveat, landed vs deferred, verification status, references. Cross-linked from the header and companion docs.

- **POST_ALPHA entry filed: shell-diffusion long-duration validation run.** Realistic Portland paste at 100³+, 28d–90d, Alite with transport block, watch emergent throttling grow with shell thickness. Setup sketch, success criteria, what-we-learn-if-it-fails, refinements-worth-first (nonlinear Brent, dynamic limiting-DC selection). The empirical anchor needed before defensibly enabling transport for a production phase.

- **Science-TODO synopsis delivered + captured as continuity memory** (`project_science_todos_snapshot_s65.md`). Five groups: (1) shell-diffusion refinements + long-duration validation, (2) ln K audit continuation (C2S, C4AF blocked on calibration; C3A T-varying deferred; H0 audit; C3S enthalpy tracking), (3) kinetic-model coverage (**JMAK-CSHQ for [Si] decay is natural next**; JMAK-Portlandite production wire-up; pure-C3S CH bootstrap deadlock; CNT portlandite zero-placement diagnostic), (4) K-correction consequences (PK→SR migrations blocked on calibration), (5) longer-horizon transport research. **Recommended next-session order**: Windows follow-ups first for alpha-3, then JMAK-CSHQ as the science entry point. The memory is designed to be pulled up on request at start of any future session when Jeff asks "where do we stand on the science?"

- **Two-phase git wrap-up.** Submodule doc-cleanup commit + push (`f795965`), then super-repo wrap-up carrying the pointer bump, SHELL_DIFFUSION.md, POST_ALPHA entry, release-notes softening, session summary, CLAUDE.md history, and continuity memory. Jeff explicitly authorized me to run the sync steps this time despite the "transport work: Jeff drives git" standing rule.

### Session 66 (Sep 16, 2026): alpha-3 Windows installer shipped + release-notes polish (Jeff-driven on Windows)

Jeff-only session on Windows; no session summary file. Reconstructed here from the commit range `05bab429..6991f30f` (five commits) since S67 needed the context. Full detail lives in the individual commit messages.

- **`05bab429` version bump to `1.0.0-alpha.3`.** `src/app/resources/app_info.py` APP_VERSION + `installer/thames-windows.iss` MyAppVersion. Windows installer `THAMES-1.0.0-alpha.3-win64-setup.exe` (627 MB) built and uploaded to a **new** GH release page at tag `v1.0.0-alpha.3` (not additional-asset on alpha-2 like the 2.1 hotfix was — alpha-3 is a full release step). In-place upgrade over `1.0.0-alpha.2.1` verified: About dialog shows new version; cem151-fa-1 microstructure gen + 28-day hydration completed cleanly with the S62 clamp firing 856 times.
- **`71609038` KL#2 pencil-edit workaround.** S66 smoke test hit the Arcanite depletion + dt collapse around cycle 10,200. Jeff's fix: pencil-edit Arcanite from Standard to Thermodynamic. Same simulation completes in ~2 min. Release-notes KL#2 rewritten with the pencil-edit as "Recommended workaround"; POST_ALPHA filed to change the default kinetic type for soluble sulfates (Arcanite, Thenardite; audit candidates: Anhydrite, Bassanite, Gypsum, other alkali salts).
- **`e1f93f77` three thames.log cosmetic items filed.** ThemeManager CSS parse error at `<data>:309:39`; missing Carbon icons 48-database + 48-statistics; mixed VCCTL/THAMES/app logger prefixes. Pre-existing; not shipping blockers.
- **`d8e06d48` release-notes polish.** Typos, renumbering (unbroken 1-15), cross-refs re-anchored, KL#7 qualified to fly-ash-only after Windows Portland-only byte-parity confirmation against the Mac S60 reference `docs/reference_data/mac_reference_today.json`.
- **`6991f30f` strip "working draft" preamble line** now that we're publishing.

### Session 67 (Sep 16, 2026): alpha-3 macOS artifact shipped + spec version bump + build-env POST_ALPHA entries

Single-focus mac session same-day as S66 Windows ship. Full narrative: `docs/session67_summary.md`. Commit `0c97a0db` (pushed).

- **Backend rebuild via `./build-macos.sh clean`** from submodule tip `f795965`. `version.h` embeds `THAMES_GIT_HASH "f7959659"` + build date `2026-09-16T19:55:38Z`. Every alpha-3 mac op's `run_metadata.json` carries correct provenance.

- **Spec-file drift caught + fixed.** `thames-windows.spec` mac BUNDLE block had `'CFBundleVersion': '1.0.0-alpha.2'` / `'CFBundleShortVersionString': '1.0.0-alpha.2'` — stale by one release. Cross-Platform Safety Protocol check before build surfaced it. One-line-per-string edit to `1.0.0-alpha.3`; change is inside `if IS_MACOS:` so Windows path untouched. POST_ALPHA filed to source both strings from `APP_VERSION` at spec-file top.

- **Three false starts on PyInstaller before success.** (i) `/opt/homebrew/bin/pyinstaller` runs against its own isolated Python with no THAMES deps → bundle missing PIL / scipy / matplotlib / pyvista → harfbuzz post-hook errored on the missing PIL/__dot__dylibs/ path. Fix: `pip install pyinstaller` inside `thames-env`. (ii) Second attempt hit `Could not find GIR file 'GLib-2.0.gir'` — homebrew's `/opt/homebrew/share/gir-1.0/` isn't in `XDG_DATA_DIRS` by default. (iii) Third attempt with full env exports (`XDG_DATA_DIRS`, `GI_TYPELIB_PATH`, `PKG_CONFIG_PATH`, `DYLD_LIBRARY_PATH` all pointing at `/opt/homebrew/*`) succeeded — Analysis found scipy/matplotlib/pandas/PIL hooks correctly, BUNDLE built, harfbuzz post-hook swapped PIL's copy for Homebrew's CoreText-capable one and re-signed.

- **Package + upload.** `ditto -c -k --keepParent --rsrc dist/THAMES.app dist/THAMES-1.0.0-alpha.3-macOS.zip` → 649 MB / 680,896,478 bytes. SHA-256 `57c61d65e4442c450b9364ed0e368556c2baca4958fbd300e445156c1388b25b`. Uploaded via `gh release upload v1.0.0-alpha.3 dist/...macOS.zip` — tag untouched. Release body updated with a `### Downloads` section prepended (naming both artifacts + first-launch guidance + macOS min); `release-notes-alpha-3.md` file not touched (Downloads lives only in the GH release body as page metadata).

- **Verifications:** Info.plist stamps correct via `plutil -p`; backend binaries in `Contents/Resources/bin/`; `codesign --verify --deep --strict` passes; launcher is arm64 Mach-O. Live GUI smoke test skipped by design (didn't want to pop windows during Jeff's other work).

- **Two POST_ALPHA entries filed:** (i) source `CFBundleVersion` from `APP_VERSION` to prevent drift; (ii) add `pyinstaller` to `requirements.txt` + extend `build-macos.sh` / `build-windows.sh` with a `--package` mode that pre-exports GTK env vars so nobody has to remember the four exports.

- **Memory updates:** `project_nist_patch_state.md` marked superseded (alpha-2.1 hotfix subsumed by alpha-3 full release); `project_alpha2_macos_followup.md` marked done (the "defer mac hotfix to alpha-3" decision from S63 has been executed).

- **Homebrew-pin question (Jeff-asked).** None of the three S67 build surprises were caused by Homebrew version drift, so existing pins don't need to change. The pins matter for **runtime version-skew** between `pygobject3` / `gtk+3` / `glib` / `harfbuzz` / `pango` / `cairo` / `gobject-introspection` / `gdk-pixbuf` — the class of bug the harfbuzz-swap workaround exists for. The shipped .app is insulated from future brew updates (all typelibs/dylibs/gir files bundled inside `Contents/Frameworks` and `Contents/Resources`).

---

### Sessions 68-69 (Sep 18, 2026): self-desiccation — RH→rate coupling restored; volume-accounting blocker found

Full narrative: `docs/session69_summary.md`. Commits: submodule `0575a60`, super-repo `fc9794dd` + wrap-up.

- **Reprioritization (S68).** Self-desiccation first (sponsor: nm-scale partitioning of pore solution), calorimetry enthalpy second; supersedes S65's JMAK-CSHQ recommendation.
- **RH throttle was dead in every kinetic model.** Kelvin RH computed only in constructors on an empty pore distribution → constant rhFactor (0.98 PK, 0.998 others); per-step recompute removed in submodule `85f55e6`. `getLargestSaturatedPore` also tested `volfrac` instead of `volfracsat`.
- **Literature.** PK-1984 f = [(rh−0.55)/0.45]⁴ confirmed (loose fit). Patel et al. 1988 (Mater. Struct. 21:192) QXRD 14→90 d increments fit linear h0 = 0.70 far better (PK underestimates ~3× at 81 % RH); per-mineral curves exist. Killoh et al. 1989 (ACI SP-114-7): pozzolanic reaction restricted below 80 %. Drying collapse moves < 37 nm pore volume into > 37 nm pores, time-dependent, below ~95 % RH.
- **Landed (six supervised steps).** New `HumidityParameters.h` (f = [max(0,(h−h0)/(1−h0))]ⁿ, **h0 = 0.70, n = 1**); RH state + `setRelativeHumidity()` on `KineticModel` base; `KineticController::updateRelativeHumidity()` per fresh step (saturated → 1 exactly); optional per-phase `rh_dependence` JSON block; `Lattice::getKelvinRH/getInternalRH`, `ChemicalSystem::getWaterActivity`; PSD CSVs report Kelvin RH, water activity, internal RH. Rates use Kelvin RH only. Bound-check fix in `calcMasterPoreSizeDist`. Saturated runs change slightly (rhFactor now exactly 1).
- **Blocker found in validation.** Sealed mode never desaturates (old and new binaries): phase volumes grow ~17 % instead of showing ~7 % chemical shrinkage, so `adjustMicrostructureVolumes` always trims excess water. Confirmed contributor: gel water double-counted (solid volume / (1−φ) plus full GEMS aqueous volume); ~8 % unexplained. **Next session starts from memory `project_volume_accounting_handoff.md`.** Gel-pore collapse (step 8) designed but deferred until sealed mode works.
- **POST_ALPHA:** pore-solution surface tension γ as a simulation parameter (matters for shrinkage-reducing admixtures; inorganic salts raise γ only ~1 mN/m).

---

### Session 70 (Sep 20, 2026): water created in kinetic IC transfer fixed; sealed mode now self-desiccates

Full narrative: `docs/session70_summary.md`. Commits: submodule `0343374`, super-repo `26069888` + wrap-up.

- **All water-distribution issues escalated to high priority** (sponsor). Jeff's design answers: gel water rides with CSHQ (option (a) — already how `adjustMicrostructureVolumes` works); keep the microstructure volume fixed; chemical-shrinkage emptiness goes to the largest pores as Electrolyte → VOID, ideally clustered spherical cavities.
- **Root cause of the S69 blocker:** `KineticController::commitSolidICTransfer` (from S55 `94bd4b0`) moved solid elements to fixed stand-in ions and balanced charge with OH⁻/H⁺ but never O or H → +3 H₂O per C₃S dissolved (+2 C₂S, +6 C₃A). GEMS3K takes bulk composition from THAMES's DC amounts, so ~1.04 mol H₂O per 100 g was manufactured over 28 d; removing it gives −7.7 % chemical shrinkage. Not a kinetic-model bug. S69's "gel water double-counted" claim retracted.
- **Landed:** step A — O/H balanced with H₂O@ in the transfer (warns on H imbalance or negative water); step A2 — Fe → Fe⁺³ in both IC maps (Fe⁺² broke C₄AF and stalled a saturated run at the dt floor via ettr-AlFe instability).
- **Validation (cem151-neat, 28 d):** sealed H/O conserved exactly; VOID forms, meniscus enters gel pores after ~400 h; internal RH 0.925 (Kelvin 0.971 × a_w 0.953). Saturated DOR unchanged (0.7967), external water uptake ≈ 0.062 mL/g cement.
- **Open:** VOID ignored by the pore-size distribution (step B proposal in memory `project_volume_accounting_handoff.md`); late-age products fill VOID voxels once Electrolyte is gone; plain `make` stamps a stale git hash (re-run `cmake ..`).
- **Decisions:** after capillary depercolation treat saturated runs as sealed; connectivity every 10 min until set, every 1–2 h after; port VCCTL `burnset`/`burn3d` modernized for C++ with good docs (needs `.pimg` particle IDs). POST_ALPHA: per-solid oxidation states in the IC transfer (needed soon for sulfide slag, Fe(II), regolith).

---

### Session 71 (Sep 23, 2026): alpha-3 emergency — Mix Design aggregate trap, progress bar, cement_psd.csv

Full narrative: `docs/alpha-3.1-windows-build.md` (handoff) + `release-notes-alpha-3.1.md`. Commit `c6ae763e`, tag `v1.0.0-alpha.3.1`.

- **Reported as an emergency** (NIST/ERDC on alpha-3). Jeff's mix (0.9 cement133 + 0.1 NormalLimestone + 0.4 water + 0.2 fine + 0.7 coarse agg) failed Validate with "mass fractions sum to 0.536/0.526". **Cause:** aggregate mass entered with no aggregate chosen in the dropdown is added to `total_solid_mass` but skipped when components are built (component requires a name) → 1.0/1.9 = 0.526. Same trap for a component row with mass but no material. Introduced by S64 (placeholder default + deleted orphan dialog, judged unreachable in the wrong direction).
- **Fixed (UI-only, one commit):** new `_check_unassigned_masses()` naming the offending field, wired into live validation (skipped while `_loading_in_progress`), Validate, `_create_mix_design_from_ui`, and a new pre-flight gate in `_on_create_mix_clicked`; powder-content <10 % demoted from error to warning in `thames_mode` (it now would have blocked lean mixes); micgen progress no longer frozen at "Adding particles / 50 %" (JSON milestones jump 5→50→65; placement progress lives in the legacy .txt — blended UI-side into the 50-65 % band); `cement_psd.csv` now actually written (it called `mix_service.get_current_mix()`, a VCCTL-template method never implemented in THAMES — so ITZ width and Concelas cement PSD have ALWAYS used fallbacks).
- **The student's "micgen freeze" was not a hang:** the run completed in 3 min 6 s (operation COMPLETED, outputs on disk); only the progress display was stuck. Also corrected my own earlier claim that generation never validates — `_create_microstructure_input_file` does validate at step 3; the handler did not.
- **Shipping:** `1.0.0-alpha.3.1`, UI-only by Jeff's decision; backend binaries identical to alpha-3 so results stay reproducible; S70 water fix (submodule `0343374`) deliberately held for a later release. macOS zip built + smoke-tested (649 MB, sha256 `fd67242b…`); Windows installer + GitHub release pending the Windows session.
- **Process note:** Python-based file edits converted three CRLF files to LF, inflating the diff to ~12 k lines; caught and amended. Use the Edit tool or restore CRLF explicitly on those files.

---

### Session 72 (Sep 23-24, 2026): pore volume separated from wetting weight; percolation groundwork

Continuation of the S71 working session after alpha-3.1 shipped. Full narrative: `docs/session72_summary.md`. Submodule `fe2ed57`, `2e47292`, `a1789db`, `5ec807b`; super-repo `9c366ad1`, `80d6b0e6`.

- **Root problem:** `microPhasePorosity_` answered two questions with one number — pore volume, and the `wmc` wetting weight behind dissolution/growth eligibility. VOID needs opposite answers (entirely pore, wets nothing), so it carried 0 and the PSD was blind to empty capillary voxels: CSV said "Empty voxel-scale void = 0" while the box was several percent VOID, and Kelvin RH read exactly 1.0 with capillaries empty.
- **Jeff chose the principled fix over the workaround.** Scope check justified it: of 99 references only THREE are pore-volume semantics, ~22 are wetting weights.
- **C1 `fe2ed57`:** new `microPhasePoreVolumeFraction_` (VOID = 1, ELECTROLYTE = 1, solids = sub-voxel porosity), kept in step at all five write sites; three consumers switched; PSD path queries ChemicalSystem directly instead of Lattice's stale-prone cache. **C2 `2e47292`:** 119 substitutions renaming the old field to `microPhaseWettingWeight_`; `calcMicroPhasePorosity` keeps its name (it computes the physical porosity feeding both views).
- **Validation:** saturated Ca11mM 29/29 byte-identical at every step; sealed cem151-neat 28 d now reports empty capillary porosity matching `Microstructure.csv` VOID to five decimals, Kelvin RH 0.9979 while capillary voids coexist with capillary water, late-age RH unchanged, DOR 0.79358 vs 0.79384, H/O conserved.
- **D1 `a1789db`:** `Lattice` loads the `.pimg` particle-id image (micgen writes `partid+1`, background = ELECTROLYTE = 1 where VCCTL wrote 0, so the predicate accepts `<= 1` as "no particle"); missing file is non-fatal. Needed so grains that merely touch do not read as a connected solid path.
- **D2a `5ec807b` + `80d6b0e6`:** per-phase `rigidity.participates` in simparams.json (default true for solids), `initialMicroPhaseId_`, `bondsToNeighbors()`, `sameOriginalParticle()`. **No phase names in the C++** at Jeff's request — VCCTL's three burn rules reproduced from data, so non-portland systems need no code change.
- **Jeff's observation:** sealed VOID falls after 14 d because `nucleatePhaseRnd` (~line 2083) falls back to VOID sites once Electrolyte hits zero (~304-308 h), so late product fills empty capillaries and emptiness migrates to gel pores. Fix (densify CSHQ instead) scheduled after the cavity work.
- **Two of my hypotheses died on evidence:** the suspected empty-vector UB for VOID's PSD row (instrumented run showed the rows exist), and a 14-CSV "regression" that was really A2's Fe(III) change against a stale baseline.
- **Design decisions recorded** in memory `project_percolation_and_cavities_design.md`: EDT-based cavities with p = 0.05 new-cavity nucleation per placed void voxel, symmetric refill; initial set = 3D rigidity percolation, final set = 0.985 connected fraction (named constant, not user-editable); capillary = VOID + ELECTROLYTE; outputs = binary columns in `Microstructure.csv` AND a setting-times CSV; connectivity every 10 min until set, 1-2 h after.
- **Next:** D2b percolation core (`Percolation.h/.cc` + unit tests), then D3 schedule/outputs, depercolation-to-sealed switch, cavities, late-age densification.

---

### Session 73 (Sep 25-28, 2026): percolation wired up, sealed-mode emptying rebuilt, shrinkage + humidity outputs

Full narrative: `docs/session73_summary.md`. Submodule `5ec807b..331513d` (6 commits), super-repo `c5cbfcbc..21f039bc` (3 pointer bumps). All pushed.

- **D2b/D3 percolation** (`a5148a2`, `82fe72d`, `12b7f3e`): `Percolation.h/.cc` (namespace, no THAMES deps, **three labeling passes, one per axis**, that axis non-periodic and the other two periodic — not one pass + spanning test, the S64 bug). `Lattice::assessRigidityPercolation/assessCapillaryPercolation`; `Controller` owns cadence + set state, assesses only on the successful-cycle path. Outputs: `InitialSet`/`FinalSet` on `Microstructure.csv` (**empty, not 0, when no `.pimg`**), `_SettingTimes.csv`, `_Percolation.csv`. **`FINAL_SET_CONNECTED_FRACTION = 0.80` PROVISIONAL** (VCCTL's 0.985 gave 19 h vs initial set 2.55 h); wants Vicat calibration. Cadence **10 min until FINAL set, 2 h after** — switching at initial set pinned final set to the hour it fell in (5.618 h reported vs 4.895 h real). Segfault fixed: state initialized before `lattice_ = msh`.

- **Saturated -> sealed switch** (`ddbb30e`): capillary porosity losing spanning in all three directions turns `isSaturated_` off, one-way. **Jeff's argument, now in the code:** under periodic BCs the RVE has no surfaces, so a cluster touching a face continues into the adjacent image; only a spanning cluster forms an unbounded path to a real surface. Fires 49.93 h on saturated cem151-neat; 20/20 CSVs identical before it; VOID exactly 0 before, 3.2 % at 28 d; zero `adjustMicrostructureVolumes` errors.

- **EDT cavities** (`bf6b0ef`): `DistanceTransform.h/.cc` (exact Felzenszwalb-Huttenlocher, periodic via 3x row tiling, 57 ms at 100^3) replaces the 7^3-window count, which saturated. Deleted `findDomainSizeDistribution` + `findDomainSize`.

- **Invasion only** (`32acc9b`): **cavity nucleation probability DELETED, not retuned.** Cavitation needs ~150 MPa; this paste reaches ~4 MPa, W*/kT ~ 9e4, and hydrophilic surfaces give no heterogeneous help (the shape factor for a *vapour* nucleus uses the angle through the vapour). Vapour arrives from an air void, and air voids >100 um are larger than the RVE — Jeff's point — so one invasion front. 7 d: **1711 clusters -> 10**, singletons 0.8 % -> 0 %, largest 5,425 -> 63,851 voxels (95.6 % of void). Clusters are **ramified (Rg/Rg_sphere 1.2-2.4), not spherical**. Capillary depercolation 76 h -> 484 h. Cost +5 % after profiling showed the first version's real cost was a per-site `callRNG()` and a 500 k sort, not the EDT.

- **Shrinkage + humidity outputs** (`05c8b87`): `_Shrinkage.csv`, `_Humidity.csv`, `Homogenization.h/.cc` (self-consistent; Jeff chose it over Mori-Tanaka; under-relaxed 0.5; convergence vs the fixed Voigt reference). **Chemical shrinkage is trustworthy: 0.0569 mL/g solid, 7.5 vol% at 28 d** (lit. 0.06-0.07 at full hydration; S70's 7.7 %), from `getGEMVolume()` minus new `cumulativeWaterImbibed_`. **Autogenous strain ~10x low — framework only, do not quote** (no creep; quantized tension; Ks 21.7 GPa looks low, audit `elasticModuli_`). No final-set datum column: SC has no usable stiffness until 10 h vs final set 4.4 h, and subtracting it gave +800 ue of apparent *expansion*.

- **100 nm - 1 um gap** (`331513d`): meniscus now log-interpolated within its bin (16 -> 107 distinct diameters; changes results, since `getKelvinRH` feeds the rate throttle). **An EDT-based capillary PSD was investigated and REJECTED on measurement** — it runs *upward* from 1000 nm (median exactly 1000 at every age), implies only 0.025-0.287 MPa vs 3-10 MPa from gel pores, is nearly exact by 28 d (92 % at the floor), and would cost ~50 % runtime. **Literature: 100 nm - 1 um is a VALLEY, not a shoulder** — PDC-MIP bimodality (0.8-10 um and 0.01-0.1 um, 28-370 d) + Muller/Scrivener NMR (1, 3, 10 nm, then capillary >0.5 um) — so a linear fill would have overstated it. `CAPILLARY_BRIDGE_SHARE = 0.15` (uncalibrated) moves the **meniscus position only**, deliberately not volumes/saturation, because `emptySubVoxelPorosity` walks the master PSD largest-first without checking scale and would drain bridge volume twice. Meniscus now walks 783 -> 123 nm over 272-308 h, tension 0.37 -> 2.34 MPa, in place of a decade-wide jump.

- **Reference facts:** **cem151-neat is w/c = 0.443**, essentially ON the Powers limit for complete sealed hydration — which is why sealed vs saturated DOR differ by only 0.4 %; **use w/c 0.30-0.35 to make curing modes separate**. RH throttle barely engages (h0 = 0.70, sealed Kelvin RH >= 0.97). At 28 d: Kelvin 0.9704, activity 0.9527, internal 0.9245 — **only the Kelvin term puts the liquid in tension**. `initMicroVolume_ - microVolume_` is NOT chemical shrinkage. A new `.cc` needs `cmake ..` (GLOB cache). Doxygen hazard: `4 G*/3` and `(G*/6)` contain `*/` and close the comment block.

- **POST_ALPHA:** (1) autogenous shrinkage from a fixed-volume RVE (Biot-Bishop; every input exists); (2) the 100 nm - 1 um representation gap, rewritten after measurement with the three remaining options.

- **Next:** late-age nucleation-into-VOID moisture rule (meniscus-diameter per-phase proxy, decided 2026-09-24) — it is what re-fragments cavities once electrolyte runs out (10 clusters at 7 d -> 7,096 at 28 d, 70 % singletons).

---

### Session 74 (Sep 29-30, 2026): side-by-side review practice, moisture rule, GEMS meniscus gap, low-w/c stall

Full narrative: `docs/session74_summary.md`. Nothing pushed at time of writing.

- **Working practice changed.** Jeff split his tmux window to read backend source alongside the discussion, and asked for **`file:line` BEFORE the plan**, then what that code currently does, then his look, then the edit. Generalized from the CNT thread to all backend work in `feedback_cnt_supervision_and_stl.md`. Also recorded there: anchor header insertions on the END of the previous function body or the `/**` opening the next docblock — never on a function signature, which splits a docblock from its function (Jeff had to repair one).

- **Moisture rule for late-age nucleation into VOID (LANDED).** `ChemicalSystem::getPoreSizeDistributionRef()` (const ref, no copy); `Lattice::buildMoistPhaseTable()` (one flag per phase: any sub-voxel pore row finer than the meniscus?); `Lattice::hasMoistNeighbor()` replacing `hasPorousSolidNeighbor`; `Site::isPorousSolid` deleted (one caller). Two behavioral changes: **ELECTROLYTE now qualifies** (was excluded by `> ELECTROLYTEID`) and the solid test asks about **water** not **pores**. **Result: no change at w/c 0.443** — the rule is more permissive early, and CSHQ gel pores (1-3 nm) stay far below the ~70 nm meniscus so CSHQ reads moist throughout.

- **`nucleatePhaseAff` is dormant, and the terminology is twisted.** Both call sites commented out between `d248f87` (2024-10-30) and `f26b8bc` (2024-12-24), **no commit message mentions it**. Jeff's history: he and Florin Nita used opposite definitions — for Jeff, CSHQ on alite is *heterogeneous nucleation*; for Nita that is *growth* and "nucleation" meant only the homogeneous no-preferred-site case. **Affinity is NOT lost** — it lives in `growPhase`'s roulette wheel (`Lattice.cc:1748-1765`), contact-angle-derived since `d248f87`. What is lost is affinity in the nucleation *fallback*, which fires exactly when a phase has no surface of its own. **Decision: keep it, restore as its own change.** See `reference_nucleation_vs_growth_terminology.md`.

- **GEMS does not know about the meniscus** (Jeff's question). No capillarity anywhere in GEMS3K; `getWaterActivity()` is raw `Get_aDC`; `P_ = 101325` fixed. **The Kelvin factor IS the Poynting term for water** (V_w·σ/RT = 0.0292 vs −ln(0.9704) = 0.0300). **A pressure grid cannot fix it** — GEMS has one P per node while an unsaturated pore has liquid and solid at different pressures; also `nPp = 1` and the liquid would be at −3.9 MPa absolute, outside the water EoS. **Correct fix: shift G°(H2O@) by RT·ln(h) via `Set_DC_G0` (`node.h:1228`)** and let GEMS re-equilibrate; patching per-phase SI is basis-dependent. **Step 1 LANDED** (report-only): `getMicroPhaseWaterStoich` + `<job>_SI_MeniscusCorrected.csv`. **Step 2 ON HOLD** pending low-w/c results. Diagnostic surprise: ettringite's 32 waters are irrelevant (SI already 0.008 by 168 h); what matters is **phases poised at SI ≈ 1** — `monosulf-AlFe` 1.11 → 0.925 and `C3AH6` 0.999 → 0.834 at 672 h, precipitating to dissolving. Jeff's qualification: with CaCO3, carbonate stabilizes AFt while RH destabilizes it ~2.7× more than AFm, so the two compete — filed as a paper idea (`project_paper_idea_rh_co2_phase_stability.md`).

- **Low w/c (0.32, Jeff's UI-generated microstructure) exposed a stall.** Set 1.77/3.32 h, depercolation 62.9 h, Kelvin RH 0.936, tension 9.07 MPa, K 12.63 GPa — all far stronger than w/c 0.443. **But it stopped at 84.9 h, DOR 0.570, with 69.5 % of pore volume still holding water.** Two fixes: (i) **provenance** — `thames.cc:742` ignored `mex.getExcp()` so every graceful stop was recorded as `success: false` / "No specific error reason recorded"; now branches on the flag and reports `exit_reason: "Simulation ended early: no more water in system"`. (ii) **water accounting** — `emptySubVoxelPorosity`/`fillSubVoxelPorosity` **overwrote** their return value instead of accumulating, so the caller saw only the last bin's contribution and declared the system dry. **The fix moved the failure, not removed it**: the run now grinds at the 1e-5 h timestep floor with DOR frozen. Gel water is accounted for but not *made available*. POST_ALPHA filed with three candidates; interacts with Step 2.

- **micgen outside the UI silently mislabels phases.** micgen writes the ids it is given, leaving **a gap at id 8** (`AGGSLAB`, unused in a neat paste); the UI closes it afterwards via `mix_design_panel.py::_remap_phase_ids_to_sequential`. Driving micgen from a saved `_input.txt` skips that, shifting every phase above the gap one id high — which invented 0.6 vol% **portlandite in a starting microstructure**. Also means `<op>_input.txt` **cannot reproduce its own operation**. Ruled out: binary version and correlation files (identical); the speed difference was CPU contention. POST_ALPHA filed with three candidate fixes.

- **`filehandler.c` diagnostics** (the 2004 NIST function shared by micgen/elastic): early guard for a NULL/empty filename naming the likely missing `-w,--workdir`, plus `strerror(errno)` on the four failure paths. **This file is CRLF** — first edit attempt matched nothing (S71 lesson), caught by assertion before any write.

- **POST_ALPHA filed (4):** micgen headless mislabeling + `_input.txt` fidelity; autogenous shrinkage from a fixed-volume RVE; gel-water availability / timestep-floor stall; dead `volfracsat` mutation in the two sub-voxel functions (Jeff's question — nothing reads it before the recompute, so deleting is provably behavior-preserving and retires both the ordering inconsistency and the divide-by-zero surface).

- **Next:** settle gel-water availability together with Step 2 of the meniscus correction; then restore `nucleatePhaseAff`.

---

### Session 75 (Sep 30, 2026): GEMS database rebuild reconciled, verified, installed

Single-thread session serving one end: get 298.15 K onto the DCH temperature
grid so Step 2 of the meniscus correction can write `G0(H2O@)` at the run
temperature. Full narrative: `docs/session75_summary.md`.

- **Why it was blocked.** S74's `applyMeniscusWaterCorrection` was inert: the guard at `ChemicalSystem.cc:4458-4464` needs `fabs(T_ - TKval[j]) < Ttol`, and on the old 2 K grid 298.15 K sat exactly `Ttol` (1 K) from both neighbours, so the strict `<` failed and it warned-and-skipped every step. Widening `Ttol` in S74 crashed GEMS at construction — which is how the `strainenergy` out-of-bounds read was found and fixed in `5190772`.
- **Rebuild attempt 3 accepted.** `nIC 14 / nDC 198 / nPH 100 / nPS 11 / nDCs 109` all exact; T 278.15-354.15 K at 2 K with **298.15 exactly on grid**; P 1-1001 bar, 6 points, ambient exact. `Ca(HSiO3)+` and `Si4O10-4` deliberately excluded by Jeff (speculative per the DB author) — **their absence is not a defect**. Earlier `Ptol`-tightening recommendation withdrawn: at 20 MPa spacing, 50 kPa only ever matches the exact point.
- **Reconciled.** 46 renames new-to-current (17 phase, 29 DC), each proven by both identical stoichiometry and identical list position, scoped to the `PHNL`/`DCNL` blocks so quoted-token replacement cannot collide (`'ettringite'` vs `'ettringite05'`). Then the two G0 offsets by **name**, broadcast across all 234 T x P slots: C3S -65,211.81 and C3A -206,549.59 J/mol. Audit: name lists identical including order; exactly two G0 lines differ from the fresh export; everything else byte-identical to it.
- **Verified at 298.15 K:** C3S ln K **-50.70**, C3A **-48.75**, Portlandite log Ksp **-5.2002** (control; the old file could only give -5.1895 because it had to interpolate). **Verification trap:** C3S reads -41.05 in the HSiO3- basis and -50.70 in the H4SiO4/SiO2@ basis S56 calibrated in — use `C3S + 3 H2O -> 3 Ca+2 + SiO2@ + 6 OH-`.
- **Installed** over `src/data/gems/thames-{dch,dbr,ipm}.dat` with `*.pre-dch-rebuild-20260930` backups, after a clean backend rebuild (the old `bin/thames` predated the `strainenergy` fix and would have died on this DCH). Repo `.lst` manifests unchanged; the export's `thames-new-*.lst` discarded; IPM `<ID_key>` left as `"Pyrr G thames-new"` (GEM-Selektor record key, unused at runtime). **`src/data/gems/` is ignored wholesale** by the `Data/` rule at `.gitignore:227`, case-insensitively on macOS — backups need no gitignore work, but new files there are untracked.
- **Smoke test** (Ca11mM): exit 0 in 29 s vs 27 s, DBR at `TK 298.15`/`P 100000` both exact, peak total_Si 104.8 uM vs 104.6 and final [Ca+2] 9.858 vs 9.857 mM — the 0.2 % shift is the 1 K grid change, not a regression.
- **`strainenergy` DEFERRED entry corrected.** It claimed the index mismatch was hidden twice over, partly because 298.15 K interpolates. **That guard is now gone** — the reading branch fires on every call. Also found: `ElasticModel.cc:825-826` re-resizes the shared global to `numDCs_`, undoing the sizing fix for the elastic and sulfate-attack paths (`ThermalStrain.cc:2764`, `AppliedStrain.cc:959`); hydration unaffected. The proper fix must settle shape ownership and whether `ElasticModel` should touch a process-global at all.
- **Gel water still untested, and two record corrections.** The 84.9 h w/c 0.32 stall was an Arcanite DC-depletion clamp (S66 KL#2), **not** gel water — my misdiagnosis. Step 2 is verified only as far as "the grid-point path constructs and runs"; the smoke fixture is saturated so the shift is zero by construction and the correction has never been seen to fire. **Next session, first thing:** sealed w/c 0.32 from the UI microstructure `cem151-w32-neat`, Arcanite and Thenardite pencil-edited to Thermodynamic, 672 h, Step 2 live. See memory `project_gel_water_handoff.md`, which now opens with it.
- **Loose end flagged not taken:** `ChemicalSystem.cc:4453-4455` still says "a run at 298 K writes the 297.15 K point", now false.

---

### Session 76 (Oct 1, 2026): w/c 0.32 run, meniscus reporting fixes, C-S-H gel outputs

Full narrative: `docs/session76_summary.md`. Submodule `924de7a`, `b21ed21`; super-repo `93f67efd`, `a24b59fd`. All pushed.

- **The w/c 0.32 run** (sealed, `cem151-w32-neat`, Arcanite+Thenardite Thermodynamic) passed 85 h cleanly, confirming the S75 diagnosis, then **stopped at 96 h, DOR 0.587, on space**: CSHQ needed 2799 voxels, electrolyte 0, only 315 moist VOID sites. Gel water still untested; the physical fix is C-S-H densification.
- **`924de7a`:** `MeniscusG0Shift(J/mol)` column (Step 2 confirmed live, -112 J/mol at 96 h); meniscus flicker was a **floating-point artifact** (1e-19 remainder, `0.50-(0.50-1e-19)=0` walked the drain to the 100 nm bin) — fixed with `min(available, remaining)` and `SUBVOXEL_REMAINDER_TOL`; pore-size rebuild before the three meniscus-reading writers so output matches what the kinetics use; `runmeta::finalize` on the space-exhausted stop (sidecar was stuck at `in_progress`).
- **`b21ed21`:** `_CSH.csv` gains GelPorosity, SolidDensity, SatGelDensity, H2O/Si, GelPoreSaturation, Psi (Königsberger ψ on the Allen basis via function-local constants; no GEMS molar volume touched). **`_CSH.csv` and `_CSratio_solid.csv` composition was frozen at input-DBR values (Ca/Si 1.6046) in every past run** — `pGEMPhaseStoich_` was filled only at construction; now refreshed.
- **Literature** (Königsberger 2016, Muller 2013, Jennings 2008, Allen 2007): gel porosity is packing not Ca/Si; master curve ρ_gel(ψ) independent of w/c; regime III φ = ψ → 0; no floor; largest gel pores first (inference).
- **Evidence:** GEMS CSHQ solid is 2.25 g/cm³ with ~2.86 H₂O/Si. THAMES gel density flat ~1.715 for w/c 0.32 and 0.443 (coincide); crosses Königsberger Eq. 42 at ψ ≈ 0.59 — too dense early (~25 %), too light late (~7 %). Figure `~/Research/THAMES-Tests-2026/Figures/gel_density_vs_psi.png`. Matching Eq. 42 would give ~1.9× more C-S-H voxels early — step 2 changes setting/percolation, not just late age.
- **Next:** Jeff's five densification decisions (main one: replace composition φ with φ(ψ)), then steps 2-5. See memory `project_gel_water_handoff.md`.

---

### Session 77 (Oct 2-3, 2026): C-S-H densification landed, generality-tested

Full narrative: `docs/session77_summary.md`. Submodule `2110309`, `e6312b6`; super-repo `13163f69`, `46755d44`. All pushed.

- **MSMSE Fig. 9 image bug** (`2110309`): image/PSD trigger tolerance 0.0167 h -> 1e-9 h (rounding tolerance, not zero: the clipped step can land one ulp short). MSMSE frozen build is `c6f84fb` (S38) — none of S55+ fixes in the manuscript runs.
- **Step 2** (`e6312b6`): CSHQ gel porosity from Königsberger ψ (Eq. 42/13, onset held above ψ 0.942), exact conversion to the GEMS-solid basis; φ = 0 at ψ = 0.221. `GelDensificationParameters.h`, `ChemicalSystem::calcCSHPsi` (shared with `_CSH.csv`), optional `gel_densification` block (`enabled:false` byte-identical), `corPorCSHQ` deleted.
- **Gel-envelope rule (parameter-free):** solid growing -> envelope may not shrink; solid shrinking -> envelope between proportional shrink and unchanged; committed only on accepted steps. Without it w/c 0.32 lost C-S-H voxels after 160 h. **Jeff's standing bar: rules must generalize, not fit one run** — my first version would have blocked carbonation/leaching; the unit test (`test_gel_densification.cc`, 19 checks) found the second gap.
- **Generality:** sealed w/c 0.32 (672 h, DOR 0.697; was 96 h/0.587), sealed w/c 0.443 (envelope never binds), saturated w/c 0.443 (depercolation 49 -> 21 h), saturated fly ash, sealed 10 % limestone `cem151-w32-0p1LS` (672 h vs out-of-room at 100 h). DOR unchanged where both ran full length; setting/percolation earlier everywhere.
- **Pitfalls:** never copy GEMS `.dat` files from a UI op folder (alpha-3 DB); `dist/THAMES.app` runs the alpha-3 backend; restart from a hydrated image re-equilibrates (unsupported); fixed CO₃ in sealed paste breaks GEMS regardless (filed, with the fatal `calculateSI` failure and its provenance gap).
- **Docs:** `docs/gel_densification.tex/.pdf` + figures — Jeff's eyes-only explainer, deliberately untracked.
- **Next:** step 4 (largest gel pores first), `wmc0_` restamp, then the gel-water drawdown test at w/c 0.32.

---

### Session 78 (Oct 12, 2026): DEFERRED corrections, the temperature bug, the sum-tree port

Full narrative: `docs/session78_summary.md`. Submodule `57c6484`, `dbc9751`; super-repo `bc86a648`, `23ef7b45`, `a4a7cd98`, `b11498ac`. All pushed.

- **DEFERRED corrections.** Two of Jeff's CCRL 168 entries compared `c6f84fb` with the UI backend `f7959659`, which is the **alpha-3 build, not current code**. Its sealed-run water gain is the S55 bug fixed in S70; current code conserves H/O through 672 h. Real remaining issue: the **released alpha-3/3.1 binaries still create water** in sealed runs. **Lesson: the UI app (`dist/THAMES.app`) runs its own frozen backend; never call it HEAD.**
- **Temperature bug fixed (`57c6484`).** GEMS always ran at the DBR's 298.15 K (`parseDoc` never read `environment.temperature`); only kinetics used the requested T. Now read, range-checked (278.15–354.15 K), applied to GEMS, lattice and `.report`. Also: GEMS used grid data directly within `Ttol` = 1 K on a 2 K grid (up to 1 K error) → `Ttol` = 0.01 K in code (`GEMS_GRID_T_TOLERANCE`); meniscus correction now writes all (T, P) grid points so it works at any T. 298.15 K byte-identical; verified at 296.15/297.15/313.15 K. **Pre-fix runs at T ≠ 298.15 K (e.g. CCRL 168 at 23 °C) used 25 °C thermodynamics.**
- **Sum-tree port (`dbc9751`).** Fenwick-tree weighted picks in growPhase/dissolvePhase/transformPhase; per-cycle cost N⁶ → N³ (N = 200 C168 672 h run: 31 min). Exact mode proven byte-identical at N = 32–100 and sealed w/c 0.32; then **pure mode only** (old scan deleted; also byte-identical at N = 100). `THAMES_SUMTREE_CHECK` self-test kept; `test_sum_tree.cc`. `transformPhase` untestable by a run (stale sulfate-attack fixture; filed).
- **Next:** densification step 4 (largest gel pores first), `wmc0_` restamp, gel-water drawdown test.

---

### Session 79 (Oct 13, 2026): densification step 4, Known Limitations published, alpha-4 plan

Full narrative: `docs/session79_summary.md`. Submodule `af0c95f`; super-repo `6bc12300` + wrap-up. All pushed.

- **Step 4a (largest gel pores first) REVERTED.** φ 0.73 → 0.18 emptied the CSHQ curve above about 4 nm; with no pore capacity between 4 and 1000 nm, the sealed meniscus flip-flopped between about 2 nm (RH 0.35, kinetics off) and 1000 nm (densification water refloods VOID). Proportional scaling stays.
- **Step 4b LANDED (`af0c95f`):** `Lattice::restampWettingWeights` brings old sites' `wmc0_` up to date. Neutral: setting-time shifts are seed noise (two seeds differ by up to 0.46 h); sum-tree self-check clean.
- **DEFERRED (2):** setting-time seed noise (calibrate over seeds; seed hardcoded at `thames.cc:139`); erratic capillary-depercolation event in sealed runs.
- **Physics:** option B (tracked sub-voxel pore population) comes after alpha-4 and will be designed together with inner/outer-product C-S-H. Jeff: densification proceeds outward from clinker. Shell throttle and proximity both hinge on D through inner product (a 1 µm rim limits only if D ≲ 10⁻¹⁵–10⁻¹⁴ m²/s). Memory `project_late_age_csh_pore_physics.md`.
- **Known Limitations 9–12 published** on alpha-3 and alpha-3.1 (water creation, 25 °C equilibrium, `_Enthalpy.csv`, early stop shown as Completed).
- **Next: alpha-4.** Four DEFERRED items wait. Steps: release notes → version bump → macOS build and bundle smoke test → draft release → Windows build (first since S66; expect MinGW fixes) → publish.

---

### Session 80 (Oct 14, 2026): alpha-4 steps 1-4 — notes, version bump, macOS build, draft release

Full narrative: `docs/session80_summary.md`. Commit `c61752dd` (pushed).

- **Release notes** `release-notes-alpha-4.md` (Jeff-edited; no longer pure ASCII). **Version** `1.0.0-alpha.4` in `app_info.py`, `.iss`, spec CFBundle strings.
- **macOS build:** backend `af0c95f1`, DCH sha256 `51521ce7…`; PyInstaller with the S67 GTK exports worked first time. Jeff's sealed w/c 0.32 UI run completed 672 h with all new CSVs. The hash isn't visible via `strings`; check `version.h` or a sidecar.
- **UI fixes from the smoke test:** Data Plots list was hardcoded (two copies) → one `CSV_PLOT_FILES` table, 12 categories incl. DOR, pH, Humidity, Shrinkage, CSH, Percolation, meniscus-corrected SI; Hydration microstructure dropdown alphabetical; Operations page newest first (prepend + queries ordered by id). Two DEFERRED items closed.
- **Draft prerelease** with `THAMES-1.0.0-alpha.4-macOS.zip` (sha256 `e613388c…`); no tag until publish.
- **`post-session-sync.sh` does `git add -A`** — would commit Jeff's untracked gel-densification files; commit by name.
- **Next: step 5 on Windows** (sync, `build-windows.sh clean`, PyInstaller, Inno Setup, smoke test), then step 6 (upload installer, edit Downloads line, publish).

---

### Session 81 (Oct 14, 2026): alpha-4 Windows build, timestep crawl fixed, Stop button fixed

Full narrative: `docs/session81_summary.md`. Submodule `243c616`, super-repo `3f5c9433` (both pushed).

- **Crawl, not hang.** Windows smoke test (cem151 w/c 0.32 sealed) sat at 213.65 h: a sub-voxel Anhydrite remainder made the kinetics limit shrink dt by exactly 0.95 per cycle (Zeno). A rerun crawled at the 1e-5 h floor at 93.68 h on Gypsum/Bassanite but escaped after ~900 cycles. Same inputs and hash on the Mac never went sub-voxel (floating-point divergence despite the shared seed); the mechanism is platform-independent (seen on macOS in S41).
- **Voxel floor (`243c616`):** `dt = f·max(|n|, n_vox)/|r|`, `n_vox = 100/(N·1e6·V_m·ρ_0)` (per-100-g frame); the S62 clamp clears the remainder in one step. `KineticTimestepLimit.h` + `test_kinetic_timestep_limit.cc` (16 checks). Runs: 1454 → 439 cycles; Jeff's installed-app rerun 462 cycles, 8.6 min, DOR 0.698.
- **Stop button:** hydration Popen lives in `THAMESExecutionService`, so the Operations panel's Stop marked Cancelled and left `thames` running. Now cancels via the service, kills any `thames`/`micgen` whose cwd is the op folder, marks Cancelled only when none remain. Jeff-verified in the UI.
- **Notes:** Fixed #9/#10; KL 2 and 4 removed, list renumbered 1-12. DEFERRED entries LANDED.
- **Installer** `THAMES-1.0.0-alpha.4-win64-setup.exe` (sha256 `3d07448e…`), copied to the Mac. Windows has no `gh`.
- **Pitfalls:** Windows op folders copied to the Mac need CRs stripped from `input.in`/`thames-dat.lst` (`getline` keeps `\r`); DCH sha256 differs across platforms only through `core.autocrlf`.
- **Next (Mac):** commit the Mac's DEFERRED edit, pull, rebuild (`243c616`), zip, smoke test, update the draft body (renumbered KLs), replace the stale mac zip, upload the installer, publish.

### Session 80, continued (Oct 14-15, 2026): alpha-4 PUBLISHED

Narrative appended to `docs/session80_summary.md`. Super-repo `a652d47a`, `53d9e597`, `7bff8fd0`, `49c5b1e2` (all pushed).

- **Released:** https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.4. Prerelease, published 2026-10-15T03:06Z. Assets: mac zip (backend `243c6165`, sha256 `d07b5a45…`) and Windows installer (`3d07448e…`).
- **Tags:** super-repo `v1.0.0-alpha.4` at `49c5b1e2`. It was moved there from `53d9e597` before publishing; the change is docs only, with the same submodule pointer. Submodule `v1.0.0-alpha.4` and `v5.2.0` at `243c616`.
- **Backend version never bumped.** CMake has reported 5.2.0 since Nov 2025, so the alpha-3 and alpha-4 backends both report 5.2.0. Filed in DEFERRED: bump to 5.3.0 or 6.0.0 in the first backend commit, then on every backend-changing release.
- **Filed, also Known Limitations 13–14:** a stopped run's `run_metadata.json` stays `in_progress` (Stop kills before finalize; fix it in the UI); the Hydration page's Resolution field is unused (the backend reads the image header).
- **Windows wc32 inputs on the Mac** (old `af0c95f1`): both ran 672 h without collapse; the sulfates never went sub-voxel (S81: floating-point divergence).
- **Pitfalls:**
  - `pre-session-sync.sh` is CRLF and won't run on macOS: do its steps by hand (backup branch, `pull --rebase`, `submodule update`).
  - `build-macos.sh clean`, not `make`, to restamp the git hash.
  - Commit only when asked.

### Session 82 (Oct 15, 2026): backend 6.0.0, Resolution field removed, tutorial project started

Full narrative: `docs/session82_summary.md`. Submodule `c380cb6` + super-repo `d2a9c036` (pushed); `15aee172` + wrap-up local, not pushed.

- **Backend 6.0.0** (`c380cb6`): CMake MAJOR 6; `VERSIONBUGFIX`, back-compat `VERSION*` macros and unused `THAMES_HYDRATION_VERSION` deleted; `Lattice.cc` and `AppliedStrain.cc` use `THAMES_VERSION_STRING`. Image headers now `#THAMES:Version: 6.0.0`. Submodule on branch `main`. **Bump again on every backend-changing release.**
- **Resolution field removed** from the Hydration page (`15aee172`): widget, config field, `to_dict`/`from_dict`, Load Operation restore. Old configs with `"resolution"` still load. Files stayed CRLF.
- **Tutorial videos** moved to their own project, `~/Teaching/Tutorials/THAMES-Videos/`, with its own memories.
- **Open:** push when Jeff says; alpha-3/3.1 pages pointing to alpha-4; CRLF sync scripts; stopped-run sidecar fix; backend CRLF stripping on stdin paths.

### Session 83 (Oct 16, 2026): four DEFERRED items closed; densification/meniscus code map

Full narrative: `docs/session83_summary.md`. Submodule `c23c5a8`; super-repo `c4c2f62b`, `ffaeebde`, `255d18da` + wrap-up (all pushed).

- **Stop** writes `exit_reason: "Stopped by user"` (`exit_code` null) into a still-`in_progress` sidecar; Jeff-verified.
- **CRLF `input.in`** runs on POSIX: `readInputLine` in `thames.cc` drops a trailing `\r` at the four file-name reads (`c23c5a8`).
- **Sync scripts LF**, `.gitattributes` `/*.sh text eol=lf` (root-anchored; unanchored would hit 53 vendored zlib scripts). **The Mac can now run `./pre-session-sync.sh`**; untested on both platforms. Never run the sync scripts as a test (they take no arguments).
- **Final time** range is 365 d in the chosen unit; the number is kept, not converted.
- **Code map** `docs/gel_meniscus_code_map.{md,pdf}` (untracked): function, `file:line`, commit, one-line purpose for gel densification and meniscus tracking.
- **Next:** science — where/how gel densification happens (proximity to clinker, option B) and the 100 nm-1 um PSD gap. Start from memory `project_late_age_csh_pore_physics.md`.

### Session 84 (Oct 19, 2026): pore populations re-examined; Allen-basis gel porosity reported

Full narrative: `docs/session84_summary.md`. Submodule + super-repo wrap-up (pushed).

- **`pre-session-sync.sh` works on macOS** (first real run after the S83 LF conversion).
- **The CSHQ pore curve mixes three NMR populations** (from Naber 2020): 0.1-2 nm interlayer (25 %), 2-10 nm gel (36 %), 20-100 nm interhydrate (39 %). Konigsberger's phi is gel-pore porosity only (interlayer is in the Allen solid; interhydrate is capillary), so the interlayer and interhydrate bins are gel volume with wrong size labels. **Muller 2013 sizes adopted** (0.85 / 2.5 / 8-10 nm).
- **Water inventory:** relabeling changes no water, envelope or voxel count. But ~1.07 H2O/Si of NMR gel water sits inside the GEMS CSHQ solid (17 % of gel water at 24 h, 41 % at 28 d), invisible to PSD/Kelvin; `GelPorosity` in `_CSH.csv` is GEMS-basis and under-reports Muller's.
- **Landed:** `_CSH.csv` column `GelPorosityAllen` (0.397 vs 0.235 at 28 d, sealed w/c 0.32); Allen constants at file scope in `ChemicalSystem.cc`; other columns byte-identical.
- **Next:** gel curve = Muller gel pores only (log-normal, with width); fine capillary class (~8 nm to voxel size) carried by hydrate voxels, calibrated on Muller Fig. 2, resolution-aware; retire `CAPILLARY_BRIDGE_SHARE`. Memory `project_late_age_csh_pore_physics.md`.

### Session 85 (Oct 20, 2026): new banner, version label, tagline, app icons

Full narrative: `docs/session85_summary.md`. Commits `ce553bbc`, `beb3d83e` + wrap-up (pushed).

- **Home page:** single banner image `icons/thames-banner-light.png` (from the tutorial project's `Graphics/Tools/banner.py`, white paper), HiDPI-sharp; tagline "An integrated cement hydration simulation package using the GEMS3K library".
- **Version label** showed VCCTL's hard-coded `10.0.0`; `application.py` now uses `app_info.APP_VERSION` (`v1.0.0-alpha.4`), also in exported project metadata.
- **Icons:** teal tower tile in `icons/thames-icon.png`, `icon.ico`, `icon.icns` (macOS on Apple's 824/1024 grid); same file names, no spec change.
- **Left:** `app_name = "VCCTL"`, NIST epilog, app ID `edu.tamu.vcctl.gtk`.
- **1.0.0-alpha.4.1** (`c2305717`): internal build for the tutorial videos, no tag/release; installed at `~/Applications/THAMES.app` (backend 6.0.0 `6e49f9a7`); `dist/THAMES.app` is this build.

### Session 86 (Oct 22, 2026): alpha-4.1 prepared as a public prerelease

Full narrative: `docs/session86_summary.md`. Commits `78767261`, `effc5e56` + wrap-up (pushed).

- **Decision:** publish 1.0.0-alpha.4.1 as a separate prerelease (alpha-3.1 pattern); the video Ep 2 end card points to `/releases`.
- **Results unchanged vs alpha-4:** smoke fixture, 33 files identical except `_CSH.csv`'s added `GelPorosityAllen` column.
- **Draft prerelease** created with the macOS zip (sha256 `04707cf6…`) and `release-notes-alpha-4.1.md`; no tag until publish.
- **Next:** Windows build per `docs/alpha-4.1-windows-build.md` (rebuild backend to 6.0.0), then on the Mac upload the installer, publish, tag backend `v6.0.0` at `6e49f9a`.

### Session 87 (Oct 30 - Nov 5, 2026): kinetics bugs filed, UI list in the repo, alpha-4.2 UI fixes

Full narrative: `docs/session87_summary.md`. Commits `ec9be522`, `965985bd`, `0d2b00bb`, `495e3e36` + wrap-up (pushed). alpha-4.1 published 2026-10-22 (tag at `958792fb`, backend `v6.0.0` at `6e49f9a`).

- **DEFERRED (latent bug classes, from S55 `94bd4b0`):** kinetic precipitation capped by one stand-in ion (`HCO3-` for C) instead of the element's total in solution, while the timestep limit uses the uncapped rate; kinetic dissolution overshoots a small aqueous pool. Together they made a limestone rerun take 16,831 cycles with a sawtooth. Also filed: limestone 5 h `E06IPM` stop needing `SO4_CO3_AFt`.
- **UI to-do list is now `docs/UI-Issues.md`** (moved from the unversioned tutorial folder). Its top section is the alpha.4.2 / alpha.5 release triage.
- **`0d2b00bb`, alpha-4.2 UI fixes (Jeff-tested):** hydrotalcite / zeolite P no longer duplicated as two phases (rerun-verified); Load from previous locks only starting-microstructure phases; Kinetics column; Pozzolanic list; scroll guard; menu tabs; Fullscreen; log noise; Mix Design limits. Operations Delete no longer raises `files_store` AttributeError: the hidden Files sub-tab's 722 lines of file-browser code deleted.
- **Load from previous reruns from the original microstructure;** starting from a later age needs backend restart support (alpha.5 decision).
- **alpha-4.2 macOS side done (Nov 5):** version bumped, notes `release-notes-alpha-4.2.md` (Jeff-edited), zip built + smoke-tested + installed in `~/Applications`, draft prerelease created (`ddf10f36`). Backend unchanged (6.0.0, `6e49f9a`).
- **alpha-4.2 PUBLISHED 2026-11-11:** https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.4.2 (prerelease, tag at `61a77821`; Windows installer 623,568,930 bytes, sha256 `97bac2b3…`; no backend tag). alpha-4.1 page amended with Known Limitations 15–17.
- **Also (Nov 11):** DEFERRED icon entry corrected — `48-database`/`48-statistics` warnings are log noise (custom fallback loads them); a GTK `missing-image-ltr` warning means one unknown image is blank.
- **Next:** alpha.5 after the video series (triage in `docs/UI-Issues.md`); science thread from memory `project_late_age_csh_pore_physics.md`.

### Session 88 (Nov 17, 2026): alpha-4.3 fixes, log-normal PSD bug, VCCTL PSDs recovered

Full narrative: `docs/session88_summary.md`. One super-repo commit (UI/data only; backend 6.0.0 unchanged).

- **Grading editor:** entry is cumulative % passing, storage stays % retained (`passing_to_retained`/`retained_to_passing` in `widgets/grading_curve.py`; no pan row, so material past the end sieves counts on them); standard plot; Preset/Type/Normalize/Smooth removed; coarse table gains No. 8 and No. 16. Migration `20261117_01` fixes C-33 and #57 (mid-band) and deletes two junk templates. Also fixed `.gdg` import/export keys and a file-chooser hang.
- **Elastic (items 2-8):** mixes store applied gradings (`20261117_02`); `cement_psd.csv` copied into hydration folders; Elastic form read-only, ITZ always on (what-if overrides rejected for provenance, in DEFERRED); unique `-01`/`-02` operation names (`utils/operation_names.py`) — reused names used to overwrite files and delete records; ITZ viewer `#` line; Effective Moduli labels; air max 0.15; `ConcelasStatus.txt`; no stray `.gdg`. **8c open** (fixed densities vs SGs).
- **Log-normal PSD bug since S7:** micgen used density, not CDF differences (MyCement d50 0.74 vs ~9 µm). Fixed; micgen and `cement_psd.csv` now use the **stored PSD table for every mode** (measured PSDs never carry a model). "Std Dev" → "σ of ln(d)".
- **VCCTL measured PSDs recovered** from `~/Code/VCCTL` Derby DB (readable only at `f2eb05a0^`) → `docs/reference_data/vcctl_psd/`. Migrations `20261117_03_split_shared_psd` (Duplicate shared PSD records) and `_04_vcctl_measured_psd` (ustype1 = cement151, cement116, cement168, sacci-425). dh/cementhoc/cementotc/cementrci: no data anywhere yet.
- **Rule:** import checks must use a scratch HOME — two checks migrated Jeff's real DB this session (memory `feedback_scratch_home_for_imports.md`).
- **Nov 18:** grading import rescaling, item 8c (SG-based volume fractions), one Operations record per Elastic run; notes + version bump. **Bundle ship-blocker:** `MigrationManager.__init__` mkdir failed inside PyInstaller, so no migration ran in any packaged release since alpha-3; fixed (`563d949a`). macOS zip in a draft prerelease (sha256 `2d218c10…`).
- **alpha-4.3 PUBLISHED 2026-11-19:** https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.4.3 (prerelease). Assets replaced the same day (S89): tag moved to `04bb3164`, mac zip sha256 `a9973c6b…`, Windows installer `bf6d1f34…`. Known Limitations A-G added to the alpha-2 through 4.2 pages (alpha-3's body is CRLF).
- **Next:** tutorial Ep 7 re-record and Ep 8; alpha.5 after the series (DEFERRED: migration errors invisible in `thames.log`; possibly delete the four PSD-less VCCTL cements).


### Session 89 (Nov 19, 2026): to-dos for alpha.5; transport.c and genaggpack.c added

Full narrative: `docs/session89_summary.md`. Commit `8b1d0fb7` + wrap-up (pushed). Planning only.

- **UI-Issues (alpha.5):** log-normal σ default 1.0; aggregate SG/K/G as editable per-mix fields replacing the source dropdowns (migration from current aggregate rows); Manage Grading Templates into the Grading dialog; Plot Data folded into the Results viewer; any variable as abscissa; **Diffusive Transport page** (output: formation factor; Jeff supplies per-phase diffusivities).
- **`backend/src/transport.c`** (VCCTL; paste-scale CG conductivity + `conctransport()` EMT with ITZ) and **`genaggpack.c`** (random-parking aggregate, one-voxel ITZ, connectivity) added unmodified, not built. Plan: standalone `bin/transport` like micgen, THAMES phase mapping instead of VCCTL ids.
- **DEFERRED research direction:** concrete scale by explicit mesostructure + FE to capture ITZ percolation; ITZ resolution needs ~1e10-1e12 voxels; Jeff to think it over before any work.
- **alpha-4.3 assets replaced (same version):** Mix Design shows aggregate SG/K/G in small green text under each source dropdown; stray `MA107-6-fine_copy_2` removed from the seed DB. **Pitfall:** deleting a release's remote tag turns the release into a draft; move tags with `git push --force origin <tag>`.


### Session 90 (Nov 23, 2026): alpha-4.4 — failed runs shown as Failed, Logs tab; PUBLISHED

Full narrative: `docs/session90_summary.md`. Submodule `a27385f` (tagged `v6.0.1`); super-repo `ff91efbe`, `15852faa`, `360ca40a` (Jeff, Windows), `fde54f52` + wrap-up (all pushed).

- **Ep 9 blocker:** a GEMS failure showed Completed / 100 %. Backend `finalize(1, …)` + `break` exited 0 (`finalize` is first-call-wins); the UI decided status from the return code only. **Backend 6.0.1** exits 1 via `runmeta::recordedExitCode()`; **UI** reads the sidecar everywhere via `src/app/utils/run_outcome.py` (Failed, "FAILED at <t> of <T>: <reason>", fraction reached, one dialog per session; old runs relabeled on load). Ended-early runs stay Completed with step text.
- **Logs tab** (summary + log tail + Refresh) and **Export Logs...** zip; GitHub "Bug report" template asks for it. Windows found the Duration clock kept running on failure (fixed `360ca40a`).
- **Paned pitfall:** details pane is `shrink=False` and a notebook is as wide as its widest page, so any long unwrapped label on any tab pins the divider.
- **Published 2026-11-23** (tag at `fde54f52`); new Known Limitation added to the alpha-2 through 4.3 pages. alpha-3's body is mixed CRLF/LF: splice raw bytes.
- **Nov 24, Pause fixed** (`0072e9cf`): broken since alpha-3 (no process handle on hydration ops); now found by operation folder and suspended with psutil (works on Windows too); Stop enabled for paused runs; Delete refuses them. **4.4 assets replaced**, tag force-moved to `cb77a724`. Play/Start button is a VCCTL demo stub (alpha.5).
- **Next:** 4.4 installed in `~/Applications` (ready for Ep 9); alpha.5 after the series.


### Session 91 (Nov 30, 2026): alpha-4.5 — fixes from tutorial Eps 9–10; PUBLISHED

Full narrative: `docs/session91_summary.md`. Super-repo `d99bcf4a`, `8e3d3b67`, `07c3d942` (Jeff, Windows), `d19e0041` + wrap-up (all pushed). Backend unchanged (6.0.1).

- **CAS2(am)/CAS(am) had no default kinetic model** → Thermodynamic → dissolved in hours; shipped ClassF-FlyAsh is 60 % CAS2(am). Now Pozzolanic with CA2S(am) rates, dissolvedUnits 5/4; also added to the impurity table and the "pozzolan" elastic category (were "unknown"). **Changes fly-ash results.**
- **Play** VCCTL demo stub deleted; Play resumes a paused selection only. **Water Mass tooltip** fixed (binder = all powders). **ClassF-FlyAsh description** "Basic Class F fly ash" (seed + migration `20261130_01`, shipped text only).
- **Published 2026-11-30** (tag at `d19e0041`); KL added to alpha-3 through 4.4 pages (alpha-2 skipped). 4.5 installed in `~/Applications`; Ep 10 unblocked.
- **Pitfall:** `git add src/data/database/thames.db` errors on the `src/data` ignore rule and breaks an `&&` chain, though the tracked file still stages.


### Session 92 (Dec 1, 2026): fly ash in THAMES examined; alpha-4.6 published

Full narrative: `docs/session92_summary.md`. Submodule `cb2e910` (tagged `v6.0.2`); super-repo `15b1aab4`, `3063598d`, `f22ac0ef`, `b6d68b1c`, `41e69dcb` (Jeff, Windows), `3f439bd9` + wrap-up (all pushed).

- **DOR is clinker-only.** The Ep 10 fly-ash deficit (0.73 vs 0.80) came from `setPozzEffectOnPK`: pfk = 0.49 on every clinker PK rate whenever a pozzolan was present. Since all PK terms depend only on D, a constant factor **rescales time** (fly ash at 28 d = plain at 14 d). Unsourced; removed in 6.0.2.
- **PK f(w/c) bug:** used the phase's own DOR instead of the total (Parrot & Killoh 1984, Lothenbach 2008), accelerating lagging belite/ferrite in low-w/c pastes; fixed, base clamped at 0. **PK is blind to space at late age** (shell term, own D only).
- **Pozzolanic rate law broken:** Dove-Crerar quartz alkali terms swamp the user constant; slow term zero-order. Provisional glass diffusion constants 8.3e-7 -> 2.0e-9 (~15 % glass at 28 d for 20 % ClassF-FlyAsh). Silica fume effectively inert with defaults. Saved `kinetic_defaults.json` silently overrides changed built-ins (KL 22).
- **Literature review committed** (`ResearchNotes/`, `Reports/`); Aughenbaugh 2013 / Chancey 2010 LEGS ash: class compositions don't mass-balance; Jeff's NBO/T ranking (C2AS fastest, CAS2 slowest).
- **alpha-4.6 published 2026-12-01** (tag `3f439bd9`), KL 18-22. Ep 10 DOR: plain 0.779, limestone 0.788, fly ash 0.789. Large DEFERRED set at the end of `docs/DEFERRED.md` (PK replacement goal, SCM Stage 1/2, glass rate law, LEGS, silica fume, PK constants provenance, stale defaults). PK journal paper started in `~/Research/ParrotKillohLimits/`.

### Session 93 (Dec 3, 2026): three UI issues recorded

Full narrative: `docs/session93_summary.md`. Commit `d6ced36d` + wrap-up (pushed). No code changed.

- Filed in `docs/UI-Issues.md` (alpha.5): Clear All must keep starting-microstructure phases enabled; Results Type column Mix / Hydration / Mechanical from the stored operation type, and the Elastic Moduli tab renamed Mechanical Properties; C-S-H gel porosity basis stated in Data Plots labels.

### Session 94 (Dec 9, 2026): alpha-4.7 — backend 6.0.3, UI items 1–10, mac draft release

Full narrative: `docs/session94_summary.md`. Submodule `1f985de`; super-repo `12f53365`, `70674c24` + wrap-up (all pushed).

- **Backend 6.0.3:** capillary percolation counts ELECTROLYTE only (sealed pastes now depercolate: 13.2 h at w/c 0.32, 31.8 h at 0.45); imbibed-water counter is a trial committed with `commitCSHEnvelope` (saturated chemical shrinkage was inflated by retried cycles, 0.083 → 0.056 mL/g at 0.45). Ep 12 acceptance: DOR identical, shrinkage per unit DOR ~0.067 everywhere.
- **UI:** C3(AF)S0.84H relabeled siliceous hydrogarnet (affinity Ferrite 0, stays Pozzolanic); pencil kinetics no longer leak; adaptive dt units restored; Estimate SSA from PSD (Blaine is usually *lower* than the sphere estimate — Jeff); PSD panel sync; fixed plot colors; element totals in Solution Chemistry from the DCH `<A>` matrix; page-wide tooltips removed (accessibility manager set them on whole panels) plus tightened label/checkbox tooltips.
- **Release:** draft prerelease `v1.0.0-alpha.4.7` with mac zip (`506c85cc…`); 4.7 in `~/Applications`; Windows build in progress. KL block for the alpha-4 … 4.6 pages approved (`known-limitations-from-alpha-4.7.md`, untracked).
- **Pitfall:** `gh release` on a draft needs the tag name, not the `untagged-…` slug; `--target` needs a branch or full SHA.
- **PUBLISHED 2026-12-10** (tag at `cb0664b9`; Windows installer sha256 `28b11880…`); backend tagged `v6.0.3`; KL block on the alpha-4 … 4.6 pages. Gel-densification explainer moved to `~/Teaching/Tutorials/Powers-Brownyard/`.
- **Next:** Jeff re-runs the Ep 12 pastes in 4.7 and records Ep 12; alpha.5 after the video series.

### Session 95 (Dec 21, 2026): phase elastic moduli tables; seven DEFERRED items

Full narrative: `docs/session95_summary.md`. Commit `85ff0638` + wrap-up (pushed).

- **Elastic moduli:** UI defaults (`elastic_defaults_service.py`) go into `simparams.json` and override the backend's `initElasticModuliMap` table, which matters only without the UI. Tables of the UI values in `docs/elastic_moduli_defaults.tex/.pdf` (untracked). The two tables disagree (Gypsum, Bassanite, Anhydrite, AFm, AFmc).
- **DEFERRED:** moduli mismatch; editable moduli; Materials mass-fraction sum not re-read after a blocked save (plus orphan PSD record per blocked save); Phase Data to markdown; LD/HD C-S-H; particle centroids; operation export/import guardrails.
- **Dec 23:** DEFERRED adds status-bar GitHub link + Check for Updates (`1c0595bc`). Next: after the last three videos, plan the DEFERRED list.

### Session 96 (Dec 26, 2026): alpha.5 fixes from the DEFERRED list; backend 6.0.4–6.0.6

Full narrative: `docs/session96_summary.md`. Branch `fix/material-save-atomic` (pushed, not merged to `main`); submodule `7588d56`.

- **UI:** all-or-nothing material save + Normalize; Check for Updates; Arcanite/Thenardite default Thermodynamic; questions about stale kinetics (saved defaults, Load from previous); Cement Type exchanges products + Reset to Suggested; runs followed across a THAMES restart; Create Mix explains failures and checks names. micgen fixed above ~278³.
- **Backend 6.0.4:** buried kinetic phases have zero area. **6.0.5:** SI from the main GEMS solve (the second solve's floor put Al/Fe phases off by up to 1e5–1e9); second solve only for fixed/attack concentrations. **6.0.6:** fixed concentrations were corrected twice (`GEM_from_MT` adds `ICMoles_` to `DCMoles_`): Garrault Ca now within 0.3 %, peak Si 85.8 µM (measured 85).
- **Loop style:** range-based when visiting a whole container; index loops when the position matters; iterators only for `find()`/erasing.
- **Next:** Jeff's test list in the summary; then `checkICMoles` double top-up and the rest of the DEFERRED order. Rebuild both binaries on Windows. App version is bumped when alpha-5 is built.

### Session 97 (Dec 27-30, 2026): backend 6.0.7–6.0.11; branch merged into `main`

Full narrative: `docs/session97_summary.md`. Submodule `b1b9df2`; `fix/material-save-atomic` merged into `main`.

- **6.0.7:** fixed concentrations work in cement paste. **6.0.8:** scarce elements topped up once, as neutral oxides. **6.0.9 / 6.0.10:** kinetic phases stop at equilibrium, and phases that start a step at equilibrium can still react (Jeff's 28 d limestone UI run passed).
- **6.0.11, units:** Saturating Rate ran 3600× too slowly (S52–S96); the shell factor and JMAK growth had unit errors too. No default phase uses them and the UI does not offer them. **S57's "alite rate validated" is wrong:** C-S-H equilibrium sets dissolved Si.
- **UI:** Load from previous shows creation dates, newest first; mix names keep periods.
- **Next:** (1) shell formula with the full rate law (it slows alite too much); (2) the alpha.5 must-fix UI items, scope decisions, tests and builds.

### Session 98 (Jan 1, 2027): backend 6.0.12–6.0.13; alpha.5 must-fix list done; phase volumes corrected

Full narrative: `docs/session98_summary.md`. Submodule `14aa4d8`; everything on `main`, pushed.

- **Backend:** 6.0.12 shell factor uses the full rate law; 6.0.13 strain energy sums all components.
- **UI:** dead controls removed; full material export/import; Add from Material works with cements; clinker phases without clinker data become separate particles; clinker-only pastes hydrate; dates show the year everywhere.
- **Mass fractions were used as volume fractions in every microstructure.** Fixed with GEMS densities (`get_phase_volume_fractions`). Gypsum and bassanite had about 3/4 of their proper amount; ettringite changes a lot (cement151 at 24 h: 3.8 → 8.0 vol%), DOR by ~0.005. **Do not compare new results point by point with older ones; remake mixes to get the correction.**
- **Next:** small alpha.5 UI items, 14 outdated tests, release notes and Known Limitations, final test pastes, Mac and Windows builds.

---

## PRIORITY TASKS

### 1. Adaptive Time Stepping (COMPLETE)
AdaptiveTimeController + GEMS convergence accessors + kinetics-based initial timestep + UI configuration (7 SpinButtons) + simparams.json. Defaults dt_initial=0.001h, dt_max=4h, growth_factor=1.5, successes_for_growth=2. See `docs/adaptive_timestepping_implementation_plan.md`.

### 2. GEMS Error Recovery (COMPLETE)
IC depletion recovery with charge compensation, IC_FLOOR=1e-5 (must NOT exceed), runtime electrolyte concentration safety, exit_status.json + UI alerts, concentration_overrides.json.

### 3. Documentation (MOSTLY COMPLETE)
User Manual at `docs/USER_MANUAL.md` (~1,200 lines) with 26 screenshots. 2 screenshots still missing (elastic results, workflow1 results).

### 4. Known Issues
- UI memory bloat: Loading 200³ microstructures causes ~5.9 GB RAM usage
- micgen exit segfault during `freemicgen()` cleanup (after output written, low priority)
- Reconciler flips live child operations to CANCELLED on UI restart (persist child PID at launch)
- Silent Pydantic validation failures in Mix Design auto-save

### 5. Deferred Work List
Deferred improvements are tracked in `docs/DEFERRED.md` (renamed from `POST_ALPHA_TODOS.md` on 2026-09-30 — the old name implied a single unblocking release that has since shipped five times over). Append there whenever a "later" / "not now" / "not blocking" item comes up in conversation; do NOT add deferred items directly to this file.

The list holds three distinct kinds of item, and it helps to say which when filing: **release hygiene** (genuinely "after we ship"), **latent bug classes** (waiting on someone deciding they matter, not on a release), and **research directions** that will outlive beta and 1.0. Dated session summaries and history entries keep the old filename on purpose, as a record of what things were called at the time.

---

## Immutable Materials

38 materials are immutable (read-only, migrated from VCCTL): all materials beginning with "cement", csatype10, csatype50, danwhite, dh, frcement, ma157, ma160, ma165, ma178, rossi, sacci-425, sacement, ustype1, NormalLimestone.

---

## MANDATORY: Cross-Platform Safety Protocol

**CRITICAL: Before making ANY change to these files, ALWAYS check both platforms:**
- `.spec` files (`thames-windows.spec` is now the canonical cross-platform spec; `thames-macos.spec` was deleted in S45)
- Path-related code (`directories_service.py`, `config_manager.py`, `app_info.py`)
- Build scripts (`build-macos.sh`, `build-windows.sh`)
- Hooks directory

**Required checks for EVERY change:**

1. Read BOTH platform code paths (`grep -n "pattern" thames-windows.spec` and check IS_MACOS/IS_WINDOWS branches).
2. **State explicitly BEFORE making the change:**
   - "This change affects: [macOS / Windows / both]"
   - "Windows currently does: [X]"; "macOS currently does: [Y]"; "After this change: [Z]"
   - "This will/won't break Windows because: [reason]"
3. For path changes: verify where files are bundled AND where code looks for them on BOTH platforms.

**Failure to follow this protocol causes platform regressions and wastes user time.**

---

## Git commands
- Do not run a git command unless requested.
- Use `git add -A` to stage.
- ALWAYS include both co-authors in commit messages:
  - `Co-Authored-By: Jeffrey W. Bullard <jwbullard@tamu.edu>`
  - `Co-Authored-By: Claude <noreply@anthropic.com>`
- **CNT/JMAK/transport work: Jeff drives all git operations.** Submodule push first, then super-repo pointer bump.

## Responses
- Do not use "You're absolutely right!". Instead use "Good point." or "I see what you are saying."

---

## OS Switching Procedures (CRITICAL - READ FIRST)

When working across Mac/Windows/Linux, use these scripts to keep the git repo synchronized:

### Starting Work on Different OS
```bash
./pre-session-sync.sh
```
Fetches, shows incoming commits, creates a backup branch, pulls with rebase, verifies. Use ALWAYS at start of session on different OS.

### Ending Work Session
```bash
./post-session-sync.sh
```
Shows uncommitted changes, prompts for message, `git add -A`, commits with standard format, pushes to remote. Use ALWAYS at end of work session.

---

## Key Technical Patterns

### PyInstaller Path Resolution
```python
# WRONG - breaks in PyInstaller:
project_root = Path(__file__).parent.parent.parent
# RIGHT - use service abstraction:
operations_dir = self.service_container.directories_service.get_operations_path()
```

### Platform-Specific subprocess
```python
popen_kwargs = {'stdout': ..., 'stderr': ...}
if sys.platform == 'win32':
    popen_kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
process = subprocess.Popen(cmd, **popen_kwargs)
```

### Cross-Platform User Data Directories
- **macOS:** `~/Library/Application Support/THAMES/`
- **Windows:** `%LOCALAPPDATA%\THAMES\`
- **Linux:** `~/.local/share/THAMES/`

### Threading discipline (S44)
Widget mutation from a non-main thread on Windows causes silent heap corruption + Heap-Terminate-on-Corruption fastfail. Use `src/app/utils/thread_safety.py::assert_main_thread()` at entry points of widget-touching methods; BG threads must go through `GLib.idle_add`.

### THAMES per-100-g normalized frame (S53)
`DCMoles_[]`, `microPhaseMass_[]`, `microPhaseVolume_[]`, and `KineticModel::scaledMass_` are stored in a normalized "per 100 g of total solid" frame (established by `Lattice::normalizePhaseMasses`). **Consult before combining with physical `getVolumePerVoxel`/`getDCMolarVolume`** — off by ~10⁷× cost us Session 53. See memory `reference_thames_per100g_convention.md`.

### Phase IDs must be contiguous 0..N-1 (S55)
Phase IDs are used as array indices; gaps cause `microPhaseMass_ contains N elements, but tried to access element K` crashes. Not documented anywhere. POST_ALPHA TODO candidate.

---

# Important Instructions
Do what has been asked; nothing more, nothing less.
NEVER create files unless they're absolutely necessary for achieving your goal.
ALWAYS prefer editing an existing file to creating a new one.
NEVER proactively create documentation files (*.md) or README files. Only create documentation files if explicitly requested by the User.
