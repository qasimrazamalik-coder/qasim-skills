# Animation

## Which tool

| Need | Use |
|---|---|
| Frame-by-frame sprites | `AnimatedSprite2D` + `SpriteFrames` (`sprite_frames.from_sheet`) |
| Doors, platforms, cutscenes, UI transitions, anything authored | `AnimationPlayer` (`animation.create`) |
| Character with many states and blends (idle/run/jump/attack) | `AnimationTree` with a state machine or blend spaces |
| One-off motion from code (pop, flash, slide-in, hit flash) | `Tween` (`create_tween()`) |
| Imported 3D character | glTF animations → AnimationPlayer inside the imported scene, driven by an AnimationTree |
| Procedural motion (bobbing, look-at, spring tails, IK feet) | code in `_process`, or SkeletonModifier3D nodes |

## AnimationPlayer via the bridge

`animation.create` builds a whole animation in one call (see `bridge-api.md`). Tips:
- Track path = `NodePath:property` relative to the player's `root_node` (default: its parent).
- `loop: "linear"` for idle loops, `"pingpong"` for back-and-forth.
- `autoplay: true` starts it when the scene loads.
- Method tracks call functions at exact times (spawn a projectile on the attack frame, play a footstep).
- Play from code: `$AnimationPlayer.play("door_open")`, then `await $AnimationPlayer.animation_finished`.

## AnimationTree state machine (from code, once, in the editor)

Run with `gdscript` target=editor after the AnimationPlayer has `idle`, `run`, `jump`, `attack`:
```gdscript
var player_node := node("Player")
var tree_node := AnimationTree.new()
tree_node.name = "AnimationTree"
var sm := AnimationNodeStateMachine.new()
for anim in ["idle", "run", "jump", "attack"]:
	var a := AnimationNodeAnimation.new()
	a.animation = anim
	sm.add_node(anim, a)
for pair in [["idle", "run"], ["run", "idle"], ["idle", "jump"], ["run", "jump"], ["jump", "idle"], ["idle", "attack"], ["run", "attack"]]:
	var t := AnimationNodeStateMachineTransition.new()
	t.xfade_time = 0.1
	sm.add_transition(pair[0], pair[1], t)
var back := AnimationNodeStateMachineTransition.new()
back.switch_mode = AnimationNodeStateMachineTransition.SWITCH_MODE_AT_END
sm.add_transition("attack", "idle", back)
sm.add_transition("Start", "idle", AnimationNodeStateMachineTransition.new())
tree_node.tree_root = sm
add(tree_node, player_node)
tree_node.anim_player = tree_node.get_path_to(player_node.get_node("AnimationPlayer"))
tree_node.active = true
return "ok"
```
In the character script:
```gdscript
extends CharacterBody2D

@onready var anim_tree: AnimationTree = $AnimationTree
@onready var playback: AnimationNodeStateMachinePlayback = anim_tree.get("parameters/playback")


func _physics_process(_delta: float) -> void:
	if Input.is_action_just_pressed("attack"):
		playback.travel("attack")
	elif not is_on_floor():
		playback.travel("jump")
	elif absf(velocity.x) > 5.0:
		playback.travel("run")
	else:
		playback.travel("idle")
	move_and_slide()
```
Blend spaces (`AnimationNodeBlendSpace1D/2D`) give smooth walk/run blends: set `parameters/<name>/blend_position`.

## Tweens

```gdscript
extends Node2D


func pop(node: Node2D) -> void:
	node.scale = Vector2(0.6, 0.6)
	var tw := create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(node, "scale", Vector2.ONE, 0.25)


func flash(item: CanvasItem) -> void:
	var tw := create_tween()
	tw.tween_property(item, "modulate", Color(3, 3, 3), 0.04)
	tw.tween_property(item, "modulate", Color.WHITE, 0.12)


func float_text(text: String, at: Vector2) -> void:
	var label := Label.new()
	label.text = text
	label.position = at
	add_child(label)
	var tw := create_tween().set_parallel()
	tw.tween_property(label, "position:y", at.y - 24.0, 0.6).set_ease(Tween.EASE_OUT)
	tw.tween_property(label, "modulate:a", 0.0, 0.6).set_delay(0.2)
	tw.chain().tween_callback(label.queue_free)
```

## 3D characters

- glTF animations import into the model's internal AnimationPlayer. Open the import settings to set loop modes per clip, or rename clips with an `-loop` suffix in the DCC tool.
- Different skeletons: use a `BoneMap` with `SkeletonProfileHumanoid` in the import settings to retarget (Mixamo, Quaternius and Kenney characters work well).
- Modifiers (4.4+; IK expanded in 4.6+). Add them as children of `Skeleton3D`:
  - `LookAtModifier3D`: head/eyes follow a target (`target_node`, `bone_name`).
  - `TwoBoneIK3D` / `FABRIK3D` / `CCDIK3D`: feet on uneven ground, hands on objects.
  - `SpringBoneSimulator3D`: hair, tails, capes jiggle.
  - `BoneAttachment3D`: attach a sword to a hand bone.
  - `RetargetModifier3D`: share animations between different rigs at runtime.
  Use `class_docs` for each one's settings API (they use indexed `settings/<i>/...` properties).

## Game feel ("juice") checklist

- Squash and stretch on jump and land (tween `scale`).
- Hit flash, plus a short hit-stop: `Engine.time_scale = 0.05`, then restore it after 0.06 s using a timer that ignores time scale (`get_tree().create_timer(0.06, true, false, true)`).
- Screen shake with a decaying `Camera2D.offset` / `Camera3D.h_offset`:

```gdscript
extends Camera2D

var trauma := 0.0


func shake(amount: float = 0.5) -> void:
	trauma = minf(trauma + amount, 1.0)


func _process(delta: float) -> void:
	trauma = maxf(trauma - delta * 1.5, 0.0)
	var s := trauma * trauma
	offset = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * 8.0 * s
	rotation = randf_range(-1.0, 1.0) * 0.05 * s
```
- Particles on landing, hits, pickups, deaths. Sounds on *every* action. Easing on all UI motion.
- Anticipation and follow-through on attacks (wind-up frames, recovery frames).
