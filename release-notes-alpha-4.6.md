THAMES 1.0.0-alpha.4.6 - Release Notes
=============================================

This patch release corrects how fly ash affects hydration, and corrects the late-age water/space limit on clinker hydration. **Hydration results change for every mix that contains fly ash, and change slightly for plain portland cement pastes**: please rerun any existing hydrations you rely on. The hydration model is updated to version 6.0.2. Upgrading in place preserves your database, operations, and settings, because they are located separately (%LOCALAPPDATA%\THAMES\ on Windows, ~/Library/Application Support/THAMES/ on macOS) from where the installer changes files.

### Downloads

- **Windows:** `THAMES-1.0.0-alpha.4.6-win64-setup.exe` (624 MB). Inno Setup installer; in-place upgrade over 1.0.0-alpha.4.5 preserves user data (AppId unchanged).
- **macOS (Apple Silicon):** `THAMES-1.0.0-alpha.4.6-macOS.zip` (674 MB). Unzip anywhere and drag `THAMES.app` to `/Applications`. First launch: right-click → Open (ad-hoc signed; Gatekeeper may otherwise refuse).

### Fixes since alpha-4.5 that change results

  1. **Fly ash no longer slows the cement for the whole run.** Whenever a mix contained fly ash (or any other phase under the Pozzolanic kinetic model), THAMES multiplied the hydration rate of every clinker phase (alite, belite, aluminate, ferrite) by about 0.5 for the entire simulation. Because of how the clinker rate equations work, this did not just delay hydration: it made the whole run proceed at half speed, so a fly-ash paste at 28 days looked like a plain paste at 14 days. Measurements show instead that fly ash delays the start of hydration by an hour or two and that, later on, the cement in a fly-ash mix hydrates as much as in a plain paste, or more. The rule had no published basis and has been removed.

  2. **Late-age water/space limit on clinker hydration is corrected.** In pastes with little water per gram of cement, THAMES slows clinker hydration at late ages to represent the lack of water and space. This limit was calculated incorrectly and, instead of slowing them, *sped up* the slower clinker phases (belite and ferrite) in pastes with less water. It now follows the original formulation (Parrot and Killoh, 1984).

  3. **Fly ash glass reacts more slowly.** In alpha-4.5 the glassy phases of fly ash reacted almost completely within a few days (87 % of the glass by 28 days) and consumed all of the portlandite within about 2 days, which also produced unrealistic amounts of hydrogarnet. Their default rates are now about 400 times lower, so that a paste with 20 % of the shipped `ClassF-FlyAsh` reacts about 15 % of its glass by 28 days, in line with published measurements for Class F fly ash, and keeps most of its portlandite. This applies to all five glass phases (`C2AS(am)`, `CA2S(am)`, `CAS(am)`, `CAS2(am)`, `K6A2S(am)`). See Known Limitation 18.

  For example, the clinker degree of hydration at 28 days for one cement (water/binder 0.446, saturated, 25 °C):

  | Paste | alpha-4.5 | alpha-4.6 |
  |---|---|---|
  | Plain portland cement | 0.798 | 0.779 |
  | 10 % limestone replacement | 0.797 | 0.788 |
  | 20 % Class F fly ash replacement | 0.729 | 0.789 |

  The mixes with limestone or fly ash now hydrate slightly more of their cement than the plain paste, because each gram of cement has more water and space, which is the expected trend.

  **If you reload an earlier fly-ash run with "Load from previous",** it keeps the fly ash rates saved with that run. To use the new rates, open the kinetics editor for each glass phase (for the shipped fly ash, `CAS2(am)` and `CA2S(am)`) and click **Reset to Defaults**, or set up the hydration again. If you have saved kinetic defaults of your own, see Known Limitation 22 first.

