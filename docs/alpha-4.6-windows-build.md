# Alpha-4.6 Windows build handoff (2026-12-01)

Written on macOS for the follow-on Windows session. Project memory is keyed to
the working-directory path, so the Windows session will **not** see the mac
session's memories; this file carries everything needed.

## Status

| Item | State |
|---|---|
| Source | pushed; `main` at `3063598d` or later |
| Version strings | already `1.0.0-alpha.4.6` in `app_info.py`, `installer/thames-windows.iss` (version + display "1.0.0 (alpha 4.6)"), and the macOS block of `thames-windows.spec` |
| Backend | **changed**: submodule `cb2e910` = THAMES-Hydration **6.0.2**. The Windows `bin\` must be rebuilt |
| macOS artifact | built on the Mac (zip + draft prerelease) |
| GitHub release | the Mac creates the draft |
| Release notes | `release-notes-alpha-4.6.md` (Mac). Nothing to do on Windows |

## What alpha-4.6 is

Found while checking tutorial Ep 10's three pastes (plain, 10 % limestone, 20 %
Class F fly ash). **Changes results** for fly-ash pastes and, slightly, for
plain pastes. List in `docs/UI-Issues.md`, section alpha.4.6.

1. Backend 6.0.2: the "pozzolanic effect" multiplier that halved every clinker
   Parrot-Killoh rate whenever a pozzolan was present is removed
   (`KineticController::setPozzEffectOnPK`, `ParrotKillohModel::pfk_`).
2. Backend 6.0.2: the PK water/space factor now uses the total clinker degree
   of hydration (it used each phase's own, which accelerated belite/ferrite in
   low-w/c pastes); its base is clamped at zero.
3. UI defaults: the five fly-ash glass phases' "diffusion" constants lowered
   from ~8.3e-7 to 2.0e-9 (`kinetic_defaults_service.py`), so 20 %
   ClassF-FlyAsh reacts ~15 % of its glass by 28 d (was 87 %).

No platform branches in any of it.

## Windows build steps

```bash
./pre-session-sync.sh
git log --oneline -1                      # must be 3063598d or later
git submodule update --init               # submodule must be at cb2e910
./build-windows.sh clean                  # REQUIRED: backend changed to 6.0.2
find backend/thames-hydration -name version.h | xargs grep -h "GIT_HASH\|VERSION_STRING"
                                          # expect "6.0.2" and "cb2e9103"
PATH="/c/msys64/mingw64/bin:$PATH" pyinstaller --clean --noconfirm thames-windows.spec
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\thames-windows.iss
```

Expected output: `dist\THAMES-1.0.0-alpha.4.6-win64-setup.exe` (alpha-4.5's
was 623,618,419 bytes).

**Cautions**

- Use the `pyinstaller` inside the project venv, not a system one (Session 67).
- Working directory must be `C:\Users\jwbullard\Desktop\foo\THAMES`, not
  `C:\Users\jwbullard\THAMES` (Session 33).
- AppId unchanged, so installs upgrade in place; user data in
  `%LOCALAPPDATA%\THAMES\` is untouched.
- Several Python files are CRLF; don't let an editor convert them.
- Any check that imports app modules from source runs the migrations on the
  **real** database. Set a scratch `LOCALAPPDATA` for such checks.
- Inno Setup failed once in 4.4 with "EndUpdateResource failed" (antivirus
  lock); a rerun succeeded.

## Smoke test before copying the installer back

Install over the existing alpha-4.5, then:

1. Help -> About shows **1.0.0-alpha.4.6**.
2. Hydration page with a fly-ash microstructure (20 % ClassF-FlyAsh): set up
   the hydration fresh (not Load from previous), open the kinetics editor for
   CAS2(am) and check the diffusion constants read 2.0e-9 (UI shows them in
   its own units; compare with CA2S(am) and Quartz). Run 28 d.
3. Results, from `<name>_Microstructure.csv` at 672 h: CAS2(am) volume about
   12 % below its starting value and CA2S(am) about 24 % below; portlandite
   clearly above zero (Mac reference: 0.085). `run_metadata.json` reports
   backend 6.0.2 / `cb2e9103`.
4. A plain paste runs normally (Mac reference, same cement w/b 0.446,
   saturated: clinker DOR 0.779 at 28 d).

## Publishing (back on the Mac; Windows has no `gh`)

Copy the installer to the Mac's `dist/` and record its size and SHA-256 in
the table below. On the Mac, with Jeff approving each GitHub change: upload
the installer, fill in the Windows size, publish (tag `v1.0.0-alpha.4.6` on
`main`, prerelease; backend tag `v6.0.2` at `cb2e910`), then add the fly-ash
Known Limitations to the earlier pages and tell the video session.

| Windows installer | (fill in: commit built from, size in bytes, SHA-256, smoke-test result) |
|---|---|
| macOS zip | (filled in on the Mac) |
