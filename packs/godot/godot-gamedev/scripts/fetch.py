#!/usr/bin/env python3
"""Search and download free (CC0) game assets into a Godot project. No dependencies.

Sources:
  polyhaven  3D models (glTF), PBR textures, HDRI skies   — CC0          https://polyhaven.com
  ambientcg  PBR materials                               — CC0          https://ambientcg.com
  kenney     2D/3D/audio/UI packs (zip)                  — CC0          https://kenney.nl
  freesound  sound effects (HQ ogg previews)             — CC0 by default, needs FREESOUND_API_KEY
             (free key: https://freesound.org/apiv2/apply)

Examples:
  fetch.py search polyhaven rock --kind models
  fetch.py get polyhaven rock_moss_set_01 --kind models --res 1k --dest assets/models
  fetch.py get polyhaven rock_wall_08 --kind textures --res 1k --dest assets/textures   # also writes a StandardMaterial3D .tres
  fetch.py get polyhaven kloofendal_48d_partly_cloudy --kind hdris --res 1k --dest assets/sky  # also writes an Environment .tres
  fetch.py search ambientcg "wood floor"
  fetch.py get ambientcg WoodFloor041 --res 1K --dest assets/textures
  fetch.py search kenney platformer
  fetch.py get kenney platformer-kit --dest assets/kenney
  fetch.py search freesound "sword swing"
  fetch.py get freesound 123456 --dest assets/audio

Every download is appended to CREDITS.md in the project root.
"""
import argparse
import datetime
import io
import json
import os
import re
import sys
import urllib.parse
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import download, find_project_root, http_get, http_json, out_path, report, res_path  # noqa: E402

PH = "https://api.polyhaven.com"


def credit(name, author, source, license_, dest):
    root = find_project_root(dest if os.path.isdir(dest) else os.path.dirname(dest)) or find_project_root(os.getcwd())
    if not root:
        return
    path = os.path.join(root, "CREDITS.md")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write("# Credits\n\n| Asset | Author | Source | License |\n|---|---|---|---|\n")
    with open(path) as f:
        if source in f.read():
            return
    with open(path, "a") as f:
        f.write(f"| {name} | {author} | {source} | {license_} |\n")


def tres_path(abs_path):
    r = res_path(abs_path)
    if not r:
        raise SystemExit("--dest must be inside a Godot project to write .tres files (or pass --no-material)")
    return r


def write_material(dest_dir, name, maps):
    """maps: {albedo, normal, roughness, ao, height} -> absolute file paths."""
    ext, props = [], []
    order = [("albedo", "albedo_texture", None), ("normal", "normal_texture", "normal_enabled = true"),
             ("roughness", "roughness_texture", None), ("ao", "ao_texture", "ao_enabled = true"),
             ]  # displacement maps are downloaded but not enabled: parallax heightmaps rarely suit game meshes
    for i, (key, prop, extra) in enumerate(order):
        if maps.get(key):
            ext.append(f'[ext_resource type="Texture2D" path="{tres_path(maps[key])}" id="{i + 1}"]')
            if extra:
                props.append(extra)
            props.append(f'{prop} = ExtResource("{i + 1}")')
    if maps.get("roughness"):
        props.append("roughness_texture_channel = 0")
    body = f'[gd_resource type="StandardMaterial3D" format=3]\n\n' + "\n".join(ext) + "\n\n[resource]\nresource_name = \"" + name + "\"\n" + "\n".join(props) + "\nuv1_scale = Vector3(1, 1, 1)\n"
    path = os.path.join(dest_dir, f"{name}.tres")
    with open(path, "w") as f:
        f.write(body)
    return path


def write_sky_env(dest_dir, name, hdr_path):
    body = f"""[gd_resource type="Environment" format=3]

[ext_resource type="Texture2D" path="{tres_path(hdr_path)}" id="1"]

[sub_resource type="PanoramaSkyMaterial" id="SkyMat"]
panorama = ExtResource("1")

[sub_resource type="Sky" id="Sky"]
sky_material = SubResource("SkyMat")

[resource]
background_mode = 2
sky = SubResource("Sky")
ambient_light_source = 3
reflected_light_source = 2
tonemap_mode = 2
glow_enabled = true
"""
    path = os.path.join(dest_dir, f"{name}_environment.tres")
    with open(path, "w") as f:
        f.write(body)
    return path


# ------------------------------------------------------------------ Poly Haven

def ph_search(q, kind, limit):
    data = http_json(f"{PH}/assets?type={kind or 'all'}")
    words = q.lower().split()
    hits = []
    for aid, info in data.items():
        hay = " ".join([aid, info.get("name", ""), *info.get("categories", []), *info.get("tags", [])]).lower()
        if all(w in hay for w in words):
            t = {0: "hdris", 1: "textures", 2: "models"}.get(info.get("type"), "?")
            hits.append((info.get("download_count", 0), aid, info.get("name"), t, ", ".join(info.get("categories", [])[:3])))
    hits.sort(reverse=True)
    for _, aid, name, t, cats in hits[:limit]:
        print(f"{aid:40s} {t:9s} {name}  [{cats}]")
    if not hits:
        print("no results")


