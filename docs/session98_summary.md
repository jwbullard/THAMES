# Session 98 (January 1, 2027): shell formula, strain energy, and the alpha.5 must-fix list

All work is on `main` and pushed. Backend 6.0.13 (`14aa4d8`) is in `bin/thames` on the Mac. Jeff tested everything listed except the last item.

## Backend

| Version | Commit | Change |
|---|---|---|
| 6.0.12 | `08d6f54` | Shell factor uses each model's full rate law; unused diffusion constants removed |
| 6.0.13 | `14aa4d8` | Strain energy sums all components (it held only the xy-shear term); moduli unaffected |

## User interface and services

- `bb3847e3`, `6a74568c`: microstructure list refreshes itself; message when kinetics are reset; Clear All keeps the starting phases.
- `5b05b40f`: Strain Energy 3D view and Export View repaired.
- `dcb67443`: menu items, buttons and shortcuts that did nothing removed.
- `b92d3c26`: complete material export and import; Mix Design keeps chosen aggregates.
- `99742e47`: Add from Material works with cements. Clinker phases without clinker data become separate single-phase particles, with a note in Create Mix; a cement that lost its data, or a cement beside separate clinker phases, is refused. Pastes with only clinker phases can be hydrated (phase IDs skipped 8).
- `6be312c8`: dates with the year on the Hydration, Results, Operations and Elastic Moduli pages.

## Volume fractions (last item; not yet tried by Jeff)

Each phase's mass fraction was used as its volume fraction. `MaterialService.get_phase_volume_fractions` now converts with GEMS densities, in both places in `micgen_input_service.py`.

Test pastes: 100^3, w/c 0.45, saturated, 28 d, volume % of the paste:

| | Old | Corrected |
|---|---|---|
| cement151 DOR, 28 d | 0.778 | 0.783 |
| cement151 ettringite, 24 h | 3.8 | 8.0 |
| cement151 C3AH6, 28 d | 5.6 | 2.9 |
| cement151 monosulfate, 28 d | 12.4 | 15.5 |
| cement133 DOR, 28 d | 0.796 | 0.799 |
| cement133 ettringite, 7 d | 14.8 | 19.1 |

Two seeds each for cement151 agree within about 0.1 volume % for ettringite. One old-volume paste stopped with a GEMS failure at 1.5 h (DEFERRED). **Results are not comparable point by point with earlier versions.**

## Next

1. Jeff tries a new cement mix with the corrected volumes.
2. Small alpha.5 UI items: log-normal sigma default 1.0, plot units and phase names, Mechanical Properties tab and Results types, C-S-H gel porosity basis, outdated Home and Materials wording.
3. Outdated tests (14 known failures), release notes and Known Limitations, final test pastes.
4. Mac build, Windows build (rebuild `thames` and `micgen`), publish, tag the backend.

With Jeff's OK only: a Known Limitation on the published pages for the volume error and for materials made with Add from Material (all clinker became alite).

## Left uncommitted on purpose

`config/config.yml`, `config/preferences.yml` (this Mac's settings), `docs/gel_meniscus_code_map.*`, `docs/elastic_moduli_defaults.*`, `docs/Modulus-vs-Strength-Survey.pdf`.
