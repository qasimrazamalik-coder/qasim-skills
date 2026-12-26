#!/usr/bin/env python3
"""Paid AI asset generation adapters (images, sound effects, music, voice, 3D models). No dependencies.

API keys come from environment variables; nothing is sent anywhere unless you run a command.
  OPENAI_API_KEY        images (gpt-image-1), voice (gpt-4o-mini-tts)
  GEMINI_API_KEY        images (gemini image models)
  REPLICATE_API_TOKEN   images (flux etc.), music (musicgen), any Replicate model
  ELEVENLABS_API_KEY    sound effects, music, voice
  MESHY_API_KEY         text/image -> 3D model (GLB)

Examples:
  ai.py image --provider openai --prompt "pixel art knight, side view, idle pose" --transparent \\
        --pixelate 32 --palette sweetie16 --out assets/art/knight.png
  ai.py image --provider replicate --model black-forest-labs/flux-schnell --prompt "..." --out bg.png
  ai.py sfx --prompt "sword clashing against shield, metallic" --duration 1.2 --out assets/audio/clash.ogg
  ai.py music --provider elevenlabs --prompt "upbeat 8-bit adventure loop, 120 bpm" --seconds 60 --out theme.ogg
  ai.py voice --provider openai --text "You shall not pass!" --voice onyx --out assets/audio/vo_guard.ogg
  ai.py model3d --prompt "low poly wooden treasure chest" --out assets/models/chest.glb [--refine]
  ai.py model3d --image concept.png --out assets/models/hero.glb

Post-processing for sprites (works on any PNG, also standalone: ai.py sprite-fix in.png --out ...):
  --remove-bg      flood-fill the background from the corners to transparent
  --trim           crop to the visible pixels
  --pixelate N     downscale to N px wide (nearest) for crisp pixel art
  --palette NAME   snap colors to pico8 | sweetie16 | endesga16
"""
import argparse
import base64
import json
import os
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import Canvas, convert_audio, download, hex_color, http_get, http_json, out_path, report  # noqa: E402


def key(name):
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f"Set {name} in the environment to use this provider.")
    return v


# ------------------------------------------------------------------ images

def image_openai(prompt, size, transparent, model):
    body = {"model": model or "gpt-image-1", "prompt": prompt, "size": size, "n": 1, "output_format": "png"}
    if transparent:
        body["background"] = "transparent"
    r = http_json("https://api.openai.com/v1/images/generations", {"Authorization": f"Bearer {key('OPENAI_API_KEY')}"}, body, timeout=300)
    d = r["data"][0]
    return base64.b64decode(d["b64_json"]) if d.get("b64_json") else http_get(d["url"])


def image_gemini(prompt, size, transparent, model):
    model = model or "gemini-2.5-flash-image"
    text = prompt + (" Isolated on a plain flat solid background." if transparent else "")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r = http_json(url, {"x-goog-api-key": key("GEMINI_API_KEY")}, {"contents": [{"parts": [{"text": text}]}]}, timeout=300)
    for part in r["candidates"][0]["content"]["parts"]:
        inline = part.get("inlineData") or part.get("inline_data")
        if inline:
            return base64.b64decode(inline["data"])
    raise SystemExit(f"Gemini returned no image: {json.dumps(r)[:500]}")


def replicate_run(model, inputs, timeout=600):
    tok = key("REPLICATE_API_TOKEN")
    h = {"Authorization": f"Bearer {tok}", "Prefer": "wait"}
    if ":" in model:  # owner/name:version
        r = http_json("https://api.replicate.com/v1/predictions", h, {"version": model.split(":", 1)[1], "input": inputs}, timeout=timeout)
    else:
        r = http_json(f"https://api.replicate.com/v1/models/{model}/predictions", h, {"input": inputs}, timeout=timeout)
    t0 = time.time()
    while r.get("status") not in ("succeeded", "failed", "canceled"):
        if time.time() - t0 > timeout:
            raise SystemExit("Replicate prediction timed out")
        time.sleep(2)
        r = http_json(r["urls"]["get"], {"Authorization": f"Bearer {tok}"})
    if r["status"] != "succeeded":
        raise SystemExit(f"Replicate failed: {r.get('error')}")
    out = r["output"]
    return out[0] if isinstance(out, list) else out


