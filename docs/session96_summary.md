# Session 96 summary (Dec 26, 2026)

Work on the DEFERRED list for alpha.5, in triage order. Everything is on branch `fix/material-save-atomic` (super-repo) and `main` (backend submodule). **Not merged to `main` in the super-repo.** Backend 6.0.3 -> 6.0.6. The app version stays at 1.0.0-alpha.4.7 until the alpha-5 release is built.

`release-notes-alpha-5.md` (working draft) describes each change for users.

## User interface

| Commit | Change |
|---|---|
| `5ed3b4a3` | Materials: save is all-or-nothing; Normalize button; edits no longer lost or misplaced |
| `fc6ea39c` | Status-bar link opens the GitHub page; Help > Check for Updates |
| `505734a9` | Arcanite and Thenardite default to Thermodynamic (**changes results**) |
| `f7414491`, `f1908941` | Oversized logs trimmed at startup; database-update errors reach `thames.log` |
| `55ebde9c` | Saved kinetic defaults no longer silently hide changed built-in ones; Reset to Defaults in the pencil dialog gave rates 1e6 too large |
| `bc37999d` | Load from previous asks about kinetics that differ from today's defaults |
| `0d3cf567`, `b545cd18` | Cement Type exchanges products instead of adding; Reset to Suggested; `SO4_CO3_AFt` out of the Limestone defaults and renamed Carbonate ettringite (**changes results**) |
| `120584db` | Runs that keep going while THAMES is closed are followed after a restart |
| `c987c93b`, `3d11e308` | Create Mix says why it stopped and leaves no empty folder; the name is checked first; `my/mix` is saved as `mymix` |

`dcefb8b5`: micgen particle-capacity overflow above about 278^3 voxels fixed. A 300^3 cement paste ran to completion.

The alpha-4.6 and 4.7 release pages got a Known Limitation on Reset to Defaults, and 4.7 one on material saving.

## Backend

- **6.0.4 (`fb09458`)**: a fully buried kinetic phase has zero area instead of 1 m2 per 100 g; surface-area totals are reset. Jeff's decision: the nominal 1 m2 per 100 g stays for phases with no voxels until CNT works.
- **6.0.5 (`66b592e`)**: saturation indices come from the main GEMS solve. The second solve raised scarce elements to a floor, which put the SI of Al and Fe phases off by up to 1e5-1e9. It is kept only for fixed and attack concentrations. A run ended by a GEMS failure now records why. The starting solution is charge balanced.
- **`f53a28a`**: 28 iterator loops are now range-based; no change in results.
- **6.0.6 (`7588d56`)**: fixed concentrations were corrected twice, because `GEM_from_MT` adds `ICMoles_` to the composition it builds from `DCMoles_`. Garrault alite runs: total Ca 11.03 mM (was 11.66, target 11.0) and 22.02 mM (was 23.25, target 22.0); peak Si at 11 mM 85.8 uM (was 104.7, measured 85). This explains the 5-10 % bias of S57/S59.

`bin/thames` on the Mac is 6.0.6 (`7588d56a`); `bin/micgen` includes the overflow fix. **On Windows, rebuild both** after syncing.

## To test next session (Jeff)

1. Close THAMES during a hydration run, reopen it, and check that the run is still followed and ends with the right status.
2. Create Mix: a name already in use, a name with a slash, and a mix that cannot be saved (the dialog should give the reason, with no empty folder left behind).
3. A normal hydration run with backend 6.0.6: Saturation Index plots for ettringite and the AFm phases should look sensible at early ages.
4. A run with a Fixed concentration on the Hydration page.
5. Materials page Delete button (listed as failing silently; may already be fixed).

## Open

- `checkICMoles` adds each minimum-amount top-up twice (DEFERRED); it runs in ordinary pastes, so a fix needs full before-and-after runs.
- Fixed carbonate in a sealed cement paste is not held; the run no longer dies of a GEMS failure at 53 h (DEFERRED).
- `Controller.cc:2352` (sulfate attack) loops over `expansion` just after it is cleared, so it does nothing. Not filed yet. No sulfate-attack run was made this session.
- Saved affinity defaults can still hide changed built-in ones.
- Not tested: Windows, and the packaged app on either platform (Check for Updates needs its certificates checked there).

## Left uncommitted on purpose

`config/config.yml`, `config/preferences.yml` (this Mac's settings), `docs/gel_meniscus_code_map.*`, `docs/elastic_moduli_defaults.*`, `docs/Modulus-vs-Strength-Survey.pdf`.
