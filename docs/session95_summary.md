# Session 95 (Dec 21, 2026): phase elastic moduli tables; seven DEFERRED items

## Elastic moduli defaults

- Default phase moduli live in two places: `src/app/services/elastic_defaults_service.py` (37 explicit phases, 11 category fallbacks, 52 phase-to-category assignments), which the UI writes into `simparams.json` as `elastic_data` for every phase; and the hard-coded `ChemicalSystem::initElasticModuliMap` table. JSON values replace the built-in ones (`ChemicalSystem.cc` ~l.3788), so UI runs use the UI table only.
- `docs/elastic_moduli_defaults.tex/.pdf` (untracked, booktabs/longtable/siunitx): K, G, derived E and nu for the UI values only, per Jeff. Generator script was a one-off in the scratchpad.
- The two tables disagree (Gypsum, Bassanite, Anhydrite, AFm, AFmc); the backend table also stores E/nu inconsistent with its own K/G.

## DEFERRED (commit `85ff0638`, pushed)

1. Elastic-moduli table mismatch (latent bug class).
2. Phase elastic moduli visible and editable in the UI.
3. Materials page mass-fraction sum: after a blocked save, edited fractions that sum to 1.0 are still rejected with the same sum. Three candidates recorded (edits not reaching `self.phases`, uncommitted cell edit, clinker surface-fraction check firing instead) plus a side bug: every blocked save leaves an orphan PSD record.
4. "Phase Data" results (3D viewer) written to a markdown file.
5. Optional LD/HD C-S-H classification by gel density.
6. Particle-centroid output for initial microstructures (periodic unwrapping).
7. Operation export/import with compatibility guardrails, added to the existing S58 "Import from folder" entry.

## Left uncommitted on purpose

`config/config.yml`, `config/preferences.yml`, `docs/gel_meniscus_code_map.*`, `docs/elastic_moduli_defaults.*`.

## Continued 2026-12-23

DEFERRED (commit `1c0595bc`, pushed): status-bar link should point to the THAMES GitHub page (`APP_WEBSITE`) instead of tamu.edu (`main_window.py` ~l.373); "Check for Updates" in the Help submenu. Notes in the entry: all releases are prereleases, so `/releases/latest` won't work; tags like `alpha.4.7` need a custom version comparison; manual check only, no user data sent.

Plan: Jeff finishes the last three tutorial videos, then we plan the whole DEFERRED list together.