def image_replicate(prompt, size, transparent, model):
    w, h = (int(x) for x in size.split("x"))
    ar = "1:1" if w == h else ("16:9" if w > h else "9:16")
    url = replicate_run(model or "black-forest-labs/flux-schnell", {"prompt": prompt, "aspect_ratio": ar, "output_format": "png"})
    return http_get(url)


# ------------------------------------------------------------------ sprite post-processing

PALETTES = {
    "pico8": ["#000000", "#1d2b53", "#7e2553", "#008751", "#ab5236", "#5f574f", "#c2c3c7", "#fff1e8", "#ff004d", "#ffa300", "#ffec27", "#00e436", "#29adff", "#83769c", "#ff77a8", "#ffccaa"],
    "sweetie16": ["#1a1c2c", "#5d275d", "#b13e53", "#ef7d57", "#ffcd75", "#a7f070", "#38b764", "#257179", "#29366f", "#3b5dc9", "#41a6f6", "#73eff7", "#f4f4f4", "#94b0c2", "#566c86", "#333c57"],
    "endesga16": ["#e4a672", "#b86f50", "#743f39", "#3f2832", "#9e2835", "#e53b44", "#fb922b", "#ffe762", "#63c64d", "#327345", "#193d3f", "#4f6781", "#afbfd2", "#ffffff", "#2ce8f4", "#0484d1"],
}


def remove_bg(c: Canvas, tol=40):
    from collections import deque
    seen = bytearray(c.w * c.h)
    q = deque()
    for x, y in ((0, 0), (c.w - 1, 0), (0, c.h - 1), (c.w - 1, c.h - 1)):
        q.append((x, y, c.get(x, y)))
    while q:
        x, y, ref = q.popleft()
        if not (0 <= x < c.w and 0 <= y < c.h) or seen[y * c.w + x]:
            continue
        px = c.get(x, y)
        if px[3] and sum(abs(px[i] - ref[i]) for i in range(3)) > tol:
            continue
        seen[y * c.w + x] = 1
        c.set(x, y, (0, 0, 0, 0))
        q.extend(((x + 1, y, ref), (x - 1, y, ref), (x, y + 1, ref), (x, y - 1, ref)))
    return c


def trim(c: Canvas):
    xs = [x for y in range(c.h) for x in range(c.w) if c.get(x, y)[3]]
    ys = [y for y in range(c.h) for x in range(c.w) if c.get(x, y)[3]]
    if not xs:
        return c
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    out = Canvas(x1 - x0 + 1, y1 - y0 + 1)
    for y in range(out.h):
        for x in range(out.w):
            out.set(x, y, c.get(x0 + x, y0 + y))
    return out


