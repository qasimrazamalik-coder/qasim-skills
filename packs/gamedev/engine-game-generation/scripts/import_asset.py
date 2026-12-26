#!/usr/bin/env python3
"""Copy a generated file into the engine asset folder and record its path."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_games import GameError, import_asset


def main() -> int:
    parser = argparse.ArgumentParser(description="Import one asset into an engine project")
    parser.add_argument("--project", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--file", required=True)
    args = parser.parse_args()
    try:
        result = import_asset(args.project, args.id, args.file)
    except GameError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
