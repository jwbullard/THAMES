THAMES 1.0.0-alpha.5 - Release Notes
=============================================

(working draft)

### Downloads

- **Windows:** `THAMES-1.0.0-alpha.5-win64-setup.exe`. Inno Setup installer; installing over an earlier alpha keeps your data.
- **macOS (Apple Silicon):** `THAMES-1.0.0-alpha.5-macOS.zip`. Unzip it and drag `THAMES.app` to your Applications folder. THAMES is not notarized by Apple, so macOS blocks it the first time you open each new version:
  1. Double-click THAMES. When macOS says that "THAMES" was not opened, click **Done** (not Move to Trash).
  2. Open **System Settings → Privacy & Security** and scroll down to "THAMES" was blocked to protect your Mac.
  3. Click **Open Anyway**, then confirm with your password or Touch ID.

  Right-click → Open, which earlier release notes recommended, no longer works on macOS 15 and later.

### Fixes since alpha-4.7

  1. **Materials page: a material can no longer become impossible to save.** If the phase mass fractions of a material summed to between 0.001 and 0.01 away from 1, the material was stored but every later attempt to save it failed with "Total phase fraction must equal 1.0", whatever you entered. Materials in that state can now be corrected in the dialog and saved. A save that fails now leaves the stored material exactly as it was.

  2. **Materials page: edits to mass fractions are no longer lost or misplaced.** A value typed into the phase list was discarded if you clicked elsewhere without pressing Enter. With the list sorted by Mass Fraction, editing one phase could change a different one. **If you have edited a material with the list sorted that way, check its phase fractions.**

  3. **Materials page: removing every phase from a material is now saved.** The old phases used to be kept without a message.

  4. **Old oversized log files are cut down.** Before alpha-4.2, `thames.log` could grow to hundreds of MB, and that old file stayed on disk as `thames.log.1`. At startup THAMES now shortens any application log over 20 MB to its most recent 10 MB. Logs inside operation folders are not touched.

  5. **Database problems at startup are now logged.** When a new version updates your database at startup and that update fails, the error is written to `thames.log`. Before, it was lost, so there was nothing to send with a bug report.

  6. **Buried grains no longer react as if they were exposed (backend 6.0.4).** When every remaining voxel of a phase on the Standard or Saturating Rate model was covered by other solids, THAMES gave it a large surface area instead of none. A second fix makes each surface area start from zero when it is recalculated. Results change very little: in five 28-day pastes the degree of reaction changed by less than 0.002. Small differences from earlier versions are expected, even with identical inputs.

  7. **"Reset to Defaults" in the pencil dialog on the Hydration page no longer makes a phase react a million times too fast.** If the kinetic model was already the default one, Reset left the dialog in a broken state: the rate constants shown in μmol/m²/s were passed to the simulation without being converted to mol/m²/s, for phases on the Standard and Pozzolanic models. Clicking OK and running then gave rates one million times too large, with no warning. All earlier alpha releases have this error. **If you used Reset to Defaults there and then OK, check that run:** in the operation folder's `simparams.json`, rate constants are in mol/m²/s, so a `dissolutionRateConst` above about 1e-4 (or above about 1e-8 for Quartz, Mullite and Aggregate) that you did not enter yourself means that the run is affected and should be repeated.

  8. **Saved kinetic defaults no longer hide improved built-in ones without telling you.** If a phase has a new built-in default but you saved your own, THAMES asks once at startup whether to switch or keep yours. Phases whose saved values are only a copy of an old default are already checked. Reset to Defaults now always gives the built-in values, and saving values equal to the built-in ones no longer stores a copy.

  9. **Loss on ignition is no longer cut to 1.** The kinetics dialogs labeled it a mass fraction with a maximum of 1, but it is a mass percent. Pressing OK changed the default of 1.3 % for pozzolanic phases to 1 %, which changed their dissolution rate by about 0.3 %.

  10. **"Load from previous" no longer changes or keeps old kinetics without telling you.** If the loaded run used different kinetics from today's defaults, THAMES lists the phases with both sets of values and asks which to use. Phases that ran with an old default, or with rates made a million times too large by the Reset to Defaults error above, are already checked. **Keep All** repeats the run with its own kinetics. Before, a phase that had no kinetic model by default when the run was made silently got today's default instead. Runs made from alpha-5 on record the defaults, so THAMES asks only if a default has changed since and not about values that you chose yourself.

  11. **Hydration page: changing Cement Type no longer piles up products.** Choosing Limestone and then Portland left the carboaluminates checked. Now the products suggested only for the previous type are unchecked, and products that you checked or unchecked yourself stay as they are.

  12. **Runs that are still going when THAMES closes are no longer marked Cancelled.** Hydration, microstructure and elastic runs keep going when THAMES is closed or crashes, but on reopening they were all shown as Cancelled, even while they were still working or after they had finished. Now THAMES finds a run that is still going and follows it again, so that Pause and Stop work on it. A run that ended in the meantime shows how it really ended (Completed or Failed) and when. Only a run that ended without recording a result, for example because the computer was restarted, is marked Cancelled.
  13. **Long hydration runs are no longer shown as Completed at 95 % of their final time** while they are still running.

  14. **Microstructures larger than about 278 x 278 x 278 voxels can now be generated.** The Mix Design page accepts up to 27 million voxels (300 x 300 x 300), but above about 21.5 million the generator (`micgen`) stopped at once with "no output files created", because the number of particles it reserved room for became too large for the program to represent. It now reserves room for one particle per voxel, which is the most that can fit, and so also reserves much less memory at every size. Microstructures of other sizes are unchanged.

  15. **Create Mix now says why it stopped.** When the mix design could not be saved, or the generator's input files could not be written, the only sign was a brief status-bar message without the reason, and an empty operation folder was left behind that blocked the mix name. A dialog now names the problem (for example, a specific gravity outside the allowed range), and no empty folder is left.

  16. **Create Mix takes the next free name, and mix names can contain periods.** Clicking Create Mix with a name already in use gave only a brief status message, and saved an extra copy of the mix design (`_MixDesign_v1`, `_v2`, ...) each time. Now the mix is saved under the next free name, `MyMix-01`, `MyMix-02` and so on, as on the Hydration page; the page and the confirmation window show the name before anything is saved. Periods are kept (`Paste-0.45` used to become `Paste-045`), except at the start or end of the name. Other characters that cannot be used are dropped, so `my/mix` is saved as `mymix`; before, the save failed.

  17. **Saturation indices are now correct for phases whose elements are scarce in solution (backend 6.0.5).** THAMES calculated saturation indices in a separate step that first added a small amount of every scarce dissolved element, usually aluminum and iron. The index of any phase containing them came out far too high: in ordinary pastes, ettringite could be listed at 10,000 to 10 million in the first hours when its true value was about 1. **Do not rely on saturation indices of phases containing aluminum, iron or magnesium from earlier versions** (`_SI.csv`, `_SI_MeniscusCorrected.csv` and their plots). With the default kinetics the simulations themselves change very little: in four pastes run for up to 28 days, the degree of reaction changed by no more than 0.0032 at any age. Results would have been wrong if you put a hydrate containing one of these elements, such as ettringite, under Standard, Saturating Rate or Pozzolanic kinetics.

  18. **Fixed concentrations now work in cement paste (backend 6.0.6 and 6.0.7).** Setting a dissolved species to Fixed on the Hydration page had three faults:

      - Each correction was applied twice, so the solution drifted from its target.
      - Dissolved material was removed before it could form products. In a Portland cement paste with Ca+2 and OH- fixed, C-S-H reached only 24 % by volume at 28 days, no portlandite formed, and silica built up in solution.
      - The corrections were not balanced in charge, so the pH fell to between 7 and 9 and oxygen or sulfide appeared.

      THAMES now corrects the solution after the products have formed, and balances the charge by letting the other ions leave in proportion to their concentrations, as in an exchange with a large reservoir. The same paste now holds pH 12.5 and reaches 54 % C-S-H. In two alite pastes, peak dissolved silicon is 71 and 31 μM, against measured values of 85 and 35 μM (Garrault and Nonat, 2001). **Results of all runs with fixed concentrations will change.** Runs that use only initial concentrations are not affected.

      Two things to know: fixing Ca+2 and OH- in a cement paste leaches out nearly all of its potassium and sodium, in the example within about 12 hours; and a fixed species can still drift from its value while the paste reacts quickly (Ca+2 was about 80 % too high at 1 hour in the example).

  19. **A run that stops because the chemistry could not be solved now says so.** The Operations page showed only "Backend died before completion". It now gives the reason.

