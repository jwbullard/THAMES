THAMES 1.0.0-alpha.5 - Release Notes
=============================================

(working draft)

### Fixes since alpha-4.7

  1. **Materials page: a material can no longer become impossible to save.** If the phase mass fractions of a material summed to between 0.001 and 0.01 away from 1, the material was stored but every later attempt to save it failed with "Total phase fraction must equal 1.0", whatever you entered. Materials in that state can now be corrected in the dialog and saved. A save that fails now leaves the stored material exactly as it was.

  2. **Materials page: edits to mass fractions are no longer lost or misplaced.** A value typed into the phase list was discarded if you clicked elsewhere without pressing Enter. With the list sorted by Mass Fraction, editing one phase could change a different one. **If you have edited a material with the list sorted that way, check its phase fractions.**

  3. **Materials page: removing every phase from a material is now saved.** The old phases used to be kept without a message.

  4. **Old oversized log files are cut down.** Before alpha-4.2, `thames.log` could grow to hundreds of MB, and that old file stayed on disk as `thames.log.1`. At startup THAMES now shortens any application log over 20 MB to its most recent 10 MB. Logs inside operation folders are not touched.

  5. **Database problems at startup are now logged.** When a new version updates your database at startup and that update fails, the error is written to `thames.log`. Before, it was lost, so there was nothing to send with a bug report.

  6. **Buried grains no longer react as if they were exposed (backend 6.0.4).** When every remaining voxel of a phase on the Standard or Saturating Rate model was covered by other solids, THAMES gave it a large surface area instead of none. A second fix makes each surface area start from zero when it is recalculated. Results change very little: in five 28-day pastes the degree of reaction changed by less than 0.002. Small differences from earlier versions are expected, even with identical inputs.

### New since alpha-4.7

  7. **Materials page: Normalize.** A new button below the phase list scales all mass fractions by the same factor so that they sum to 1. If the total is more than 0.05 away from 1 it asks first, because a phase may be missing or a value mistyped.

  8. **Check for Updates.** This new item in the Help menu looks on GitHub for a newer version of THAMES and offers to open its release page. THAMES checks only when you ask, sends no information about you or your work, and does not download or install anything.

### Changed since alpha-4.7

  9. **Materials page: phase mass fractions must sum to 1 within 0.001.** The dialog used to show a green check for totals within 0.01. Use Normalize if a total is now rejected.

  10. **The link at the bottom right of the window opens the THAMES GitHub page** instead of the Texas A&M University home page.

  11. **Arcanite (K2SO4) and Thenardite (Na2SO4) are now Thermodynamic by default** instead of Standard. **This changes early-age results.** These salts dissolve in minutes, but the old rate constants spread their dissolution over several hours. In four test pastes, dissolved potassium at 6 minutes rose 6- to 7-fold and sulfate 2- to 4-fold, and the overall degree of reaction at 1 hour fell by 11-20 % of its value. After 3 days the degree of reaction and hydrate volumes are essentially unchanged. Grains buried inside other solids still dissolve only once they are exposed. To keep the old behavior, set the phase to Standard with the pencil icon on the Hydration page. Operations loaded from a previous run, and defaults saved in Preferences, keep the settings they were saved with.

### Known Limitations

  (none yet)
