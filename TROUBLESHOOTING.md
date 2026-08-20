# Troubleshooting and compatibility observations

This document separates repeatable findings from leads that still need controlled testing. An observation listed here is not an allegation that an upstream project is defective.

## Ultimate Training Modpack: unconfirmed launch-crash interaction

Status: **unconfirmed compatibility observation**

In one large SSBU 13.0.4 mod collection on native Switch hardware, launch stability appeared to improve after the Ultimate Training Modpack was disabled. The number of trials was too small to distinguish a real plugin interaction from boot-to-boot variance, resource pressure, plugin load order, stale state, or chance. Do not cite this observation as a confirmed Training Modpack bug.

The upstream project has a separate open report for Training Modpack 7.0.0 freezes on SSBU 13.0.4, but that report concerns opening the training menu or loading a save state rather than crashing during game launch. Treat it as related context, not confirmation of the same defect.

### Controlled reproduction protocol

Use an unchanged SD-card snapshot and alternate the two conditions instead of completing all tests for one condition first:

1. Record the Smash, Atmosphere, Skyline, ARCropolis, Training Modpack, CSK, Smashline, and shared hook-plugin versions. Hash the relevant `.nro` files when possible.
2. Preserve `libnro_hook.nro` and `libparam_hook.nro` if other installed mods require them. Change only whether `libtraining_modpack.nro` is loaded.
3. Cold boot condition A (Training Modpack enabled) and condition B (only its main NRO disabled) in an alternating `A-B-B-A` order. Use the same launch path and controller actions.
4. Run at least ten launches per condition. Record success, crash point, elapsed time, and the corresponding Atmosphere crash-report filename.
5. If the difference repeats, test smaller combinations: Training Modpack alone, Training Modpack plus framework plugins, Training Modpack plus CSK, and Training Modpack plus the custom-moveset set.
6. Compare repeated crash addresses and implicated modules. A changing address or symptom weakens the case for one deterministic conflict.

Holding `L` while launching disables the broader mod environment and is useful as a baseline, but it does not isolate the Training Modpack by itself.

### Reporting upstream

Search the [existing issues](https://github.com/jugeeya/UltimateTrainingModpack/issues) and the project's `#bug-reports` Discord channel first. At the time this note was written, GitHub displayed that new issue creation was restricted. Do not add an unrelated launch-crash report to [issue #740](https://github.com/jugeeya/UltimateTrainingModpack/issues/740) unless the menu/save-state freeze described there is also reproduced.

Once the launch crash is repeatable, report it as a possible interaction rather than assigning blame. Include:

- Exact versions and hashes.
- Native Switch versus emulator and relevant firmware details.
- A minimal plugin list for both conditions.
- Trial counts, such as `8/10 crashes enabled` versus `0/10 disabled`.
- The earliest reproducible crash point.
- Redacted crash logs from both conditions.
- The smallest plugin combination that reproduces it.

Do not attach game files, decrypted assets, downloaded mod archives, credentials, or personal filesystem paths.
