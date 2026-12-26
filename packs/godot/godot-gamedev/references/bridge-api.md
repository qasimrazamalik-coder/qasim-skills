# Bridge API reference

All tools are on the `godot` MCP server. `editor`, `game` and `screenshot` need the bridge (editor open / game running); the rest work headless.

## Value formats (all editor/game commands)

| Target type | Accepted JSON |
|---|---|
| Vector2/3/4(i), Rect2, Quaternion | `[x, y]`, `[x, y, z]`, `{"x":1,"y":2}`, or `"Vector3(0, 1, 0)"` |
| Color | `"#ff8800"`, `"#ff880080"`, `"red"`, `[1, 0.5, 0, 1]` |
| Resource property | `"res://path.png"` (loads it) or `{"_type": "RectangleShape2D", "size": [32, 48]}` (new sub-resource, nested props allowed) |
| enum / flags | `"MOTION_MODE_FLOATING"`, `"Center"`, `"HORIZONTAL_ALIGNMENT_CENTER"`, int, or `"A\|B"` |
| Anything | A Godot literal string: `"Transform3D(1,0,0, 0,1,0, 0,0,1, 0,2,0)"`, `"PackedVector2Array(0,0, 10,0)"` |
| Nested property | key `"material:albedo_color"`, `"position:x"` |

Returned values: Godot types come back as literal strings (`"Vector2(5, 5)"`), nodes as `{"_node": path}`, resources as `{"_class", "_resource"}`.

Node paths are relative to the scene root: `"."` is the root, `"Player/Sprite"` a child. In the game, paths are relative to the current scene, or absolute like `/root/Main/Player`.

## editor: scenes

```json
{"command": "scene.new", "args": {"path": "res://scenes/player.tscn", "root_type": "CharacterBody2D", "root_name": "Player", "script": "res://scripts/player.gd"}}
{"command": "scene.open", "args": {"path": "res://scenes/main.tscn"}}
{"command": "scene.tree", "args": {"depth": 3, "props": ["position", "visible"]}}
{"command": "scene.save"}                      // or {"path": "res://x.tscn"} = save as
```
`scene.new` options: `set_main: true` (makes it the main scene), `open: false`, `overwrite: true`, `props`.

## editor: nodes

Build a whole subtree in one call:
```json
{"command": "node.add", "args": {
  "parent": ".", "type": "CharacterBody2D", "name": "Player", "script": "res://scripts/player.gd",
  "props": {"position": [160, 90], "collision_layer": 2, "collision_mask": 1},
  "groups": ["player"],
  "children": [
    {"type": "AnimatedSprite2D", "name": "Sprite", "props": {"sprite_frames": "res://art/hero_frames.tres", "animation": "idle", "autoplay": "idle"}},
    {"type": "CollisionShape2D", "name": "Shape", "props": {"shape": {"_type": "CapsuleShape2D", "radius": 5, "height": 14}}},
    {"type": "Camera2D", "props": {"position_smoothing_enabled": true, "zoom": [2, 2]}}
  ]}}
```
Instance a scene: `{"parent": "Enemies", "scene": "res://scenes/slime.tscn", "name": "Slime1", "props": {"position": [300, 120]}}`.

Others:
```json
{"command": "node.set", "args": {"path": "Player", "props": {"speed": 250, "modulate": "#ffdddd"}}}   // exported script vars too
{"command": "node.get", "args": {"path": "Player", "props": ["position", "velocity"]}}          // omit props → all non-default
{"command": "node.get", "args": {"path": "Door", "signals": true}}                               // includes saved connections
{"command": "node.connect", "args": {"from": "Door/Area", "signal": "body_entered", "to": ".", "method": "_on_door_entered"}}
{"command": "node.move", "args": {"path": "Coin", "parent": "Pickups"}}
{"command": "node.duplicate", "args": {"path": "Enemies/Slime1", "name": "Slime2", "props": {"position": [400, 120]}}}
{"command": "node.remove", "args": {"paths": ["Old1", "Old2"]}}
{"command": "node.find", "args": {"type": "Area2D", "name": "*Coin*"}}
{"command": "node.groups", "args": {"path": "Slime1", "add": ["enemies"]}}
{"command": "node.call", "args": {"path": "Terrain", "method": "regenerate", "args": [42]}}     // @tool scripts / built-ins
```
`node.connect` warns when the method is missing or its argument count doesn't match the signal.