### Known Limitations

  These still apply:
  - 1-12 from the alpha-4 release notes (13 and 14 there were fixed in alpha-4.1);
  - 13 (limestone mixes can stop after a few hours) and 14 (calcite under kinetic control) from the alpha-4.2 release notes;
  - 15-17 from the alpha-4.3 release notes.

  New in alpha-4.6:

  18. **Fly ash glass reaction is a provisional calibration.** The rate at which fly ash glass reacts was adjusted to give about 15 % of the glass reacted at 28 days for 20 % replacement by the `ClassF-FlyAsh` that is included in the materials database. The underlying rate equation causes a fixed reaction amount per hour regardless of how much glass is present, so (a) the reaction proceeds at a constant rate from the first day, whereas real fly ash reacts very little in the first week and faster afterwards, and (b) at other replacement levels the fraction of glass that reacts is wrong: roughly 30 % at 10 % replacement and roughly 8 % at 40 %. The different glass compositions also all react at the same rate, although glasses richer in calcium should react faster. Use fly ash results for comparisons near 20 % replacement and treat them as semi-quantitative.

  19. **The early delay in cement hydration caused by fly ash is not modeled.** Fly ash, especially Class C, typically delays the main period of cement hydration by one to a few hours and delays setting. THAMES does not yet represent this, so early-age results (first day) and setting times of fly-ash mixes are too early.

  20. **Extra water and space have only a small effect on clinker hydration.** In real pastes, replacing part of the cement by fly ash, limestone, or another powder gives the remaining cement more water and space, and its degree of hydration at 28 days is often 5 % to 15 % higher than in a plain paste. THAMES shows only a small increase (about 1 %), because the clinker rate equations it uses (Parrot and Killoh) do not depend on available space until water becomes scarce.

  21. **Silica fume behavior is not realistic yet.** With its default rates, silica fume (`Sfume`) reacts very little (an estimated 1 % by 28 days), whereas real silica fume reacts substantially within the first few days. THAMES also does not represent the acceleration of early cement hydration by silica fume, and its very small particles (well under 1 μm) are much smaller than a microstructure voxel. Do not rely on THAMES results for mixes with silica fume.

  22. **Saved kinetic defaults override the new fly-ash glass constants.** If you ever saved kinetic defaults for a fly-ash glass phase (from the Hydration page's kinetics editor or from Preferences), THAMES keeps using your saved values after the upgrade, and the new constants (2.0e-9) never take effect. Nothing warns you, and **Reset to Defaults** in the kinetics editor also restores your saved values rather than the new ones. To get the alpha-4.6 behavior, rename `%LOCALAPPDATA%\THAMES\preferences\kinetic_defaults.json` (macOS: `~/Library/Application Support/THAMES/preferences/kinetic_defaults.json`) and restart THAMES, or set the glass phases' diffusion constants to 2.0e-9 by hand. Renaming the file resets every saved kinetic default, not just the glass phases.

### Crash Diagnostics
  If THAMES crashes (window disappears with no message), look in:
    - Windows: %LOCALAPPDATA%\THAMES\logs\thames-crash.log and %LOCALAPPDATA%\THAMES\logs\thames.log
    - macOS:   ~/Library/Application Support/THAMES/logs/thames-crash.log and ~/Library/Application Support/THAMES/logs/thames.log
  The first contains stack traces from native crashes; the second is the regular application log.

### Reporting Bugs
  Use the "Bug report" template at https://github.com/jwbullard/THAMES/issues. Please include:
   - The version string from Help -> About (should say 1.0.0-alpha.4.6)
   - Operating system and version (*e.g*., Windows 11 24H2, or macOS 15 with chip type from Apple menu -> About This Mac)
   - Steps to reproduce
   - The zip from **Export Logs...** (Operations page, Logs tab) for the operation that went wrong. If THAMES crashed before you could export, attach `thames-crash.log` and `thames.log` from the logs directory above instead.

Contact: https://github.com/jwbullard/THAMES/issues or jwbullard@tamu.edu
