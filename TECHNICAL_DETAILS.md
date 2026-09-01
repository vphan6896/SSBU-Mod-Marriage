# Technical details

## Architecture

The public package is `ssbu_mod_merge`. Its command-line entry points are thin adapters around reusable Python functions so graphical mod managers can consume the same JSON data without scraping terminal output.

The workflow is deliberately separated into phases:

1. **Scan** inventories relevant shared paths and hashes their contents.
2. **Compare** parses recognized XML patch formats and identifies record-level conflicts.
3. **Audit** inventories physical and configured costume slots.
4. **Plan** reserves installed high slots and allocates collision-free targets.
5. **Stage** optionally produces merged artifacts in a new output directory.
6. **Validate** reopens generated binary files through user-supplied tools.

No analysis phase writes to the mod collection or clean input tree.

Scanner and audit CLIs redact input roots, source paths, and discovered executable locations by default. `--include-absolute-paths` is an explicit local-debugging opt-in; reusable Python functions retain real paths internally so staged conversion can operate correctly.

## Shared-file merge model

A binary replacement is meaningful only relative to the clean file from the same game version. For each source, the semantic merger calculates `modded - clean`. Non-overlapping changes can be combined. Different values assigned to the same semantic key are reported as conflicts and are not silently resolved.

### MSBT and XMSBT

XMSBT entries are keyed by their `label`. Identical values deduplicate; competing values conflict. Binary MSBT input requires a separately supplied converter and is decoded only into a staging directory.

### PRC formats

PRCXML is parsed directly. Binary PRC and PRCX inputs require a separately supplied ParamXML-compatible converter. Hash40 labels are normalized so symbolic and hexadecimal representations compare as the same field.

### NUS3AUDIO

The scanner identifies narration archive collisions. Semantic entry extraction and rebuilding require an external compatible NUS3AUDIO tool. The repository does not redistribute such a binary.

## Costume-slot model

Physical files in `c00-c07` count as vanilla costume replacements. Low slots referenced only as sources in an Arcropolis configuration do not count as replacements. Existing `c08+` slots are reserved before the planner allocates the lowest available high slot.

Reachability is checked conservatively against `color_num` in a user-supplied XML conversion of `ui_chara_db.prc`. Runtime plugins may extend behavior beyond this static view, so reachability warnings remain advisory.

`effective_mod_root` recognizes a sole child containing standard asset directories when the outer package does not contain assets itself. Shared-file paths are canonicalized relative to that effective root, preventing wrappers from hiding conflicts or portraits.

The auditor treats model/body, motion/body, fighter voice, and portrait paths as costume evidence. Slot-like content without that evidence is classified as `auxiliary_only` and excluded from the remap planner. A CSS preview requires `chara_1_<fighter>_<slot>.bntx` under `ui/replace` or `ui/replace_patch` and a `BNTX` file signature.

## Added-slot correctness

An added costume requires more than increasing `color_num`. Each visible slot must be contiguous from `c08`, have `cNN_index` and `cNN_group` fields in `ui_chara_db`, provide the relevant CSS portrait classes, and have ARCropolis directory inheritance and file registration in `config.json`. The previous helper incorrectly emitted `nNN_index`; the corrected helper emits `cNN_index` plus `cNN_group` and is covered by regression tests.

FighterSort-style rewrites may retain the source mod's original `new-dir-files` bucket. For a c00-c07 source moved to c08 or higher, `remove_vanilla_source_file_group` deletes only that stale fighter bucket after target generation; target inheritance maps remain intact because their vanilla paths are source keys, not registered destinations. This prevents an added-slot package from continuing to override the original vanilla costume.

Share maps are treated as ordered package metadata, not a conventional
one-source dependency graph. Known-good extra-slot packages can intentionally
list the same destination under several vanilla sources for costume-specific
fallback behavior. Validation therefore checks registration and reachability
without deleting those entries.

One-slot `.eff` resources are file additions even when their filename already
contains a valid costume suffix. Each `effect/fighter/<name>/ef_<name>_cNN.eff`
must therefore appear in the `fighter/<name>/cNN` list under `new-dir-files`.

