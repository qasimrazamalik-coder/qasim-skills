# Audio and music

## Setup

- Buses: Master → `Music`, `SFX`, `UI` (create them from `gdscript` editor code with `AudioServer.add_bus()` and `set_bus_name()`, then save the layout with `ResourceSaver.save(AudioServer.generate_bus_layout(), "res://default_bus_layout.tres")`). Volume sliders map to `AudioServer.set_bus_volume_db(idx, linear_to_db(value))`.
- Players: `AudioStreamPlayer` (non-positional: music/UI), `AudioStreamPlayer2D` / `3D` (positional SFX). Set `bus` on each.
- Formats: `.wav` for short SFX (instant playback), `.ogg` for music (small, streamable).
- Looping music: in the Import dock, enable *Loop* (OGG/MP3) or set *Loop Mode: Forward* (WAV), then Reimport. In code: `(stream as AudioStreamOggVorbis).loop = true`. The music generator renders seamless loops (the reverb tail wraps around to the start).
- Variation: `AudioStreamRandomizer` (random pitch/volume, several takes per sound) prevents repetitive SFX.
- `AudioStreamPolyphonic` plays many sounds from one player.

## Music manager autoload with crossfade

```gdscript
extends Node
## Autoload "Music". Music.play(preload("res://assets/audio/theme.ogg"))

var _a := AudioStreamPlayer.new()
var _b := AudioStreamPlayer.new()
var _current: AudioStreamPlayer


func _ready() -> void:
	for p in [_a, _b]:
		p.bus = "Music" if AudioServer.get_bus_index("Music") >= 0 else "Master"
		add_child(p)
	_current = _a
	process_mode = Node.PROCESS_MODE_ALWAYS


func play(stream: AudioStream, fade: float = 1.0) -> void:
	if _current.stream == stream and _current.playing:
		return
	var old := _current
	_current = _b if _current == _a else _a
	_current.stream = stream
	_current.volume_db = -40.0
	_current.play()
	var tw := create_tween().set_parallel()
	tw.tween_property(_current, "volume_db", 0.0, fade)
	tw.tween_property(old, "volume_db", -40.0, fade)
	tw.chain().tween_callback(old.stop)


func stop(fade: float = 1.0) -> void:
	var tw := create_tween()
	tw.tween_property(_current, "volume_db", -40.0, fade)
	tw.tween_callback(_current.stop)
```

## Interactive / adaptive music

- `AudioStreamInteractive`: clips plus transitions (on beat, on bar, crossfade). Switch with `get_stream_playback().switch_to_clip_by_name("combat")`.
- `AudioStreamSynchronized`: stems played in sync. Fade layers in and out (drums when enemies appear) with `set_sync_stream_volume(i, db)`.
- `AudioStreamPlaylist`: sequential or shuffled tracks.
- Generate stems that line up by rendering the same song JSON with different tracks removed (same bpm and length).

## Generating sounds (free, offline)

```
sfx.py coin --seed 3 --out res://assets/audio/coin.wav
sfx.py jump --variations 3 --out res://assets/audio/jump.wav      # jump_1..3 → AudioStreamRandomizer
sfx.py explosion|laser|hit|hurt|powerup|blip|select|random --out ...
sfx.py custom --params '{"wave":"noise","base_freq":0.15,"freq_ramp":-0.1,"env_decay":0.5}' --out rumble.wav
```
Try several seeds and keep the best. Parameters are sfxr-style (0..1; ramps −1..1): `wave` (square/saw/sine/noise), `base_freq`, `freq_ramp`, `duty`, `vib_strength`, `env_attack/sustain/decay/punch`, `lpf_freq`, `hpf_freq`, `arp_mod/speed`, `repeat_speed`.

```
music.py generate --style chiptune --key A --scale minor --bars 16 --seed 4 --out res://assets/audio/level.ogg --save-json res://assets/audio/level.song.json
```
Styles and typical uses:
- `chiptune`: retro platformer levels.
- `action`: combat, chases.
- `ambient`: exploration, menus, space.
- `lofi`: cozy games, shops.
- `dark`: dungeons, horror.
- `town`: villages, RPG overworld.
- `boss`: boss fights.
- `victory`, `gameover`, `levelup`: short jingles (not looped).

Edit the saved JSON (patterns, instruments, bpm) and re-render with `music.py render song.json --out ...` to compose deliberately: write a real melody in `patterns`, change `wave`/`adsr`/`echo`/`reverb`, add tracks. Rendering takes about 10–40 s per minute of music. Use `--rate 22050` for faster drafts.

Composition tips: pick a key and mode that fit the mood (major = bright, minor/dorian = adventurous, phrygian/harmonic minor = dark/boss). Keep loops 16–32 bars, and leave the melody out of menu loops so they don't fatigue.

## Fetching and AI

- Freesound CC0 SFX: `fetch.py search freesound "door creak"` → `fetch.py get freesound <id> --dest assets/audio` (needs `FREESOUND_API_KEY`).
- Kenney audio packs (CC0): `fetch.py search kenney audio` → e.g. `interface-sounds`, `impact-sounds`, `rpg-audio`.
- AI (paid, ask first): `ai.py sfx --prompt "..." --duration 1.5`, `ai.py music --prompt "..." --seconds 60`, `ai.py voice --text "..." --voice onyx --instructions "gruff"`.

## SFX checklist for a game

UI: hover, click, back, error. Player: footsteps, jump, land, hurt, death, attack swing and hit. World: pickup, door, switch, explosion, ambience loop. Enemy: alert, hurt, death. Keep each under 1 s (except ambience), and normalize peak levels (the generator does this).
