---
name: engine-game-generation
description: >
  Build playable Godot, Unity, or Unreal games and their sprites, textures,
  rigged 3D, music, and SFX. Uses the Higgsfield CLI for generation and a
  local engine-games MCP (scaffold_game, import_asset, validate_game) for the
  project. Use when the user asks for a Unity, Unreal, or Godot game, a game
  engine project, a spritesheet, a tileable texture, or an animated 3D
  character for an engine. Not for browser games, higgsfield website deploy,
  or ordinary image or video generation.
---

# Engine game generation

Build a Godot, Unity, or Unreal project. Higgsfield generates art and audio. This skill writes the engine project. Never create a browser game and never run `higgsfield website` or `higgsfield game`.

## Pick the engine once

If the user did not name an engine, ask once: Godot, Unity, or Unreal. Godot is the default only when they say the choice does not matter. Godot 4.4 imports PNG, WAV, OGG, and GLB directly. Unity 6 opens the stub with the built-in pipeline. Unreal 5.5 compiles the C++ module; `EngineAssociation` in the `.uproject` must match the installed editor.

Dimension is `2d` or `3d`. Genre is a short label (`arcade`, `puzzle`, `shooter`, `platformer`, `rpg`, `racing`).

## Workflow

1. Read [references/assets.md](references/assets.md) and the one engine file: [references/godot.md](references/godot.md), [references/unity.md](references/unity.md), or [references/unreal.md](references/unreal.md).
2. Settle the profile before any generation: one experience sentence, two or three verbs, and a STYLE FORMULA (English, 60–90 words: rendering, shapes, palette by role, light, readability plus perspective). Show the formula to the user when they did not state a style. Reuse it byte-for-byte in every visual prompt.
3. Scaffold, then write `design/assets.csv` before spending credits.

```bash
python3 scripts/scaffold.py --engine godot --name "Battery Run" --dir ./battery-run --dimension 2d --genre arcade
```

MCP tool `scaffold_game` takes `engine`, `name`, `directory`, `dimension`, `genre`. Same result.

4. Generate each `source=generate` row. Import the file before wiring it:

```bash
python3 scripts/import_asset.py --project ./battery-run --id hero --file /tmp/hero.png
```

MCP tool `import_asset` takes `project`, `id`, `file`.

5. Replace the stub loop so the experience sentence is playable on keyboard. Keep physical key codes. Wire imported paths. The stub already moves and collects; change rules, do not throw away the entry file.
6. Validate. `--strict` before telling the user the game is ready.

```bash
python3 scripts/validate.py ./battery-run --strict
```

MCP tool `validate_game` takes `project` and `strict`.

## Manifest

`design/assets.csv` columns, in order:

`id,role,type,description,size,style_line_ref,source,path`

`source` is `generate`, `file`, or `primitive`. `path` stays empty until import. `style_line_ref` is `formula` or `token`.

`design/profile.json` holds `style_formula` and `style_token`. Fill both before the first visual job.

## Rules that decide quality

- One new pattern at a time. The stub's collect loop is the first pattern, not the whole game.
- `validateAction`-style checks live in game code: illegal moves do nothing visible except feedback.
- Fixed timestep where motion depends on frame time. No gameplay randomness without a stored seed.
- Swarms of identical actors share one draw, mesh, or multimesh.
- Player-visible strings go in `design/strings.json` once there is more than the stub label.
- Generated files are the user's outputs under the Higgsfield terms. Do not commit API keys. Do not claim the result is hand-drawn.

## Delivery

Tell the user the project path, the engine and version to open, and how to press play. Godot: open `project.godot`. Unity: open the folder, scene `Assets/Scenes/Main.unity`. Unreal: open the `.uproject` and let the editor compile. Do not deploy the project to a Higgsfield subdomain.
