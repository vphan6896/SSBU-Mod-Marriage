# SSBU Mod Marriage

SSBU Mod Marriage is a safety-first toolkit for diagnosing and reconciling Super Smash Bros. Ultimate mod conflicts. It distinguishes harmless duplicate files from true semantic conflicts, audits costume-slot usage, and creates dry remapping plans without modifying an installed mod collection.

The project does not include game files, decrypted assets, clean databases, mod downloads, or third-party executables. Users provide their own legally obtained, version-matched files and compatible conversion tools.

## Current features

- Read-only discovery of shared MSBT/XMSBT, PRC/PRCXML/PRCX, and narration NUS3AUDIO files.
- SHA-256 comparison of duplicates and replacements.
- Semantic XMSBT and PRC patch comparison.
- Costume-slot auditing that distinguishes physical vanilla replacements from configured high slots and auxiliary-only effects.
- Nested package-root discovery for downloads shaped like `Package/Actual Mod/fighter/...`.
- CSS preview checks that require a slot-numbered `chara_1` BNTX container.
- Collision-free dry allocation plans for moving replacements to `c08+`.
- Manifest-driven planning and staging for slot-gated custom movesets mounted under their root fighter.
- Staged PRC/MSBT merge generation through user-supplied conversion tools.
- JSON and Markdown reports suitable for other applications, including mod managers.
- Shareable JSON reports with host paths redacted by default; absolute paths require an explicit opt-in.
- Synthetic CI coverage for the packaged commands and advanced helpers, plus a narrow tracked-file privacy check.

The packaged commands remain read-only or staging-only. The `tools/` directory also contains advanced, parameterized deployment helpers. They default to dry runs, require an explicit `--apply`, write an incremental journal after every operation, and keep overwritten files in a separate backup tree. Fully automatic extra-slot configuration still requires a separately obtained compatible filesystem dataset whose license permits the user's use.

`tools/reslot_added_costume.py` stages one costume at a new `c08+` slot. It uses a separately obtained FighterSort checkout for the game filesystem metadata, writes to a new output directory, preserves package metadata, and intentionally excludes source-slot/global files that do not map to the requested costume.

`tools/merge_css_character.py` appends a donor custom-character record and matching layout record to already staged PRCXML files, merges only that identity's name labels into an existing XMSBT patch, and rejects duplicate or ambiguous identities.

## Lessons encoded in the tools

- A visible filename conflict is not necessarily a semantic conflict; compare records against a clean file from the same game version.
- A download may contain an extra wrapper directory. Asset and configuration paths must be interpreted relative to the effective mod root.
- A screenshot on a download page is not proof that the installed package contains a working CSS preview. Verify the actual `chara_1` BNTX file for every target slot.
- Result, camera, or victory-theme content can contain slot-like paths without being a costume. Auxiliary-only packages should not be reslotted automatically.
- Increasing `color_num` is insufficient by itself. Added slots require the correct `cNN_index` and `cNN_group` metadata, compatible Arcropolis directory configuration, and contiguous visible allocation where required by the active setup.
- Removable-media deployment may outlast an interactive command window. Work must be resumable and journaled incrementally rather than recording a manifest only at the end.
- Only the root mod `config.json` is package metadata; a nested file with the same name may be a slot asset and must not be silently exempted.
- Diagnostic reports are often uploaded publicly. Host paths and discovered executable locations must be redacted unless the user explicitly opts in.
- A custom moveset can share its original fighter's CSS entry only when its runtime is gated to the added costumes. A marker in every mapped slot is evidence of that gate; an ungated fighter-wide plugin must not be treated as a safe costume merge.
- A marker gate does not prove that a compiled runtime is roster-neutral. The root-integration audit blocks runtimes that also contain the custom `ui_chara` identity plus `original_ui_chara_hash` and `color_start_index`, a signature of dedicated CSS-entry registration.

## Third-party tools and project references

SSBU Mod Marriage does not bundle these projects. Follow each project's own releases, license, and compatibility notes; a binary or filesystem dataset that worked for one Smash/ARCropolis version may not be appropriate for another.

