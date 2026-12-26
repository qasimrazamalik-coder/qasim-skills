# GDScript 4 essentials

## Syntax at a glance

```gdscript
class_name Enemy
extends CharacterBody2D
## Doc comment shown in the editor.

signal died(points: int)
signal health_changed(current: int, maximum: int)

enum AIState { IDLE, CHASE, ATTACK }

const SPEED := 80.0

@export var max_health: int = 3
@export_range(0.0, 500.0, 1.0) var chase_speed: float = 120.0
@export var loot: PackedScene
@export_group("Combat")
@export var damage: int = 1

var state: AIState = AIState.IDLE
var health: int:
	set(value):
		health = clampi(value, 0, max_health)
		health_changed.emit(health, max_health)
		if health == 0:
			_die()

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var detector: Area2D = %Detector   # unique name (node.set unique_name_in_owner: true)


func _ready() -> void:
	health = max_health
	detector.body_entered.connect(_on_body_entered)


func _physics_process(delta: float) -> void:
	match state:
		AIState.IDLE:
			velocity = velocity.move_toward(Vector2.ZERO, SPEED * delta)
		AIState.CHASE:
			var target := get_tree().get_first_node_in_group("player") as Node2D
			if target:
				velocity = global_position.direction_to(target.global_position) * chase_speed
	move_and_slide()


func take_damage(amount: int) -> void:
	health -= amount
	var tw := create_tween()
	tw.tween_property(sprite, "modulate", Color.RED, 0.05)
	tw.tween_property(sprite, "modulate", Color.WHITE, 0.15)


func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("player"):
		state = AIState.CHASE


func _die() -> void:
	died.emit(10)
	if loot:
		var drop := loot.instantiate() as Node2D
		drop.global_position = global_position
		get_parent().add_child.call_deferred(drop)
	queue_free()
```

Notes:
- `await` replaces `yield`: `await get_tree().create_timer(0.5).timeout`, `await anim.animation_finished`.
- Lambdas: `button.pressed.connect(func(): start_game())`. Bind args: `callable.bind(x)`.
- Typed collections: `var enemies: Array[Enemy] = []`, `var scores: Dictionary[String, int] = {}` (4.4+).
- 4.5+: `@abstract` classes/methods, variadic functions `func log_all(...args: Array)`.
- `@export_tool_button("Regenerate") var regen := regenerate` adds an inspector button (with `@tool`).
- `%Name` = unique-name node lookup; set `unique_name_in_owner: true` on the node.
- `get_node_or_null()` when a node may be missing. `is_instance_valid(obj)` before using freed objects.
- Deferred calls (`call_deferred`, `set_deferred`) when changing physics state inside physics callbacks (e.g. disabling a CollisionShape in `body_entered`).
- Don't name an inner `enum` the same as a global `class_name` (e.g. `enum State` vs `class_name State`); the global class wins and you get confusing type errors.
- `.uid` files (4.4+) sit next to scripts and shaders. Keep and commit them; never delete them.

## Godot 3 → 4 (never write the left column)

| Godot 3 | Godot 4 |
|---|---|
| `KinematicBody2D/3D`, `move_and_slide(vel, up)` | `CharacterBody2D/3D`; set `velocity`, call `move_and_slide()` |
| `Spatial`, `Position2D/3D` | `Node3D`, `Marker2D/3D` |
| `export var x = 1`, `onready var`, `tool` | `@export var x := 1`, `@onready var`, `@tool` |
| `yield(obj, "sig")` | `await obj.sig` |
| `connect("sig", self, "_m")`, `emit_signal("sig", a)` | `sig.connect(_m)`, `sig.emit(a)` |
| `instance()` | `instantiate()` |
| `get_tree().change_scene("x")` | `get_tree().change_scene_to_file("x")` / `change_scene_to_packed()` |
| `setget` | `var x: int: set(v): ... get: ...` |
| `Tween` node | `create_tween()` |
| `TileMap` (deprecated) | one `TileMapLayer` node per layer |
| `ParallaxBackground/ParallaxLayer` | `Parallax2D` |
| `Light2D`, `Particles2D`, `YSort` | `PointLight2D`, `GPUParticles2D`/`CPUParticles2D`, `y_sort_enabled` on any CanvasItem |
| `VisibilityNotifier2D` | `VisibleOnScreenNotifier2D` |
| `RayCast2D.cast_to` | `target_position` |
| `rand_range`, `deg2rad`, `stepify` | `randf_range`, `deg_to_rad`, `snappedf` |
| `File`, `Directory` | `FileAccess`, `DirAccess` |
| `OS.get_ticks_msec()` | `Time.get_ticks_msec()` |
| `.empty()`, `update()` (redraw) | `.is_empty()`, `queue_redraw()` |
| `PoolStringArray` etc. | `PackedStringArray` etc. |
| `Engine.editor_hint` | `Engine.is_editor_hint()` |
| `str2var`, `var2str`, `to_json` | `str_to_var`, `var_to_str`, `JSON.stringify` |
| `BUTTON_LEFT`, `KEY_SPACE` (scancode) | `MOUSE_BUTTON_LEFT`, `KEY_SPACE` (`keycode`/`physical_keycode`) |
| `rotation_degrees` on 3D as Vector3 | same, but prefer `rotation` (radians) / `basis` |
| `linear_interpolate` | `lerp` |

