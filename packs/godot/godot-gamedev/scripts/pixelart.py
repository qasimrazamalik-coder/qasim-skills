#!/usr/bin/env python3
"""Pixel-art sprites, spritesheets, tiles, icons and parallax backgrounds as PNG. No dependencies.

Draw from ASCII (most control):
  pixelart.py sprite hero.json --out assets/art/hero.png
  hero.json = {"palette": {"k": "#1a1c2c", "s": "#f4b41b", "r": "#b13e53"},     ('.' / ' ' = transparent)
               "frames": [["..kk..", ".kssk.", ...], [...]],                       (all frames same size)
               "scale": 1, "columns": 0, "outline": "#000000" (optional auto-outline),
               "mirror": false (draw left half, mirror to the right)}
  → horizontal sheet (or grid with "columns"); use editor sprite_frames.from_sheet with frame_size.

Procedural:
  pixelart.py creature --seed 7 --size 16 --frames 4 --kind creature|robot|ship|slime --out enemy.png
  pixelart.py tiles --kind grass|dirt|stone|water|sand|brick|wood|lava|snow --size 16 --variants 4 --out tiles.png
  pixelart.py icon --shape coin|heart|gem|star|key|potion|sword|shield --size 16 --color "#f4b41b" --out coin.png
  pixelart.py background --kind sky|mountains|hills|stars|clouds|forest --size 320x180 --layers 3 --out bg.png
             (writes bg_0.png .. bg_N.png: far → near, use with Parallax2D)
  pixelart.py upscale in.png --factor 4 --out big.png
  pixelart.py palette pico8|endesga16|sweetie16 — print a palette as JSON
"""
import argparse
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import Canvas, hex_color, hsv, out_path, report, shade  # noqa: E402

PALETTES = {
    "pico8": ["#000000", "#1d2b53", "#7e2553", "#008751", "#ab5236", "#5f574f", "#c2c3c7", "#fff1e8",
              "#ff004d", "#ffa300", "#ffec27", "#00e436", "#29adff", "#83769c", "#ff77a8", "#ffccaa"],
    "sweetie16": ["#1a1c2c", "#5d275d", "#b13e53", "#ef7d57", "#ffcd75", "#a7f070", "#38b764", "#257179",
                  "#29366f", "#3b5dc9", "#41a6f6", "#73eff7", "#f4f4f4", "#94b0c2", "#566c86", "#333c57"],
    "endesga16": ["#e4a672", "#b86f50", "#743f39", "#3f2832", "#9e2835", "#e53b44", "#fb922b", "#ffe762",
                  "#63c64d", "#327345", "#193d3f", "#4f6781", "#afbfd2", "#ffffff", "#2ce8f4", "#0484d1"],
}


