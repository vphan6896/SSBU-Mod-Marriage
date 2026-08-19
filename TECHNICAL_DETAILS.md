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

## Privacy and redistribution boundaries

The repository excludes generated reports, staging output, local drive paths, mod inventories, downloaded executables, game-derived data, and third-party hash/directory datasets. Tests construct small synthetic trees at runtime and contain no game assets.

Automatic added-slot configuration generation is deferred until the project has either an independently implemented data source or explicit permission to redistribute every required dependency.
