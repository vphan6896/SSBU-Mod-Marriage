#!/usr/bin/env python3
"""Reject common personal filesystem paths in Git-tracked text files."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
PATTERNS = {
    "Windows user-profile path": re.compile(
        rb"(?i)(?:[a-z]:)?[\\/]users[\\/](?!your(?:name)?[\\/]|username[\\/]|<)[^\\/\s\"']+"
    ),
    "Unix user-profile path": re.compile(
        rb"(?i)/(?:home|users)/(?!your(?:name)?/|username/|<)[^/\s\"']+"
    ),
    "known local backup label": re.compile(rb"(?i)backup[_-]sid(?:onius)?"),
}


def tracked_files() -> list[Path]:
    completed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPOSITORY_ROOT,
        check=True,
        capture_output=True,
    )
    return [REPOSITORY_ROOT / item.decode("utf-8") for item in completed.stdout.split(b"\0") if item]


def main() -> int:
    findings: list[str] = []
    for path in tracked_files():
        if path.resolve() == SELF or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        for label, pattern in PATTERNS.items():
            if pattern.search(data):
                findings.append(f"{path.relative_to(REPOSITORY_ROOT).as_posix()}: {label}")
    if findings:
        print("Public-tree privacy check failed:")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print("Public-tree privacy check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
