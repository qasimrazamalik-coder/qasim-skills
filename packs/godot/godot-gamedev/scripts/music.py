#!/usr/bin/env python3
"""Music for games: a tiny synth + tracker, plus a procedural composer. No dependencies.

Generate a loopable track in a style:
  music.py generate --style chiptune --key A --scale minor --bars 16 --seed 3 --out assets/audio/theme.ogg
  styles: chiptune, action, ambient, lofi, dark, town, boss, victory (short jingle), gameover (short jingle)
  Add --save-json song.json to keep the composition, edit it, then re-render it.

Render a written song:
  music.py render song.json --out assets/audio/level1.ogg

Song JSON format (durations in beats; notes like C4, F#3, Bb2; chords with +; rests r):
{
  "bpm": 120, "beats_per_bar": 4, "loop": true, "swing": 0.0,
  "master": {"volume": 0.85, "reverb_size": 0.6},
  "instruments": {
    "lead": {"wave": "square", "duty": 0.25, "adsr": [0.01, 0.1, 0.6, 0.1], "volume": 0.3,
             "pan": -0.2, "vibrato": [5.5, 0.15], "lowpass": 6000, "echo": [0.375, 0.3], "reverb": 0.15,
             "legato": 0.9, "detune": 0.0},
    "drums": {"wave": "drums", "volume": 0.6}
  },
  "patterns": {"melody": "E5:0.5 G5:0.5 A5:1 r:1 C5+E5:1", "beat": "k:1 h:0.5 h:0.5 s+h:1 h:1"},
  "tracks": {"lead": ["melody*2"], "drums": ["beat*2"]}
}
Waves: square, pulse, triangle, saw, sine, noise, fm (bells/e-piano: "fm": [ratio, index, decay]),
       pluck (plucked string), organ, supersaw, drums (k kick, s snare, h hat, o open hat, p clap,
       c crash, t tom, b low tom). Token "X:beats:velocity" sets velocity 0..1.
"""
import argparse
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import midi_to_freq, note_to_midi, out_path, report, save_audio  # noqa: E402

TAU = math.tau

# ============================================================ synthesis


def adsr_env(n_gate, n_release, a, d, s, rate):
    na, nd = max(1, int(a * rate)), max(1, int(d * rate))
    ia = min(na, n_gate)
    idd = min(nd, max(0, n_gate - na))
    env = [i / na for i in range(ia)]
    env += [1.0 - (1.0 - s) * i / nd for i in range(idd)]
    env += [s] * max(0, n_gate - ia - idd)
    last = env[-1] if env else 0.0
    env += [last * (1.0 - i / n_release) for i in range(n_release)]
    return env


_NOTE_CACHE = {}


def osc_note(inst, freq, n_gate, rate, rng, vel):
    """Renders one note (gate + release). Cached: repeated notes cost nothing."""
    key = (id(inst), freq, n_gate, rate)
    base = _NOTE_CACHE.get(key)
    if base is None:
        base = _osc(inst, freq, n_gate, rate, rng)
        if len(_NOTE_CACHE) < 4000:
            _NOTE_CACHE[key] = base
    return base if vel == 1.0 else [x * vel for x in base]


