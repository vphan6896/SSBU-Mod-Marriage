from __future__ import annotations

import argparse
import json
from pathlib import Path

from .root_integration import build_root_integration_plan, load_manifest, render_root_integration_markdown, stage_root_integration


def main() -> int:
    parser = argparse.ArgumentParser(description="Dry-run and stage a slot-gated custom moveset under its root fighter")
    parser.add_argument("mod", type=Path, help="Custom character mod folder")
    parser.add_argument("manifest", type=Path, help="Root-integration JSON manifest")
    parser.add_argument("--json", type=Path, help="Write the full plan as JSON")
    parser.add_argument("--markdown", type=Path, help="Write a human-readable plan")
    parser.add_argument("--stage", type=Path, help="Copy a validated transformed package to a new staging folder")
    args = parser.parse_args()

    manifest = load_manifest(args.manifest.resolve())
    plan = build_root_integration_plan(args.mod.resolve(), manifest)
    if args.stage:
        plan = stage_root_integration(args.mod.resolve(), args.stage.resolve(), manifest, plan)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(render_root_integration_markdown(plan), encoding="utf-8")
    print(json.dumps({"mode": plan["mode"], "safe_to_stage": plan["safe_to_stage"], **plan["summary"]}, indent=2))
    return 0 if plan["safe_to_stage"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
