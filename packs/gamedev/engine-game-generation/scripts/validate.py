#!/usr/bin/env python3
"""Check an engine game project against the skill contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_games import validate_game


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an engine game project")
    parser.add_argument("project")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    result = validate_game(args.project, strict=args.strict)
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