### New since alpha-4.7

  20. **Materials page: Normalize.** A new button below the phase list scales all mass fractions by the same factor so that they sum to 1. If the total is more than 0.05 away from 1 it asks first, because a phase may be missing or a value mistyped.

  21. **Check for Updates.** This new item in the Help menu looks on GitHub for a newer version of THAMES and offers to open its release page. THAMES checks only when you ask, sends no information about you or your work, and does not download or install anything.

  22. **Hydration page: Reset to Suggested.** This button replaces Select Suggested, which only added products. It checks exactly the default products for the chosen cement type and unchecks all others. Use it after unchecking products by hand, or when starting a new simulation after loading a previous run, because the loaded run's product list stays in place.

### Changed since alpha-4.7

  23. **Materials page: phase mass fractions must sum to 1 within 0.001.** The dialog used to show a green check for totals within 0.01. Use Normalize if a total is now rejected.

  24. **The link at the bottom right of the window opens the THAMES GitHub page** instead of the Texas A&M University home page.

  25. **Arcanite (K2SO4) and Thenardite (Na2SO4) are now Thermodynamic by default** instead of Standard. **This changes early-age results.** These salts dissolve in minutes, but the old rate constants spread their dissolution over several hours. In four test pastes, dissolved potassium at 6 minutes rose 6- to 7-fold and sulfate 2- to 4-fold, and the overall degree of reaction at 1 hour fell by 11-20 % of its value. After 3 days the degree of reaction and hydrate volumes are essentially unchanged. Grains buried inside other solids still dissolve only once they are exposed. To keep the old behavior, set the phase to Standard with the pencil icon on the Hydration page. If you load a previous run, or saved your own defaults for these phases, THAMES asks which settings to use.

  26. **Limestone cement: carbonate-bearing ettringite is no longer a default product.** **This changes results for limestone mixes slightly.** GEMS could fail after a few hours when this phase (`SO4_CO3_AFt`) formed while Gypsum and Bassanite were under kinetic control, which is their default. In the limestone paste where this was found, the bulk results at 28 days were nearly the same without it, but ettringite can then take up no carbonate (the carbonate part was 8-9 mol% in that paste). Hemi- and monocarboaluminate are still default products. Check the phase by hand if carbonate in ettringite matters to your work. It is now called **Carbonate ettringite (SO4-CO3 AFt)**; the old name, Thaumasite precursor, was misleading, because the phase contains no silicon. Thaumasite is a separate phase on the list.

  27. **Elements that are nearly used up are no longer topped up twice (backend 6.0.8).** THAMES adds a trace of any element that is almost absent, because the chemistry solver needs some of each. It added up to twice the intended amount, and about 100 times too much when only a little was missing. In a saturated Portland cement paste, total magnesium rose by 0.06 % in 28 days; it now stays constant. **Results of ordinary cement pastes change very little.** Runs with fixed concentrations, and pastes of pure phases such as alite, can change by several percent.

  28. **Kinetic phases now stop at equilibrium (backend 6.0.9 and 6.0.10).** A phase with a Standard, Pozzolanic or Saturating Rate model could dissolve or grow past equilibrium within one time step, and its growth was limited by a single dissolved species instead of the element's total (for calcite, by HCO3- alone). In cement with limestone and fast calcite kinetics, this gave a sawtooth in calcite, ettringite and the AFm phases, and very long runs. THAMES now checks each step and stops the phase where it reaches equilibrium. A phase that starts a step at equilibrium can still react during that step, if other phases use up its elements. The limestone paste where this was found now finishes in fewer than 500 time steps instead of about 16,800, and its curves follow those of the same paste with calcite set to Thermodynamic, without the sawtooth. In the other pastes tested, the degree of reaction at 28 days changed by less than 0.0002. Phases with a Parrot-Killoh model still react by their full kinetic amount.

  29. **Impurities are released only from the original powder (backend 6.0.9).** The impurities listed for a phase (K2O, Na2O, MgO, SO3) describe the material you started with. THAMES used to take them up again when the phase grew. It no longer does.

  30. **Hydration page: "Load from previous" shows dates.** Each run in the list now has its creation date beside it. The newest run is still first.

  31. **Saturating Rate model: rates are no longer 3600 times too low (backend 6.0.11).** The rate constant is given per second but was used per hour. No phase uses this model by default, so ordinary runs do not change. The optional shell-diffusion and JMAK growth settings also had unit errors, now fixed.

  32. **Shell diffusion now uses each phase's full rate law (backend 6.0.12).** The optional setting that slows a phase as products cover it assumed a simple rate law, and slowed alite about four times too much under a shell 1 μm thick. No phase uses this setting by default, so ordinary runs do not change.

  33. **Unused diffusion rate constants are gone from the kinetics editors.** "Diff. late" was never used by any Standard or Pozzolanic phase, and "Diff. early" was never used by Standard phases. Results do not change. In the Pozzolanic model, "Diff. early" does limit the rate and is now called "Diff. limit". Earlier runs and saved defaults still load.

  34. **Hydration page: new microstructures appear in the list by themselves.** The list of starting microstructures was filled only when THAMES started or when you clicked the refresh button, so it was easy to start a run from an older microstructure by mistake. The list is now updated when a microstructure is finished and each time you open the Hydration page. Your selection and kinetics stay as they were. Refreshing used to clear the selection.

  35. **Hydration page: a notice when kinetics are reset.** Choosing a microstructure sets every phase back to its default kinetics. If that discards kinetics you had changed, a message now names the phases.

  36. **Hydration page: Clear All keeps the phases of the starting microstructure.** Clear All, and the checkbox on the "Microstructure Phases" heading, unchecked these phases in the list, although the run still used them. They now stay checked. The filter box also finds them and shows them in blue.

  37. **Strain Energy 3D view works again.** It showed only the coordinate axes. It now opens with all voxels colored by their strain energy density, and the cross-section controls work. You can show all voxels or only those with the highest energy. Isosurface and Pixel Art never did anything in this view and are gone. The button now appears only if the run has a strain energy file.

  38. **Strain energies are now correct (backend 6.0.13).** The file `energy.img` held only one of the shear terms, and so left out most of the energy. **Elastic moduli were never affected**, because they are calculated from the stresses. To correct the strain energy of an earlier run, run its elastic calculation again; the view shows a warning for the older files.

  39. **Export View saves a file.** In both 3D viewers, this button asked for a file name but saved nothing.

  40. **Controls that did nothing are gone.** These are File → New Project, Open Project, Import Data and Export Data; Import and Columns on the Materials page; and Normalize and Export on the Mix Design page. Import on the Materials page is back with a real purpose (item 43).

  41. **Keyboard shortcuts: only the working ones remain.** They are F1 (User Manual section for the page), F11 (fullscreen), Ctrl+? (list of shortcuts) and Ctrl+Q (quit). The others only wrote a line to the log. Ctrl+C, Ctrl+V, Ctrl+X, Ctrl+A and Ctrl+Z were among them, which could stop copy, paste and undo from working in text boxes on Windows. Those keys now go to the text box.

  42. **Operations page: the Results Analysis tab is gone.** It looked for your runs in the wrong folder, so its numbers were usually zero or unknown. To remove old runs, select them in the list and use Delete.

  43. **Materials can be moved between computers.** On the Materials page, Export Selected now saves everything about the checked materials, including composition, particle size distribution and clinker data. It used to save only a short summary. The new Import button adds the materials in such a file to THAMES on any computer with alpha.5 or later. It never changes your existing materials. Kinetic parameters are not included, because they are set for each run.

  44. **Mix Design page: the chosen aggregates are kept.** If you chose a fine or coarse aggregate and then visited another page, the choice was lost when you came back, although its mass stayed. The mix then failed validation.

  45. **Add from Material works with cements.** In earlier versions, a material made from a cement with Add from Material did not get the cement's clinker data. Create Mix gave no error, and the microstructure had all of its clinker as alite, with no belite, aluminate or ferrite. Now the clinker data is copied and the specific gravity is recalculated. **If you made a material this way in an earlier version, make it again, and repeat any simulations that used it.** Duplicates of a cement were not affected.

  46. **Pure clinker phases can be mixed as separate particles.** A material with clinker phases typed in by hand, such as 70 % alite and 30 % belite, is now placed like limestone or gypsum: every particle is a single phase. Earlier versions made all of it alite, with no error. Create Mix says so before it starts. It stops with an explanation if a cement has lost its surface fractions or correlation data, or if a cement and separate clinker phases are in the same mix.

  47. **ma157 is complete in older databases.** If you first installed THAMES before May 2026, the built-in cement ma157 had no clinker surface fractions in your database. They are filled in when this version first starts.
  48. **A paste with only clinker phases can be hydrated.** Hydration stopped at once with "Process exited with code 1" when the starting microstructure had no other solid, such as gypsum or limestone. Mixes made with earlier versions now work too, without being made again.
  49. **Hydration page: starting microstructures are listed newest first, with dates.** The list now looks like "Load from previous". The image file name is shown only if a folder holds more than one image.
  50. **Results page: sorting by date takes the year into account.** The Last Modified column had no year, so results from the same month of different years were sorted together. It now shows the full date. So do the Started column on the Operations page, which had the same problem, and the list of hydration runs on the Elastic Moduli page.
  51. **Microstructures now have the right amount of each phase. This changes the results for every cement.** THAMES used the mass fraction of each phase in a material as if it were the volume fraction. Light phases got too little: gypsum and bassanite had only about three quarters of their proper amount. Ferrite had about 19 % too much. In a test paste of cement133 (w/c 0.45, saturated), the correction changed the degree of reaction at 7 days by only 0.004, but ettringite rose from 14.8 % to 19.1 % of the volume and monosulfate fell from 9.1 % to 6.9 %. In cement151, ettringite at 24 h rose from 3.8 % to 8.0 %, and katoite (C3AH6) at 28 d fell from 5.6 % to 2.9 %. Microstructures made with earlier versions keep their old amounts, so create the mix again to get the correct ones.

### Known Limitations

  1. **Do not use sulfate attack or leaching simulations yet.** The THAMES interface does not offer them, but they can be started from the command line (simulation types 3 and 4). With adaptive time steps, simulated time jumps backward when the attack begins, and the pore solution can contain large amounts of sulfide or oxygen that should not be there. Results after the attack begins are not reliable. The program now prints a warning when one of these simulations starts, and records it in `run_metadata.json`. Ordinary hydration runs are not affected.
