# Setup and troubleshooting

## Components

| Piece | Where | What it does |
|---|---|---|
| Agent Bridge addon | `godot/addons/agent_bridge/` → copied into each project's `addons/` | Editor plugin (port 6550) + `AgentRuntime` autoload inside the game (port 6551) |
| MCP server | `mcp/server.mjs` (Node 18+, no dependencies) | Exposes the tools to the agent; talks to the bridge over localhost TCP |
| Skill | `skills/godot-gamedev/` | This guidance + Python asset scripts (Python 3.9+, no dependencies) |

## Install (Claude Code)

As a plugin (recommended):

```
/plugin marketplace add <path-or-git-url-of-this-repo>
/plugin install godot-agent-kit@godot-agent-kit
```

Or manually:

```bash
claude mcp add godot -- node /path/to/repo/mcp/server.mjs
ln -s /path/to/repo/skills/godot-gamedev ~/.claude/skills/godot-gamedev
```

Optional environment variables for the MCP server:

- `GODOT_BIN`: path to the Godot 4 executable if `godot` isn't on PATH.
- `GODOT_PROJECT`: default project folder.
- `GODOT_AGENT_EDITOR_PORT` / `GODOT_AGENT_RUNTIME_PORT`: ports (defaults 6550 / 6551). They must match the environment the editor/game see.
- `FREESOUND_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `REPLICATE_API_TOKEN`, `ELEVENLABS_API_KEY`, `MESHY_API_KEY`: only for the asset scripts that need them.

Other MCP clients (Cursor, Codex, etc.): register `node /path/to/repo/mcp/server.mjs` as a stdio MCP server.

## Adding the bridge to a project

- New project: `project_create` installs it.
- Existing project: `bridge_install {project}`, then restart the editor (or Project Settings → Plugins → enable "Agent Bridge").
- Updating the kit: run `bridge_install` again; it replaces `addons/agent_bridge/`.

The runtime bridge only listens when the game is started from the editor (debugger attached) or with the `--agent-bridge` argument. Exported release builds never open a port. You can also remove the `AgentRuntime` autoload before shipping.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "No Godot editor bridge on 127.0.0.1:6550" | Editor not open, plugin disabled, or another editor already uses 6550. `editor_launch`, or enable the plugin. Check `logs source=process`. |
| "No game runtime bridge" | Game not running. `run.play` / `game_launch`. If running: was it started from the editor or with `--agent-bridge`? |
| Screenshots fail with "headless" | Editor/game started with `--headless`. Launch with a window. |
| Script changes not visible in the editor | `fs.scan`. If a script is open in the script editor with unsaved changes, the editor may ask to reload; save/close it first. |
| `Identifier "X" not declared` for a `class_name` | The global class cache is stale: `fs.scan`, or `check_project` (runs an import). |
| `Procgen` not found | Use `Procgen` inside the `gdscript` tool (preloaded), or `AgentProcgen` in project code after an `fs.scan`. Old addon copy? Run `bridge_install`. |
| Port already in use | Another editor/game holds it, often the user's own session. Don't kill it. `game_launch` picks a free port by itself. For the editor, set `GODOT_AGENT_EDITOR_PORT` for both the MCP server and Godot. |
| Clicks land in the wrong place | Coordinates are viewport coords (game screenshot px × `coord_scale`). Update the addon (`bridge_install`) if replies lack `coord_scale`. Game polls `get_mouse_position()`? Add `"warp": true`. |
| Need to find/stop Godot processes | `game_stop` for games this server started. In a shell, `pgrep -af '(^|/)godot( |$)'`. Never `pkill -f <project>`: it also matches the agent's shell and the user's editor. |
| MCP server shows "connection closed" | Restart the client session. Run `node mcp/server.mjs status` to check that it starts. Recent versions log stray errors to stderr instead of exiting. |
| Timed out waiting | Long command (big import, long `game.wait`). Retry; the editor may be busy importing. |
