# Python implementation

This directory contains the `ssbu_mod_merge` Python package and its synthetic unit tests. Install the project from the repository root with `python -m pip install -e .` and use the console commands documented in the root README. Root-character integration is exposed through `ssbu-root-plan`; it is read-only unless an explicit, new staging directory is supplied.

The package contains no game files or third-party executables. Binary conversions require paths to compatible tools supplied separately by the user.

Repository-level scripts under `tools/` provide reviewed database preparation, external config-generation integration, dry-run-first overlay deployment, slot quarantine, and journal-verified rollback. They are deliberately not installed as ordinary console commands.

Vanilla-to-added rewrites must discard the input config's stale vanilla `new-dir-files` bucket after the added-slot target is generated. The reusable cleanup primitive is regression-tested in the package test suite.
