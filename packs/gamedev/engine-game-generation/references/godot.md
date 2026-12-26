# Godot

Open `project.godot` in Godot 4.4 or newer. The playable entry is `scenes/main.tscn` plus `scripts/main.gd`.

2D root is `Node2D`, player is `CharacterBody2D`, HUD is a `CanvasLayer`. 3D root is `Node3D`, player is `CharacterBody3D`, camera is a child of the player. Both stubs move with physical keys and complete when the player reaches the pickup.

Replace rules inside `main.gd`. Keep `move_and_slide()` and physical keycodes (`Input.is_physical_key_pressed(KEY_A)`, not `event.keycode` letters). Load art with `preload("res://assets/<id>.png")` or the path stored in `design/assets.csv`. Assign a `Sprite2D` or `Sprite3D` / imported `PackedScene` for GLB, then hide the placeholder polygon or box.

Call `get_tree().paused` on focus loss only if the design is realtime. Read seed and tuning numbers from `design/profile.json` or a sibling json, not from scattered literals, once values start changing.

Exports: Godot editor, Project, Export. This skill does not upload the export.
