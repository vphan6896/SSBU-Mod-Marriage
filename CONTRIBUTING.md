# Contributing

Contributions are welcome. Keep analysis read-only by default and require explicit output paths for generated artifacts.

## Development setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python tools\run_tests.py
python tools\check_public_tree.py
```

Do not submit copyrighted game assets, decrypted files, real mod collections, personal filesystem paths, downloaded tool binaries, credentials, or generated reports. New fixtures must be synthetic and minimal.

The privacy check scans Git-tracked text files for common personal Windows and Unix profile paths and known local backup labels. It is a narrow accidental-disclosure guard, not a general secret scanner; contributors must still review staged changes before committing.

Changes that can modify a user's mod collection must provide a dry run, exact target validation, timestamped backups, a machine-readable manifest, and a tested rollback path.
