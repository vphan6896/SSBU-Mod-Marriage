from __future__ import annotations

import argparse
from pathlib import Path

from .scanner import build_report, redact_report_paths, render_markdown, write_json


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Read-only SSBU shared-file conflict scanner")
    result.add_argument("--mods", required=True, type=Path, help="Path to ultimate/mods")
    result.add_argument("--base", required=True, type=Path, help="Path containing clean game files")
    result.add_argument("--json", type=Path, help="Optional JSON report destination")
    result.add_argument("--markdown", type=Path, help="Optional Markdown report destination")
    result.add_argument("--include-absolute-paths", action="store_true", help="Opt in to host paths in JSON output")
    return result


def main() -> int:
    args = parser().parse_args()
    if not args.mods.is_dir():
        raise SystemExit(f"Mods directory not found: {args.mods}")
    if not args.base.is_dir():
        raise SystemExit(f"Base directory not found: {args.base}")
    report = build_report(args.mods, args.base)
    if not args.include_absolute_paths:
        report = redact_report_paths(report)
    if args.json:
        write_json(report, args.json)
    markdown = render_markdown(report)
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown, encoding="utf-8")
    print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
