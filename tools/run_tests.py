#!/usr/bin/env python3
"""Run the package and standalone helper test suites from a clean checkout."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


TOOLS_ROOT = Path(__file__).resolve().parent
PACKAGE_ROOT = TOOLS_ROOT / "ssbu_mod_merge"


def main() -> int:
    sys.path.insert(0, str(PACKAGE_ROOT))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite(
        (
            loader.discover(str(PACKAGE_ROOT / "tests"), pattern="test_*.py"),
            loader.discover(str(TOOLS_ROOT), pattern="test_*.py"),
        )
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
