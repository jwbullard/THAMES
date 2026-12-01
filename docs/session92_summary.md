# Session 92 (Dec 1, 2026): fly ash in THAMES examined; alpha-4.6 published

Started from Jeff's question about tutorial Ep 10: why does a 20 % Class F fly
ash paste reach a lower clinker DOR (0.73) than plain and limestone pastes
(~0.80)? Ended with backend 6.0.2, alpha-4.6, a literature review, a large set
of DEFERRED entries and the start of a journal paper.

## Commits (all pushed)

| Commit | What |
|---|---|
| submodule `cb2e910` (tag `v6.0.2`) | `setPozzEffectOnPK`/`pfk` removed; PK f(w/c) uses total DOR, base clamped at 0; version 6.0.2 |
| `15b1aab4` | pointer, calibrated glass constants (CA2S, CAS2, CAS), DEFERRED (PK replacement, glass rate law, LEGS), version 1.0.0-alpha.4.6, UI-Issues |
| `3063598d` | same glass constant for C2AS(am), K6A2S(am) |
| `f22ac0ef` | Windows handoff; DEFERRED: SCM Stage 1/2, PK space blindness, silica fume, PK constants provenance, stale kinetics on reload, PK paper |
| `b6d68b1c` | literature review (`ResearchNotes/PozzolanEffectsOnClinkerHydration/`, `Reports/PozzolanEffectsOnClinkerHydration.md`) |
| `41e69dcb` | (Jeff, Windows) installer + Known Limitation for saved kinetic defaults |
| `3f439bd9` | release notes (Jeff-edited, KL 22), DEFERRED: saved defaults override built-ins, unknown-name exits. Release tag |

## Findings

- **DOR is clinker-only** (PK phases; `KineticController.cc:212`).
- **The fly-ash deficit was an artifact.** `KineticController::setPozzEffectOnPK` multiplied every clinker PK rate by pfk = [min over pozzolans of (SiO2/0.94)^2 (area/29), floored at 0.8] x 0.8/maxLOI = 0.4923 (default LOI 1.3; the "BET" input was lattice area per 100 g solid, so the floor always applied). Found with a short verbose run (first-step rate exactly 0.49x). Because every PK term depends only on D, a constant factor **rescales time**: fly ash at 24 h = plain at ~12 h, at 28 d ~ plain at 14 d. No published source (Jeff added the SiO2/BET term 2023-12-20, `af83803`, "needs debug").
- **Literature** (4-way search + synthesis report): fly ash *delays* the silicate peak by hours (Class F ~1.3 h mean at 20 %, Class C more and more variable), chemical not dilution (Deschner 2012 vs quartz); later, clinker DOH in blends equals or exceeds plain (5-15 points). Filler acceleration sub-linear; silica fume accelerates early. No published PK model uses a composition-based clinker multiplier.
- **PK f(w/c) error:** triggered on total DOR but evaluated with the phase's own DOR, so f > 1 accelerated lagging belite/ferrite in low-w/c pastes. Parrot & Killoh 1984 (read from the scanned original) use total D; so does Lothenbach 2008. Fixed.
- **PK is blind to space at late age:** from 7 d the shell term (own D only) limits every phase; alite and C3A identical in all three pastes. Blends gain only ~1 point.
- **Fly-ash glass reacted far too fast in 4.5** (87 % by 28 d, portlandite gone in ~2 d, 11 % hydrogarnet). The Pozzolanic rate law is broken: hard-coded Dove-Crerar quartz alkali terms swamp the user's dissolution constant; the slow "diffusion" term is zero-order (no area, no remaining-mass dependence). Provisional fix: glass diffusion constants 8.3e-7 -> 2.0e-9, giving 15.8 % glass reacted at 28 d (target 15 %).
- **Aughenbaugh et al. 2013** (LEGS Class F, Chancey 2010 characterization): ~16 % of glass reacted at 28 d (consistent); but the MSIA glass-class compositions do not mass-balance with the bulk oxides, so they cannot be mapped to THAMES phases. Jeff's NBO/T argument (C2AS 0.67 > CA2S peraluminous > CAS2 0) stands; my "ranking backwards" reading was withdrawn.
- **Silica fume** is effectively inert with defaults (measured 0.01 % at 6 h on a 15 % SF paste; ~1 % at 28 d by extrapolation); defaults unchanged since 2025-12-30.
- **Windows smoke test** found saved `kinetic_defaults.json` entries silently override new built-in defaults, including Reset to Defaults.

## Release

alpha-4.6 published 2026-12-01T18:13Z: https://github.com/jwbullard/THAMES/releases/tag/v1.0.0-alpha.4.6. mac zip 673,939,789 bytes `ec0bc0e0…`; Windows 623,604,547 bytes `8c3516aa…`. 28-d clinker DOR (Ep 10 pastes): plain 0.779, limestone 0.788, fly ash 0.789. Known Limitations 18-22.

## Also

- Long-term goal recorded (Jeff): replace PK with per-phase solution-coupled kinetics; my assessment (product nucleation kinetics first; PK as regression, not calibration, target) in DEFERRED and memory `project_replace_pk_clinker_kinetics.md`.
- Paper folder `~/Research/ParrotKillohLimits/` (Findings.md, data from three code states, analysis script).
- Ep 10 notes for the video project: `~/Teaching/Tutorials/THAMES-Videos/Scripts/Episode10-FlyAshNotes.md`.

## Pitfalls

- An `rm -rf` on an unguarded `$VAR/$VAR` path is blocked by a safety check; use `"${A:?}/${B:?}"`.
- Session 55-era inputs use bare glass names (`C2AS`); the current DCH needs `C2AS(am)`. The backend then exits with no reason recorded (filed).
- `thames.log` in a run folder appends across runs; check timestamps before trusting a grep.
- Background Bash with `timeout` set can kill long runs; use `nohup ... &` plus a Monitor.

## Open

- Known Limitations for earlier release pages (pozzolan multiplier and w/c error affect all releases since alpha-3); Jeff to decide.
- Install 4.6 in `~/Applications`; re-run Ep 10 pastes on 4.6.
