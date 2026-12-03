# Session 93 (Dec 3, 2026): three UI issues recorded

Short session. Jeff recorded three UI issues found while making the tutorial
videos; no code changed.

## Commits (all pushed)

| Commit | What |
|---|---|
| `d6ced36d` | `docs/UI-Issues.md`: new section "To-dos raised by Jeff (2026-12-03)" and a pointer in the alpha.5 triage |

## Items filed (alpha.5)

1. **Clear All** on the Hydration page's phase selector also disables the
   starting-microstructure (blue) phases; they should always stay enabled
   (`widgets/hydration_product_selector.py:751`).
2. **Results Type column** labels mix operations "Hydration Simulation" (guessed
   from operation names and folder contents, `results_panel.py:735-760`,
   `:841-855`). Use the stored operation type, labeled Mix / Hydration /
   Mechanical. Rename the **Elastic Moduli** tab to **Mechanical Properties**
   (five places listed in the entry).
3. **C-S-H gel porosity basis** is not stated in Data Plots (raw column names
   `GelPorosity`, `GelPorosityAllen`). Believed to be fractions of C-S-H gel
   volume (GEMS and Allen solid bases); confirm in `ChemicalSystem.cc` before
   writing labels and units.

## Open

Unchanged from Session 92: Known Limitations for earlier release pages; install
4.6 in `~/Applications`; Ep 10 pastes re-run on 4.6.
