# Package internals

- `scanner.py`: recursive shared-file inventory, hashing, XML patch parsing, and reports.
- `semantic_merge.py`: Hash40 normalization, clean-base deltas, staged MSBT/PRC conversion, and merge validation.
- `slot_audit.py`: physical/configured slot inventory and conservative reachability checks.
- `slot_remap_plan.py`: stable, collision-free high-slot allocation.
- `slot_remap_apply.py`: generic configuration-cloning and XML slot-count primitives; it does not deploy files.
- `mod_roots.py`: effective asset-root detection for singly wrapped downloads.
- `root_integration.py`: manifest validation, marker-gate checks, collision-safe path planning, and immutable-source staging for root-character integrations.
- `*_cli.py`: command-line adapters around the reusable modules.

Tests use temporary synthetic files and verify that scanners never mutate their input trees.

`remove_vanilla_source_file_group` handles a narrow post-generation cleanup: it removes `fighter/<name>/c00-c07` from `new-dir-files` after a replacement is rewritten to an added slot. It deliberately leaves `share-to-vanilla` source keys untouched because those keys provide the target slot's inherited game files.

Share mappings from known-good packages are preserved. Repeated destinations
can represent intentional costume-specific fallbacks and are not sufficient
evidence of a conflict by themselves.

Root-character integration uses boundary-aware substitutions so `c06` does not accidentally rewrite `c060`. The planner requires one-to-one source and target slots, verifies every declared marker and portrait, and refuses staging when any blocker remains. Runtime files and slot-independent fighter files are surfaced for manual review because copying a costume cannot make fighter-wide logic independent.

Third-party conversion and runtime dependencies are intentionally kept outside the Python package. See the root [README](../../README.md#third-party-tools-and-project-references) for their upstream repositories and source pages, and the root [technical details](../../TECHNICAL_DETAILS.md#external-tool-boundaries-and-provenance) for the exact integration boundaries.
