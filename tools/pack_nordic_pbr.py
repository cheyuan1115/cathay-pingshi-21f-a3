"""Pack RTX 4070 Cycles-baked 2K PBR PNGs into AAA WebP maps (albedo + normal + ORM[AO/Rough/Metal])."""
from pathlib import Path
from PIL import Image

OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "models" / "nordic_icons"

STEMS = [
    "sofa_audo_eave",
    "sofa_fritz_lune",
    "sofa_tradition_fly",
    "table_gubi_epic",
    "table_fritz_pk61",
    "table_audo_plinth",
    "lounge_little_petra",
    "lounge_fritz_pk22",
    "desk_gubi_private",
    "desk_ch110",
    "chair_audo_harbour",
    "chair_fritz_series7",
]

for stem in STEMS:
    p_alb = OUT_DIR / f"{stem}_albedo.png"
    p_nrm = OUT_DIR / f"{stem}_normal.png"
    p_rgh = OUT_DIR / f"{stem}_rough.png"
    p_met = OUT_DIR / f"{stem}_metal.png"
    p_ao  = OUT_DIR / f"{stem}_ao.png"
    if not (p_alb.exists() and p_nrm.exists() and p_rgh.exists() and p_met.exists() and p_ao.exists()):
        print(f"SKIP {stem}: missing baked PNGs")
        continue

    # 1. Albedo (sRGB 2K WebP, high quality)
    alb = Image.open(p_alb).convert("RGB")
    alb_out = OUT_DIR / f"{stem}_albedo.webp"
    alb.save(alb_out, "WEBP", quality=92, method=5)

    # 2. Tangent-Space Normal Map (2K WebP, quality=96 so normal micro-relief stays razor sharp!)
    nrm = Image.open(p_nrm).convert("RGB")
    nrm_out = OUT_DIR / f"{stem}_normal.webp"
    nrm.save(nrm_out, "WEBP", quality=96, method=5)

    # 3. Packed ORM Texture: R = Cycles OptiX AO, G = Roughness, B = Metallic
    ao_g  = Image.open(p_ao).convert("L")
    rgh_g = Image.open(p_rgh).convert("L")
    met_g = Image.open(p_met).convert("L")
    orm = Image.merge("RGB", (ao_g, rgh_g, met_g))
    orm_out = OUT_DIR / f"{stem}_orm.webp"
    orm.save(orm_out, "WEBP", quality=93, method=5)

    # Keep a fresh *_ao.webp copy only if needed? Remove intermediate PNGs!
    for p in (p_alb, p_nrm, p_rgh, p_met, p_ao):
        p.unlink(missing_ok=True)
    # Remove old separate *_ao.webp so repo stays clean
    (OUT_DIR / f"{stem}_ao.webp").unlink(missing_ok=True)

    print(
        f"PACKED {stem}: albedo={alb_out.stat().st_size//1024}KB, "
        f"normal={nrm_out.stat().st_size//1024}KB, orm={orm_out.stat().st_size//1024}KB"
    )
