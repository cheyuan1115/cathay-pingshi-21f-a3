"""Download authentic CC0 macro-photoscanned PBR texture sets and sunlit indoor HDRI from Poly Haven."""
import json
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEX_DIR = REPO_ROOT / "tools" / "polyhaven_cache"
HDRI_DIR = REPO_ROOT / "assets" / "hdri"
TEX_DIR.mkdir(parents=True, exist_ok=True)
HDRI_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "AntigravityArchViz/1.0"}

TEXTURES = [
    "wool_boucle",
    "curly_teddy_natural",
    "poly_wool_herringbone",
    "marble_01",
    "clay_plaster",
    "american_walnut_veneer",
    "oak_veneer_01",
    "brown_leather",
]

HDRI_NAME = "brown_photostudio_02"  # Bright sunlit modern studio with large tall windows (ideal architectural reflections!)


def get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def download(url, dest):
    if dest.exists() and dest.stat().st_size > 1024:
        print(f"  [CACHED] {dest.name} ({dest.stat().st_size // 1024} KB)")
        return
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())
    print(f"  [OK] {dest.name} ({dest.stat().st_size // 1024} KB)")


def pick_map(files_dict, keys, res="2k"):
    for k in keys:
        if k in files_dict and res in files_dict[k]:
            fmts = files_dict[k][res]
            for fmt in ("jpg", "png"):
                if fmt in fmts and "url" in fmts[fmt]:
                    return k, fmt, fmts[fmt]["url"]
    return None, None, None


for name in TEXTURES:
    print(f"Fetching Poly Haven PBR: {name}...")
    files = get_json(f"https://api.polyhaven.com/files/{name}")
    out_sub = TEX_DIR / name
    out_sub.mkdir(exist_ok=True)
    for role, candidates in [
        ("diff",  ["Diffuse", "col", "albedo"]),
        ("nor",   ["nor_gl", "Normal"]),
        ("rough", ["Rough", "arm"]),
        ("disp",  ["Displacement"]),
    ]:
        k, fmt, url = pick_map(files, candidates, "2k")
        if url:
            download(url, out_sub / f"{role}.{fmt}")
        else:
            print(f"  [WARN] {name}: no {role} map found (keys={list(files.keys())})")

print(f"Fetching Poly Haven HDRI: {HDRI_NAME}...")
hfiles = get_json(f"https://api.polyhaven.com/files/{HDRI_NAME}")
for res, fname in [("1k", "arch_interior_1k.hdr"), ("2k", "arch_interior_2k.hdr")]:
    if "hdri" in hfiles and res in hfiles["hdri"] and "hdr" in hfiles["hdri"][res]:
        url = hfiles["hdri"][res]["hdr"]["url"]
        dest = (HDRI_DIR if res == "1k" else TEX_DIR) / fname
        download(url, dest)

print("ALL POLY HAVEN CC0 PHOTOSCANNED ASSETS READY!")