`prepare_corrective_deployment.py` applies a reviewed JSON slot specification to a separate staged database XML. `generate_added_slot_config.py` accepts an explicit path to a separately obtained FighterSort-compatible checkout; none of its code or datasets are bundled.

`deploy_corrective_slots.py` installs a reviewed overlay only with `--apply`. It writes `deployment-journal.json` before mutation and rewrites it after each copied or already-installed file so interruption remains observable and resumable. Overwritten originals are retained under the chosen backup root. `rollback_slot_deployment.py` defaults to a dry run and verifies the journal's recorded mods root before restoring anything.

## Privacy and redistribution boundaries

The repository excludes generated reports, staging output, local drive paths, mod inventories, downloaded executables, game-derived data, and third-party hash/directory datasets. Tests construct small synthetic trees at runtime and contain no game assets.

GitHub Actions installs the package and uses `tools/run_tests.py` to run both
test trees on Python 3.11, 3.12, and 3.13. The runner adds the package source
directory explicitly, so the same command also works from a clean checkout.
`tools/check_public_tree.py` then scans Git-tracked text files
for common personal profile paths and a known local backup-label pattern. Binary
files are skipped, and the check deliberately remains narrower than a secret
scanner to avoid pretending that pattern matching replaces review.

Automatic added-slot configuration generation is deferred until the project has either an independently implemented data source or explicit permission to redistribute every required dependency.

## External tool boundaries and provenance

The root README maintains the authoritative link table for third-party projects used or discussed during development. Integration boundaries are deliberately narrow:

