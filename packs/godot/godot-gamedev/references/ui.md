# UI

## Structure

- Screen-space UI goes under a `CanvasLayer` (layer 10 for HUD, 20 for pause, 30 for transitions) so cameras don't move it.
- Root `Control` with `anchors_preset: 15` (full rect), then containers do the layout: `MarginContainer` → `VBoxContainer`/`HBoxContainer`/`GridContainer`. Avoid absolute positions; set `size_flags_horizontal: 3` (fill + expand) to stretch.
- `anchors_preset` values: 0 top-left, 1 top-right, 2 bottom-left, 3 bottom-right, 5 center-top, 7 center-bottom, 8 center, 15 full rect.
- Text: `Label` (+ `LabelSettings` for outline/shadow), `RichTextLabel` with `bbcode_enabled` for colored/animated text.
- Theme: create one `Theme` resource (`resource.create {type: "Theme", path: "res://ui/theme.tres"}`), set default font and size, and assign it to the root Control. Pixel games: use a pixel font at integer sizes with antialiasing disabled.

## HUD example (one node.add call)

```json
{"type": "CanvasLayer", "name": "HUD", "children": [
  {"type": "MarginContainer", "name": "Margin", "props": {"anchors_preset": 15, "theme_override_constants/margin_left": 12, "theme_override_constants/margin_top": 8, "theme_override_constants/margin_right": 12},
   "children": [{"type": "HBoxContainer", "name": "Bar", "props": {"size_flags_vertical": 0}, "children": [
     {"type": "Label", "name": "Score", "props": {"text": "SCORE 0", "size_flags_horizontal": 3}},
     {"type": "Label", "name": "Lives", "props": {"text": "♥♥♥"}}]}]}]}
```
`anchors_preset` set through `node.set` only changes anchors. Also set `offset_*` to 0, or set `size` / `position` explicitly, if the control doesn't fill as expected.

HUD script listening to the Game autoload:
```gdscript
extends CanvasLayer

@onready var score_label: Label = $Margin/Bar/Score


func _ready() -> void:
	Game.score_changed.connect(func(s: int) -> void: score_label.text = "SCORE %d" % s)
```
(Validate this one only in a project that has the `Game` autoload.)

## Menus

- Title screen scene: `VBoxContainer` with Buttons, `grab_focus()` on the first button in `_ready()` so keyboard and gamepad work. Connect `pressed`.
- Pause menu: a CanvasLayer with `process_mode = PROCESS_MODE_WHEN_PAUSED` (or ALWAYS), toggled by the `pause` action. It sets `get_tree().paused`. Gameplay nodes keep the default `PROCESS_MODE_INHERIT` and stop.
- Scene transitions: a full-screen `ColorRect` on a top CanvasLayer. Tween `modulate:a` to 1, change scene, tween back to 0.
- Settings: `HSlider` for volumes (bus volume via `linear_to_db`), `CheckButton` for fullscreen, `OptionButton` for resolution. Persist with ConfigFile (see `gdscript.md`).

```gdscript
extends Control

@onready var start_button: Button = %Start
@onready var quit_button: Button = %Quit


func _ready() -> void:
	start_button.grab_focus()
	start_button.pressed.connect(func() -> void: get_tree().change_scene_to_file("res://scenes/main.tscn"))
	quit_button.pressed.connect(get_tree().quit)
```

## Touch / mobile

- `VirtualJoystick` (new in 4.6+): set `action_left/right/up/down` to your input actions. `TouchScreenButton` for jump/attack.
- Check `DisplayServer.is_touchscreen_available()` to show touch controls only when needed.

## Testing UI with the bridge

`game.input {events: [{click: [x, y]}]}` uses viewport coordinates. Get a control's position via `node.get {props: ["global_position", "size"]}` and click its center. For keyboard/gamepad navigation, send `{key: "Down"}`, then `{key: "Enter"}` (`ui_*` actions).
