"""Sample loop script. Run from the repository root on Windows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from automator.loop import run_loop


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the config-driven automator loop")
    parser.add_argument(
        "config",
        nargs="?",
        default=str(ROOT / "configs" / "example.json"),
        help="JSON config file or a directory of JSON config files",
    )
    args = parser.parse_args()
    ctx = run_loop(args.config)
    print(f"iterations={ctx.iteration}")
    for line in ctx.log:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