- [FighterSort](https://github.com/Mode8fx/FighterSort) is dynamically loaded only when the caller explicitly supplies its checkout. Its `reslotter.py`, hash lists, and directory datasets are not copied into this repository.
- [prc-rs/param-xml](https://github.com/ultimate-research/prc-rs) and a compatible [Smash Ultimate Tools/MSBT](https://github.com/Coolsonickirby/SmashUltimateToolsRewrite) converter are subprocess boundaries. SSBU Mod Marriage supplies paths and validates outputs; it does not vendor those binaries.
- [`nus3audio-rs`](https://github.com/jam1garner/nus3audio-rs) is the referenced archive tool for narration work. NUS3AUDIO editing remains external until a stable semantic adapter and round-trip tests are implemented here.
- [ArcExplorer](https://github.com/ScanMountGoat/ArcExplorer) is the referenced extractor for user-owned, version-matched inputs. Extracted game data is never a project fixture or distributable dependency.
- [ARCropolis](https://github.com/Raytwo/ARCropolis), [Skyline](https://github.com/skyline-dev/skyline), [Smashline](https://github.com/HDR-Development/smashline), [`nro-hook-plugin`](https://github.com/ultimate-research/nro-hook-plugin), [`lib_paramconfig`](https://github.com/CSharpM7/lib_paramconfig), [CSK](https://gamebanana.com/mods/499008), [One Slot Effects](https://gamebanana.com/mods/549058), and [One Slot Victory Theme](https://github.com/Coolsonickirby/One-Slot-Victory-Theme) define runtime behavior that static reports can only approximate. Their release notes and each character mod's declared requirements remain authoritative.
- [FightPlanner](https://github.com/FIREXDF/FightPlannerBetaSourceCode) is complementary prior art and a possible consumer of the JSON reports. The repository does not depend on or copy FightPlanner source.
- [CSK CSS Manager](https://ko-fi.com/coolsonickirby) is a separate graphical authoring workflow for custom CSS records. Its output can be inspected by this project's scanners, but the application is not invoked or redistributed here. The [CSK Collection page](https://gamebanana.com/mods/499008) remains the runtime reference, and third-party mirrors are intentionally not linked.
- [`prcEditor`](https://github.com/BenHall-7/paracobNET/tree/master/prcEditor) is the graphical editor shipped from the paracobNET repository. It is appropriate for manual record inspection; automated merge and round-trip validation continue to use a ParamXML-compatible command-line boundary so operations are reproducible.
- [Ultimate Training Modpack](https://github.com/jugeeya/UltimateTrainingModpack) is a Skyline runtime plugin, so filesystem collision scans cannot prove or disprove interactions with other hooks. The [troubleshooting note](TROUBLESHOOTING.md#ultimate-training-modpack-unconfirmed-launch-crash-interaction) therefore records the observation separately and requires alternating, repeated A/B launches before treating it as evidence of a compatibility defect.

These links identify provenance, not blanket compatibility endorsements. Runtime dependencies must be checked together against the user's game, framework, and plugin versions before deployment.

`reslot_added_costume.py` is the narrow staging wrapper used for single-costume moves. It initializes FighterSort with a caller-supplied checkout, copies only paths recognized as belonging to the source costume, and serializes the generated ARCropolis configuration. Excluding unmatched files is important for packages that bundle global CSS names, announcer calls, music, or dormant per-slot alternatives: those files would otherwise affect every costume or retain the old slot. The wrapper never edits the source directory and refuses to reuse an existing output directory.

`merge_css_character.py` identifies donor character and layout records by the Hash40 of `ui_chara_<identity>`, appends each record at the next contiguous index, updates list sizes when present, and merges only message labels ending in that identity. This avoids replacing the current CSS databases with a mod author's older full database while still preserving custom fields such as `original_ui_chara_hash` and `color_start_index`.

## Root-character integration model

`root_integration.py` generalizes the root-character trick without claiming to merge arbitrary moveset binaries. A manifest supplies a custom identity, the fighter whose runtime it extends, one-to-one slot/UI mappings, required runtime files, a marker-path template, and required portrait classes.

Planning resolves a singly wrapped package root, inventories every file, applies boundary-aware `cNN` and UI identity substitutions, recursively previews the same substitutions in `config.json`, and rejects two sources that would reach one destination. It also requires the root configuration, every declared runtime file, every per-slot marker, and every required portrait. The plan lists `.nro`, `.nrs`, and `.lua` files; fighter-wide files that do not contain a mapped slot component; shared message/database/narration files; and suspicious path components ending in a semicolon.

The marker requirement is intentional. Slot-scoped models, UI, voices, and effects can move to added slots, but a fighter-wide plugin or motion tree remains shared by the root fighter. Preserving a marker filename allows an already marker-aware plugin to recognize only the custom costumes. If no equivalent runtime gate exists, the correct result is a blocker—not a staged package.

Marker gating and CSS identity registration are independent. During planning, each `.nro`, `.nrs`, or `.lua` runtime is also scanned for the custom `ui_chara_<identity>` string together with `original_ui_chara_hash` and `color_start_index`. Finding all three blocks staging because the runtime appears to create a separate roster entry even when its battle assets live beneath the root fighter. This is a conservative static signature, not decompilation; removing that behavior requires source code or reviewed AArch64 binary analysis.

Staging is a pure copy into a new, nonexistent directory. Binary files are copied byte-for-byte; only the root JSON configuration is decoded and rewritten. The tool does not update `ui_chara_db`, slot-specific MSBT labels, narration records, or one-slot effect registration beyond transformations already represented in the source configuration. Those shared-file changes remain part of the existing semantic merge and reviewed deployment workflows.

## Base-fighter-wide override isolation

`strip_base_fighter_overrides.py` removes only paths named in a reviewed JSON
manifest. Its classifier recognizes an unscoped `ef_<fighter>.eff`, resources
under the fighter's shared `trail` directory, and motion or parameter paths
that contain no `cNN` component. Costume-scoped effect archives such as
`ef_ike_c104.eff` and motion trees containing `c104` are rejected. Apply mode
requires a nonexistent backup root, copies files with metadata, verifies every
SHA-256 digest, and only then unlinks the active copies. Compiled moveset NROs
are deliberately outside this workflow because removing one disables the added
fighter rather than isolating its assets.

`scope_fighter_effects.py` is the preserving counterpart. It clones an
unscoped effect archive once per reviewed costume, names each copy using the
One Slot Effects `ef_<fighter>_cNN.eff` convention, and registers it under the
matching `fighter/<fighter>/cNN` `new-dir-files` group. Existing scoped targets
are never overwritten. Optional shared trail files may be removed only when
they are explicitly listed; this is useful for vanilla-named texture overrides
that would otherwise continue leaking into every costume of the base fighter.