def pixelate(c: Canvas, width):
    k = c.w / width
    h = max(1, round(c.h / k))
    out = Canvas(width, h)
    for y in range(h):
        for x in range(width):
            # majority-alpha box sample
            acc = [0, 0, 0, 0]
            n = 0
            for sy in range(int(y * k), min(c.h, int((y + 1) * k))):
                for sx in range(int(x * k), min(c.w, int((x + 1) * k))):
                    p = c.get(sx, sy)
                    if p[3] > 127:
                        acc[0] += p[0]
                        acc[1] += p[1]
                        acc[2] += p[2]
                        n += 1
                    acc[3] += 1
            if n * 2 >= acc[3] and n:
                out.set(x, y, (acc[0] // n, acc[1] // n, acc[2] // n, 255))
    return out


def quantize(c: Canvas, name):
    pal = [hex_color(h) for h in PALETTES[name]]
    for y in range(c.h):
        for x in range(c.w):
            p = c.get(x, y)
            if p[3]:
                best = min(pal, key=lambda q: (q[0] - p[0]) ** 2 * 3 + (q[1] - p[1]) ** 2 * 4 + (q[2] - p[2]) ** 2 * 2)
                c.set(x, y, best[:3] + (255,))
    return c


def postprocess(path, a):
    if not (a.remove_bg or a.trim or a.pixelate or a.palette):
        return path
    c = Canvas.load(path)
    if a.remove_bg:
        c = remove_bg(c)
    if a.trim:
        c = trim(c)
    if a.pixelate:
        c = pixelate(c, a.pixelate)
    if a.palette:
        c = quantize(c, a.palette)
    c.save(path)
    return path


def ensure_png(raw: bytes, path: str):
    """Writes bytes; converts JPEG/WebP to PNG via ffmpeg when needed."""
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        with open(path, "wb") as f:
            f.write(raw)
        return path
    ff = shutil.which("ffmpeg")
    if not ff:
        raise SystemExit("Provider returned a non-PNG image and ffmpeg is not installed to convert it.")
    with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as t:
        t.write(raw)
    import subprocess
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", t.name, path], check=True)
    os.unlink(t.name)
    return path


def cmd_image(a):
    fn = {"openai": image_openai, "gemini": image_gemini, "replicate": image_replicate}[a.provider]
    raw = fn(a.prompt, a.size, a.transparent, a.model)
    path = ensure_png(raw, out_path(a.out))
    if a.transparent and a.provider != "openai" and not a.remove_bg:
        a.remove_bg = True
    postprocess(path, a)
    report(files=[path], provider=a.provider, note="AI-generated: check the provider's terms for commercial use")


def cmd_sprite_fix(a):
    path = out_path(a.out)
    shutil.copyfile(a.input, path)
    postprocess(path, a)
    report(files=[path])


# ------------------------------------------------------------------ audio

def save_bytes_audio(raw: bytes, out: str, src_ext: str):
    path = out_path(out)
    if path.lower().endswith(src_ext):
        with open(path, "wb") as f:
            f.write(raw)
        return path
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "in" + src_ext)
        with open(tmp, "wb") as f:
            f.write(raw)
        convert_audio(tmp, path)
    return path


def cmd_sfx(a):
    body = {"text": a.prompt, "prompt_influence": a.influence}
    if a.duration:
        body["duration_seconds"] = a.duration
    raw = http_json("https://api.elevenlabs.io/v1/sound-generation", {"xi-api-key": key("ELEVENLABS_API_KEY")}, body, timeout=300)
    if not isinstance(raw, (bytes, bytearray)):
        raise SystemExit(f"Unexpected response: {str(raw)[:400]}")
    report(files=[save_bytes_audio(raw, a.out, ".mp3")], provider="elevenlabs")


def cmd_music(a):
    if a.provider == "elevenlabs":
        raw = http_json("https://api.elevenlabs.io/v1/music", {"xi-api-key": key("ELEVENLABS_API_KEY")},
                        {"prompt": a.prompt, "music_length_ms": int(a.seconds * 1000)}, timeout=600)
        if not isinstance(raw, (bytes, bytearray)):
            raise SystemExit(f"Unexpected response: {str(raw)[:400]}")
        path = save_bytes_audio(raw, a.out, ".mp3")
    else:
        url = replicate_run(a.model or "meta/musicgen", {"prompt": a.prompt, "duration": int(a.seconds), "output_format": "wav", "model_version": "stereo-large"})
        path = save_bytes_audio(http_get(url), a.out, ".wav")
    report(files=[path], provider=a.provider, hint="Set loop on the imported stream for background music")


def cmd_voice(a):
    if a.provider == "openai":
        body = {"model": a.model or "gpt-4o-mini-tts", "voice": a.voice or "alloy", "input": a.text, "response_format": "wav"}
        if a.instructions:
            body["instructions"] = a.instructions
        raw = http_json("https://api.openai.com/v1/audio/speech", {"Authorization": f"Bearer {key('OPENAI_API_KEY')}"}, body, timeout=300)
        path = save_bytes_audio(raw, a.out, ".wav")
    else:
        vid = a.voice or "21m00Tcm4TlvDq8ikWAM"
        raw = http_json(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128", {"xi-api-key": key("ELEVENLABS_API_KEY")},
                        {"text": a.text, "model_id": a.model or "eleven_multilingual_v2"}, timeout=300)
        path = save_bytes_audio(raw, a.out, ".mp3")
    report(files=[path], provider=a.provider)


# ------------------------------------------------------------------ 3D

def cmd_model3d(a):
    k = key("MESHY_API_KEY")
    h = {"Authorization": f"Bearer {k}"}

    def poll(url):
        t0 = time.time()
        while True:
            r = http_json(url, h)
            st = r.get("status")
            if st == "SUCCEEDED":
                return r
            if st in ("FAILED", "CANCELED", "EXPIRED"):
                raise SystemExit(f"Meshy task {st}: {r.get('task_error')}")
            if time.time() - t0 > a.timeout:
                raise SystemExit("Meshy task timed out")
            print(f"  meshy: {st} {r.get('progress', 0)}%", file=sys.stderr)
            time.sleep(5)

    if a.image:
        with open(a.image, "rb") as f:
            uri = "data:image/png;base64," + base64.b64encode(f.read()).decode()
        tid = http_json("https://api.meshy.ai/openapi/v1/image-to-3d", h, {"image_url": uri, "should_texture": True, "enable_pbr": True, "should_remesh": True, "target_polycount": a.polycount})["result"]
        r = poll(f"https://api.meshy.ai/openapi/v1/image-to-3d/{tid}")
    else:
        tid = http_json("https://api.meshy.ai/openapi/v2/text-to-3d", h, {"mode": "preview", "prompt": a.prompt, "art_style": a.style, "should_remesh": True, "target_polycount": a.polycount})["result"]
        r = poll(f"https://api.meshy.ai/openapi/v2/text-to-3d/{tid}")
        if a.refine:
            tid2 = http_json("https://api.meshy.ai/openapi/v2/text-to-3d", h, {"mode": "refine", "preview_task_id": tid, "enable_pbr": True})["result"]
            r = poll(f"https://api.meshy.ai/openapi/v2/text-to-3d/{tid2}")
    url = r["model_urls"]["glb"]
    path = download(url, out_path(a.out))
    report(files=[path], provider="meshy", hint="Godot imports .glb as a scene: instance it, or open it and add collision (Mesh > Create Trimesh/Convex collision)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_post(p):
        p.add_argument("--remove-bg", action="store_true")
        p.add_argument("--trim", action="store_true")
        p.add_argument("--pixelate", type=int, default=0)
        p.add_argument("--palette", choices=list(PALETTES), default=None)

    p = sub.add_parser("image")
    p.add_argument("--provider", choices=["openai", "gemini", "replicate"], default="openai")
    p.add_argument("--model", default=None)
    p.add_argument("--prompt", required=True)
    p.add_argument("--size", default="1024x1024")
    p.add_argument("--transparent", action="store_true")
    p.add_argument("--out", required=True)
    add_post(p)
    p = sub.add_parser("sprite-fix")
    p.add_argument("input")
    p.add_argument("--out", required=True)
    add_post(p)
    p = sub.add_parser("sfx")
    p.add_argument("--prompt", required=True)
    p.add_argument("--duration", type=float, default=None)
    p.add_argument("--influence", type=float, default=0.4)
    p.add_argument("--out", required=True)
    p = sub.add_parser("music")
    p.add_argument("--provider", choices=["elevenlabs", "replicate"], default="elevenlabs")
    p.add_argument("--model", default=None)
    p.add_argument("--prompt", required=True)
    p.add_argument("--seconds", type=float, default=30)
    p.add_argument("--out", required=True)
    p = sub.add_parser("voice")
    p.add_argument("--provider", choices=["openai", "elevenlabs"], default="openai")
    p.add_argument("--model", default=None)
    p.add_argument("--voice", default=None)
    p.add_argument("--text", required=True)
    p.add_argument("--instructions", default=None, help="openai: speaking style, e.g. 'gruff old guard'")
    p.add_argument("--out", required=True)
    p = sub.add_parser("model3d")
    p.add_argument("--prompt", default=None)
    p.add_argument("--image", default=None)
    p.add_argument("--style", default="realistic", choices=["realistic", "sculpture"])
    p.add_argument("--polycount", type=int, default=20000)
    p.add_argument("--refine", action="store_true", help="textured high-quality pass (more credits)")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        {"image": cmd_image, "sprite-fix": cmd_sprite_fix, "sfx": cmd_sfx, "music": cmd_music, "voice": cmd_voice, "model3d": cmd_model3d}[a.cmd](a)
    except RuntimeError as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
