# Testing, verification and shipping

## After every change

1. `check_project` → zero errors.
2. Run, then `logs {source: "game", errors_only: true}` once the first frames have run.
3. Run the test cases that touch the change (below). Screenshot only to judge visuals: framing, readability, stretched/blurry/black/magenta things.
4. `game_stop`.

## Test plan (write it before running)

```
GDD core loop: <one line>          setup: fresh save (deleted user://progress.cfg), seed 1, port from game_launch
T1 golden path   pre: main menu    steps: click_node Level1 → build reference bridge → Space
                 expect: mode==TEST within 1 s; vehicle x passes finish; result screen shows ≥1 star
T2 fail path     pre: Level1 empty steps: Space   expect: vehicle falls (y < water) and the retry button is visible
T3 edge          out of budget → "Out of budget!" toast, money unchanged
T4 coverage      every level loads, its spawn is on-screen and the goal is reachable (headless harness)
```
Expected results must be things a call can return: values, signals, node visibility. "Looks right" is not one.

## Recipes

Find and press UI without a screenshot:
```json
{"command": "game.ui"}
{"command": "game.input", "args": {"events": [
  {"click_node": "Menu/Levels/Level1"},
  {"until": "node('.').mode == 1", "timeout": 3},
  {"assert": "node('HUD/Money').text == '$3500'", "label": "budget shown", "show": "node('HUD/Money').text"}
]}}
```
Movement with closed-loop timing (no guessed waits):
```json
{"command": "game.input", "args": {"events": [
  {"action": "move_right", "pressed": true},
  {"until": "node('Player').position.x > 300", "timeout": 4},
  {"action": "move_right", "pressed": false},
  {"action": "jump"},
  {"until": "node('Player').is_on_floor()", "timeout": 2},
  {"observe": {"pos": "node('Player').position", "coins": "node('.').score"}}
]}}
```
Trace motion/physics precisely (jump height, speed, a timer, stress):
```json
{"command": "game.watch", "args": {"track": {"y": "node('Player').position.y", "vy": "node('Player').velocity.y"}, "seconds": 1.2, "every": 3, "events": [{"action": "jump", "hold": 0.3}]}}
```
→ `summary.y.min` is the apex. Check it against the design value instead of eyeballing a screenshot.

Other tools: teleport (`node.set {path: "Player", props: {"global_position": [2000, 100]}}`), slow motion (`game.time {scale: 0.2}`), force states (`node.call {path: "Player", method: "take_damage", args: [99]}`), `gdscript` target=game returning a small dict of facts.

Mouse/pointer games: prefer `click_node` / `hover`. Raw coords = screenshot px × `coord_scale`. Injected events arrive in `_input(event)` with `event.position` in viewport coords. They don't move the OS cursor, so code polling `get_mouse_position()` needs `"warp": true` (`analyze` flags it as `[mouse-poll]`).

## Triage: game bug or test bug?

| Symptom | Usually the test |
|---|---|
| Click did nothing | Wrong coords or space; control hidden or disabled (`game.ui`); game polls the mouse (warp) |
| Passes sometimes | Timed by seconds instead of `until`; unseeded RNG; frame-rate dependent logic |
| Different start state each run | Save data in `user://`; the previous test left the game mid-level (`game.scene {reload: true}`) |
| Value "wrong" | Expectation wrong (read the code or GDD); local vs global position; units |
| Nothing visible | Spawn or camera off-screen; game still in the menu; headless run |

Re-run a failing case once. Same result → real. Different → flaky: fix the test (or the nondeterminism) before trusting either result. When the cause was non-obvious, record it: `lessons {action: "add", scope: "project", entry: {title, tags, symptom, cause, fix, check}}` (scope `user` if it applies to any game).

## Headless unit tests

`res://tests/test_math.gd`:
```gdscript
extends SceneTree

var failures := 0


func _initialize() -> void:
	check(clampi(5, 0, 3) == 3, "clamp works")
	check(Vector2(3, 4).length() == 5.0, "vector length")
	print("FAILURES: %d" % failures)
	quit(1 if failures > 0 else 0)


func check(cond: bool, label: String) -> void:
	if not cond:
		failures += 1
		printerr("FAIL: " + label)
```
Run with `run_script {script: "res://tests/test_math.gd"}`. The exit code shows pass/fail. Scene tests can `load("res://scenes/x.tscn").instantiate()`, add it to `root`, await frames and check state. Autoloads are not loaded automatically in `-s` mode; instance what you need.

## Simulation and balance tests

For physics puzzles, AI, economy or level balance, write a headless `run_script` harness that builds a level from data, runs N fixed steps and prints a one-line verdict per case (`L3 truss: PASS max_stress=0.82 t=6.1s`). It is faster and more precise than play-testing through screenshots, and it catches regressions when you tune constants. Play-test in the window only for feel and visuals.

## Performance

- `game.stats`: aim for a stable 60 fps on the target hardware. Watch draw calls and node counts as the game grows.
- 2D: batch sprites with shared textures and atlases; avoid thousands of individual Area2D checks (use groups and distance checks, or the physics server directly).
- 3D: MultiMesh for repeated props, LODs (automatic on import), `visibility_range`, occlusion culling for indoor levels.
- GDScript is much slower than engine C++ code: per-frame loops over thousands of items (custom physics, particles, grids) should use `PackedFloat64Array`/`PackedVector2Array`, avoid allocating objects per step, and cap solver iterations adaptively. Measure the step time with `Time.get_ticks_usec()` before and after.
- Long sessions: check `orphan_nodes` in `game.stats` (memory leaks from nodes never freed).

## Export

1. Install export templates for the exact Godot version (Editor → Manage Export Templates). The agent can't do this unattended; ask the user.
2. Create presets in Project → Export (Linux/Windows/macOS/Web/Android). This writes `export_presets.cfg`.
3. `export_project {preset: "Linux", output: "build/linux/game.x86_64"}`. For Web: preset "Web", output `build/web/index.html`, and use the `gl_compatibility` renderer.
4. Before release: remove debug UI, check that `AgentRuntime` is absent or inert (it only listens when launched from the editor or with `--agent-bridge`), set the version in `application/config/version`, and ship `CREDITS.md`.
