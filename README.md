# SSBU Mod Marriage

SSBU Mod Marriage is a safety-first toolkit for diagnosing and reconciling Super Smash Bros. Ultimate mod conflicts. It distinguishes harmless duplicate files from true semantic conflicts, audits costume-slot usage, and creates dry remapping plans without modifying an installed mod collection.

The project does not include game files, decrypted assets, clean databases, mod downloads, or third-party executables. Users provide their own legally obtained, version-matched files and compatible conversion tools.

## Current features

- Read-only discovery of shared MSBT/XMSBT, PRC/PRCXML/PRCX, and narration NUS3AUDIO files.
- SHA-256 comparison of duplicates and replacements.
- Semantic XMSBT and PRC patch comparison.
- Costume-slot auditing that distinguishes physical vanilla replacements from configured high slots.
- Collision-free dry allocation plans for moving replacements to `c08+`.
- Staged PRC/MSBT merge generation through user-supplied conversion tools.
- JSON and Markdown reports suitable for other applications, including mod managers.

Direct deployment and fully automatic extra-slot configuration generation are intentionally not part of the first public release. Those operations require additional format data, dependency licensing work, and stronger transactional validation.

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

## Safety model

Scanning, auditing, and planning are read-only. Generated artifacts are written only to explicit output paths. Source mods and clean game files are never silently modified. A future deployment feature must remain a separate command with validation, backups, manifests, and rollback.

## Documentation

- [Technical details](TECHNICAL_DETAILS.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## License

Original project code is available under the [MIT License](LICENSE). Third-party tools and user-provided files remain under their respective licenses.

Super Smash Bros. Ultimate and related names and assets belong to their respective owners. This is an independent community project and is not affiliated with Nintendo.
