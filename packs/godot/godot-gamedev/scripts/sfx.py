#!/usr/bin/env python3
"""Retro sound-effect generator (a port of the classic sfxr synth). No dependencies.

Examples:
  sfx.py coin --out assets/audio/coin.wav
  sfx.py jump --seed 4 --variations 3 --out assets/audio/jump.wav   # jump_1.wav .. jump_3.wav
  sfx.py explosion --out res://assets/audio/boom.ogg                # ogg needs ffmpeg
  sfx.py laser --params '{"base_freq": 0.7, "env_decay": 0.2}' --out laser.wav
  sfx.py custom --params '{"wave": "noise", "base_freq": 0.2, "freq_ramp": -0.2}' --out x.wav
Presets: coin, jump, laser, explosion, powerup, hit, hurt, blip, select, random, custom
"""
import argparse
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import normalize, out_path, report, save_audio  # noqa: E402

WAVES = {"square": 0, "saw": 1, "sawtooth": 1, "sine": 2, "noise": 3}

DEFAULTS = dict(
    wave=0, base_freq=0.3, freq_limit=0.0, freq_ramp=0.0, freq_dramp=0.0, duty=0.0, duty_ramp=0.0,
    vib_strength=0.0, vib_speed=0.0, env_attack=0.0, env_sustain=0.3, env_punch=0.0, env_decay=0.4,
    lpf_freq=1.0, lpf_ramp=0.0, lpf_resonance=0.0, hpf_freq=0.0, hpf_ramp=0.0,
    pha_offset=0.0, pha_ramp=0.0, repeat_speed=0.0, arp_speed=0.0, arp_mod=0.0, volume=0.5,
)


