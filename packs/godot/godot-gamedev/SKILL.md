---
name: godot-gamedev
description: Build complete games with the Godot 4 engine (2D or 3D) — scenes, GDScript, physics, animation, UI, audio, music and art assets — by driving the live Godot editor and the running game through the godot MCP tools, and generating or fetching assets. Use whenever the user wants to make, prototype, extend, debug, playtest or polish a Godot game or Godot project, mentions Godot/GDScript/.tscn, or asks for game assets (sprites, tilesets, sound effects, music, 3D models) for a game.
---

# Godot game development

Tools: `editor` (live scene editing, undoable) · `game` / `screenshot` / `logs` (play-test the running game) · `gdscript` (run code in editor or game) · `analyze` (pre-test project scan) · `lessons` (memory of past test failures) · `check_project` · `class_docs` · `run_script` (headless) · `game_launch` / `game_stop` · `assets` (procedural SFX/music/pixel art, CC0 fetch, paid AI). Godot 4.5+.
No godot MCP tools? Read `references/setup.md`; you can still write files and run `godot` from the shell.

## 1. Understand before building

- **Pin down the genre and core loop first.** If the user names an existing game or sends screenshots, study them (store page, images) and restate the mechanic in one line before writing code: "physics bridge-building puzzle: place beams under a budget, then a vehicle tests it", not "a game about bridges". Ask one question if it's still ambiguous. Building the wrong game is the most expensive mistake.
- Write `GDD.md` in the project: core loop, controls, win/lose, scope for this iteration.

## 2. The loop

1. **Orient**: `status`. New game → `project_create` (`kind`, `pixel_art`) → `editor_launch`. Existing project → `analyze` first (structure, risks, past lessons), then `bridge_install` if needed and restart the editor.
2. **Build the smallest playable slice** (one mechanic + win/lose), then content, then juice.
   - Logic: write `.gd` files, then `editor fs.scan`.
   - Scenes: `scene.new` → one `node.add` with nested `children` per object → `scene.save`. Reusable things get their own `.tscn`.
   - Bulk/procedural content: `gdscript` target=editor (`add(node)` makes it saved).
   - Input: `project.input_add` actions, never hard-coded keys.
3. **Verify statically**: `check_project` → zero errors before running.
4. **Play-test like a QA tester** (section 3).
5. **Fix**: one coherent change per iteration, verified in-game.

Report what you **observed** (assert results, traced values, screenshots), what's untested, and the next step. Never call a feature done because the code looks right.

## 3. Testing like a QA tester

1. **Pre-analyse**: `analyze` gives the click coordinate space, input map, test hooks (signals, state vars), broken references, risks (mouse polling, unseeded RNG, save data, wall-clock timers) and lessons from earlier sessions. Act on the lessons it lists.
2. **Plan**: write the cases before running anything, each with a precondition, steps and an **observable expected fact**: "after clicking Level 1, `mode == DESIGN` and money == budget". Cover the golden path, the fail path, an edge case, and every level/screen, not just the first. Note the setup: fresh save, seeded RNG, which port.
3. **Execute with facts, not pixels**: `game.ui` finds controls, `click_node` clicks them by path, `{until: expr}` replaces guessed waits, `{assert}` / `{observe}` record results in the same call, and `game.watch` traces motion/physics/timers. Logic and balance run as headless `run_script` harnesses. Screenshots are for visuals only.
4. **Triage every failure**: game bug or test bug? Test bugs include wrong coordinates, timing, stale save data, a wrong expectation, or the game polling the mouse. Re-run the case once to separate flaky from broken.
5. **Learn**: when a failure or a false pass had a non-obvious cause, call `lessons action=add`. Use scope `project` for this game, or `user` when it applies to any game. Include symptom, cause, fix and check. The next `analyze` brings it back.

Details and recipes: `references/testing.md`.

## 4. Accuracy rules