## editor: scripts, resources, project

```json
{"command": "fs.scan"}                                                           // after writing files externally
{"command": "script.validate", "args": {"paths": ["res://scripts/player.gd"]}}  // or {"source": "..."}
{"command": "script.attach", "args": {"path": "Player", "script": "res://scripts/player.gd"}}
{"command": "resource.create", "args": {"type": "StandardMaterial3D", "path": "res://materials/red.tres", "props": {"albedo_color": "#cc3333", "roughness": 0.4}}}
{"command": "resource.set", "args": {"path": "res://materials/red.tres", "props": {"emission_enabled": true, "emission": "#ff0000"}}}
{"command": "project.input_add", "args": {"actions": {"move_left": ["key:A", "key:Left", "joy_axis:left_x:-1"], "jump": ["key:Space", "joy_button:a"], "shoot": ["mouse:left", "key:J"]}}}
{"command": "project.set", "args": {"settings": {"application/run/main_scene": "res://scenes/main.tscn", "layer_names/2d_physics/layer_1": "world", "layer_names/2d_physics/layer_2": "player"}}}
{"command": "project.autoload", "args": {"name": "Game", "path": "res://scripts/game.gd"}}
```
Key names follow Godot: `A`, `Space`, `Enter`, `Escape`, `Shift`, `Up`, `F1`, `Ctrl+S`. Joypad buttons: `a b x y back start left_shoulder right_shoulder dpad_up …`. Axes: `left_x left_y right_x right_y trigger_left trigger_right`.

## editor: animation and 2D helpers

```json
{"command": "animation.create", "args": {"player": "AnimationPlayer", "name": "door_open", "length": 0.6, "loop": "none",
  "tracks": [
    {"path": "Door:position", "interp": "cubic", "keys": [{"time": 0, "value": [0, 0]}, {"time": 0.6, "value": [0, -48]}]},
    {"path": "Door/Sprite:modulate", "keys": [{"time": 0, "value": "#ffffff"}, {"time": 0.6, "value": "#ffffff00"}]},
    {"path": "Door/Shape:disabled", "keys": [{"time": 0.5, "value": true}]},
    {"path": "AudioPlayer", "type": "audio", "keys": [{"time": 0, "stream": "res://audio/door.wav"}]},
    {"path": ".", "type": "method", "keys": [{"time": 0.6, "method": "on_door_opened", "args": []}]}
  ]}}
```
Track paths are relative to the AnimationPlayer's `root_node`, which defaults to its parent. 3D transforms use `position_3d` / `rotation_3d` (value `[x°, y°, z°]` Euler degrees or a quaternion) / `scale_3d` tracks for efficiency. bool/int/resource values become discrete tracks automatically.

```json
{"command": "sprite_frames.from_sheet", "args": {"texture": "res://art/hero.png", "frame_size": [16, 16],
  "animations": {"idle": {"row": 0, "count": 2, "fps": 3}, "run": {"row": 1, "fps": 10}, "jump": {"frames": [8], "loop": false}},
  "save_path": "res://art/hero_frames.tres", "target": "Player/Sprite", "play": "idle"}}
{"command": "tileset.from_atlas", "args": {"texture": "res://art/tiles.png", "tile_size": [16, 16], "collision": "all", "save_path": "res://art/tiles.tres", "target": "Level/Ground"}}
{"command": "tilemap.paint", "args": {"path": "Level/Ground", "clear": true, "legend": {"#": [0, 0], "=": [1, 0], "^": [2, 0]},
  "rows": ["#..........................#",
           "#.......====.......====....#",
           "#..^^.................^^...#",
           "############################"]}}
```
`collision` may be `"all"`, `"none"`, or a list of atlas coords `[[0,0],[1,0]]`. Characters missing from the legend are skipped; map a char to `null` to erase.

## editor: run and inspect

```json
{"command": "run.play"}                                   // main scene; or {"scene": "current"} / {"scene": "res://levels/test.tscn"}
{"command": "run.stop"}
{"command": "editor.state"}
{"command": "editor.logs", "args": {"errors_only": true}}
{"command": "class.info", "args": {"name": "CharacterBody2D"}}
```

## game (running game)