## Patterns

### Game state autoload (signal bus + persistent data)

```gdscript
extends Node
## Autoload "Game": project.autoload {name: "Game", path: "res://scripts/game.gd"}

signal score_changed(score: int)
signal player_died
signal level_completed(level: int)

const SAVE_PATH := "user://save.json"

var score: int = 0:
	set(v):
		score = v
		score_changed.emit(score)
var level: int = 1
var best_score: int = 0


func add_score(points: int) -> void:
	score += points
	best_score = maxi(best_score, score)


func save_game() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	f.store_string(JSON.stringify({"level": level, "best_score": best_score}))


func load_game() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if data is Dictionary:
		level = int(data.get("level", 1))
		best_score = int(data.get("best_score", 0))


func goto_scene(path: String) -> void:
	get_tree().change_scene_to_file.call_deferred(path)
```

### Node-based state machine

```gdscript
class_name StateMachine
extends Node

@export var initial_state: State
var current: State


func _ready() -> void:
	for child in get_children():
		if child is State:
			child.machine = self
	await owner.ready
	transition_to(initial_state.name)


func transition_to(state_name: StringName, data: Dictionary = {}) -> void:
	var next := get_node_or_null(NodePath(state_name)) as State
	if next == null:
		push_error("No state %s" % state_name)
		return
	if current:
		current.exit()
	current = next
	current.enter(data)


func _unhandled_input(event: InputEvent) -> void:
	if current:
		current.handle_input(event)


func _process(delta: float) -> void:
	if current:
		current.update(delta)


func _physics_process(delta: float) -> void:
	if current:
		current.physics_update(delta)
```

```gdscript
class_name State
extends Node

var machine: StateMachine


func enter(_data: Dictionary) -> void:
	pass


func exit() -> void:
	pass


func handle_input(_event: InputEvent) -> void:
	pass


func update(_delta: float) -> void:
	pass


func physics_update(_delta: float) -> void:
	pass
```

### Object pooling / spawning

```gdscript
extends Node2D

@export var enemy_scene: PackedScene
@export var spawn_interval: float = 1.5

var _timer := 0.0


func _process(delta: float) -> void:
	_timer += delta
	if _timer >= spawn_interval:
		_timer = 0.0
		var e := enemy_scene.instantiate() as Node2D
		e.position = Vector2(randf_range(0, 320), -16)
		add_child(e)
```

### Saving settings with ConfigFile

```gdscript
extends Node

const PATH := "user://settings.cfg"


func save_settings(music_volume: float, fullscreen: bool) -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "music", music_volume)
	cfg.set_value("video", "fullscreen", fullscreen)
	cfg.save(PATH)


func apply_saved() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return
	var vol: float = cfg.get_value("audio", "music", 0.8)
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Master"), linear_to_db(vol))
	if cfg.get_value("video", "fullscreen", false):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
```

## Common runtime errors

- `Invalid access to property or key 'x' on a base object of type 'null instance'`: an `@onready` path is wrong, or the node was freed. Check with `scene.tree`.
- `Attempt to call function 'x' in base 'previously freed'`: guard with `is_instance_valid()`.
- `Can't change this state while flushing queries`: use `set_deferred("disabled", true)` / `call_deferred`.
- `Method expected N argument(s)`: the signal signature doesn't match the handler. Fix the handler parameters.
- `Cannot infer the type of "x" variable because the value doesn't have a set type`: `:=` on a Variant (`dict.get()`, `arr[i]` of an untyped array, `max()`, `load()`). Declare the type: `var x: float = d.get("k", 0.0)`.
- Loop variable is Variant: `for b in beams:` over an untyped array. Use `for b: Beam in beams:` or a typed array `Array[Beam]`.
- `Identifier "MyClass" not declared` only in headless/`-s` runs: the `class_name` cache is stale. Run `godot --headless --import` once (`check_project` does).
- Physics body doesn't collide: check `collision_layer` vs `collision_mask`, and that the shape has a size.
