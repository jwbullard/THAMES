# Alpha-4.5 Windows build handoff (2026-11-30)

Written on macOS for the follow-on Windows session. Project memory is keyed to
the working-directory path, so the Windows session will **not** see the mac
session's memories; this file carries everything needed.

## Status

| Item | State |
|---|---|
| Source | pushed; `main` at `d99bcf4a` or later |
| Version strings | already `1.0.0-alpha.4.5` in `app_info.py`, `installer/thames-windows.iss` (version + display "1.0.0 (alpha 4.5)"), and the macOS block of `thames-windows.spec` |
| Backend | **unchanged**: submodule `a27385f` = THAMES-Hydration 6.0.1, the same as alpha-4.4. No backend rebuild |
| macOS artifact | in progress on the Mac (zip + draft prerelease) |
| GitHub release | not yet created; the Mac creates the draft |
| Release notes | `release-notes-alpha-4.5.md`, being written on the Mac |

## What alpha-4.5 is

A patch needed before tutorial Ep 10 (Comparing SCMs) is recorded. UI and data
only, but item 1 **changes fly-ash results**. List in `docs/UI-Issues.md`,
section alpha.4.5.

1. **CAS2(am) and CAS(am) now default to Pozzolanic kinetics**
   (`kinetic_defaults_service.py`). Before, they had no entry, fell to
   Thermodynamic control and dissolved within hours; the shipped
   `ClassF-FlyAsh` is 60 % CAS2(am). Rates copied from CA2S(am); dissolvedUnits
   5 and 4. Also added to the impurity table and the "pozzolan" elastic
   category (`elastic_defaults_service.py`).
2. **Operations Play button** resumes a paused run and is grayed out
   otherwise. The old VCCTL demo dialog ("Start New Operation", which added a
   fake Running row) is deleted.
3. **Mix Design Water Mass tooltip** reads "W/B = Water mass / Binder mass,
   where Binder = all powders".
4. **ClassF-FlyAsh description** "Basic Class F fly ash": seed DB, plus
   migration `20261130_01_classf_flyash_description`, which changes only the
   shipped text "Mockup of a simple Class F Fly ash".

No platform branches in any of it.

## Windows build steps

```bash
./pre-session-sync.sh
git log --oneline -1                      # must be d99bcf4a or later
git submodule update --init               # submodule stays at a27385f (6.0.1)
PATH="/c/msys64/mingw64/bin:$PATH" pyinstaller --clean --noconfirm thames-windows.spec
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\thames-windows.iss
```

Expected output: `dist\THAMES-1.0.0-alpha.4.5-win64-setup.exe` (alpha-4.4's
was 623,565,332 bytes). `bin\` should already hold 6.0.1 / `a27385f6` from the
4.4 build; check a sidecar if unsure, and run `./build-windows.sh clean` only if
it does not.

**Cautions**

- Use the `pyinstaller` inside the project venv, not a system one (Session 67).
- Working directory must be `C:\Users\jwbullard\Desktop\foo\THAMES`, not
  `C:\Users\jwbullard\THAMES` (Session 33).
- AppId unchanged, so installs upgrade in place; user data in
  `%LOCALAPPDATA%\THAMES\` is untouched.
- Several Python files are CRLF; don't let an editor convert them.
- Any check that imports app modules from source runs the migrations on the
  **real** database. Set a scratch `LOCALAPPDATA` for such checks.
- `git add` of `src/data/database/thames.db` warns that `src/data` is
  ignored; the file is tracked, so the add still works.

## Smoke test before copying the installer back

Install over the existing alpha-4.4, then:

1. Help -> About shows **1.0.0-alpha.4.5**.
2. Materials: ClassF-FlyAsh's description reads "Basic Class F fly ash"
   (unless it was edited by hand on this machine), and the `migrations` table
   holds `20261130_01_classf_flyash_description`.
3. Hydration page with a fly-ash microstructure: the Kinetics column shows
   **Pozzolanic** for CAS2(am). A short run (a day or so) still has CAS2(am)
   well past 5 h (`<name>_Microstructure.csv`).
4. Operations: Play is grayed out unless the selected run is Paused; pause a
   running hydration, click Play, and it resumes.
5. Mix Design: the Water Mass tooltip reads as in item 3 above.

## Publishing (back on the Mac; Windows has no `gh`)

Copy the installer to the Mac's `dist/` and record its size and SHA-256 in
the table below. On the Mac, with Jeff approving each GitHub change: upload the
installer, fill in the Windows size, publish (tag `v1.0.0-alpha.4.5` on
`main`, prerelease, no backend tag), then add the CAS2(am) Known Limitation to
the alpha-4.4 and earlier pages and tell the video session the version.

| Windows installer | `THAMES-1.0.0-alpha.4.5-win64-setup.exe`, built 2026-11-30 from `8e3d3b67` (backend `bin/` unchanged: 6.0.1, `a27385f6`); 623,618,419 bytes; SHA-256 `8364794375AF6F45CBF3E1FF90D5CCC8EC1555E61AA35C02716D03A933E7F808`; smoke test passed all five items (installed over alpha-4.4) |
|---|---|
| macOS zip | `THAMES-1.0.0-alpha.4.5-macOS.zip`, built 2026-11-30 from `8e3d3b67` (backend 6.0.1, `a27385f6`); 673,940,480 bytes; SHA-256 `84af9fc0c4ba07b440d5dcbcf3d7634f78717bbdadcccf6481b2cdd430fede09`; bundled backend ran the Ca11mM fixture (exit 0); app launched on a scratch HOME (1.0.0-alpha.4.5, new description and `20261130_01` migration present) |