def _osc(inst, freq, n_gate, rate, rng):
    a, d, s, r = inst.get("adsr", [0.01, 0.1, 0.7, 0.1])
    env = adsr_env(n_gate, max(1, int(r * rate)), a, d, s, rate)
    n = len(env)
    wave = inst.get("wave", "square")
    sin = math.sin
    two_pi = TAU
    if wave == "pluck":
        period = max(2, int(rate / freq))
        buf = [rng.random() * 2 - 1 for _ in range(period)]
        damp = inst.get("damping", 0.996)
        out = [0.0] * n
        g_end = env[n_gate - 1] or 1.0
        idx = 0
        for i in range(n):
            nxt = idx + 1
            if nxt == period:
                nxt = 0
            v = buf[idx]
            buf[idx] = (v + buf[nxt]) * 0.5 * damp
            idx = nxt
            out[i] = v if i < n_gate else v * env[i] / g_end
        return out
    # phase increments per sample (vibrato applied up front)
    inc0 = freq / rate
    vib_rate, vib_depth = inst.get("vibrato", [0, 0])
    if vib_depth:
        delay = int(0.12 * rate)
        k = two_pi * vib_rate / rate
        incs = [inc0 if i < delay else inc0 * 2 ** (vib_depth * sin(k * i) / 12) for i in range(n)]
    else:
        incs = None
    # phase track
    phases = [0.0] * n
    ph = 0.0
    if incs is None:
        for i in range(n):
            ph += inc0
            ph -= int(ph)
            phases[i] = ph
    else:
        for i in range(n):
            ph += incs[i]
            ph -= int(ph)
            phases[i] = ph
    if wave in ("square", "pulse"):
        duty = inst.get("duty", 0.5 if wave == "square" else 0.125)
        return [(0.6 if p < duty else -0.6) * e for p, e in zip(phases, env)]
    if wave == "triangle":
        return [(4 * p - 1 if p < 0.5 else 3 - 4 * p) * e for p, e in zip(phases, env)]
    if wave == "sine":
        return [sin(two_pi * p) * e for p, e in zip(phases, env)]
    if wave == "organ":
        return [(sin(two_pi * p) + 0.5 * sin(2 * two_pi * p) + 0.25 * sin(3 * two_pi * p) + 0.12 * sin(4 * two_pi * p)) * 0.55 * e for p, e in zip(phases, env)]
    if wave == "saw":
        det = inst.get("detune", 0.0)
        if not det:
            return [(2 * p - 1) * e for p, e in zip(phases, env)]
        f2 = 1 + det
        return [((2 * p - 1) + (2 * ((p * 0 + (i * inc0 * f2)) % 1.0) - 1)) * 0.6 * e for i, (p, e) in enumerate(zip(phases, env))]
    if wave == "supersaw":
        a1, a2 = inc0 * 1.006, inc0 * 0.994
        return [((2 * p - 1) + (2 * ((i * a1) % 1.0) - 1) + (2 * ((i * a2) % 1.0) - 1)) * 0.4 * e for i, (p, e) in enumerate(zip(phases, env))]
    if wave == "fm":
        ratio, index, idecay = inst.get("fm", [2.0, 2.5, 3.0])
        mul = math.exp(-idecay / rate)
        out = [0.0] * n
        kidx = index
        mi = inc0 * ratio
        for i in range(n):
            out[i] = sin(two_pi * phases[i] + kidx * sin(two_pi * ((i * mi) % 1.0))) * env[i]
            kidx *= mul
        return out
    if wave == "noise":
        out = [0.0] * n
        v = 0.0
        prev = 1.0
        for i in range(n):
            if phases[i] < prev:
                v = rng.random() * 2 - 1
            prev = phases[i]
            out[i] = v * env[i]
        return out
    return [0.0] * n


_DRUM_CACHE = {}


def drum(kind, rate, rng):
    key = (kind, rate)
    if key in _DRUM_CACHE:
        return _DRUM_CACHE[key]
    out = []
    if kind == "k":
        n = int(0.4 * rate)
        ph = 0.0
        for i in range(n):
            t = i / rate
            f = 45 + 110 * math.exp(-t * 30)
            ph += f / rate
            out.append(math.sin(TAU * ph) * math.exp(-t * 9) * 1.0 + (rng.random() * 2 - 1) * math.exp(-t * 300) * 0.3)
    elif kind in ("s", "p"):
        n = int(0.25 * rate)
        prev = 0.0
        for i in range(n):
            t = i / rate
            nz = rng.random() * 2 - 1
            hp = nz - prev
            prev = nz
            if kind == "s":
                v = hp * 0.55 * math.exp(-t * 18) + math.sin(TAU * 185 * t) * 0.5 * math.exp(-t * 30)
            else:
                burst = 1.0 if (t % 0.011) < 0.006 and t < 0.035 else 0.0
                v = hp * (0.7 * burst + 0.5 * math.exp(-t * 25) * (t >= 0.033))
            out.append(v)
    elif kind in ("h", "o", "c"):
        decay = {"h": 0.05, "o": 0.3, "c": 1.4}[kind]
        n = int(decay * 3 * rate)
        prev = 0.0
        for i in range(n):
            t = i / rate
            nz = rng.random() * 2 - 1
            hp = nz - prev
            prev = nz
            out.append(hp * 0.35 * math.exp(-t / decay * 2.2))
    elif kind in ("t", "b"):
        base = 140 if kind == "t" else 90
        n = int(0.45 * rate)
        ph = 0.0
        for i in range(n):
            t = i / rate
            ph += (base * 0.8 + base * 0.4 * math.exp(-t * 20)) / rate
            out.append(math.sin(TAU * ph) * math.exp(-t * 7) * 0.8)
    _DRUM_CACHE[key] = out
    return out