def outline(c: Canvas, color) -> Canvas:
    out = Canvas(c.w, c.h)
    out.px = bytearray(c.px)
    for y in range(c.h):
        for x in range(c.w):
            if c.get(x, y)[3] == 0 and any(c.get(x + dx, y + dy)[3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.set(x, y, color)
    return out


def sheet(frames, columns=0) -> Canvas:
    fw, fh = frames[0].w, frames[0].h
    cols = columns or len(frames)
    rows = math.ceil(len(frames) / cols)
    s = Canvas(fw * cols, fh * rows)
    for i, f in enumerate(frames):
        s.blit(f, (i % cols) * fw, (i // cols) * fh)
    return s


# ------------------------------------------------------------------ ascii sprites

def cmd_sprite(a):
    with open(a.spec) as f:
        spec = json.load(f)
    pal = {k: (hex_color(v) if v else None) for k, v in spec.get("palette", {}).items()}
    frames = []
    for rows in spec["frames"]:
        if spec.get("mirror"):
            rows = [r + r[::-1] for r in rows]
        w = max(len(r) for r in rows)
        c = Canvas(w, len(rows))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in (".", " ") and ch not in pal:
                    continue
                col = pal.get(ch)
                if col is None:
                    if ch not in pal:
                        sys.exit(f"palette has no color for '{ch}'")
                    continue
                c.set(x, y, col)
        if spec.get("outline"):
            c = outline(c, hex_color(spec["outline"]))
        frames.append(c)
    s = sheet(frames, spec.get("columns", 0)).scaled(int(spec.get("scale", 1)))
    path = out_path(a.out)
    s.save(path)
    k = int(spec.get("scale", 1))
    report(files=[path], frames=len(frames), frame_size=[frames[0].w * k, frames[0].h * k])


# ------------------------------------------------------------------ procedural creatures

def cmd_creature(a):
    rng = random.Random(a.seed)
    n = a.size
    half = (n + 1) // 2
    hue = rng.random() if a.hue is None else a.hue
    body = hsv(hue, 0.55 + rng.random() * 0.3, 0.75 + rng.random() * 0.2)
    accent = hsv(hue + 0.45 + rng.random() * 0.1, 0.6, 0.95)
    dark = shade(body, 0.55)
    light = shade(body, 1.35)
    eye = (255, 255, 255, 255)
    pupil = (20, 20, 30, 255)
    kind = a.kind
    # cell map: 0 empty, 1 maybe body, 2 always body, 3 maybe accent
    grid = [[0] * half for _ in range(n)]
    for y in range(n):
        for x in range(half):
            cx = (half - 1 - x) / half  # 0 at center column
            cy = (y - n / 2) / (n / 2)
            if kind == "slime":
                inside = cy > -0.3 and cx * cx + (cy - 0.35) ** 2 * 1.4 < 0.75
                grid[y][x] = 2 if inside and cx < 0.6 else (1 if inside else 0)
            elif kind == "ship":
                inside = abs(cy) < 0.95 and cx < 0.3 + (cy + 1) * 0.45
                grid[y][x] = (2 if cx < 0.25 else 1) if inside else 0
                if inside and cy > 0.5 and rng.random() < 0.4:
                    grid[y][x] = 3
            elif kind == "robot":
                inside = abs(cy) < 0.85 and cx < 0.8
                grid[y][x] = (2 if cx < 0.5 and abs(cy) < 0.6 else 1) if inside else 0
            else:  # creature
                inside = cx * cx + cy * cy * 0.9 < 0.8
                grid[y][x] = (2 if cx * cx + cy * cy < 0.3 else 1) if inside else 0
                if inside and cy > 0.55 and rng.random() < 0.5:
                    grid[y][x] = 1
    filled = [[False] * half for _ in range(n)]
    acc = [[False] * half for _ in range(n)]
    for y in range(n):
        for x in range(half):
            g = grid[y][x]
            if g == 2 or (g == 1 and rng.random() < (0.75 if kind == "robot" else 0.55)) or (g == 3 and rng.random() < 0.6):
                filled[y][x] = True
                acc[y][x] = g == 3 or (kind != "slime" and rng.random() < 0.12)
    ey = int(n * (0.38 if kind != "slime" else 0.55))
    ex = half - 1 - max(1, n // 6)

    def draw_frame(fi):
        c = Canvas(n, n)
        bob = 0
        leg_phase = 0
        if a.frames > 1:
            bob = 1 if fi % 2 == 1 and kind in ("creature", "slime", "robot") else 0
            leg_phase = fi % 2
        for y in range(n):
            for x in range(half):
                if not filled[y][x]:
                    continue
                yy = y + (bob if y < n * 0.7 else 0)
                if kind == "creature" and y >= n * 0.8:
                    # legs alternate per frame
                    if (x + leg_phase) % 2:
                        continue
                if kind == "slime" and fi % 2 == 1:
                    yy = y + (1 if y < n * 0.6 else 0)
                col = accent if acc[y][x] else body
                if y < n * 0.3:
                    col = light if not acc[y][x] else accent
                if y > n * 0.75:
                    col = dark
                c.set(x, yy, col)
                c.set(n - 1 - x, yy, col)
        if kind != "ship":
            blink = a.frames >= 4 and fi == a.frames - 1
            big = n >= 16
            for side, sx in ((-1, ex), (1, n - 1 - ex)):
                if blink:
                    c.set(sx, ey + bob + 1, pupil)
                    if big:
                        c.set(sx + side, ey + bob + 1, pupil)
                    continue
                c.set(sx, ey + bob, eye)
                c.set(sx, ey + bob + 1, pupil)
                if big:
                    c.set(sx + side, ey + bob, eye)
                    c.set(sx + side, ey + bob + 1, eye)
        else:
            c.set(half - 1, int(n * 0.35), accent)
            c.set(n - half, int(n * 0.35), accent)
            if fi % 2:
                for x in range(half - 2, n - half + 2):
                    c.set(x, n - 1, (255, 180, 60, 255))
        return outline(c, shade(body, 0.25)) if a.outline else c

    frames = [draw_frame(i) for i in range(a.frames)]
    s = sheet(frames).scaled(a.scale)
    path = out_path(a.out)
    s.save(path)
    report(files=[path], frames=a.frames, frame_size=[n * a.scale, n * a.scale], seed=a.seed, kind=kind)


# ------------------------------------------------------------------ tiles

def value_noise(rng, w, h, cell):
    gw, gh = w // cell + 2, h // cell + 2
    g = [[rng.random() for _ in range(gw)] for _ in range(gh)]

    def at(x, y):
        # tileable: wrap the lattice
        cx, cy = x / cell, y / cell
        x0, y0 = int(cx), int(cy)
        fx, fy = cx - x0, cy - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        wx, wy = w // cell, h // cell
        a_ = g[y0 % wy][x0 % wx]
        b_ = g[y0 % wy][(x0 + 1) % wx]
        c_ = g[(y0 + 1) % wy][x0 % wx]
        d_ = g[(y0 + 1) % wy][(x0 + 1) % wx]
        return (a_ * (1 - fx) + b_ * fx) * (1 - fy) + (c_ * (1 - fx) + d_ * fx) * fy

    return at


TILE_COLORS = {
    "grass": ("#3e8948", "#63c74d", "#265c42"), "dirt": ("#9e5b3c", "#be7a4a", "#6e3b2a"),
    "stone": ("#7a7a85", "#9b9ba6", "#4f4f5a"), "water": ("#2a6fcf", "#4fa4f0", "#1f4f9a"),
    "sand": ("#e3c27a", "#f0d898", "#c49a54"), "brick": ("#a34a3a", "#c4644f", "#5a2a24"),
    "wood": ("#a86a3c", "#c98a50", "#6e4224"), "lava": ("#e8501f", "#ffb02e", "#9a2010"),
    "snow": ("#dfe9f3", "#ffffff", "#aebfd2"),
}


def tile(kind, size, rng):
    base, hi, lo = (hex_color(x) for x in TILE_COLORS[kind])
    c = Canvas(size, size)
    n1 = value_noise(rng, size, size, max(2, size // 4))
    n2 = value_noise(rng, size, size, max(1, size // 8))
    for y in range(size):
        for x in range(size):
            v = n1(x, y) * 0.65 + n2(x, y) * 0.35
            col = lo if v < 0.35 else (hi if v > 0.68 else base)
            if kind == "brick":
                bh = max(2, size // 4)
                row = y // bh
                off = (size // 4) if row % 2 else 0
                mortar = y % bh == bh - 1 or (x + off) % (size // 2) == 0
                col = shade(lo, 1.2) if mortar else (hi if v > 0.6 else base)
            elif kind == "wood":
                plank = max(2, size // 4)
                col = lo if x % plank == 0 else (hi if (y + int(v * 6)) % 7 == 0 else base)
            elif kind == "water":
                wave = math.sin((x + y * 0.5) / size * math.tau * 2 + v * 3)
                col = hi if wave > 0.85 else (lo if v < 0.3 else base)
            elif kind == "grass" and rng.random() < 0.06:
                col = hi
            c.set(x, y, col)
    return c


def cmd_tiles(a):
    rng = random.Random(a.seed)
    kinds = a.kind.split(",")
    frames = []
    for k in kinds:
        if k not in TILE_COLORS:
            sys.exit(f"unknown tile kind {k}; choose from {', '.join(TILE_COLORS)}")
        for _ in range(a.variants):
            frames.append(tile(k, a.size, rng))
    s = sheet(frames, a.variants if len(kinds) > 1 else 0).scaled(a.scale)
    path = out_path(a.out)
    s.save(path)
    report(files=[path], tile_size=[a.size * a.scale] * 2, layout=f"rows={len(kinds)} ({', '.join(kinds)}), columns={a.variants} variants",
           hint="editor tileset.from_atlas with tile_size, then tilemap.paint")


# ------------------------------------------------------------------ icons

def cmd_icon(a):
    n = a.size
    col = hex_color(a.color) if a.color else None
    c = Canvas(n, n)
    cx = cy = (n - 1) / 2
    r = n * 0.42
    shape = a.shape
    defaults = {"coin": "#f4b41b", "heart": "#e53b44", "gem": "#2ce8f4", "star": "#ffe762", "key": "#f4b41b",
                "potion": "#b13e53", "sword": "#afbfd2", "shield": "#3b5dc9"}
    col = col or hex_color(defaults.get(shape, "#ffffff"))
    hi, lo = shade(col, 1.45), shade(col, 0.6)
    for y in range(n):
        for x in range(n):
            dx, dy = (x - cx) / r, (y - cy) / r
            inside = False
            if shape == "coin":
                inside = dx * dx + dy * dy <= 1
            elif shape == "heart":
                hx, hy = abs(dx) * 1.1, -dy * 1.1 + 0.25
                inside = (hx * hx + hy * hy - 0.6) ** 3 - hx * hx * hy ** 3 <= 0 or (hx - 0.42) ** 2 + (hy - 0.35) ** 2 < 0.19
            elif shape == "gem":
                inside = abs(dx) + abs(dy) * (1.6 if dy > 0 else 0.6) <= 1 and dy > -0.6
            elif shape == "star":
                ang = math.atan2(dy, dx)
                rad = math.hypot(dx, dy)
                inside = rad <= 0.5 + 0.5 * (0.5 + 0.5 * math.cos(5 * (ang + math.pi / 2))) ** 3
            elif shape == "key":
                inside = (dx + 0.45) ** 2 + dy ** 2 < 0.2 or (abs(dy) < 0.13 and -0.1 < dx < 0.9) or (0.5 < dx < 0.65 and 0 < dy < 0.4) or (0.75 < dx < 0.9 and 0 < dy < 0.3)
                inside = inside and not ((dx + 0.45) ** 2 + dy ** 2 < 0.05)
            elif shape == "potion":
                inside = (dx * dx + (dy - 0.25) ** 2 < 0.62) or (abs(dx) < 0.2 and -0.95 < dy < -0.3) or (abs(dx) < 0.32 and -1.0 < dy < -0.85)
            elif shape == "sword":
                u, v = (dx - dy) / 1.414, (dx + dy) / 1.414  # u runs bottom-left -> top-right
                blade_w = 0.13 * min(1.0, (1.25 - u) / 0.3)
                inside = (abs(v) < blade_w and -0.35 < u < 1.25) or (abs(u + 0.35) < 0.09 and abs(v) < 0.42) or (abs(v) < 0.09 and -0.95 < u < -0.35) or ((u + 1.0) ** 2 + v * v < 0.03)
            elif shape == "shield":
                inside = abs(dx) < 0.85 and dy < 0.9 - abs(dx) * 0.9 and dy > -0.85
            if inside:
                shading = hi if (dx + dy) < -0.6 else (lo if (dx + dy) > 0.7 else col)
                if shape == "sword":
                    u = (dx - dy) / 1.414
                    shading = hex_color("#743f39") if u < -0.44 else (hex_color("#f4b41b") if u < -0.26 else shading)
                if shape == "potion" and dy < -0.3:
                    shading = hex_color("#afbfd2") if dy > -0.85 else hex_color("#9e5b3c")
                if shape == "potion" and -0.3 <= dy < 0.0 and dx * dx + (dy - 0.25) ** 2 < 0.62:
                    shading = hex_color("#c2c3c7")
                c.set(x, y, shading)
    if shape == "coin":
        for y in range(int(n * 0.3), int(n * 0.72)):
            c.set(int(cx), y, lo)
    c = outline(c, (20, 16, 28, 255))
    c = c.scaled(a.scale)
    path = out_path(a.out)
    c.save(path)
    report(files=[path], size=[n * a.scale] * 2)


# ------------------------------------------------------------------ backgrounds

def midpoint_line(rng, w, rough, base, amp):
    pts = [base, base]
    seg = 1
    while seg < w:
        new = []
        for i in range(len(pts) - 1):
            new.append(pts[i])
            new.append((pts[i] + pts[i + 1]) / 2 + (rng.random() * 2 - 1) * amp)
        new.append(pts[-1])
        pts = new
        amp *= rough
        seg *= 2
    return [pts[int(x * (len(pts) - 1) / max(1, w - 1))] for x in range(w)]


def cmd_background(a):
    w, h = (int(v) for v in a.size.lower().split("x"))
    rng = random.Random(a.seed)
    top = hex_color(a.top or "#29366f")
    bottom = hex_color(a.bottom or "#ef7d57")
    files = []
    base = os.path.splitext(out_path(a.out))
    # layer 0: sky gradient (+ stars/clouds)
    sky = Canvas(w, h)
    for y in range(h):
        t = y / max(1, h - 1)
        col = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)) + (255,)
        for x in range(w):
            sky.set(x, y, col)
    if a.kind in ("stars", "sky"):
        for _ in range(w * h // 180):
            x, y = rng.randrange(w), rng.randrange(int(h * 0.7))
            sky.set(x, y, (255, 255, 240, 120 + rng.randrange(135)))
    if a.kind in ("clouds", "sky"):
        noise = value_noise(rng, w, h, max(4, w // 10))
        for y in range(int(h * 0.6)):
            for x in range(w):
                if noise(x, y) > 0.7:
                    sky.set(x, y, (255, 255, 255, int(min(1, (noise(x, y) - 0.7) * 5) * 200)))
    p = f"{base[0]}_0{base[1]}"
    sky.save(p)
    files.append(p)
    # silhouette layers far → near
    layers = 0 if a.kind in ("stars", "clouds") else a.layers
    for li in range(layers):
        depth = (li + 1) / (layers + 1)
        layer = Canvas(w, h)
        col = tuple(int(top[i] * (1 - depth) * 0.6 + 20 * depth) for i in range(3)) + (255,)
        if a.kind == "mountains" or (a.kind == "sky" and li == 0):
            line = midpoint_line(rng, w, 0.55, h * (0.45 + depth * 0.25), h * 0.25)
        elif a.kind == "forest":
            line = midpoint_line(rng, w, 0.5, h * (0.55 + depth * 0.2), h * 0.05)
        else:  # hills
            line = [h * (0.55 + depth * 0.2) + math.sin(x / w * math.tau * (1 + li) + rng.random()) * h * 0.06 for x in range(w)]
        # make it horizontally tileable: blend the ends
        blend = w // 8
        for x in range(blend):
            t = x / blend
            line[w - blend + x] = line[w - blend + x] * (1 - t) + line[x] * t
        for x in range(w):
            top_y = int(line[x])
            if a.kind == "forest":
                tree_w = 6 + li * 3
                phase = (x + li * 7) % tree_w
                top_y -= int((tree_w / 2 - abs(phase - tree_w / 2)) * 2.2)
            for y in range(max(0, top_y), h):
                layer.set(x, y, col)
        p = f"{base[0]}_{li + 1}{base[1]}"
        layer.save(p)
        files.append(p)
    report(files=files, size=[w, h], hint="Put each layer in a Sprite2D under its own Parallax2D (scroll_scale 0.1 far ... 0.8 near, repeat_size.x = width)")


def cmd_upscale(a):
    c = Canvas.load(a.input).scaled(a.factor)
    path = out_path(a.out)
    c.save(path)
    report(files=[path], size=[c.w, c.h])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sprite")
    s.add_argument("spec")
    s.add_argument("--out", required=True)
    s = sub.add_parser("creature")
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--size", type=int, default=16)
    s.add_argument("--frames", type=int, default=4)
    s.add_argument("--kind", default="creature", choices=["creature", "robot", "ship", "slime"])
    s.add_argument("--hue", type=float, default=None)
    s.add_argument("--scale", type=int, default=1)
    s.add_argument("--outline", action=argparse.BooleanOptionalAction, default=True)
    s.add_argument("--out", required=True)
    s = sub.add_parser("tiles")
    s.add_argument("--kind", default="grass", help="one or comma-separated: " + ", ".join(TILE_COLORS))
    s.add_argument("--size", type=int, default=16)
    s.add_argument("--variants", type=int, default=4)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--scale", type=int, default=1)
    s.add_argument("--out", required=True)
    s = sub.add_parser("icon")
    s.add_argument("--shape", required=True, choices=["coin", "heart", "gem", "star", "key", "potion", "sword", "shield"])
    s.add_argument("--size", type=int, default=16)
    s.add_argument("--color", default=None)
    s.add_argument("--scale", type=int, default=1)
    s.add_argument("--out", required=True)
    s = sub.add_parser("background")
    s.add_argument("--kind", default="mountains", choices=["sky", "mountains", "hills", "stars", "clouds", "forest"])
    s.add_argument("--size", default="320x180")
    s.add_argument("--layers", type=int, default=3)
    s.add_argument("--top", default=None)
    s.add_argument("--bottom", default=None)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--out", required=True)
    s = sub.add_parser("upscale")
    s.add_argument("input")
    s.add_argument("--factor", type=int, default=4)
    s.add_argument("--out", required=True)
    s = sub.add_parser("palette")
    s.add_argument("name", choices=list(PALETTES))
    a = ap.parse_args()
    if a.cmd == "palette":
        print(json.dumps(PALETTES[a.name]))
        return
    {"sprite": cmd_sprite, "creature": cmd_creature, "tiles": cmd_tiles, "icon": cmd_icon,
     "background": cmd_background, "upscale": cmd_upscale}[a.cmd](a)


if __name__ == "__main__":
    main()
