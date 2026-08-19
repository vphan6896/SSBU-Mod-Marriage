# Python implementation

This directory contains the `ssbu_mod_merge` Python package and its synthetic unit tests. Install the project from the repository root with `python -m pip install -e .` and use the console commands documented in the root README.

The package contains no game files or third-party executables. Binary conversions require paths to compatible tools supplied separately by the user.

Repository-level scripts under `tools/` provide reviewed database preparation, external config-generation integration, dry-run-first overlay deployment, slot quarantine, and journal-verified rollback. They are deliberately not installed as ordinary console commands.