def ph_get(aid, kind, res, dest, material=True):
    info = http_json(f"{PH}/info/{aid}")
    files = http_json(f"{PH}/files/{aid}")
    kind = kind or {0: "hdris", 1: "textures", 2: "models"}[info["type"]]
    dest = out_path(os.path.join(dest, aid, "x"))
    dest = os.path.dirname(dest)
    written = []
    if kind == "models":
        g = files["gltf"].get(res) or files["gltf"][sorted(files["gltf"])[0]]
        main = g["gltf"]
        p = download(main["url"], os.path.join(dest, os.path.basename(urllib.parse.urlparse(main["url"]).path)))
        written.append(p)
        for rel, inc in main.get("include", {}).items():
            written.append(download(inc["url"], os.path.join(dest, rel)))
        primary = p
    elif kind == "textures":
        maps = {}
        keymap = {"Diffuse": "albedo", "nor_gl": "normal", "Rough": "roughness", "AO": "ao", "Displacement": "height"}
        for k, role in keymap.items():
            if k in files and res in files[k]:
                f = files[k][res].get("jpg") or files[k][res].get("png")
                if f:
                    maps[role] = download(f["url"], os.path.join(dest, os.path.basename(urllib.parse.urlparse(f["url"]).path)))
                    written.append(maps[role])
        primary = write_material(dest, aid, maps) if material else maps.get("albedo")
        if material:
            written.append(primary)
    else:  # hdris
        f = files["hdri"][res]["hdr"]
        p = download(f["url"], os.path.join(dest, os.path.basename(urllib.parse.urlparse(f["url"]).path)))
        written.append(p)
        primary = write_sky_env(dest, aid, p) if material else p
        if material:
            written.append(primary)
    credit(info.get("name", aid), ", ".join(info.get("authors", {}).keys()), f"https://polyhaven.com/a/{aid}", "CC0", dest)
    report(files=written, primary=res_path(primary) or primary, license="CC0", kind=kind)


# ------------------------------------------------------------------ ambientCG

def acg_search(q, limit):
    url = "https://ambientcg.com/api/v2/full_json?" + urllib.parse.urlencode({"q": q, "type": "Material", "limit": limit, "sort": "Popular"})
    data = http_json(url)
    for a in data.get("foundAssets", []):
        print(f"{a['assetId']:24s} {a.get('displayName', '')}  [{a.get('displayCategory', '')}]")
    if not data.get("foundAssets"):
        print("no results")


def acg_get(aid, res, dest, material=True):
    res = res.upper().replace("K", "K")
    url = "https://ambientcg.com/api/v2/full_json?" + urllib.parse.urlencode({"id": aid, "include": "downloadData"})
    data = http_json(url)
    if not data.get("foundAssets"):
        raise SystemExit(f"ambientCG asset {aid} not found")
    a = data["foundAssets"][0]
    dls = a["downloadFolders"]["default"]["downloadFiletypeCategories"]["zip"]["downloads"]
    want = f"{res}-JPG"
    pick = next((d for d in dls if d["attribute"] == want), None) or next(d for d in dls if d["attribute"].endswith("JPG"))
    dest = os.path.dirname(out_path(os.path.join(dest, aid, "x")))
    blob = http_get(pick["downloadLink"])
    written = []
    maps = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for n in z.namelist():
            base = os.path.basename(n)
            if not base or base.endswith((".usda", ".usdc", ".mtlx", ".tres", ".blend")) or "NormalDX" in base or base == f"{aid}.png":
                continue
            p = os.path.join(dest, base)
            with open(p, "wb") as f:
                f.write(z.read(n))
            written.append(p)
            for tag, role in (("_Color", "albedo"), ("_NormalGL", "normal"), ("_Roughness", "roughness"), ("_AmbientOcclusion", "ao"), ("_Displacement", "height")):
                if tag in base and base.lower().endswith((".jpg", ".png")):
                    maps[role] = p
    primary = None
    if material and maps:
        primary = write_material(dest, aid, maps)
        written.append(primary)
    credit(a.get("displayName", aid), "ambientCG", f"https://ambientcg.com/a/{aid}", "CC0", dest)
    report(files=written, primary=res_path(primary) if primary else None, license="CC0")


# ------------------------------------------------------------------ Kenney

def kenney_search(q, limit):
    html = http_get("https://kenney.nl/assets?" + urllib.parse.urlencode({"search": q}), headers={"User-Agent": "Mozilla/5.0 godot-agent-kit"}).decode(errors="replace")
    slugs = []
    for m in re.finditer(r"""href=["']https://kenney\.nl/assets/([a-z0-9-]+)["']""", html):
        s = m.group(1)
        if s not in slugs:
            slugs.append(s)
    for s in slugs[:limit]:
        print(s)
    if not slugs:
        print("no results")


