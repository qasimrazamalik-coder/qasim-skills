# Lessons (kit)

Failures and misleading tests seen in real projects. `analyze` shows the ones whose tags match a
project; `lessons` searches them. Add new ones with `lessons action=add` (scope user or project).

## Built the wrong game from a name
tags: design, testing
symptom: User asked for a game "like <title>"; a plausible but different genre was built and had to be redone.
cause: Guessed the mechanic from the title instead of looking at the real game.
fix: Before coding, look at the store page or screenshots, restate the core loop in one line, and confirm if anything is unclear.
check: GDD.md names the core loop, the win/lose condition and the reference it came from.

## Injected clicks landed in the wrong place
tags: mouse, input, display, testing
symptom: Cursor or click hit a different spot than requested; worked for the real mouse.
cause: Window size differed from the viewport (stretch + letterbox); positions were treated as window pixels.
fix: Use viewport coords (game screenshot px × coord_scale) or click_node; the bridge converts them. Updated addons do this automatically.
check: observe the game's cursor/target position after a mouse_move and compare with the requested point.

## Game ignores injected mouse moves
tags: mouse, input, testing
symptom: Clicks register but hover/aim/cursor stays where the OS mouse is.
cause: Game polls get_mouse_position()/get_global_mouse_position() instead of reading events.
fix: Send "warp": true with mouse events, or change the game to store event.position in _input (also better for touch).
check: analyze reports [mouse-poll]; observe the cursor node position after a move.

## Killed the user's editor with pkill
tags: process, testing
symptom: Shell command died mid-run and the user's Godot editor/game closed.
cause: pkill -f <project-name> matched the agent's own shell and the user's processes.
fix: Stop games with game_stop. Find processes with pgrep -af '(^|/)godot( |$)'. Never pkill by project name.
check: Nothing of the user's is in the kill list.

## Runtime port already taken by the user's game
tags: process, testing
symptom: game_launch failed or commands went to the user's game instead of the test instance.
cause: The user had their own play session on 6551.
fix: game_launch picks a free port and routes later calls to it; never quit a game you didn't start.
check: game_launch reply shows the port; gdscript OS.get_process_id() matches the launched pid.

## Stale class_name cache in headless runs
tags: gdscript, testing
symptom: Identifier "MyClass" not declared, only with -s / --headless, while the editor is fine.
cause: .godot/global_script_class_cache.cfg not regenerated for new class_name scripts.
fix: Run godot --headless --import (check_project does) before run_script tests.
check: run_script succeeds after import.

## Type inference fails on Variant values
tags: gdscript
symptom: Parse error "Cannot infer the type" or Variant warnings in typed loops.
cause: := on dict.get(), untyped array items, max()/min(), load(); untyped for-loop variables.
fix: Declare the type: var x: float = d.get("k", 0.0); for b: Beam in beams.
check: check_project reports 0 errors.

## Truss/ragdoll physics exploded at start
tags: physics, simulation, testing
symptom: Structures broke or jittered in the first half second even when the design was sound.
cause: Constraint solver settling oscillation counted as real load; break checks ran from frame 0.
fix: Damp velocities during a short settle phase, start load (vehicles, break checks) after it, require a force to persist several frames before breaking.
check: Headless harness: a known-good design survives 10 s with max stress < 1.

## Custom simulation too slow in GDScript
tags: performance, simulation, physics
symptom: Game dropped to a few fps during the test phase (~48 ms per physics step).
cause: Per-step object/Dictionary allocations and method calls over hundreds of constraints.
fix: Store state in Packed*Array, loop with indices, avoid allocations per step, adapt iteration counts to size.
check: Time the step with Time.get_ticks_usec(): under ~6 ms for the largest level.

## Test passed but only the first level was ever played
tags: testing, design
symptom: Later levels were unwinnable, off-screen or mis-budgeted although "tests passed".
cause: Only level 1 was hand-played; others were assumed to work.
fix: Write a headless harness that loads every level and checks: spawn on-screen, goal reachable, a reference solution passes within budget.
check: Harness prints PASS for each level, not just the first.

## Saved progress changed what the test saw
tags: save, testing
symptom: Menu showed levels unlocked or different stars between runs; screenshots disagreed with expectations.
cause: user:// save data from earlier runs.
fix: Delete or redirect the save file before a test run (or add a --fresh user arg) and note it in the test plan.
check: First screen after launch matches a clean install.

## Vehicle or player spawned off-screen
tags: testing, display, design
symptom: Screenshot showed an empty scene; the test "waited" for nothing.
cause: Spawn point computed from level data that didn't fit the camera framing.
fix: Clamp spawn/camera so the actor starts inside the view; assert it with {hover: path} (fails when off-screen) or an assert on the camera's visible rect.
check: An assert that the actor is inside get_viewport().get_visible_rect() passes on every level.

## UI test paths changed between runs
tags: ui, testing
symptom: A click_node path from one run (e.g. @Button@33) failed in the next.
cause: Controls created in code without a name get auto-generated @Type@N names.
fix: Set node.name for every Control a test touches (Start, Level1, TestButton). Until then, re-read game.ui each run and match by text.
check: game.ui shows no "@" paths for interactive controls.

## Commands went to another project's editor
tags: process, testing
symptom: Scene commands failed with "already exists" or the wrong files; logs showed no processes started by this server.
cause: An editor left open from an earlier run (another project) still held port 6550, and the session attached to it.
fix: editor_launch now refuses a mismatched project. Run test harnesses on their own ports (GODOT_AGENT_EDITOR_PORT / GODOT_AGENT_RUNTIME_PORT) and close only the editor they started.
check: status shows editor.project_path equal to the project under test.
