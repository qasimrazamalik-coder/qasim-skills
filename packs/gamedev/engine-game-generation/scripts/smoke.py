#!/usr/bin/env python3
"""Scaffold every engine, import one file, validate, and round-trip the MCP server."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_games import import_asset, scaffold_game, tiny_png, validate_game, write_assets


def mcp_call(proc: subprocess.Popen, message: dict) -> dict:
    assert proc.stdin and proc.stdout
    proc.stdin.write(json.dumps(message) + "\n")
    proc.stdin.flush()
    while True:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("mcp server closed")
        payload = json.loads(line)
        if payload.get("id") == message.get("id"):
            return payload


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for engine in ("godot", "unity", "unreal"):
            for dimension in ("2d", "3d"):
                project = root / f"{engine}-{dimension}"
                scaffold_game(engine, f"{engine} {dimension}", project, dimension, "arcade")
                result = validate_game(project)
                if not result["ok"]:
                    raise SystemExit(f"validate failed for {engine} {dimension}: {result}")
                png = root / f"{engine}-{dimension}.png"
                tiny_png(png)
                write_assets(
                    project,
                    [
                        {
                            "id": "hero",
                            "role": "player",
                            "type": "sprite",
                            "description": "the round hero",
                            "size": "256",
                            "style_line_ref": "formula",
                            "source": "generate",
                            "path": "",
                        }
                    ],
                )
                imported = import_asset(project, "hero", png)
                if not (project / imported["path"]).is_file():
                    raise SystemExit(f"import missing for {engine} {dimension}")
                profile = json.loads((project / "design" / "profile.json").read_text(encoding="utf-8"))
                profile["style_formula"] = (
                    "flat vector shapes with thick ink outlines, coral hero against charcoal stone, "
                    "acid-green pickups, even light, high contrast, consistent side-view perspective"
                )
                (project / "design" / "profile.json").write_text(json.dumps(profile), encoding="utf-8")
                strict = validate_game(project, strict=True)
                if not strict["ok"]:
                    raise SystemExit(f"strict failed for {engine} {dimension}: {strict}")

        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "mcp_server.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            init = mcp_call(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "0"}},
                },
            )
            if init["result"]["serverInfo"]["name"] != "engine-games":
                raise SystemExit(init)
            listed = mcp_call(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            names = {tool["name"] for tool in listed["result"]["tools"]}
            if names != {"scaffold_game", "import_asset", "validate_game"}:
                raise SystemExit(names)
            made = mcp_call(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "scaffold_game",
                        "arguments": {
                            "engine": "godot",
                            "name": "MCP Probe",
                            "directory": str(root / "mcp-probe"),
                            "dimension": "2d",
                        },
                    },
                },
            )
            if made["result"].get("isError"):
                raise SystemExit(made)
            checked = mcp_call(
                proc,
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "validate_game", "arguments": {"project": str(root / "mcp-probe")}},
                },
            )
            body = json.loads(checked["result"]["content"][0]["text"])
            if not body["ok"]:
                raise SystemExit(body)
        finally:
            proc.terminate()
            proc.wait(timeout=5)
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
