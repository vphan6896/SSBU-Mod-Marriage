from __future__ import annotations

import argparse
from pathlib import Path

from .slot_remap_plan import render_markdown, write_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a dry high-slot remapping plan")
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--mods", required=True, type=Path)
    parser.add_argument("--json", required=True, type=Path)
    parser.add_argument("--markdown", required=True, type=Path)
    args = parser.parse_args()
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    plan = write_plan(args.audit, args.mods, args.json, args.markdown)
    print(render_markdown(plan), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