def lowpass(buf, cutoff, rate):
    if not cutoff or cutoff >= rate / 2:
        return buf
    a = 1 - math.exp(-TAU * cutoff / rate)
    y = 0.0
    out = [0.0] * len(buf)
    for i, x in enumerate(buf):
        y += a * (x - y)
        out[i] = y
    return out


def echo(buf, delay_s, feedback, rate, mix=0.5):
    d = int(delay_s * rate)
    if d <= 0 or feedback <= 0:
        return buf
    out = list(buf)
    for i in range(d, len(out)):
        out[i] += out[i - d] * feedback
    return [buf[i] * (1 - mix) + out[i] * mix for i in range(len(buf))] if mix < 1 else out


def reverb(buf, rate, size=0.6):
    """Small Schroeder reverb (4 combs + 2 allpasses), mono."""
    scale = rate / 44100
    combs = [int(c * scale * (0.7 + size * 0.6)) for c in (1557, 1617, 1491, 1422)]
    fb = 0.72 + size * 0.2
    n = len(buf)
    acc = [0.0] * n
    for dl in combs:
        line = [0.0] * dl
        j = 0
        for i in range(n):
            y = line[j]
            line[j] = buf[i] + y * fb
            acc[i] += y
            j += 1
            if j == dl:
                j = 0
    for dl, g in ((int(225 * scale), 0.5), (int(556 * scale), 0.5)):
        line = [0.0] * dl
        j = 0
        for i in range(n):
            bo = line[j]
            x = acc[i]
            y = -x * g + bo
            line[j] = x + bo * g
            acc[i] = y
            j += 1
            if j == dl:
                j = 0
    return [v * 0.18 for v in acc]


# ============================================================ song parsing / rendering


def parse_pattern(text):
    """Returns list of (beats, [notes], velocity). Notes are midi ints, drum letters, or empty for rests."""
    events = []
    for tok in text.replace("|", " ").split():
        parts = tok.split(":")
        names = parts[0]
        beats = float(parts[1]) if len(parts) > 1 else 1.0
        vel = float(parts[2]) if len(parts) > 2 else 1.0
        notes = []
        if names.lower() not in ("r", "rest", "-"):
            for nm in names.split("+"):
                if len(nm) == 1 and nm.lower() in "kshopctb":
                    notes.append(nm.lower())
                else:
                    notes.append(note_to_midi(nm))
        events.append((beats, notes, vel))
    return events


def expand_track(entries, patterns):
    out = []
    for e in entries:
        name, times = (e.split("*") + ["1"])[:2]
        if name not in patterns:
            raise SystemExit(f"unknown pattern '{name}'")
        out.extend(parse_pattern(patterns[name]) * int(times))
    return out


