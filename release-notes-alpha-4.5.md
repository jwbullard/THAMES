THAMES 1.0.0-alpha.4.5 - Release Notes
=============================================

This patch release fixes the kinetics of the main glass phase in fly ash, so **hydrations of mixes containing fly ash give different results from earlier versions**. It also makes the Play button on the Operations page resume a paused run, and corrects two pieces of text. The hydration model is unchanged (version 6.0.1, the same as alpha-4.4). Upgrading in place preserves your database, operations, and settings, because they are located separately (%LOCALAPPDATA%\THAMES\ on Windows, ~/Library/Application Support/THAMES/ on macOS) from where the installer changes files.

### Downloads

- **Windows:** `THAMES-1.0.0-alpha.4.5-win64-setup.exe` (624 MB). Inno Setup installer; in-place upgrade over 1.0.0-alpha.4.4 preserves user data (AppId unchanged).
- **macOS (Apple Silicon):** `THAMES-1.0.0-alpha.4.5-macOS.zip` (674 MB). Unzip anywhere and drag `THAMES.app` to `/Applications`. First launch: right-click → Open (ad-hoc signed; Gatekeeper may otherwise refuse).

### Fixed since alpha-4.4 that change results

  1. **Fly ash glass no longer dissolves within a few hours.** The glass phases `CAS2(am)` and `CAS(am)` had no default kinetic model, so on the Hydration page they were placed under thermodynamic control and dissolved almost completely in the first few hours, instead of reacting slowly as a pozzolan. The `ClassF-FlyAsh` material that ships with THAMES is 60 % `CAS2(am)`, so every hydration of a mix with fly ash was affected. Both phases now default to the Pozzolanic model, with the same rates as `CA2S(am)`. **You should rerun any hydrations of mixes that contain fly ash.** If you reload an earlier fly-ash run with "Load from previous", check that the Kinetics column shows Pozzolanic for `CAS2(am)` before starting it.

     The same two phases now also use the elastic moduli assigned to other pozzolans (bulk 36 GPa, shear 30 GPa) instead of a generic default (20 and 10 GPa), so elastic moduli of mixes with unreacted fly ash change as well.

### Other fixes since alpha-4.4

  2. **Play button on the Operations page.** It used to open a "Start New Operation" window that added a row for an operation that never ran. Play now resumes the selected paused run, and it is grayed out otherwise. New operations are started from the Mix Design, Hydration and Elastic Moduli pages. Clicking Pause a second time also resumes a paused run, as before.

  3. **Mix Design.** The tooltip on Water Mass previously was "Binder = Paste = Powder + Water", which contradicted the W/B ratio. It now reads "W/B = Water mass / Binder mass, where Binder = all powders". The W/B calculation itself was always correct.

  4. **Materials.** The description of `ClassF-FlyAsh` now reads "Basic Class F fly ash". If you changed the description yourself, your text is kept.

### Known Limitations

  These still apply:
  - 1-12 from the alpha-4 release notes (13 and 14 there were fixed in alpha-4.1);
  - 13 (limestone mixes can stop after a few hours) and 14 (calcite under kinetic control) from the alpha-4.2 release notes;
  - 15-17 from the alpha-4.3 release notes.

### Crash Diagnostics
  If THAMES crashes (window disappears with no message), look in:
    - Windows: %LOCALAPPDATA%\THAMES\logs\thames-crash.log and %LOCALAPPDATA%\THAMES\logs\thames.log
    - macOS:   ~/Library/Application Support/THAMES/logs/thames-crash.log and ~/Library/Application Support/THAMES/logs/thames.log
  The first contains stack traces from native crashes; the second is the regular application log.

### Reporting Bugs
  Use the "Bug report" template at https://github.com/jwbullard/THAMES/issues. Please include:
   - The version string from Help -> About (should say 1.0.0-alpha.4.5)
   - Operating system and version (*e.g*., Windows 11 24H2, or macOS 15 with chip type from Apple menu -> About This Mac)
   - Steps to reproduce
   - The zip from **Export Logs...** (Operations page, Logs tab) for the operation that went wrong. If THAMES crashed before you could export, attach `thames-crash.log` and `thames.log` from the logs directory above instead.

Contact: https://github.com/jwbullard/THAMES/issues or jwbullard@tamu.edu
