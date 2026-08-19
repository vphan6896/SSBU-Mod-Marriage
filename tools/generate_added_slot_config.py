"""Generate ARCropolis metadata for an already-reslotted contiguous costume mod."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mod", required=True, type=Path)
    parser.add_argument("--fighter", required=True)
    parser.add_argument("--slots", required=True, help="Comma-separated slot numbers")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--fightersort", required=True, type=Path, help="Path to a separately obtained FighterSort checkout")
    args = parser.parse_args()

    vendor = args.fightersort.resolve()
    for required in ("reslotter.py", "Hashes_all.txt", "dir_info_with_files_trimmed.json"):
        if not (vendor / required).is_file():
            raise SystemExit(f"Missing required external file: {vendor / required}")
    spec = importlib.util.spec_from_file_location("reslotter", vendor / "reslotter.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    previous = Path.cwd()
    try:
        import os
        os.chdir(vendor)
        module.init(str(vendor / "Hashes_all.txt"), str(args.mod), True)
        for number in [int(value) for value in args.slots.split(",")]:
            slot = f"c{number:02d}"
            module.main(str(args.mod), str(vendor / "Hashes_all.txt"), args.fighter, slot, slot, f"c{number % 8:02d}", "")
    finally:
        os.chdir(previous)

    config = module.resulting_config
    actual = [path.relative_to(args.mod).as_posix() for path in args.mod.rglob("*") if path.is_file() and path.name != "config.json"]
    for number in [int(value) for value in args.slots.split(",")]:
        slot = f"c{number:02d}"
        key = f"fighter/{args.fighter}/{slot}"
        bucket = config["new-dir-files"].setdefault(key, [])
        for path in actual:
            if f"/{slot}/" in f"/{path}" or f"_{slot}" in path:
                if path not in bucket:
                    bucket.append(path)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