def kenney_get(slug, dest):
    html = http_get(f"https://kenney.nl/assets/{slug}", headers={"User-Agent": "Mozilla/5.0 godot-agent-kit"}).decode(errors="replace")
    m = re.search(r"https://kenney\.nl/media/pages/assets/[^\"' ]+\.zip", html)
    if not m:
        raise SystemExit(f"No download found for kenney asset '{slug}'. Check the slug with: fetch.py search kenney <words>")
    dest = os.path.dirname(out_path(os.path.join(dest, slug, "x")))
    blob = http_get(m.group(0), headers={"User-Agent": "Mozilla/5.0 godot-agent-kit"})
    written = []
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        has_glb = any(n.lower().endswith((".glb", ".gltf")) for n in names)
        for n in names:
            if n.endswith("/") or "__MACOSX" in n:
                continue
            # skip source/vector/duplicate-format files to keep projects light (Godot prefers glTF)
            low = n.lower()
            if any(s in low for s in ("/vector/", ".svg", ".swf", ".ai", ".psd", "preview", "sample.png", ".url", ".blend")):
                continue
            if has_glb and (low.endswith((".fbx", ".obj", ".mtl", ".dae", ".stl")) or "fbx format/" in low or "obj format/" in low):
                continue
            p = os.path.join(dest, n)
            if not os.path.abspath(p).startswith(os.path.abspath(dest)):
                continue  # zip-slip guard
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(z.read(n))
            written.append(p)
    credit(slug, "Kenney", f"https://kenney.nl/assets/{slug}", "CC0", dest)
    print(f"{len(written)} files extracted to {dest}")
    tree = {}
    for p in written:
        d = os.path.relpath(os.path.dirname(p), dest)
        tree[d] = tree.get(d, 0) + 1
    for d, c in sorted(tree.items())[:40]:
        print(f"  {d}/  ({c} files)")
    report(files=[], dest=dest, res=res_path(os.path.join(dest, "x"))[:-2] if res_path(os.path.join(dest, "x")) else None, count=len(written), license="CC0")


# ------------------------------------------------------------------ Freesound

def fs_key():
    k = os.environ.get("FREESOUND_API_KEY")
    if not k:
        raise SystemExit("Set FREESOUND_API_KEY (free: https://freesound.org/apiv2/apply)")
    return k


def fs_search(q, limit, any_license):
    params = {"query": q, "fields": "id,name,license,username,duration", "page_size": limit, "token": fs_key()}
    if not any_license:
        params["filter"] = 'license:"Creative Commons 0"'
    data = http_json("https://freesound.org/apiv2/search/text/?" + urllib.parse.urlencode(params))
    for r in data.get("results", []):
        lic = r["license"].rstrip("/").split("/")[-2] if "/" in r["license"] else r["license"]
        print(f"{r['id']:>8}  {r['duration']:6.2f}s  {lic:10s} {r['name']}  (by {r['username']})")


def fs_get(sid, dest, fmt):
    r = http_json(f"https://freesound.org/apiv2/sounds/{sid}/?" + urllib.parse.urlencode({"fields": "id,name,license,username,previews", "token": fs_key()}))
    url = r["previews"]["preview-hq-ogg" if fmt == "ogg" else "preview-hq-mp3"]
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", os.path.splitext(r["name"])[0]).strip("_").lower()[:40] or str(sid)
    p = out_path(os.path.join(dest, f"{safe}_{sid}.{fmt}"))
    download(url, p)
    lic = r["license"]
    credit(r["name"], r["username"], f"https://freesound.org/s/{sid}/", lic, p)
    if "publicdomain/zero" not in lic:
        print(f"NOTE: license is {lic}; attribution required (added to CREDITS.md)")
    report(files=[p], license=lic)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("source", choices=["polyhaven", "ambientcg", "kenney", "freesound"])
    s.add_argument("query")
    s.add_argument("--kind", choices=["models", "textures", "hdris"], default=None, help="polyhaven only")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--any-license", action="store_true", help="freesound: include CC-BY etc.")
    g = sub.add_parser("get")
    g.add_argument("source", choices=["polyhaven", "ambientcg", "kenney", "freesound"])
    g.add_argument("id")
    g.add_argument("--kind", choices=["models", "textures", "hdris"], default=None)
    g.add_argument("--res", default="1k", help="polyhaven: 1k/2k/4k; ambientcg: 1K/2K/4K")
    g.add_argument("--dest", default="assets")
    g.add_argument("--format", default="ogg", choices=["ogg", "mp3"], help="freesound")
    g.add_argument("--no-material", action="store_true", help="don't write .tres material/environment")
    a = ap.parse_args()
    try:
        if a.cmd == "search":
            {"polyhaven": lambda: ph_search(a.query, a.kind, a.limit), "ambientcg": lambda: acg_search(a.query, a.limit),
             "kenney": lambda: kenney_search(a.query, a.limit), "freesound": lambda: fs_search(a.query, a.limit, a.any_license)}[a.source]()
        else:
            {"polyhaven": lambda: ph_get(a.id, a.kind, a.res.lower(), a.dest, not a.no_material),
             "ambientcg": lambda: acg_get(a.id, a.res.upper(), a.dest, not a.no_material),
             "kenney": lambda: kenney_get(a.id, a.dest), "freesound": lambda: fs_get(a.id, a.dest, a.format)}[a.source]()
    except RuntimeError as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
