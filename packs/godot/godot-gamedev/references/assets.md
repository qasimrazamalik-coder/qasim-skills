# Asset pipeline

All scripts live in `scripts/` next to this skill. They are pure Python 3 with no dependencies; ffmpeg is optional (needed for `.ogg/.mp3` output). Run them through the `assets` MCP tool (cwd = project) or directly: `python3 <skill>/scripts/<name>.py ...`. `--out` accepts `res://` paths when run inside a project. After generating files while the editor is open, run `editor` `fs.scan`.

Every script prints `wrote <path> (res://...)` and a JSON summary line.

## Art style first

Decide the style once and note it in `GDD.md`: resolution (e.g. 16×16 tiles at 320×180), palette (`pixelart.py palette sweetie16`), outline yes/no, and light direction (top-left). Consistency matters more than detail. Don't mix CC0 packs of different styles.

## Pixel art (`pixelart.py`)

| Command | Output |
|---|---|
| `sprite spec.json --out hero.png` | Sprites/spritesheets drawn from ASCII rows + palette (+ `mirror`, auto `outline`, `scale`, `columns`) |
| `creature --kind creature/robot/ship/slime --seed N --size 16 --frames 4` | Procedural enemies/NPCs with idle/walk frames |
| `tiles --kind grass,dirt,stone,water,sand,brick,wood,lava,snow --size 16 --variants 4` | Tileable tile atlas (one row per kind) |
| `icon --shape coin/heart/gem/star/key/potion/sword/shield --color '#hex'` | Item and UI icons |
| `background --kind mountains/hills/forest/sky/stars/clouds --size 320x180 --layers 3` | Parallax layers `name_0..N.png` |
| `upscale in.png --factor 4` | Nearest-neighbour upscale |

Drawing with ASCII gives you precise control. Design the character on a 16×16 or 24×24 grid with 4–6 colors from the palette, using one row string per pixel row. Make each animation frame a separate grid (walk: 4 frames with the legs alternating; idle: 2 frames with a 1-px bob). Then `sprite_frames.from_sheet` with `frame_size`.

Import settings for pixel art: the project default filter is Nearest when created with `pixel_art`. Otherwise set `texture_filter: 1` (Nearest) on the node or project-wide.

## Vector art (write SVG directly)

You can write `.svg` files with the file tools: flat shapes, gradients, clean UI icons, characters for a vector-style game. Godot rasterizes SVGs on import. For crisp results at larger sizes, set the import option `svg/scale`, or author the SVG at the target pixel size.

## 3D models

1. Primitives/CSG for prototyping. `Procgen` (terrain, low-poly trees, rocks, scatter) for natural scenes. See `3d.md`.
2. Kenney 3D kits (GLB, consistent low-poly style): `fetch.py search kenney "kit"` → e.g. `platformer-kit`, `nature-kit`, `castle-kit`, `space-kit`, `city-kit-commercial`, `furniture-kit`, `blaster-kit`, `mini-dungeon`.
3. Poly Haven (realistic, CC0): `fetch.py search polyhaven tree --kind models` → `get ... --res 1k`.
4. AI: `ai.py model3d --prompt "..."` or `--image concept.png` (Meshy; paid).

## Textures, materials and skies

- `fetch.py get ambientcg <Id> --res 1K --dest assets/textures`: PBR maps plus a ready `StandardMaterial3D` `.tres`.
- `fetch.py get polyhaven <id> --kind textures`: same. `--kind hdris` gives an `.hdr` plus a ready `Environment` `.tres` (assign it to `WorldEnvironment.environment`).
- Procedural textures inside Godot: `NoiseTexture2D` with `FastNoiseLite`, and `GradientTexture2D`. No files needed.

## Audio

See `audio.md`: `sfx.py`, `music.py`, Freesound/Kenney audio, AI SFX/music/voice.

## AI images (`ai.py image`, paid)

```
ai.py image --provider openai --prompt "16-bit pixel art treasure chest, side view, game sprite" --transparent \
            --pixelate 32 --palette sweetie16 --trim --out assets/art/chest.png
```
Prompt for game use: name the view (side/top-down/isometric), "single object", "plain background", the style ("pixel art", "flat vector", "hand-painted"), and the palette or mood. Post-processing turns a large render into a usable sprite (`--remove-bg --trim --pixelate N --palette P`). It also works on any PNG: `ai.py sprite-fix in.png ...`. For animation frames, generate a turnaround or sheet in one image and slice it, or keep characters simple and animate with tweens.

## Credits and licenses

- `fetch.py` appends every download to `CREDITS.md`. For anything you add manually, add a row yourself.
- CC0 = no attribution required (crediting is still good practice). CC-BY = attribution required. Avoid NC/ND licenses for anything that might ship.
- AI-generated assets: record the provider; the provider's terms govern commercial use.

## Organization

```
assets/
  art/        sprites, tiles, ui (png/svg) + *.tres SpriteFrames/TileSets
  audio/      sfx (*.wav), music (*.ogg), *.song.json sources
  models/     glb/gltf (+ textures)
  textures/   PBR sets + material .tres
  sky/        HDRIs + environment .tres
  fonts/
```
Use snake_case file names. Don't rename or move assets outside the editor once they're referenced (it breaks paths). If you must, run `fs.scan` and fix references, or move them in the editor's FileSystem dock.
