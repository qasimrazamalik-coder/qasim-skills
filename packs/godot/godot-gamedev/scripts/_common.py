"""Shared helpers for the asset scripts. Pure standard library (Python 3.9+)."""
from __future__ import annotations

import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import wave
import zlib

USER_AGENT = "godot-agent-kit/0.1 (+https://github.com/godot-agent-kit)"


# ------------------------------------------------------------------ paths

def find_project_root(start: str) -> str | None:
    d = os.path.abspath(start)
    while True:
        if os.path.isfile(os.path.join(d, "project.godot")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def out_path(p: str) -> str:
    """Accepts res:// paths (resolved against the project in cwd) or normal paths. Creates parent dirs."""
    if p.startswith("res://"):
        root = find_project_root(os.getcwd())
        if not root:
            sys.exit("res:// path given but no project.godot found above the current directory")
        p = os.path.join(root, p[len("res://"):])
    p = os.path.abspath(p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def res_path(abs_path: str) -> str | None:
    root = find_project_root(os.path.dirname(abs_path))
    if not root:
        return None
    rel = os.path.relpath(abs_path, root).replace(os.sep, "/")
    return "res://" + rel


def report(**kw):
    """Machine-readable result line plus the paths, printed for the agent."""
    for k, v in kw.items():
        if k == "files":
            for f in v:
                r = res_path(f)
                print(f"wrote {f}" + (f"  ({r})" if r else ""))
    print(json.dumps(kw, default=str))


# ------------------------------------------------------------------ PNG

def write_png(path: str, width: int, height: int, rgba: bytes | bytearray) -> None:
    """rgba: width*height*4 bytes."""
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(tag: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def read_png(path: str):
    """Returns (width, height, bytearray RGBA). Supports 8-bit gray/RGB/RGBA/palette, non-interlaced."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos = 8
    idat = bytearray()
    palette = None
    trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break
    if depth != 8 or interlace:
        raise ValueError("only 8-bit non-interlaced PNGs are supported")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * channels
    out = bytearray(w * h * 4)
    prev = bytearray(stride)
    i = 0
    for y in range(h):
        ft = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - channels] if x >= channels else 0
            b = prev[x]
            c = prev[x - channels] if x >= channels else 0
            if ft == 1:
                line[x] = (line[x] + a) & 255
            elif ft == 2:
                line[x] = (line[x] + b) & 255
            elif ft == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        for x in range(w):
            o = (y * w + x) * 4
            if ctype == 6:
                out[o:o + 4] = line[x * 4:x * 4 + 4]
            elif ctype == 2:
                out[o:o + 3] = line[x * 3:x * 3 + 3]
                out[o + 3] = 255
            elif ctype == 0:
                v = line[x]
                out[o:o + 4] = bytes((v, v, v, 255))
            elif ctype == 4:
                v = line[x * 2]
                out[o:o + 4] = bytes((v, v, v, line[x * 2 + 1]))
            elif ctype == 3:
                idx = line[x]
                out[o:o + 3] = palette[idx * 3:idx * 3 + 3]
                out[o + 3] = trns[idx] if trns and idx < len(trns) else 255
        prev = line
    return w, h, out


class Canvas:
    """Simple RGBA pixel canvas."""

    def __init__(self, w: int, h: int, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        self.px = bytearray(bytes(fill) * (w * h))

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = (y * self.w + x) * 4
            return tuple(self.px[o:o + 4])
        return (0, 0, 0, 0)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = (y * self.w + x) * 4
            if len(c) == 3:
                c = (*c, 255)
            if c[3] == 255 or c[3] == 0:  # opaque write, or erase
                self.px[o:o + 4] = bytes(c)
            else:
                # alpha blend over existing
                a = c[3] / 255.0
                d = self.px[o:o + 4]
                da = d[3] / 255.0
                oa = a + da * (1 - a)
                if oa <= 0:
                    self.px[o:o + 4] = b"\x00\x00\x00\x00"
                    return
                for i in range(3):
                    self.px[o + i] = int((c[i] * a + d[i] * da * (1 - a)) / oa)
                self.px[o + 3] = int(oa * 255)

    def rect(self, x0, y0, w, h, c):
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                self.set(x, y, c)

    def blit(self, other: "Canvas", ox: int, oy: int):
        for y in range(other.h):
            for x in range(other.w):
                c = other.get(x, y)
                if c[3]:
                    self.set(ox + x, oy + y, c)

    def scaled(self, k: int) -> "Canvas":
        if k == 1:
            return self
        out = Canvas(self.w * k, self.h * k)
        for y in range(self.h):
            for x in range(self.w):
                c = self.get(x, y)
                if c[3]:
                    for yy in range(k):
                        o = ((y * k + yy) * out.w + x * k) * 4
                        out.px[o:o + 4 * k] = bytes(c) * k
        return out

    def save(self, path: str):
        write_png(path, self.w, self.h, self.px)

    @staticmethod
    def load(path: str) -> "Canvas":
        w, h, px = read_png(path)
        c = Canvas(w, h)
        c.px = px
        return c


def hex_color(s: str, alpha: int = 255):
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    a = int(s[6:8], 16) if len(s) == 8 else alpha
    return (r, g, b, a)


def shade(c, f: float):
    """f < 1 darker, > 1 lighter."""
    if f >= 1:
        return tuple(int(v + (255 - v) * (f - 1)) for v in c[:3]) + (c[3] if len(c) > 3 else 255,)
    return tuple(int(v * f) for v in c[:3]) + (c[3] if len(c) > 3 else 255,)


def hsv(h: float, s: float, v: float, a: int = 255):
    h = h % 1.0
    i = int(h * 6)
    f = h * 6 - i
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i % 6]
    return (int(r * 255), int(g * 255), int(b * 255), a)


# ------------------------------------------------------------------ audio

SAMPLE_RATE = 44100


def write_wav(path: str, samples, rate: int = SAMPLE_RATE, channels: int = 1) -> None:
    """samples: floats in [-1, 1]; interleaved if channels == 2."""
    import array
    pcm = array.array("h", [int((-1.0 if v < -1.0 else (1.0 if v > 1.0 else v)) * 32767) for v in samples])
    if sys.byteorder == "big":
        pcm.byteswap()
    with wave.open(path, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def save_audio(path: str, samples, rate: int = SAMPLE_RATE, channels: int = 1, quality: int = 6) -> str:
    """Writes .wav directly; .ogg/.mp3 via ffmpeg (falls back to .wav if ffmpeg is missing)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".wav":
        write_wav(path, samples, rate, channels)
        return path
    ff = shutil.which("ffmpeg")
    if not ff:
        alt = os.path.splitext(path)[0] + ".wav"
        print(f"ffmpeg not found: writing {alt} instead of {ext}", file=sys.stderr)
        write_wav(alt, samples, rate, channels)
        return alt
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "tmp.wav")
        write_wav(tmp, samples, rate, channels)
        convert_audio(tmp, path, quality)
    return path


def convert_audio(src: str, dst: str, quality: int = 6) -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg is required to convert audio formats")
    ext = os.path.splitext(dst)[1].lower()
    codec = {".ogg": ["-c:a", "libvorbis", "-q:a", str(quality)], ".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".wav": ["-c:a", "pcm_s16le"]}.get(ext, [])
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src, *codec, dst], check=True)
    return dst


def normalize(samples, peak: float = 0.89):
    m = max((abs(s) for s in samples), default=0.0)
    if m <= 1e-9:
        return samples
    k = peak / m
    return [s * k for s in samples]


NOTE_INDEX = {"C": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3, "E": 4, "F": 5, "F#": 6, "GB": 6, "G": 7, "G#": 8, "AB": 8, "A": 9, "A#": 10, "BB": 10, "B": 11}


def note_to_midi(n: str) -> int:
    n = n.strip().upper()
    i = 2 if len(n) > 2 and n[1] in "#B" and not n[1:].lstrip("-").isdigit() else 1
    name, octave = n[:i], int(n[i:])
    return NOTE_INDEX[name] + (octave + 1) * 12


def midi_to_freq(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12.0)


# ------------------------------------------------------------------ http

def http_get(url: str, headers: dict | None = None, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def http_json(url: str, headers: dict | None = None, body=None, method: str | None = None, timeout: int = 120):
    data = None
    h = {"User-Agent": USER_AGENT, **(headers or {})}
    if body is not None:
        data = json.dumps(body).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            ctype = r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:2000]
        raise RuntimeError(f"HTTP {e.code} from {url}: {msg}") from None
    if "json" in ctype or raw[:1] in (b"{", b"["):
        return json.loads(raw)
    return raw


def download(url: str, dest: str, headers: dict | None = None) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    return dest