| Project | How it relates to this repository | Upstream links |
| --- | --- | --- |
| FightPlanner | Mod management, conflict display, plugin management, and the CSS workflow that motivated several helpers here. | [Source](https://github.com/FIREXDF/FightPlannerBetaSourceCode), [project site](https://firexdf.github.io/FightPlannerWebsite/index.html), [GameBanana](https://gamebanana.com/tools/17950) |
| FighterSort / Reslotter | Supplies the separately obtained `reslotter.py`, hashes, and directory metadata consumed by `reslot_added_costume.py` and `generate_added_slot_config.py`. | [GitHub](https://github.com/Mode8fx/FighterSort) |
| ArcExplorer | Extracts legally owned game data such as version-matched database files and the filesystem export FighterSort can use. | [GitHub](https://github.com/ScanMountGoat/ArcExplorer), [GameBanana](https://gamebanana.com/tools/9750) |
| ARCropolis | Runtime mod loader whose patch and added-directory behavior this project analyzes. | [GitHub](https://github.com/Raytwo/ARCropolis), [releases](https://github.com/Raytwo/ARCropolis/releases), [getting started](https://github.com/Raytwo/ARCropolis/wiki/Overview-(Getting-started)) |
| Skyline | Runtime hooking environment used by ARCropolis and many custom-character plugins. | [GitHub](https://github.com/skyline-dev/skyline), [releases](https://github.com/skyline-dev/skyline/releases) |
| Smashline | Runtime scripting framework used by many custom movesets. | [GitHub](https://github.com/HDR-Development/smashline), [releases](https://github.com/HDR-Development/smashline/releases) |
| `nro-hook-plugin` | Shared NRO-hook dependency declared by several Skyline plugins and custom movesets. | [GitHub](https://github.com/ultimate-research/nro-hook-plugin), [releases](https://github.com/ultimate-research/nro-hook-plugin/releases) |
| `lib_paramconfig` | Shared, slot-aware parameter hook used by some single-slot movesets; its upstream cautions against combining it with other plugins that hook the same parameter functions. | [GitHub](https://github.com/CSharpM7/lib_paramconfig), [releases](https://github.com/CSharpM7/lib_paramconfig/releases) |
| The CSK Collection | Current custom-slot/CSS dependency used by many custom characters; it also supersedes several older one-slot use cases in modern setups. | [GameBanana](https://gamebanana.com/mods/499008), [developer API](https://github.com/Coolsonickirby/the_csk_collection_api) |
| CSK CSS Manager | GUI used to duplicate and arrange CSS records and configure custom-character fields. It is separately distributed by CSK's creator rather than bundled with the CSK runtime; use the official creator channels instead of unofficial mirrors. | [creator page](https://ko-fi.com/coolsonickirby), [CSK Collection page](https://gamebanana.com/mods/499008), [community usage tutorial](https://gamebanana.com/tuts/18931) |
| One Slot Effects | Per-costume effect runtime whose `new-dir-files` registration requirements informed the effect checks. | [GameBanana](https://gamebanana.com/mods/549058) |
| One Slot Victory Theme | Older per-costume victory-fanfare plugin encountered during crash diagnosis. Check the mod's dependency instructions before installing it alongside CSK. | [GitHub](https://github.com/Coolsonickirby/One-Slot-Victory-Theme) |
| `nus3audio-rs` | Command-line inspection, extraction, replacement, and rebuilding of narration NUS3AUDIO archives. | [GitHub](https://github.com/jam1garner/nus3audio-rs) |
| `prc-rs` / `param-xml` | PRC-to-XML conversion and assembly used by the semantic merge workflow. | [GitHub](https://github.com/ultimate-research/prc-rs) |
| paracobNET / prcEditor | C# PRC library plus the cross-platform graphical `prcEditor` used for manually inspecting and editing `.prc`, `.stprm`, and `.stdat` files. The same repository also contains the ParamXML CLI. | [GitHub](https://github.com/BenHall-7/paracobNET), [prcEditor source](https://github.com/BenHall-7/paracobNET/tree/master/prcEditor), [releases](https://github.com/BenHall-7/paracobNET/releases) |
| Smash Ultimate Tools / MSBT editor | Source and web tooling around MSBT conversion/editing. The merge CLI accepts a compatible user-supplied converter rather than redistributing one. | [Website](https://www.smashultimatetools.com/), [current rewrite source](https://github.com/Coolsonickirby/SmashUltimateToolsRewrite), [archived original source](https://github.com/Coolsonickirby/smashultimatewebtools) |
| GameBanana SSBU hub | Primary source pages, requirements, updates, issues, and comments for the individual mods being diagnosed. | [SSBU hub](https://gamebanana.com/games/6498) |
| Smash Ultimate Modding Documentation | Community file-format and tooling reference useful for checking available editors and converters. | [Documentation](https://coolsonickirby.github.io/Smash-Ultimate-Documentation/), [file-format index](https://coolsonickirby.github.io/Smash-Ultimate-Documentation/File%20Formats/) |
| Ultimate Training Modpack | Skyline training-mode plugin considered during crash isolation. A possible launch-crash interaction is documented only as an unconfirmed observation pending controlled reproduction. | [GitHub](https://github.com/jugeeya/UltimateTrainingModpack), [releases](https://github.com/jugeeya/UltimateTrainingModpack/releases), [issues](https://github.com/jugeeya/UltimateTrainingModpack/issues) |

Related prior art worth comparing includes [ultimate-reslotter](https://github.com/erik-bobinski/ultimate-reslotter), which automates costume and one-slot-effect reslotting. SSBU Mod Marriage focuses on cross-mod semantic conflicts, auditable dry runs, root-character safety gates, and reversible deployment rather than replacing that tool.

## Installation

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

## Quick start

Scan a mod collection without writing to it:

```powershell
ssbu-mod-scan `
  --mods 'X:\ultimate\mods' `
  --base 'X:\path\to\your\clean-version-matched-files' `
  --json '.\output\scan.json' `
  --markdown '.\output\scan.md'
```

Audit costume slots after converting your own `ui_chara_db.prc` to XML:

```powershell
ssbu-slot-audit `
  --mods 'X:\ultimate\mods' `
  --database-xml 'X:\private\ui_chara_db.xml' `
  --json '.\output\slots.json' `
  --markdown '.\output\slots.md'
```

Create a dry high-slot allocation plan:

```powershell
ssbu-slot-plan `
  --audit '.\output\slots.json' `
  --mods 'X:\ultimate\mods' `
  --json '.\output\plan.json' `
  --markdown '.\output\plan.md'
```

### Mount a slot-gated moveset under its root fighter

Start from [the synthetic manifest](examples/root-integration.json) and replace its identities, source/target slots, marker pattern, runtime requirements, and portrait requirements with values verified in the mod package.

```powershell
# Read-only analysis. Exit code 2 means the plan has blockers.
ssbu-root-plan `
  'X:\path\to\custom-character-mod' `
  '.\my-root-integration.json' `
  --json '.\output\root-plan.json' `
  --markdown '.\output\root-plan.md'

# Optional: copy the validated transformed package into a new folder.
# The source mod remains untouched and the output must not already exist.
ssbu-root-plan `
  'X:\path\to\custom-character-mod' `
  '.\my-root-integration.json' `
  --stage '.\staging\custom-character-on-root'
```

The tool maps `cNN` paths and palette UI identities, recursively rewrites string paths in the root `config.json`, preserves marker filenames, checks required portraits, detects output collisions, and inventories fighter-wide and shared files for manual review. Suspicious archive paths such as a component ending in `;` are also reported. It deliberately does not edit binary moveset code, the live `ui_chara_db`, MSBT names, narration archives, or an installed mods directory.

This is the reusable form of the Krystal→Dark Pit trick: Krystal's plugin already used per-costume marker files, so its costumes could be placed in added Dark Pit slots while retaining the marker that selects Krystal's runtime logic. The same idea is unsafe for a plugin that applies to every slot of its root fighter.

When a vanilla replacement is rewritten into an added slot, remove its stale
`fighter/<name>/c00-c07` entry from `new-dir-files`. Keeping that source bucket
can continue registering an override against the original costume even after
the physical payload has moved.

Preserve share mappings produced by a known-good package or compatible
reslotter. Multiple source entries can intentionally provide slot-specific
fallbacks; they must not be collapsed based only on a filename pattern.

One-slot effect files also require explicit `new-dir-files` registration under
the costume group they serve. Merely naming an effect `ef_<fighter>_cNN.eff`
is insufficient and can fault inside the one-slot-effects plugin when the
costume loads.

## Advanced deployment helpers

These helpers are intentionally separate from the installed console commands:

```powershell
# Preview an overlay deployment.
python tools\deploy_corrective_slots.py --mods 'X:\ultimate\mods' --overlay '.\reviewed-overlay' --backup 'X:\backups\operation-001'

# Apply the same reviewed plan and write an incremental journal.
python tools\deploy_corrective_slots.py --mods 'X:\ultimate\mods' --overlay '.\reviewed-overlay' --backup 'X:\backups\operation-001' --apply

# Preview its rollback; add --apply only after review.
python tools\rollback_slot_deployment.py --mods 'X:\ultimate\mods' --backup 'X:\backups\operation-001'
```

## Safety model

Scanning, auditing, and planning are read-only. Generated artifacts are written only to explicit output paths. Source mods and clean game files are never silently modified. Deployment remains a separate advanced command with validation, backups, an incremental journal, and rollback.

Advanced deployment helpers preserve that separation: dry run is the default, mutation requires `--apply`, backups must live outside the active mods directory, and rollback verifies that a journal belongs to the selected mods root.

### Strip reviewed base-fighter-wide overrides

Use `tools/strip_base_fighter_overrides.py` when a costume should remain
installed but bundles an unscoped base-fighter effect, trail resource, motion,
or parameter file. The command accepts only explicitly listed files from a JSON
manifest, defaults to a dry run, and refuses to remove ordinary `cNN` assets.

```powershell
python tools\strip_base_fighter_overrides.py `
  --mods-root 'X:\ultimate\mods' `
  --manifest '.\plans\ike-wide-overrides.json'
```

Apply mode additionally requires a new backup directory. Each file is copied
and SHA-256 verified before any source file is removed.

For an effect archive that should remain available on specific costumes, use
`tools/scope_fighter_effects.py` instead of stripping it. A manifest names the
base fighter and target slots. The tool copies `ef_<fighter>.eff` to registered
`ef_<fighter>_cNN.eff` files, updates each `new-dir-files` costume group, backs
up the original effect and configuration, and removes the all-slot source.

## Documentation

- [Technical details](TECHNICAL_DETAILS.md)
- [Troubleshooting and compatibility observations](TROUBLESHOOTING.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## License

Original project code is available under the [MIT License](LICENSE). Third-party tools and user-provided files remain under their respective licenses.

Super Smash Bros. Ultimate and related names and assets belong to their respective owners. This is an independent community project and is not affiliated with Nintendo.