def render(song, rate=44100, seed=0, progress=True):
    rng = random.Random(seed)
    bpm = float(song.get("bpm", 120))
    spb = 60.0 / bpm
    swing = float(song.get("swing", 0.0))
    patterns = song["patterns"]
    tracks = {k: expand_track(v, patterns) for k, v in song["tracks"].items()}
    total_beats = max(sum(e[0] for e in evs) for evs in tracks.values())
    if song.get("beats_per_bar"):
        bpb = song["beats_per_bar"]
        total_beats = math.ceil(total_beats / bpb - 1e-9) * bpb
    n_total = int(round(total_beats * spb * rate))
    tail = int(4.0 * rate)
    left = [0.0] * (n_total + tail)
    right = [0.0] * (n_total + tail)
    send = [0.0] * (n_total + tail)
    any_reverb = False
    for tname, events in tracks.items():
        inst = song["instruments"].get(tname)
        if inst is None:
            raise SystemExit(f"track '{tname}' has no instrument definition")
        if progress:
            print(f"  rendering {tname} ({inst.get('wave')})", file=sys.stderr)
        buf = [0.0] * (n_total + tail)
        beat = 0.0
        legato = inst.get("legato", 0.9)
        octave = inst.get("octave", 0)
        for beats, notes, vel in events:
            t = beat
            # swing delays every off-8th note
            if swing and abs((beat * 2) % 2 - 1) < 1e-6:
                t += swing * 0.5
            start = int(t * spb * rate)
            for nt in notes:
                if isinstance(nt, str):
                    smp = drum(nt, rate, rng)
                    v = vel * inst.get("drum_volumes", {}).get(nt, 1.0)
                else:
                    smp = osc_note(inst, midi_to_freq(nt + 12 * octave), max(1, int(beats * spb * rate * legato)), rate, rng, vel)
                    v = 1.0
                end = min(len(buf), start + len(smp))
                if v == 1.0:
                    buf[start:end] = [x + y for x, y in zip(buf[start:end], smp)]
                else:
                    buf[start:end] = [x + y * v for x, y in zip(buf[start:end], smp)]
            beat += beats
        if inst.get("lowpass"):
            buf = lowpass(buf, inst["lowpass"], rate)
        if inst.get("echo"):
            dl, fb = inst["echo"][:2]
            buf = echo(buf, dl * spb if dl < 4 else dl / 1000, fb, rate)
        vol = inst.get("volume", 0.3)
        pan = max(-1.0, min(1.0, inst.get("pan", 0.0)))
        gl = vol * math.cos((pan + 1) * math.pi / 4) * 1.414
        gr = vol * math.sin((pan + 1) * math.pi / 4) * 1.414
        rv = inst.get("reverb", 0.0)
        any_reverb = any_reverb or rv > 0
        left = [l + v * gl for l, v in zip(left, buf)]
        right = [r + v * gr for r, v in zip(right, buf)]
        if rv:
            k = vol * rv
            send = [x + v * k for x, v in zip(send, buf)]
    master = song.get("master", {})
    if any_reverb:
        if progress:
            print("  reverb", file=sys.stderr)
        wet = reverb(send, rate, master.get("reverb_size", 0.6))
        left = [l + w for l, w in zip(left, wet)]
        right = [r + w * 0.97 for r, w in zip(right, wet)]
    if song.get("loop", True):
        for i in range(tail):  # wrap the tail onto the start so the loop is seamless
            left[i] += left[n_total + i]
            right[i] += right[n_total + i]
        left, right = left[:n_total], right[:n_total]
    else:
        # trim silence at the end
        end = len(left)
        while end > n_total and abs(left[end - 1]) < 1e-4 and abs(right[end - 1]) < 1e-4:
            end -= 1
        left, right = left[:end], right[:end]
    peak = max(max(left), -min(left), max(right), -min(right), 1e-9)
    gain = master.get("volume", 0.85) / peak
    inter = [0.0] * (len(left) * 2)
    inter[0::2] = [x * gain for x in left]
    inter[1::2] = [x * gain for x in right]
    return inter, total_beats * spb


# ============================================================ composer

SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10], "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10], "lydian": [0, 2, 4, 6, 7, 9, 11], "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11], "pentatonic": [0, 2, 4, 7, 9], "minor_pentatonic": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
}
PROGRESSIONS = {
    "major": [[0, 4, 5, 3], [0, 5, 3, 4], [5, 3, 0, 4], [0, 3, 0, 4], [0, 3, 5, 4], [3, 4, 0, 0]],
    "minor": [[0, 5, 2, 6], [0, 3, 4, 0], [0, 6, 5, 6], [0, 5, 3, 4], [0, 3, 6, 2], [0, 0, 5, 6]],
}

