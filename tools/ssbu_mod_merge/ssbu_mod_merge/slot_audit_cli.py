from __future__ import annotations

import argparse
import json
from pathlib import Path

from .slot_audit import audit_slots, redact_audit_paths, render_markdown


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit SSBU costume slots for vanilla replacements and reachability")
    parser.add_argument("--mods", required=True, type=Path)
    parser.add_argument("--database-xml", required=True, type=Path)
    parser.add_argument("--json", required=True, type=Path)
    parser.add_argument("--markdown", required=True, type=Path)
    parser.add_argument("--include-absolute-paths", action="store_true", help="Opt in to host paths in JSON output")
    args = parser.parse_args()
    report = audit_slots(args.mods, args.database_xml)
    if not args.include_absolute_paths:
        report = redact_audit_paths(report)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    args.markdown.write_text(render_markdown(report), encoding="utf-8")
    print(render_markdown(report), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
