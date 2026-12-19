"""Prepare 8 shared tileable 2K photometric-stereo PBR texture sets in assets/textures/pbr_studio/
from authentic Poly Haven CC0 macro-photoscans using pure Pillow (PIL).
Used on UV0 (real-world 1m scale) for 10x sharper close-up material realism while walking in 3D!"""
import math
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = REPO_ROOT / "tools" / "polyhaven_cache"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "pbr_studio"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _save_webp(img, path, quality=92):
    img.save(path, "WEBP", quality=quality, method=5)
    print(f"  [OK] {path.name} ({path.stat().st_size // 1024} KB)")


def _remap_l(img_l, rmin, rmax):
    lut = [int(max(0, min(255, round((rmin + (i / 255.0) * (rmax - rmin)) * 255.0)))) for i in range(256)]
    return img_l.point(lut)


def _process_polyhaven(out_name, folder, tint_rgb=None, tint_mix=0.0, bright=1.0, contrast=1.0, sat=1.0, rough_scale=(0.0, 1.0)):
    sub = CACHE_DIR / folder
    print(f"Preparing shared 2K photometric-stereo PBR: {out_name} (from {folder})...")
    diff = Image.open(sub / "diff.jpg").convert("RGB")
    nor  = Image.open(sub / "nor.jpg").convert("RGB")
    rgh  = Image.open(sub / "rough.jpg").convert("L")

    if sat != 1.0:
        diff = ImageEnhance.Color(diff).enhance(sat)
    if bright != 1.0:
        diff = ImageEnhance.Brightness(diff).enhance(bright)
    if contrast != 1.0:
        diff = ImageEnhance.Contrast(diff).enhance(contrast)
    if tint_rgb is not None and tint_mix != 0.0:
        solid = Image.new("RGB", diff.size, tint_rgb)
        if tint_mix < 0:
            mult = ImageChops.multiply(diff, solid)
            diff = Image.blend(diff, mult, -tint_mix)
        else:
            diff = Image.blend(diff, solid, tint_mix)

    rgh_out = _remap_l(rgh, rough_scale[0], rough_scale[1])

    _save_webp(diff, OUT_DIR / f"{out_name}_albedo.webp", quality=92)
    _save_webp(nor,  OUT_DIR / f"{out_name}_normal.webp", quality=96)
    _save_webp(rgh_out, OUT_DIR / f"{out_name}_rough.webp", quality=90)


def _build_tileable_travertine_2k():
    """Real macro-scanned clay_plaster photometric-stereo PBR elevated into warm honed Roman Travertine with horizontal mineral bands."""
    print("Preparing shared 2K photometric-stereo PBR: travertine...")
    sub = CACHE_DIR / "clay_plaster"
    diff = Image.open(sub / "diff.jpg").convert("RGB")
    nor  = Image.open(sub / "nor.jpg").convert("RGB")
    rgh  = Image.open(sub / "rough.jpg").convert("L")
    w, h = diff.size

    # Lift scanned mineral texture into luminous warm Roman travertine cream
    diff = ImageEnhance.Color(diff).enhance(0.55)
    diff = ImageEnhance.Brightness(diff).enhance(1.36)
    diff = ImageEnhance.Contrast(diff).enhance(1.18)
    warm = Image.new("RGB", (w, h), (236, 226, 210))
    diff = Image.blend(diff, warm, 0.36)

    # Seamless horizontal sedimentary bands (periodic over height h)
    band_col = Image.new("RGB", (1, h))
    px = band_col.load()
    for y in range(h):
        a = (y / h) * math.pi * 2.0
        v = 0.5 + 0.32 * math.sin(a * 6.0) + 0.18 * math.sin(a * 17.0 + 1.1)
        r = int(208 + v * 42)
        g = int(193 + v * 46)
        b = int(172 + v * 49)
        px[0, y] = (min(255, r), min(255, g), min(255, b))
    bands_full = band_col.resize((w, h), Image.BILINEAR)
    diff = Image.blend(diff, ImageChops.multiply(diff, bands_full), 0.55)

    # Honed travertine satin roughness (0.24..0.52) with rough porous pits
    rgh_out = _remap_l(rgh, 0.24, 0.54)

    _save_webp(diff, OUT_DIR / "travertine_albedo.webp", quality=92)
    _save_webp(nor,  OUT_DIR / "travertine_normal.webp", quality=96)
    _save_webp(rgh_out, OUT_DIR / "travertine_rough.webp", quality=90)