STYLES = {
    "chiptune": dict(bpm=140, scale="minor", density=0.75, lead_oct=5, swing=0.0,
                     inst={"lead": {"wave": "square", "duty": 0.25, "adsr": [0.005, 0.08, 0.6, 0.05], "volume": 0.26, "pan": -0.15, "vibrato": [6, 0.12], "echo": [0.75, 0.25]},
                           "arp": {"wave": "pulse", "duty": 0.125, "adsr": [0.002, 0.05, 0.3, 0.03], "volume": 0.13, "pan": 0.3},
                           "bass": {"wave": "triangle", "adsr": [0.003, 0.05, 0.8, 0.03], "volume": 0.5, "legato": 0.8},
                           "drums": {"wave": "drums", "volume": 0.5, "drum_volumes": {"h": 0.6}}},
                     bass="octave8", arp="up16", drums="chip", melody_rhythms="busy"),
    "action": dict(bpm=150, scale="minor", density=0.8, lead_oct=5,
                   inst={"lead": {"wave": "saw", "detune": 0.008, "adsr": [0.01, 0.1, 0.7, 0.1], "volume": 0.2, "lowpass": 5000, "vibrato": [5, 0.1], "reverb": 0.15},
                         "power": {"wave": "saw", "detune": 0.01, "adsr": [0.005, 0.2, 0.6, 0.08], "volume": 0.16, "lowpass": 2200, "pan": 0.25},
                         "bass": {"wave": "saw", "adsr": [0.005, 0.1, 0.8, 0.05], "volume": 0.3, "lowpass": 900, "legato": 0.7},
                         "drums": {"wave": "drums", "volume": 0.65}},
                   bass="drive8", power="stabs", drums="rock", melody_rhythms="busy"),
    "ambient": dict(bpm=68, scale="major", density=0.35, lead_oct=5,
                    inst={"pad": {"wave": "supersaw", "adsr": [1.5, 1.0, 0.8, 2.5], "volume": 0.12, "lowpass": 1400, "reverb": 0.6, "legato": 1.0},
                          "bell": {"wave": "fm", "fm": [3.5, 3.0, 4.0], "adsr": [0.005, 0.8, 0.0, 1.2], "volume": 0.16, "pan": 0.3, "echo": [1.5, 0.35], "reverb": 0.5},
                          "bass": {"wave": "sine", "adsr": [0.5, 0.5, 0.8, 1.5], "volume": 0.35, "legato": 1.0}},
                    bass="whole", pad="pad", drums=None, melody_rhythms="sparse", melody_inst="bell"),
    "lofi": dict(bpm=78, scale="dorian", density=0.5, lead_oct=5, swing=0.33, sevenths=True,
                 inst={"keys": {"wave": "fm", "fm": [1.0, 1.6, 2.5], "adsr": [0.01, 0.6, 0.35, 0.5], "volume": 0.13, "lowpass": 3000, "reverb": 0.25, "legato": 0.95},
                       "lead": {"wave": "triangle", "adsr": [0.02, 0.2, 0.5, 0.3], "volume": 0.2, "lowpass": 2500, "vibrato": [4.5, 0.08], "echo": [0.75, 0.3], "reverb": 0.2},
                       "bass": {"wave": "sine", "adsr": [0.01, 0.2, 0.7, 0.1], "volume": 0.45, "legato": 0.85},
                       "drums": {"wave": "drums", "volume": 0.5, "lowpass": 6000, "drum_volumes": {"h": 0.5, "s": 0.7}}},
                 bass="lofi", pad="keys", drums="lofi", melody_rhythms="sparse"),
    "dark": dict(bpm=84, scale="harmonic_minor", density=0.45, lead_oct=4,
                 inst={"organ": {"wave": "organ", "adsr": [0.4, 0.5, 0.8, 1.0], "volume": 0.13, "lowpass": 1800, "reverb": 0.5, "legato": 1.0},
                       "pluck": {"wave": "pluck", "damping": 0.995, "volume": 0.3, "pan": -0.3, "echo": [0.75, 0.3], "reverb": 0.3},
                       "bass": {"wave": "triangle", "adsr": [0.05, 0.3, 0.8, 0.5], "volume": 0.4, "legato": 0.95},
                       "drums": {"wave": "drums", "volume": 0.45, "reverb": 0.3}},
                 bass="whole", pad="organ", arp="pluck8", drums="toms", melody_rhythms=None),
    "town": dict(bpm=104, scale="major", density=0.6, lead_oct=5,
                 inst={"lead": {"wave": "fm", "fm": [2.0, 1.2, 2.0], "adsr": [0.01, 0.3, 0.5, 0.2], "volume": 0.22, "vibrato": [5, 0.1], "reverb": 0.2, "pan": -0.1},
                       "pluck": {"wave": "pluck", "damping": 0.996, "volume": 0.24, "pan": 0.3, "reverb": 0.15},
                       "bass": {"wave": "triangle", "adsr": [0.005, 0.1, 0.8, 0.05], "volume": 0.4, "legato": 0.8},
                       "drums": {"wave": "drums", "volume": 0.35, "drum_volumes": {"k": 0.7, "h": 0.5}}},
                 bass="root_fifth", arp="pluck8", drums="light", melody_rhythms="normal"),
    "boss": dict(bpm=168, scale="phrygian", density=0.85, lead_oct=5,
                 inst={"lead": {"wave": "square", "duty": 0.5, "adsr": [0.005, 0.1, 0.7, 0.05], "volume": 0.22, "vibrato": [7, 0.2], "echo": [0.5, 0.2]},
                       "power": {"wave": "saw", "detune": 0.012, "adsr": [0.005, 0.15, 0.7, 0.05], "volume": 0.17, "lowpass": 2500},
                       "bass": {"wave": "saw", "adsr": [0.003, 0.08, 0.8, 0.03], "volume": 0.32, "lowpass": 800, "legato": 0.6},
                       "drums": {"wave": "drums", "volume": 0.7}},
                 bass="drive16", power="stabs", drums="double", melody_rhythms="busy"),
}
JINGLES = {
    "victory": ("major", 132, "C5:0.25 E5:0.25 G5:0.25 C6:0.75 G5:0.25 C6:1.5", "C3:1 G2:0.5 C3:1.5"),
    "gameover": ("minor", 80, "E5:0.75 D5:0.75 C5:0.75 B4:0.75 A4:2", "A2:1.5 E2:1.5 A2:2"),
    "levelup": ("major", 150, "C5:0.25 D5:0.25 E5:0.25 G5:0.25 C6:0.25 E6:0.25 G6:1", "C3:1 C3:1"),
}


