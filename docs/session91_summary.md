# Session 91 (Nov 30, 2026): alpha-4.5 — fixes from tutorial Eps 9–10, published

Driven by the memory `project_pending_from_videos_2026-11-30.md` (four items
found while making Eps 9–10). Ep 10 (Comparing SCMs) waited on item 1.

## Commits (all pushed)

| Commit | What |
|---|---|
| `d99bcf4a` | The four fixes + version 1.0.0-alpha.4.5 + UI-Issues alpha.4.5 section |
| `8e3d3b67` | `docs/alpha-4.5-windows-build.md` |
| `07c3d942` | (Jeff, Windows) installer built and smoke-tested |
| `d19e0041` | `release-notes-alpha-4.5.md` (Jeff-edited); macOS zip recorded. Release tag |

## The fixes

1. **CAS2(am) and CAS(am) had no default kinetic model.** Missing from
   `POZZOLANIC_DEFAULTS`, so `get_kinetic_type` returned None and they fell to
   Thermodynamic control, dissolving within hours. The shipped `ClassF-FlyAsh`
   is 60 % CAS2(am), so every fly-ash run was affected. Both now use CA2S(am)'s
   Pozzolanic rates; dissolvedUnits 5 (CAS2) and 4 (CAS), the cations per
   formula unit (Jeff's choice; the n in `1 − Ω^(1/n)`, `PozzolanicModel.cc:378`).
   They were also missing from the impurity table and the elastic-category map
   (`elastic_defaults_service.py`), so unreacted fly ash got "unknown" moduli
   (K 20 / G 10 GPa) instead of pozzolan (36 / 30); fixed too.
2. **Play button** was a VCCTL demo stub (`_show_start_operation_dialog` +
   `_create_sample_operation`, a fake Running row). Deleted; Play is enabled
   only for a paused selection and resumes it.
3. **Water Mass tooltip** said "Binder = Paste = Powder + Water"; now matches
   W/B (binder = all powders). The unused `_calculate_total_paste_mass` /
   `_calculate_total_binder_mass` with the wrong definition deleted.
4. **ClassF-FlyAsh description** "Basic Class F fly ash": seed DB plus
   migration `20261130_01_classf_flyash_description`, which changes only the
   shipped text (tested on scratch copies: seed text updated, edited text kept).
   Jeff's real DB reads "Simulation of a Class F Fly Ash" and is untouched.

All Jeff-tested from source before the bump.

## Release

- Published 2026-11-30T20:27Z:
  https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.4.5
  (prerelease, tag at `d19e0041`, no backend tag; backend 6.0.1 unchanged).
- macOS zip 673,940,480 bytes `84af9fc0…` (bundled backend ran the Ca11mM
  fixture; app launched on a scratch HOME with the new description and
  migration). Windows installer 623,618,419 bytes `83647943…` (Jeff; five-point
  smoke test passed).
- Known Limitation "Fly ash glass dissolves within a few hours (fixed in
  alpha-4.5)" added to alpha-3 (21), 3.1 (21), 4 (23), 4.1 (26), 4.2 (23),
  4.3 (19) and 4.4 (unnumbered: its KL section only references other pages).
  alpha-2 skipped (Jeff). Only additions; all pages still published.
- 4.5 installed in `~/Applications`; the tutorial project's
  `project_release_dependencies.md` tells the Ep 10 session to rerun the fly-ash
  hydration on 4.5.

## Pitfalls

- `git add src/data/database/thames.db` errors because `src/data` matches a
  `.gitignore` rule, and the `&&`-chained commit did not run; the tracked file
  was staged anyway. Commit separately (or use `-f`).
- The scratchpad smoke fixture had been cleared; recopy it from
  `~/tmp/thames-alite-Ca11mM` with the GEMS files from `src/data/gems`.
- "Load from previous" restores saved `kinetic_overrides`, so an old fly-ash
  config can carry a stale CAS2(am) setting (the release notes say to check).

## Next

- Ep 10 recording (video session). alpha.5 after the series (`docs/UI-Issues.md`).
