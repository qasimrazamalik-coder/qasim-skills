#!/usr/bin/env python3
"""stdio MCP server: scaffold, import, and validate engine games."""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from engine_games import GameError, import_asset, scaffold_game, validate_game

PROTOCOL = "2024-11-05"


def send(message: dict) -> None:
    sys.stdout.write(json.dumps(message, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def read_message() -> dict | None:
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        if line.lower().startswith(b"content-length:"):
            length = int(line.split(b":", 1)[1].strip())
            while True:
                header = sys.stdin.buffer.readline()
                if header in (b"\r\n", b"\n", b""):
                    break
            payload = sys.stdin.buffer.read(length)
            return json.loads(payload)
        text = line.strip()
        if not text:
            continue
        return json.loads(text)


TOOLS = [
    {
        "name": "scaffold_game",
        "description": "Create a playable Godot, Unity, or Unreal stub project with design/profile.json and design/assets.csv.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "engine": {"type": "string", "enum": ["godot", "unity", "unreal"]},
                "name": {"type": "string"},
                "directory": {"type": "string", "description": "Absolute project directory"},
                "dimension": {"type": "string", "enum": ["2d", "3d"], "default": "2d"},
                "genre": {"type": "string"},
                "force": {"type": "boolean", "default": False},
            },
            "required": ["engine", "name", "directory"],
        },
    },
    {
        "name": "import_asset",
        "description": "Copy a generated file into the project's engine asset folder and set its assets.csv path. The id must already exist in the manifest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string"},
                "id": {"type": "string"},
                "file": {"type": "string"},
            },
            "required": ["project", "id", "file"],
        },
    },
    {
        "name": "validate_game",
        "description": "Check project layout, manifest, and, when strict, that every generated asset file exists.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string"},
                "strict": {"type": "boolean", "default": False},
            },
            "required": ["project"],
        },
    },
]


def call_tool(name: str, arguments: dict) -> dict:
    if name == "scaffold_game":
        return scaffold_game(
            arguments["engine"],
            arguments["name"],
            arguments["directory"],
            arguments.get("dimension") or "2d",
            arguments.get("genre") or "arcade",
            bool(arguments.get("force")),
        )
    if name == "import_asset":
        return import_asset(arguments["project"], arguments["id"], arguments["file"])
    if name == "validate_game":
        return validate_game(arguments["project"], bool(arguments.get("strict")))
    raise GameError(f"unknown tool {name}")


def handle(message: dict) -> None:
    method = message.get("method")
    msg_id = message.get("id")
    if method and method.startswith("notifications/"):
        return
    if method == "initialize":
        send(
            {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": PROTOCOL,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "engine-games", "version": "0.1.0"},
                },
            }
        )
        return
    if method == "tools/list":
        send({"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}})
        return
    if method == "tools/call":
        params = message.get("params") or {}
        try:
            result = call_tool(params.get("name", ""), params.get("arguments") or {})
            send(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
                        "isError": False,
                    },
                }
            )
        except (GameError, KeyError, OSError, ValueError) as exc:
            send(
                {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": str(exc)}],
                        "isError": True,
                    },
                }
            )
        return
    if method == "ping":
        send({"jsonrpc": "2.0", "id": msg_id, "result": {}})
        return
    if msg_id is not None:
        send(
            {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32601, "message": f"method not found: {method}"},
            }
        )


def main() -> int:
    while True:
        try:
            message = read_message()
        except json.JSONDecodeError as exc:
            print(f"invalid json: {exc}", file=sys.stderr)
            continue
        if message is None:
            return 0
        try:
            handle(message)
        except Exception:
            traceback.print_exc(file=sys.stderr)
            if message.get("id") is not None:
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": message["id"],
                        "error": {"code": -32603, "message": "internal error"},
                    }
                )


if __name__ == "__main__":
    raise SystemExit(main())
