from __future__ import annotations

import argparse
import os
from pathlib import Path

from .semantic_merge import ToolPaths, build_semantic_outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate staged SSBU shared-file merges")
    parser.add_argument("--mods", required=True, type=Path)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--msbt-dll", required=True, type=Path)
    parser.add_argument("--paramxml", required=True, type=Path)
    args = parser.parse_args()
    os.environ.setdefault("DOTNET_ROLL_FORWARD", "Major")
    report = build_semantic_outputs(
        args.mods,
        args.base,
        args.output,
        ToolPaths("dotnet", args.msbt_dll.resolve(), args.paramxml.resolve()),
    )
    print(f"MSBT conflicts: {len(report['msbt']['conflicts'])}")
    print(f"PRC conflicts: {len(report['prc']['conflicts'])}")
    print(f"PRC variants: {len(report['prc']['outputs'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
