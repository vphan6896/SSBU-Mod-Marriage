"""Reslot one costume into an ARCropolis added slot using FighterSort metadata."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--fighter", required=True)
    parser.add_argument("--source-slot", required=True, type=int)
    parser.add_argument("--target-slot", required=True, type=int)
    parser.add_argument("--share-slot", type=int)
    parser.add_argument("--fightersort", required=True, type=Path)
    args = parser.parse_args()

    source = args.source.resolve()
    output = args.output.resolve()
    vendor = args.fightersort.resolve()
    if output.exists():
        raise SystemExit(f"Output must not already exist: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    for required in ("reslotter.py", "Hashes_all.txt", "dir_info_with_files_trimmed.json"):
        if not (vendor / required).is_file():
            raise SystemExit(f"Missing FighterSort input: {vendor / required}")

    spec = importlib.util.spec_from_file_location("fightersort_reslotter", vendor / "reslotter.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    source_slot = f"c{args.source_slot:02d}"
    target_slot = f"c{args.target_slot:02d}"
    share_slot = f"c{(args.share_slot if args.share_slot is not None else args.source_slot):02d}"
    previous = Path.cwd()
    try:
        os.chdir(vendor)
        module.init(str(vendor / "Hashes_all.txt"), str(source), True)
        module.main(
            str(source),
            str(vendor / "Hashes_all.txt"),
            args.fighter,
            source_slot,
            target_slot,
            share_slot,
            str(output),
        )
    finally:
        os.chdir(previous)

    # Preserve package metadata, but deliberately omit unmatched gameplay/UI
    # files so a source-slot or global identity override cannot leak through.
    for name in ("info.toml", "preview.webp", "Readme.txt", "README.txt", "readme.txt"):
        candidate = source / name
        if candidate.is_file():
            shutil.copy2(candidate, output / name)

    (output / "config.json").write_text(
        json.dumps(module.resulting_config, indent=2) + "\n", encoding="utf-8"
    )
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