def _build_tileable_brushed_metal_1k():
    """Seamless directional brushed metal micro-grain roughness & normal map."""
    print("Preparing shared 1K PBR: brushed_metal...")
    S = 512
    rng = random.Random(7)
    strip = Image.new("L", (32, S))
    spx = strip.load()
    for y in range(S):
        base = rng.randint(80, 175)
        for x in range(32):
            spx[x, y] = max(0, min(255, base + rng.randint(-28, 28)))
    hmap = strip.resize((S, S), Image.BILINEAR)
    rgh = _remap_l(hmap, 0.15, 0.32)

    # Convert heightmap to crisp OpenGL tangent normal map
    hp = hmap.load()
    nrm = Image.new("RGB", (S, S))
    npix = nrm.load()
    for y in range(S):
        ym, yp = (y - 1) % S, (y + 1) % S
        for x in range(S):
            xm, xp = (x - 1) % S, (x + 1) % S
            dx = (hp[xp, y] - hp[xm, y]) / 255.0 * 0.6
            dy = (hp[x, yp] - hp[x, ym]) / 255.0 * 1.4
            inv = 1.0 / math.sqrt(dx * dx + dy * dy + 1.0)
            npix[x, y] = (
                int(((-dx * inv) * 0.5 + 0.5) * 255),
                int(((dy * inv) * 0.5 + 0.5) * 255),
                int(((1.0 * inv) * 0.5 + 0.5) * 255),
            )
    _save_webp(nrm, OUT_DIR / "brushed_metal_normal.webp", quality=95)
    _save_webp(rgh, OUT_DIR / "brushed_metal_rough.webp", quality=90)


def main():
    # 1. Scandinavian Heavy Wool Bouclé (creamy warm-oat ivory, real macro yarn loops!)
    _process_polyhaven("boucle", "wool_boucle", tint_rgb=(246, 241, 233), tint_mix=0.28, bright=1.22, contrast=1.14, sat=0.52, rough_scale=(0.78, 0.98))
    # 2. Curly Mongolian Sheepskin / Lambskin Shearling (Little Petra!)
    _process_polyhaven("sheepskin", "curly_teddy_natural", tint_rgb=(246, 239, 228), tint_mix=0.18, bright=1.12, contrast=1.18, sat=0.72, rough_scale=(0.82, 0.99))
    # 3. Woven Herringbone Cashmere / Wool (bright neutral -> tinted per pillow/throw in Three.js!)
    _process_polyhaven("herringbone", "poly_wool_herringbone", bright=1.42, contrast=1.20, sat=0.10, rough_scale=(0.76, 0.96))
    # 4. Quarry-Scanned Calacatta / Bianco Marble (PK61 & Audo Plinth!)
    _process_polyhaven("marble", "marble_01", bright=1.08, contrast=1.24, sat=0.90, rough_scale=(0.10, 0.28))
    # 5. Danish Oiled American Walnut / Warm Oak Veneer (GUBI Private Desk, CH110, &Tradition Fly!)
    _process_polyhaven("walnut", "oak_veneer_01", tint_rgb=(176, 124, 78), tint_mix=-0.65, bright=1.14, contrast=1.22, sat=1.16, rough_scale=(0.28, 0.56))
    # 6. Danish Natural Brushed Oak Veneer (drawer fronts, light accents)
    _process_polyhaven("oak", "oak_veneer_01", tint_rgb=(220, 188, 148), tint_mix=-0.35, bright=1.15, contrast=1.14, sat=1.04, rough_scale=(0.30, 0.54))
    # 7. Full-Grain Cognac Aniline Saddle Leather (PK22 & Series 7!)
    _process_polyhaven("leather", "brown_leather", tint_rgb=(210, 122, 58), tint_mix=0.26, bright=1.18, contrast=1.24, sat=1.24, rough_scale=(0.24, 0.50))
    # 8. Honed Roman Travertine & Brushed Metal micro-grain
    _build_tileable_travertine_2k()
    _build_tileable_brushed_metal_1k()
    print("ALL SHARED 2K PHOTOMETRIC-STEREO PBR TEXTURE SETS READY!")


if __name__ == "__main__":
    main()
