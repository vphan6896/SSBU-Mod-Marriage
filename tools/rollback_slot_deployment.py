"""Dry-run-first rollback for a journal produced by deploy_corrective_slots.py."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mods", required=True, type=Path)
    parser.add_argument("--backup", required=True, type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    mods, backup = args.mods.resolve(), args.backup.resolve()
    journal = json.loads((backup / "deployment-journal.json").read_text(encoding="utf-8"))
    if Path(journal["mods_root"]).resolve() != mods:
        raise SystemExit("Journal belongs to a different mods root")
    operations = []
    for item in reversed(journal["operations"]):
        if item["action"] != "install" or item["status"] not in {"backup_saved", "installed"}:
            continue
        target = Path(item["target"])
        relative = target.resolve().relative_to(mods)
        original = backup / "originals" / relative
        operations.append({"target": str(target), "restore": str(original) if original.is_file() else None})
    if args.apply:
        for item in operations:
            target = Path(item["target"])
            if target.is_file():
                target.unlink()
            if item["restore"]:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item["restore"], target)
    print(json.dumps({"mode": "apply" if args.apply else "dry-run", "operations": operations}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
