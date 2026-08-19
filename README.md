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

The packaged commands remain read-only or staging-only. The `tools/` directory also contains advanced, parameterized deployment helpers. They default to dry runs, require an explicit `--apply`, write an incremental journal after every operation, and keep overwritten files in a separate backup tree. Fully automatic extra-slot configuration still requires a separately obtained compatible filesystem dataset whose license permits the user's use.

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

## Documentation

- [Technical details](TECHNICAL_DETAILS.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## License

Original project code is available under the [MIT License](LICENSE). Third-party tools and user-provided files remain under their respective licenses.

Super Smash Bros. Ultimate and related names and assets belong to their respective owners. This is an independent community project and is not affiliated with Nintendo.