def preset(name: str, rng: random.Random) -> dict:
    p = dict(DEFAULTS)
    frnd = lambda r: rng.random() * r  # noqa: E731
    rnd = lambda n: rng.randint(0, n)  # noqa: E731
    if name == "coin":
        p.update(base_freq=0.4 + frnd(0.5), env_sustain=frnd(0.1), env_decay=0.1 + frnd(0.4), env_punch=0.3 + frnd(0.3))
        if rnd(1):
            p.update(arp_speed=0.5 + frnd(0.2), arp_mod=0.2 + frnd(0.4))
    elif name == "laser":
        p["wave"] = rnd(2)
        if p["wave"] == 2 and rnd(1):
            p["wave"] = rnd(1)
        p["base_freq"] = 0.5 + frnd(0.5)
        p["freq_limit"] = max(0.2, p["base_freq"] - 0.2 - frnd(0.6))
        p["freq_ramp"] = -0.15 - frnd(0.2)
        if rnd(2) == 0:
            p.update(base_freq=0.3 + frnd(0.6), freq_limit=frnd(0.1), freq_ramp=-0.35 - frnd(0.3))
        if rnd(1):
            p.update(duty=frnd(0.5), duty_ramp=frnd(0.2))
        else:
            p.update(duty=0.4 + frnd(0.5), duty_ramp=-frnd(0.7))
        p.update(env_sustain=0.1 + frnd(0.2), env_decay=frnd(0.4))
        if rnd(1):
            p["env_punch"] = frnd(0.3)
        if rnd(2) == 0:
            p.update(pha_offset=frnd(0.2), pha_ramp=-frnd(0.2))
        if rnd(1):
            p["hpf_freq"] = frnd(0.3)
    elif name == "explosion":
        p["wave"] = 3
        if rnd(1):
            p.update(base_freq=0.1 + frnd(0.4), freq_ramp=-0.1 + frnd(0.4))
        else:
            p.update(base_freq=0.2 + frnd(0.7), freq_ramp=-0.2 - frnd(0.2))
        p["base_freq"] *= p["base_freq"]
        if rnd(4) == 0:
            p["freq_ramp"] = 0.0
        if rnd(2) == 0:
            p["repeat_speed"] = 0.3 + frnd(0.5)
        p.update(env_sustain=0.1 + frnd(0.3), env_decay=frnd(0.5))
        if rnd(1) == 0:
            p.update(pha_offset=-0.3 + frnd(0.9), pha_ramp=-frnd(0.3))
        p["env_punch"] = 0.2 + frnd(0.6)
        if rnd(1):
            p.update(vib_strength=frnd(0.7), vib_speed=frnd(0.6))
        if rnd(2) == 0:
            p.update(arp_speed=0.6 + frnd(0.3), arp_mod=0.8 - frnd(1.6))
    elif name == "powerup":
        if rnd(1):
            p["wave"] = 1
        else:
            p["duty"] = frnd(0.6)
        if rnd(1):
            p.update(base_freq=0.2 + frnd(0.3), freq_ramp=0.1 + frnd(0.4), repeat_speed=0.4 + frnd(0.4))
        else:
            p.update(base_freq=0.2 + frnd(0.3), freq_ramp=0.05 + frnd(0.2))
            if rnd(1):
                p.update(vib_strength=frnd(0.7), vib_speed=frnd(0.6))
        p.update(env_sustain=frnd(0.4), env_decay=0.1 + frnd(0.4))
    elif name in ("hit", "hurt"):
        p["wave"] = rnd(2)
        if p["wave"] == 2:
            p["wave"] = 3
        if p["wave"] == 0:
            p["duty"] = frnd(0.6)
        p.update(base_freq=0.2 + frnd(0.6), freq_ramp=-0.3 - frnd(0.4), env_sustain=frnd(0.1), env_decay=0.1 + frnd(0.2))
        if rnd(1):
            p["hpf_freq"] = frnd(0.3)
        if name == "hurt":
            p.update(base_freq=p["base_freq"] * 0.7, env_decay=p["env_decay"] + 0.1)
    elif name == "jump":
        p.update(wave=0, duty=frnd(0.6), base_freq=0.3 + frnd(0.3), freq_ramp=0.1 + frnd(0.2), env_sustain=0.1 + frnd(0.3), env_decay=0.1 + frnd(0.2))
        if rnd(1):
            p["hpf_freq"] = frnd(0.3)
        if rnd(1):
            p["lpf_freq"] = 1.0 - frnd(0.6)
    elif name in ("blip", "select"):
        p["wave"] = rnd(1)
        if p["wave"] == 0:
            p["duty"] = frnd(0.6)
        p.update(base_freq=0.2 + frnd(0.4), env_sustain=0.1 + frnd(0.1), env_decay=frnd(0.2), hpf_freq=0.1)
        if name == "select":
            p.update(env_sustain=0.05, env_decay=0.08)
    elif name == "random":
        p.update(
            wave=rnd(3), base_freq=(frnd(2) - 1) ** 2 if rnd(1) else frnd(1) ** 3 + 0.5,
            freq_ramp=(frnd(2) - 1) ** 5, freq_dramp=(frnd(2) - 1) ** 3, duty=frnd(2) - 1, duty_ramp=(frnd(2) - 1) ** 3,
            vib_strength=(frnd(2) - 1) ** 3, vib_speed=frnd(2) - 1, env_attack=(frnd(2) - 1) ** 3,
            env_sustain=(frnd(2) - 1) ** 2, env_decay=frnd(2) - 1, env_punch=frnd(0.8) ** 2,
            lpf_resonance=frnd(2) - 1, lpf_freq=1 - frnd(1) ** 3, lpf_ramp=(frnd(2) - 1) ** 3,
            hpf_freq=frnd(1) ** 5, hpf_ramp=(frnd(2) - 1) ** 5, pha_offset=(frnd(2) - 1) ** 3,
            pha_ramp=(frnd(2) - 1) ** 3, repeat_speed=frnd(2) - 1, arp_speed=frnd(2) - 1, arp_mod=frnd(2) - 1,
        )
        p["base_freq"] = min(max(p["base_freq"], 0.05), 1.0)
        if p["env_attack"] + p["env_sustain"] + p["env_decay"] < 0.2:
            p["env_sustain"] += 0.2 + frnd(0.3)
            p["env_decay"] += 0.2 + frnd(0.3)
        for k in ("env_attack", "env_sustain", "env_decay"):
            p[k] = abs(p[k])
    elif name != "custom":
        sys.exit(f"unknown preset {name}")
    return p


