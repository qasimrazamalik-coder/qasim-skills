#!/usr/bin/env python3
"""Create a Godot, Unity, or Unreal project skeleton."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_games import GameError, scaffold_game


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold an engine game project")
    parser.add_argument("--engine", required=True, choices=["godot", "unity", "unreal"])
    parser.add_argument("--name", required=True)
    parser.add_argument("--dir", required=True)
    parser.add_argument("--dimension", default="2d", choices=["2d", "3d"])
    parser.add_argument("--genre", default="arcade")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        result = scaffold_game(args.engine, args.name, args.dir, args.dimension, args.genre, args.force)
    except GameError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
