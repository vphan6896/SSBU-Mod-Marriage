# Package internals

- `scanner.py`: recursive shared-file inventory, hashing, XML patch parsing, and reports.
- `semantic_merge.py`: Hash40 normalization, clean-base deltas, staged MSBT/PRC conversion, and merge validation.
- `slot_audit.py`: physical/configured slot inventory and conservative reachability checks.
- `slot_remap_plan.py`: stable, collision-free high-slot allocation.
- `slot_remap_apply.py`: generic configuration-cloning and XML slot-count primitives; it does not deploy files.
- `mod_roots.py`: effective asset-root detection for singly wrapped downloads.
- `*_cli.py`: command-line adapters around the reusable modules.

Tests use temporary synthetic files and verify that scanners never mutate their input trees.