def nname(m):
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return f"{names[m % 12]}{m // 12 - 1}"


def compose(style, key, scale_name, bars, seed, bpm=None):
    rng = random.Random(seed)
    if style in JINGLES:
        sc, jbpm, mel, bass = JINGLES[style]
        shift = note_to_midi(key + "4") - note_to_midi("C4")
        tr = lambda pat: " ".join(  # noqa: E731
            (nname(note_to_midi(t.split(":")[0]) + shift) + ":" + ":".join(t.split(":")[1:])) for t in pat.split())
        return {
            "bpm": bpm or jbpm, "loop": False, "master": {"volume": 0.85},
            "instruments": {"lead": {"wave": "square", "duty": 0.25, "adsr": [0.005, 0.1, 0.6, 0.3], "volume": 0.3, "vibrato": [6, 0.15], "echo": [0.5, 0.25], "reverb": 0.2},
                            "bass": {"wave": "triangle", "adsr": [0.005, 0.1, 0.8, 0.3], "volume": 0.4}},
            "patterns": {"m": tr(mel), "b": tr(bass)}, "tracks": {"lead": ["m"], "bass": ["b"]},
        }
    cfg = STYLES[style]
    scale_name = scale_name or cfg["scale"]
    scale = SCALES[scale_name]
    minorish = 3 in scale and 4 not in scale
    chord_scale = SCALES["minor"] if minorish and scale_name not in ("dorian", "phrygian", "harmonic_minor") else (scale if len(scale) == 7 else SCALES["minor" if minorish else "major"])
    root = note_to_midi(key + "3") - 12 * 0
    prog = rng.choice(PROGRESSIONS["minor" if minorish else "major"])
    bpb = 4

    def chord(deg, octave_base=root, sevenths=False):
        tones = []
        for k in (0, 2, 4) + ((6,) if sevenths else ()):
            d = deg + k
            tones.append(octave_base + chord_scale[d % 7] + 12 * (d // 7))
        return tones

    def scale_note(idx, base):
        return base + scale[idx % len(scale)] + 12 * (idx // len(scale))

    sections = []
    n_sections = max(1, bars // 4)
    plan = ["A", "A2", "B", "A"] * ((n_sections + 3) // 4)
    plan = plan[:n_sections]
    patterns = {}
    tracks = {}
    sev = cfg.get("sevenths", False)

    # --- melody motifs
    rhythm_sets = {
        "busy": [[0.5, 0.5, 0.5, 0.5, 1, 1], [1, 0.5, 0.5, 1, 1], [0.5] * 8, [0.75, 0.75, 0.5, 1, 1], [1.5, 0.5, 0.5, 0.5, 1]],
        "normal": [[1, 1, 1, 1], [1, 0.5, 0.5, 2], [1.5, 0.5, 1, 1], [2, 1, 1], [0.5, 0.5, 1, 2]],
        "sparse": [[2, 2], [3, 1], [1, 1, 2], [4], [1.5, 2.5]],
    }

    def melody_bar(motif_rng, deg, start_idx, rhythm):
        tones_pc = {(chord_scale[(deg + k) % 7]) % 12 for k in (0, 2, 4)}
        mel_base = note_to_midi(key + str(cfg["lead_oct"]))
        idx = start_idx
        toks = []
        beat = 0.0
        for dur in rhythm:
            strong = abs(beat % 2) < 1e-6
            if motif_rng.random() < 0.12 and not strong:
                toks.append(f"r:{dur}")
                beat += dur
                continue
            step = motif_rng.choice([-2, -1, -1, 0, 1, 1, 2, 3, -3])
            idx = max(-3, min(len(scale) + 2, idx + step))
            note = scale_note(idx, mel_base)
            if strong:
                for off in (0, -1, 1, -2, 2):
                    if scale_note(idx + off, mel_base) % 12 in tones_pc:
                        idx += off
                        note = scale_note(idx, mel_base)
                        break
            toks.append(f"{nname(note)}:{dur}")
            beat += dur
        return " ".join(toks), idx

    melody_inst = cfg.get("melody_inst", "lead")
    if cfg.get("melody_rhythms"):
        for sec in ("A", "A2", "B"):
            mrng = random.Random(seed * 31 + (0 if sec.startswith("A") else 7))
            rhythms = rhythm_sets[cfg["melody_rhythms"]]
            motif = [mrng.choice(rhythms) for _ in range(2)]
            bars_txt = []
            idx = 0
            for b, deg in enumerate(prog):
                rhythm = motif[b % 2]
                if sec == "A2" and b == 3:
                    rhythm = mrng.choice(rhythms)
                txt, idx = melody_bar(random.Random(seed * 101 + b + (0 if sec == "A" else 50 if sec == "A2" else 99)), deg, idx, rhythm)
                bars_txt.append(txt)
            if sec != "B":
                # resolve the phrase to the root on the last bar
                last = bars_txt[-1].split()
                dur = float(last[-1].split(":")[1])
                last[-1] = f"{nname(scale_note(0, note_to_midi(key + str(cfg['lead_oct']))))}:{dur}"
                bars_txt[-1] = " ".join(last)
            patterns[f"mel_{sec}"] = " | ".join(bars_txt)
        tracks[melody_inst] = [f"mel_{s}" for s in plan]

    # --- bass
    def bass_bar(deg, kind):
        r = chord(deg, root - 12)[0]
        f = r + 7
        o = r + 12
        return {
            "whole": f"{nname(r)}:4",
            "octave8": " ".join(f"{nname(x)}:0.5" for x in [r, o] * 4),
            "drive8": " ".join(f"{nname(r)}:0.5" for _ in range(8)),
            "drive16": " ".join(f"{nname(r if i % 4 else o)}:0.25" for i in range(16)),
            "root_fifth": f"{nname(r)}:1 {nname(f)}:1 {nname(r)}:1 {nname(f)}:1",
            "lofi": f"{nname(r)}:1.5 {nname(r)}:0.5 r:1 {nname(f)}:1",
        }[kind]

    patterns["bass"] = " | ".join(bass_bar(d, cfg["bass"]) for d in prog)
    tracks["bass"] = ["bass"] * len(plan)

    # --- pads / chords / stabs
    if cfg.get("pad"):
        pname = cfg["pad"]
        toks = []
        for d in prog:
            ch = "+".join(nname(n) for n in chord(d, root + 12, sev))
            toks.append(f"{ch}:4" if pname != "keys" else f"{ch}:1.5 {ch}:2.5")
        patterns["pad"] = " | ".join(toks)
        tracks[pname] = ["pad"] * len(plan)
    if cfg.get("power"):
        toks = []
        for d in prog:
            r = chord(d, root)[0]
            pc = f"{nname(r)}+{nname(r + 7)}+{nname(r + 12)}"
            toks.append(f"{pc}:0.75 {pc}:0.75 {pc}:0.5 r:1 {pc}:0.5 {pc}:0.5")
        patterns["power"] = " | ".join(toks)
        tracks["power"] = ["power"] * len(plan)
    if cfg.get("arp"):
        kind = cfg["arp"]
        toks = []
        for d in prog:
            ch = chord(d, root + 12)
            seq = ch + [ch[0] + 12]
            if kind == "up16":
                toks.append(" ".join(f"{nname(seq[i % 4])}:0.25" for i in range(16)))
            else:  # pluck8
                order = [0, 1, 2, 3, 2, 1, 2, 3]
                toks.append(" ".join(f"{nname(seq[i])}:0.5" for i in order))
        patterns["arp"] = " | ".join(toks)
        tracks["pluck" if kind == "pluck8" else "arp"] = ["arp"] * len(plan)

    # --- drums
    dk = cfg.get("drums")
    if dk:
        bar = {
            "chip": "k+h:0.5 h:0.5 s+h:0.5 h:0.5 k+h:0.5 k+h:0.5 s+h:0.5 h:0.5",
            "rock": "k+h:0.5 h:0.5 s+h:0.5 h:0.5 k+h:0.5 k+h:0.5 s+h:0.5 h:0.5",
            "double": "k+h:0.25 k:0.25 k+h:0.25 k:0.25 s+h:0.25 k:0.25 k+h:0.25 k:0.25 k+h:0.25 k:0.25 k+h:0.25 k:0.25 s+h:0.25 k:0.25 s+h:0.25 s:0.25",
            "lofi": "k+h:1 s+h:0.5 h:0.5 k:0.5 k+h:0.5 s+h:1",
            "light": "k+h:1 h:1 k+h:1 h:0.5 h:0.5",
            "toms": "b:1.5 b:0.5 r:1 t:0.5 t:0.5",
        }[dk]
        fill = {"rock": "k+h:0.5 h:0.5 s+h:0.5 h:0.5 s:0.25 s:0.25 t:0.25 t:0.25 b:0.5 c+k:0.5",
                "double": "s:0.25 s:0.25 s:0.25 s:0.25 t:0.25 t:0.25 t:0.25 t:0.25 b:0.25 b:0.25 b:0.25 b:0.25 c+k:1"}.get(dk, bar)
        patterns["beat"] = bar
        patterns["fill"] = fill
        patterns["crash_bar"] = "c+" + bar.split(" ", 1)[0] + " " + bar.split(" ", 1)[1] if dk in ("rock", "double") else bar
        drum_track = []
        for i, sec in enumerate(plan):
            drum_track += ["crash_bar" if i == 0 else "beat", "beat", "beat", "fill"]
        tracks["drums"] = drum_track

    instruments = {k: v for k, v in cfg["inst"].items() if k in tracks}
    return {
        "bpm": bpm or cfg["bpm"], "beats_per_bar": bpb, "loop": True, "swing": cfg.get("swing", 0.0),
        "master": {"volume": 0.85, "reverb_size": 0.6},
        "meta": {"style": style, "key": key, "scale": scale_name, "progression_degrees": prog, "seed": seed, "plan": plan},
        "instruments": instruments, "patterns": patterns, "tracks": tracks,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="compose + render")
    g.add_argument("--style", default="chiptune", choices=list(STYLES) + list(JINGLES))
    g.add_argument("--key", default="A", help="C, D#, Bb ...")
    g.add_argument("--scale", default=None, choices=list(SCALES))
    g.add_argument("--bars", type=int, default=16, help="multiple of 4")
    g.add_argument("--bpm", type=float, default=None)
    g.add_argument("--seed", type=int, default=None)
    g.add_argument("--out", required=True)
    g.add_argument("--save-json", default=None)
    g.add_argument("--rate", type=int, default=32000, help="32000 is plenty for game music; 22050 renders faster")
    r = sub.add_parser("render", help="render a song JSON")
    r.add_argument("song")
    r.add_argument("--out", required=True)
    r.add_argument("--rate", type=int, default=32000)
    r.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    if a.cmd == "generate":
        seed = a.seed if a.seed is not None else random.randrange(1 << 20)
        song = compose(a.style, a.key.upper() if len(a.key) == 1 else a.key[0].upper() + a.key[1:], a.scale, max(4, a.bars), seed, a.bpm)
        if a.save_json:
            p = out_path(a.save_json)
            with open(p, "w") as f:
                json.dump(song, f, indent=1)
            print(f"saved composition {p}", file=sys.stderr)
    else:
        with open(a.song) as f:
            song = json.load(f)
        seed = a.seed
    samples, seconds = render(song, a.rate, seed)
    path = save_audio(out_path(a.out), samples, a.rate, channels=2, quality=5)
    report(files=[path], seconds=round(seconds, 2), loop=song.get("loop", True), bpm=song.get("bpm"), seed=seed,
           hint="For looping in Godot: select the file > Import dock > Loop (OGG/MP3) or Loop Mode Forward (WAV) > Reimport; or in code: stream.loop = true")


if __name__ == "__main__":
    main()
