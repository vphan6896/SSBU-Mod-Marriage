"""Apply a reviewed added-slot specification to a staged database XML file."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from ssbu_mod_merge.slot_remap_apply import ensure_fighter_slots


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-xml", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path, help="JSON list of fighter, color_num, and slots objects")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.resolve() == args.database_xml.resolve():
        raise SystemExit("Output must be a separate staging path")
    specification = json.loads(args.spec.read_text(encoding="utf-8"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.database_xml, args.output)
    for item in specification:
        ensure_fighter_slots(args.output, str(item["fighter"]), int(item["color_num"]), [int(slot) for slot in item["slots"]], args.output)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
