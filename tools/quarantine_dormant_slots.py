"""Move reviewed slot-specific files out of active mods without deleting them."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def matches(relative: Path, slot: int) -> bool:
    label = f"c{slot:02d}"
    value = relative.as_posix()
    return f"/{label}/" in f"/{value}/" or f"_{label}" in relative.name or f"_{slot:02d}.bntx" in relative.name


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mods", required=True, type=Path)
    parser.add_argument("--quarantine", required=True, type=Path)
    parser.add_argument("--target", action="append", required=True, metavar="MOD:SLOT")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.quarantine.resolve() == args.mods.resolve() or args.quarantine.resolve().is_relative_to(args.mods.resolve()):
        raise SystemExit("Quarantine must be outside the active mods directory")
    operations = []
    for target in args.target:
        mod, raw_slot = target.rsplit(":", 1)
        root = args.mods / mod
        for source in root.rglob("*"):
            if source.is_file() and matches(source.relative_to(root), int(raw_slot)):
                operations.append({"source": str(source), "destination": str(args.quarantine / mod / source.relative_to(root))})
    if args.apply:
        for operation in operations:
            source, destination = Path(operation["source"]), Path(operation["destination"])
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(source, destination)
    print(json.dumps({"mode": "apply" if args.apply else "dry-run", "operations": operations}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
