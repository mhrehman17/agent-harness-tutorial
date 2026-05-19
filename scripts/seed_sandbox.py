#!/usr/bin/env python3
"""Seed the sandbox directory with example buggy code.

Usage:
    python scripts/seed_sandbox.py [--scenario calculator|csv_parser]
                                   [--sandbox ./sandbox]
                                   [--clear]
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

SCENARIOS = {
    "calculator": "examples/sandbox_seed/calculator_bug",
    "csv_parser": "examples/sandbox_seed/csv_parser",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenario",
        choices=list(SCENARIOS),
        default="calculator",
        help="Which buggy scenario to copy into the sandbox.",
    )
    parser.add_argument(
        "--sandbox",
        default="./sandbox",
        help="Destination sandbox directory.",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Delete the sandbox directory before seeding.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).parent.parent
    source = repo_root / SCENARIOS[args.scenario]
    sandbox = Path(args.sandbox).resolve()

    if args.clear and sandbox.exists():
        shutil.rmtree(sandbox)
        print(f"Cleared {sandbox}")

    sandbox.mkdir(parents=True, exist_ok=True)

    for src_file in source.iterdir():
        if src_file.is_file():
            dst = sandbox / src_file.name
            shutil.copy(src_file, dst)
            print(f"Copied {src_file.name} → {dst}")

    print(f"\nSandbox ready at {sandbox}")
    print(f"Try: python examples/coding_agent.py "
          f"\"Fix the failing tests\" --sandbox {sandbox}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
