# Assets

Generate only rows in `design/assets.csv`. Discover parameters with `higgsfield model get <model>` and pass only keys that contract lists. Authenticate with `higgsfield auth login` when `higgsfield account status` says the session is expired. Do not ask for a Meshy, Tripo, or other provider key. Billing is the user's Higgsfield workspace.

Put the STYLE FORMULA unchanged after the subject description in every visual prompt. Perspective in the formula matches the game: side view, top-down, or three-quarter. A top-down game does not get a side-view hero.

## Sprites and sheets

Prefer `autosprite` when `higgsfield model list` includes it. Upload a full-body source first.

```bash
higgsfield upload create ./hero.png --json
higgsfield model get autosprite
higgsfield generate create autosprite \
  --image_url "<upload url>" \
  --kind walk \
  --video_tier turbo \
  --frame_count 12 \
  --frame_size 256 \
  --remove_bg default \
  --with_sound false \
  --is_humanoid true \
  --wait --json
```

If `autosprite` is absent, make one key pose with `flux_2` (full body, empty margin, flat key color that does not appear on the subject), animate that still with `seedance1_5` for 4 seconds, then extract frames locally with ffmpeg, remove the background per frame, and pack a grid. Do not swap in a newer Seedance id when the contract names `seedance1_5`. Looping actions use the same image as start and end. One-shot actions (attack, death) use only the start frame.

## Textures

Prompt a seamless tile: uniform density, wrap on both axes, no border, no vignette, no single focal object. Include the formula. Download the image and, if a seam is visible, crop a square and rerun an edit that reconciles opposite edges. Record the file with `import_asset`.

## 3D

Use `image_to_3d` with texture, rigging, and one animation for humanoids. Read `higgsfield model get image_to_3d` and `higgsfield preset list animation-action` before submit. Concept art is a full-body three-quarter view on white, formula in the prompt. Extra clips use `3d_rigging` on the returned GLB.

Auto-rig is for bipeds. For a creature, keep a static GLB and animate it in engine code (rotation, bob, procedural bones). Do not promise a Mixamo API.

Godot consumes GLB from `res://assets`. Unity needs the glTFast package before a GLB becomes a prefab; PNG and WAV do not. Unreal wants FBX in `Content/Game`. If the job returns only GLB, say so and leave the GLB beside the project until an FBX exists.

## Audio

```bash
higgsfield model list --audio --json
higgsfield generate create seed_audio --prompt "single dry footstep, no music, no voice" --wait --json
```

One sound per prompt. Music prompts ask for instrumental unless vocals are intended. After import, set playback so voice sits above effects and effects sit above music. Start audio from a key press. The game stays playable muted.

## Import

Every finished file goes through `import_asset` (script or MCP). The manifest `id` must already exist. The tool copies into `assets/`, `Assets/Game/`, or `Content/Game/` and writes the `path` column.