- **Godot 4 only.** No `KinematicBody`, `yield`, `export var`, `connect("s", self, "m")`, `instance()`, new `TileMap`. Unsure of any name or signature → `class_docs {name}`; never guess.
- **Static typing**, but GDScript can't infer from Variant: `var x := dict.get("k")`, `arr[i]`, `max(a, b)`, untyped `for` vars fail to parse. Write the type: `var x: float = ...`, `for b: Beam in beams`.
- **`class_name` not found** in headless runs → the class cache is stale: `check_project` (it imports) or `godot --headless --import`.
- **Don't hand-edit a `.tscn` open in the editor** (it gets overwritten). Use the bridge, or close it. After writing files from outside, `fs.scan`.
- **Save**: editor commands only mark the scene dirty, so call `scene.save`.
- **Engine errors are attached to every bridge reply.** Read them and fix causes; never suppress them.
- **Mouse input**: prefer `click_node`. Raw `click`/`mouse_move` coords = game screenshot pixels × `coord_scale` (the screenshot reply states it). Injected events reach `_input(event)` / `event.position`; a game that polls `get_mouse_position()` needs `warp: true`. Write games to use event positions.
- **Make games testable**: name every Control and actor a test touches (`btn.name = "Level1"`), keep key state in plain vars (`mode`, `score`, `money`), emit signals for outcomes (`level_won`), seed RNG from one place, and let a `--fresh` user arg skip saved progress.
- **Heavy per-frame GDScript** (custom physics, 1000s of items): use packed arrays and few allocations; measure with `game.stats`.
- Collision layers: name them and set `collision_layer` / `collision_mask` deliberately.

## 5. Process safety

- Stop games with `game_stop`. **Never `pkill -f <project-name>`**: it matches your own shell and the user's editor. To find Godot processes use `pgrep -af '(^|/)godot( |$)'`.
- The user may have their own game running on 6551. If `game_launch` reports the port busy, don't kill it: launch with another port (`GODOT_AGENT_RUNTIME_PORT` env for the server, `port` arg on `game`/`screenshot`/`gdscript`).
- **Ask first** before paid AI generation, exporting or publishing.

## 6. Keep context small

- Read only the reference you need (table below), and only the section you need.
- `game.tree` / `scene.tree` with `depth` and `props`; `logs` with `errors_only` and `since`.
- Prefer a `gdscript` call that **returns a small dict of facts** (`{"pos": p.position, "hp": p.hp}`) over dumping trees or taking extra screenshots.
- Logic and balance: headless `run_script` tests (fast, deterministic, no images). Screenshots are for looks and framing; use `max_width: 640` for quick checks.
- Replies over ~24k chars are truncated. Narrow the query instead of re-asking.

## 7. Assets

Placeholders first, then procedural (`pixelart.py`, `sfx.py`, `music.py`, `Procgen`, hand-written SVG, code-built meshes), then CC0 (`fetch.py`: Kenney, Poly Haven, ambientCG, Freesound), then paid AI (`ai.py`, only after asking). Credit everything in `CREDITS.md` (fetch does this).

## References

| Task | Read |
|---|---|
| Command args, value formats, `gdscript` helpers | `references/bridge-api.md` |
| GDScript syntax, 3→4 renames, state machine, save/load, common errors | `references/gdscript.md` |
| 2D controllers, TileMapLayer, camera, parallax, pixel art | `references/2d.md` |
| 3D controllers, lighting, materials, glTF, navigation, Procgen | `references/3d.md` |
| AnimationPlayer/Tree, tweens, juice | `references/animation.md` |
| Buses, music manager, SFX generation | `references/audio.md` |
| HUD, menus, themes, touch | `references/ui.md` |
| Asset pipeline and import settings | `references/assets.md` |
| Play-test recipes, headless tests, performance, export | `references/testing.md` |
| Install, ports, troubleshooting | `references/setup.md` |
