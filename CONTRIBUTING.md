# Contributing

Contributions are welcome. Keep analysis read-only by default and require explicit output paths for generated artifacts.

## Development setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unittest discover -s tools\ssbu_mod_merge\tests -v
```

Do not submit copyrighted game assets, decrypted files, real mod collections, personal filesystem paths, downloaded tool binaries, credentials, or generated reports. New fixtures must be synthetic and minimal.

Changes that can modify a user's mod collection must provide a dry run, exact target validation, timestamped backups, a machine-readable manifest, and a tested rollback path.
