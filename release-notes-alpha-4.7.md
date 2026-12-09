THAMES 1.0.0-alpha.4.7 - Release Notes
=============================================

This patch release corrects two reported quantities for self-desiccation and curing (capillary depercolation and chemical shrinkage), fixes several problems on the Hydration, Materials and Results pages, and adds total element concentrations to the Solution Chemistry plots. **The simulated hydration itself is unchanged**: degree of hydration, phase volumes and solution chemistry are identical to alpha-4.6 for the same inputs, except for mixes that form siliceous hydrogarnet (fix 5). The hydration model is updated to version 6.0.3. Upgrading in place preserves your database, operations, and settings, because they are located separately (%LOCALAPPDATA%\THAMES\ on Windows, ~/Library/Application Support/THAMES/ on macOS) from where the installer changes files.

### Downloads

- **Windows:** `THAMES-1.0.0-alpha.4.7-win64-setup.exe`. Inno Setup installer; in-place upgrade over 1.0.0-alpha.4.6 preserves user data (AppId unchanged).
- **macOS (Apple Silicon):** `THAMES-1.0.0-alpha.4.7-macOS.zip`. Unzip anywhere and drag `THAMES.app` to `/Applications`. First launch: right-click → Open (ad-hoc signed; Gatekeeper may otherwise refuse).

### Fixes since alpha-4.6 that change reported results

  1. **Sealed pastes now show capillary depercolation.** THAMES counted emptied pores as part of the capillary pore network. In sealed curing the emptied pores form one connected cluster that never refills, so the "capillary network" kept spanning the microstructure: a sealed paste never depercolated, and some re-percolated at late ages. Only water-filled pores now count, because depercolation means water can no longer move through the paste. Affects the Percolation plot (`_Percolation.csv`) and the depercolation time in `_SettingTimes.csv` for sealed runs, and for saturated runs after they switch to sealed. Kinetics were never affected.

  2. **Chemical shrinkage of saturated pastes is no longer overstated.** THAMES counted the water drawn in from outside again each time it retried a time step, which inflated the reported chemical shrinkage of saturated pastes, by up to 50 % at water/cement 0.45. The water actually added to the paste was always correct. Saturated and sealed pastes now give the same chemical shrinkage at the same degree of hydration, as they should. Affects `ChemicalShrinkage` in the Shrinkage plot (`_Shrinkage.csv`) for saturated runs only.

  For example, one cement at 90 days (25 °C):

  | Paste | Depercolation, alpha-4.6 | Depercolation, alpha-4.7 | Chemical shrinkage (mL/g), alpha-4.6 | alpha-4.7 |
  |---|---|---|---|---|
  | w/c 0.32, saturated | 13.1 h | 13.1 h | 0.059 | 0.051 |
  | w/c 0.32, sealed | never | 13.2 h | 0.052 | 0.052 |
  | w/c 0.45, saturated | 35.9 h | 35.9 h | 0.083 | 0.056 |
  | w/c 0.45, sealed | never | 31.8 h | 0.056 | 0.056 |

### Other fixes since alpha-4.6

  3. **Hydration page: kinetics edited with the pencil no longer carry over to later runs.** Kinetics set for a phase with the pencil (Configure Phase) stayed in effect for every later hydration set up in the same session, including runs set up with **Load from previous**. Choosing a microstructure now starts every phase from the default kinetics (including any defaults you saved yourself), and **Load from previous** restores exactly the kinetics of the loaded run.

  4. **Hydration page: Load from previous restores the Adaptive Time Stepping fields as entered.** The time units were lost (a value entered as 0.5 minutes came back as 30 seconds). Runs set up with alpha-4.7 keep their units; older runs load as before.

  5. **The product listed as "C-A-S-H (Al-substituted)" is siliceous hydrogarnet.** The GEMS phase `C3(AF)S0.84H` is the Al-Fe siliceous hydrogarnet solid solution (end members C3AFS0.84H4.32 and C3FS0.84H4.32 in Cemdata18), not a calcium aluminosilicate hydrate gel. The current thermodynamic database has no C-A-S-H phase; aluminum-free C-S-H is `CSHQ`. It is now listed as "Siliceous hydrogarnet (Al-Fe)" among the aluminate hydrates, and remains in the suggested products for pozzolanic mixes. Its default growth preference is now on ferrite, like the other siliceous hydrogarnets, instead of on alite and belite, **which changes results slightly for mixes that form it** (mainly fly-ash mixes).

  6. **Materials page: the PSD parameters match the selected model.** When a material's Particle Size Distribution was first opened, the dropdown could say "Log-Normal" while the Rosin-Rammler parameters were shown.

  7. **Results → Data Plots: curves keep their color.** Adding or removing a variable used to recolor the curves already on the plot.

### New since alpha-4.6

  8. **Total element concentrations in Solution Chemistry.** The Solution Chemistry plot list now starts with "Total Al", "Total Ca", "Total Si", "Total S" and so on: the total dissolved concentration of each element (mol/kg water), summed over all aqueous species with the stoichiometry from the run's own thermodynamic database. These are what ICP measurements report. They are also shown for runs made with earlier versions.

  9. **Materials page: Estimate SSA from PSD.** A new button next to Specific Surface Area estimates it from the particle size distribution, treating the particles as spheres. Spheres have the least surface for their volume, so this is a lower bound: measured Blaine values for cement are typically 1.5 to 2 times higher.

### Known Limitations

  These still apply:
  - 1-12 from the alpha-4 release notes (13 and 14 there were fixed in alpha-4.1);
  - 13 (limestone mixes can stop after a few hours) and 14 (calcite under kinetic control) from the alpha-4.2 release notes;
  - 15-17 from the alpha-4.3 release notes;
  - 18-22 from the alpha-4.6 release notes.

### Crash Diagnostics
  If THAMES crashes (window disappears with no message), look in:
    - Windows: %LOCALAPPDATA%\THAMES\logs\thames-crash.log and %LOCALAPPDATA%\THAMES\logs\thames.log
    - macOS:   ~/Library/Application Support/THAMES/logs/thames-crash.log and ~/Library/Application Support/THAMES/logs/thames.log
  The first contains stack traces from native crashes; the second is the regular application log.

### Reporting Bugs
  Use the "Bug report" template at https://github.com/jwbullard/THAMES/issues. Please include:
   - The version string from Help -> About (should say 1.0.0-alpha.4.7)
   - Operating system and version (*e.g*., Windows 11 24H2, or macOS 15 with chip type from Apple menu -> About This Mac)
   - Steps to reproduce
   - The zip from **Export Logs...** (Operations page, Logs tab) for the operation that went wrong. If THAMES crashed before you could export, attach `thames-crash.log` and `thames.log` from the logs directory above instead.

Contact: https://github.com/jwbullard/THAMES/issues or jwbullard@tamu.edu
