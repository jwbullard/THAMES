# Session 97 summary (Dec 27-30, 2026)

alpha.5 fixes, continued. Backend 6.0.6 -> 6.0.11. `fix/material-save-atomic` was merged into `main` on Dec 30, and work is now on `main`. The app version stays at 1.0.0-alpha.4.7 until the alpha.5 release is built.

## Backend

| Version | Commit | Change |
|---|---|---|
| 6.0.7 | `201a4d6` | Fixed concentrations are reset after the solve, with charge balanced; they now work in cement paste |
| - | `66b58c0` | Warning that sulfate attack and leaching runs are not reliable (warn, do not refuse: Jeff) |
| 6.0.8 | `64ec7e7` | Scarce elements are topped up once, as neutral oxides |
| 6.0.9 | `18688db` | Kinetic phases stop at equilibrium; GEMS moves the elements |
| 6.0.10 | `30e1dda` | Phases that start a step at equilibrium can still react (Standard and Saturating Rate models) |
| 6.0.11 | `b1b9df2` | Unit errors in the Saturating Rate model, the shell factor and JMAK growth |

**6.0.10 check:** Jeff's UI run `HY-w32LS-610` (sealed limestone paste, w/c 0.32, 28 d) was smooth and matched the test runs.

**6.0.11:** the Saturating Rate constant is given per second but was used per hour, so rates were 3600 times too low. The Standard and Pozzolanic models gave per-hour constants to the shell factor and JMAK growth, which need them per second. All three gave the shell factor concentrations in mol/kg instead of mol/m3. A comment in `TransportCorrection.cc` defines Da. No default phase uses these options and the UI does not offer them. Limestone and fly ash pastes are identical before and after.

**Consequence:** the Session 57 conclusion that the Garrault comparison validates the alite rate is wrong. C-S-H equilibrium sets the dissolved Si, whatever the rate.

## User interface

- `4937736b`: mix names keep periods and take the next free number.
- `f91e6397`: Load from previous lists runs newest first, with creation dates (Jeff-tested).
- `34b7fce2`: the K and Na Rd values are gone from the C-S-H entry; the backend ignores them. Rd stays in the code.

`bin/thames` on the Mac is 6.0.11 (`b1b9df21`). **On Windows, pull `main`, update the submodule, and rebuild `thames` and `micgen`.**

## Next, in this order (Jeff)

1. **Finish the shell formula.** It assumes that the surface reacts at a rate close to k, which slows alite far too much: 0.10 instead of 0.42 for a 1 um shell. Details in DEFERRED, "Shell-diffusion long-duration validation run".
2. **Then finish alpha.5:** must-fix UI items, scope decisions, final test pastes, builds.

## Left uncommitted on purpose

- `README.md`, the Downloads section of `release-notes-alpha-5.md`, and `docs/UI-Issues.md`: install instructions from the tutorial-video session, awaiting Jeff's go-ahead.
- `config/config.yml`, `config/preferences.yml` (this Mac's settings), `docs/gel_meniscus_code_map.*`, `docs/elastic_moduli_defaults.*`, `docs/Modulus-vs-Strength-Survey.pdf`.