```json
{"command": "game.tree", "args": {"depth": 4, "props": ["velocity"]}}
{"command": "game.input", "args": {"events": [
  {"action": "move_right", "hold": 0.8},
  {"action": "jump"},                                     // tap
  {"wait": 0.4},
  {"action": "move_left", "pressed": true}, {"wait": 0.3}, {"action": "move_left", "pressed": false},
  {"key": "Escape"},
  {"click": [640, 360]},                                  // viewport coords = screenshot px × coord_scale; add "warp": true if the game polls get_mouse_position()
  {"text": "PLAYER1"}
]}}
{"command": "game.input", "args": {"events": [           // steps also: frames, until, assert, observe, click_node, hover
  {"click_node": "UI/Start"}, {"frames": 2},
  {"until": "node('.').state == 'playing'", "timeout": 3},
  {"assert": "node('Player').hp == 3", "label": "full hp", "show": "node('Player').hp"},
  {"observe": {"pos": "node('Player').position"}}
], "stop_on_fail": true}}                                 // → {events, passed, asserts, observed, stopped: {step, reason}}
{"command": "game.watch", "args": {"track": {"x": "node('Player').position.x"}, "seconds": 2, "every": 6, "events": [{"action": "move_right", "hold": 1}]}}
{"command": "game.ui", "args": {"labels": false}}         // visible controls: path, type, text, at [x,y], disabled
{"command": "game.wait", "args": {"until": "node('Player').is_on_floor()", "timeout": 5}}
{"command": "game.wait", "args": {"seconds": 2}}
{"command": "node.get", "args": {"path": "Player", "props": ["position", "velocity", "health"]}}
{"command": "node.set", "args": {"path": "Player", "props": {"position": [100, 50]}}}
{"command": "node.call", "args": {"path": "Player", "method": "take_damage", "args": [10]}}
{"command": "game.time", "args": {"scale": 0.25}}         // slow motion to inspect; {"paused": true}
{"command": "game.scene", "args": {"change": "res://levels/level2.tscn"}}
{"command": "game.stats"}
```

## gdscript tool

The code is a function body; `return` sends a value back; `await` works.

Editor (`target: "editor"`). Available: `root`, `node(path)`, `add(node, parent=root)`, `own(node)`, `editor` (EditorInterface), `plugin`, `Procgen`.
```gdscript
var coins := node("Coins")
for i in 20:
	var c: Node2D = load("res://scenes/coin.tscn").instantiate()
	c.position = Vector2(64 + i * 32, 100 + sin(i * 0.6) * 40)
	add(c, coins)
return coins.get_child_count()
```
Call `editor` `scene.save` afterwards.

Game (`target: "game"`). Available: `root` (current scene), `tree`, `node(path)`, `Procgen`.
```gdscript
var p = node("Player")
p.health = 1
await tree.create_timer(0.5).timeout
return {"hp": p.health, "pos": p.global_position}
```

Game screenshots are resampled to the viewport's own coordinate space, so with the default `max_width` a 1280x720 game gives a 1280x720 image whose pixels are valid `click`/`mouse_move` coordinates. When downscaled, the reply says `game input coords = image px × k`.

## Other tools

- `analyze {project}`: pre-test scan without Godot. Display/coordinate space, input map, scenes, scripts, test hooks, broken references, testing risks, matching lessons.
- `lessons {action: list|search|add}`: kit, user (`~/.godot-agent-kit/lessons.md`, override with `GODOT_AGENT_LESSONS`) and project (`.agent/lessons.md`) lessons from earlier failures.
- `check_project {project}`: imports, then parses all `.gd/.tscn/.tres/.gdshader` files; lists errors per file.
- `class_docs {name}` / `{search, base}`: real API of the installed Godot.
- `run_script {script, args}`: `godot --headless -s script`. The script `extends SceneTree` and calls `quit()`.
- `game_launch {scene?, headless?, resolution?, port?}` / `game_stop`: run the game without the editor. If 6551 is taken (e.g. by the user's own game), it picks a free port and later `game`/`screenshot`/`gdscript`/`logs` calls use it automatically. `game_stop` never quits a game it didn't start unless you pass that game's `port`.
- `export_project {preset, output}`: needs `export_presets.cfg` and installed export templates.
- `assets {generator, argv}`: runs `scripts/<generator>.py`. See `assets.md`.