def synth(p: dict, rng: random.Random, max_seconds: float = 4.0, rate: int = 44100):
    """sfxr synthesis at 44.1 kHz with 8x supersampling. Returns list of floats."""
    wave_type = p["wave"] if isinstance(p["wave"], int) else WAVES[str(p["wave"])]
    st = {}

    def reset(restart: bool):
        if not restart:
            st["phase"] = 0
        st["fperiod"] = 100.0 / (p["base_freq"] ** 2 + 0.001)
        st["period"] = int(st["fperiod"])
        st["fmaxperiod"] = 100.0 / (p["freq_limit"] ** 2 + 0.001)
        st["fslide"] = 1.0 - p["freq_ramp"] ** 3 * 0.01
        st["fdslide"] = -(p["freq_dramp"] ** 3) * 0.000001
        st["square_duty"] = 0.5 - p["duty"] * 0.5
        st["square_slide"] = -p["duty_ramp"] * 0.00005
        st["arp_mod"] = 1.0 - p["arp_mod"] ** 2 * 0.9 if p["arp_mod"] >= 0 else 1.0 + p["arp_mod"] ** 2 * 10.0
        st["arp_time"] = 0
        st["arp_limit"] = 0 if p["arp_speed"] == 1.0 else int((1.0 - p["arp_speed"]) ** 2 * 20000 + 32)
        if not restart:
            st["fltp"] = st["fltdp"] = st["fltphp"] = 0.0
            st["fltw"] = p["lpf_freq"] ** 3 * 0.1
            st["fltw_d"] = 1.0 + p["lpf_ramp"] * 0.0001
            st["fltdmp"] = min(0.8, 5.0 / (1.0 + p["lpf_resonance"] ** 2 * 20.0) * (0.01 + st["fltw"]))
            st["flthp"] = p["hpf_freq"] ** 2 * 0.1
            st["flthp_d"] = 1.0 + p["hpf_ramp"] * 0.0003
            st["vib_phase"] = 0.0
            st["vib_speed"] = p["vib_speed"] ** 2 * 0.01
            st["vib_amp"] = p["vib_strength"] * 0.5
            st["env_vol"] = 0.0
            st["env_stage"] = 0
            st["env_time"] = 0
            st["env_length"] = [int(p["env_attack"] ** 2 * 100000), int(p["env_sustain"] ** 2 * 100000), int(p["env_decay"] ** 2 * 100000)]
            fphase = p["pha_offset"] ** 2 * 1020.0
            st["fphase"] = -fphase if p["pha_offset"] < 0 else fphase
            fd = p["pha_ramp"] ** 2
            st["fdphase"] = -fd if p["pha_ramp"] < 0 else fd
            st["iphase"] = abs(int(st["fphase"]))
            st["ipp"] = 0
            st["phaser"] = [0.0] * 1024
            st["noise"] = [rng.random() * 2 - 1 for _ in range(32)]
            st["rep_time"] = 0
            st["rep_limit"] = 0 if p["repeat_speed"] == 0 else int((1.0 - p["repeat_speed"]) ** 2 * 20000 + 32)

    reset(False)
    out = []
    playing = True
    max_samples = int(max_seconds * rate)
    while playing and len(out) < max_samples:
        st["rep_time"] += 1
        if st["rep_limit"] and st["rep_time"] >= st["rep_limit"]:
            st["rep_time"] = 0
            reset(True)
        st["arp_time"] += 1
        if st["arp_limit"] and st["arp_time"] >= st["arp_limit"]:
            st["arp_limit"] = 0
            st["fperiod"] *= st["arp_mod"]
        st["fslide"] += st["fdslide"]
        st["fperiod"] *= st["fslide"]
        if st["fperiod"] > st["fmaxperiod"]:
            st["fperiod"] = st["fmaxperiod"]
            if p["freq_limit"] > 0:
                playing = False
        rfperiod = st["fperiod"]
        if st["vib_amp"] > 0:
            st["vib_phase"] += st["vib_speed"]
            rfperiod = st["fperiod"] * (1.0 + math.sin(st["vib_phase"]) * st["vib_amp"])
        period = max(8, int(rfperiod))
        st["square_duty"] = min(0.5, max(0.0, st["square_duty"] + st["square_slide"]))
        st["env_time"] += 1
        if st["env_time"] > st["env_length"][st["env_stage"]]:
            st["env_time"] = 0
            st["env_stage"] += 1
            if st["env_stage"] == 3:
                break
        el = st["env_length"]
        stage = st["env_stage"]
        if stage == 0:
            env = st["env_time"] / el[0] if el[0] else 1.0
        elif stage == 1:
            env = 1.0 + (1.0 - (st["env_time"] / el[1] if el[1] else 1.0)) * 2.0 * p["env_punch"]
        else:
            env = 1.0 - (st["env_time"] / el[2] if el[2] else 1.0)
        st["fphase"] += st["fdphase"]
        iphase = min(1023, abs(int(st["fphase"])))
        if st["flthp_d"] != 0:
            st["flthp"] = min(0.1, max(0.00001, st["flthp"] * st["flthp_d"]))
        ssample = 0.0
        for _ in range(8):
            st["phase"] += 1
            if st["phase"] >= period:
                st["phase"] %= period
                if wave_type == 3:
                    st["noise"] = [rng.random() * 2 - 1 for _ in range(32)]
            fp = st["phase"] / period
            if wave_type == 0:
                sample = 0.5 if fp < st["square_duty"] else -0.5
            elif wave_type == 1:
                sample = 1.0 - fp * 2
            elif wave_type == 2:
                sample = math.sin(fp * 2 * math.pi)
            else:
                sample = st["noise"][st["phase"] * 32 // period]
            pp = st["fltp"]
            st["fltw"] = min(0.1, max(0.0, st["fltw"] * st["fltw_d"]))
            if p["lpf_freq"] != 1.0:
                st["fltdp"] += (sample - st["fltp"]) * st["fltw"]
                st["fltdp"] -= st["fltdp"] * st["fltdmp"]
            else:
                st["fltp"] = sample
                st["fltdp"] = 0.0
            st["fltp"] += st["fltdp"]
            st["fltphp"] += st["fltp"] - pp
            st["fltphp"] -= st["fltphp"] * st["flthp"]
            sample = st["fltphp"]
            ph = st["phaser"]
            ph[st["ipp"] & 1023] = sample
            sample += ph[(st["ipp"] - iphase + 1024) & 1023]
            st["ipp"] = (st["ipp"] + 1) & 1023
            ssample += sample * env
        ssample = ssample / 8 * 0.05 * 2.0 * p["volume"] * 4.0
        out.append(max(-1.0, min(1.0, ssample)))
    # 5 ms fade-out to avoid clicks
    fade = min(len(out), 220)
    for i in range(fade):
        out[-1 - i] *= i / fade
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("preset", help="coin|jump|laser|explosion|powerup|hit|hurt|blip|select|random|custom")
    ap.add_argument("--out", required=True, help="Output .wav/.ogg (res:// paths allowed)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--variations", type=int, default=1, help="Write N variants: name_1.wav ...")
    ap.add_argument("--params", default="{}", help='JSON overrides, e.g. {"base_freq":0.6,"wave":"saw"}')
    ap.add_argument("--volume", type=float, default=None, help="Synth volume 0..1 (default 0.5)")
    ap.add_argument("--peak", type=float, default=0.8, help="Normalize to this peak (0 = off)")
    a = ap.parse_args()
    overrides = json.loads(a.params)
    files = []
    base, ext = os.path.splitext(out_path(a.out))
    for i in range(a.variations):
        seed = (a.seed if a.seed is not None else random.randrange(1 << 30)) + i
        rng = random.Random(seed)
        p = preset(a.preset, rng)
        p.update(overrides)
        if a.volume is not None:
            p["volume"] = a.volume
        samples = synth(p, rng)
        if a.peak > 0:
            samples = normalize(samples, a.peak)
        path = f"{base}_{i + 1}{ext}" if a.variations > 1 else base + ext
        files.append(save_audio(path, samples))
        print(f"seed {seed}: {len(samples) / 44100:.2f}s", file=sys.stderr)
    report(files=files, preset=a.preset, seed=a.seed)


if __name__ == "__main__":
    main()
