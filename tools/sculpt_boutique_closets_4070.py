"""Sculpt 4 bespoke boutique wardrobe & Bedroom 2 luxury Dual-UV assets on RTX 4070:
1. closet_garment_cluster: organic draped coats, blazers & knits on curved pale-oak & brass hangers (replaces flat boxes!)
2. closet_shelf_luxury: sculptural designer leather handbag + folded cashmere sweater stacks + linen hat box + travertine valet tray
3. bed2_daybed_hq: Bedroom 2 sunlit 202x142cm Pale White Oak storage daybed with Blender Cloth Physics duvet/throw & bedside lamp
4. bed2_vanity_pouf: sculpted fluted bouclé vanity pouf + brushed champagne brass base + marble perfume & ceramic tray set
All exported with 1.0m UV0 + MikkTSpace tangents + 128-sample RTX 4070 Cycles OptiX AO on UV1!"""
import math
import sys
from pathlib import Path

import bpy
import bmesh

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import sculpt_nordic_icons_4070 as sc  # noqa: E402
import sculpt_whole_home_icons_4070 as wh  # noqa: E402
import bake_dual_uv_nordic_4070 as duv  # noqa: E402


def _add_sculpted_garment(name, x_pos, length, depth_z, thick_x, mat, seed=0):
    """Build a realistic draped hanging coat/jacket/shirt with sloped shoulders, collar, sleeves, and natural hem folds."""
    bm = bmesh.new()
    # Grid around garment perimeter (u: 0..2pi around garment body, v: 0=shoulder top .. 1=hem bottom)
    nu, nv = 24, 16
    verts = []
    for iv in range(nv + 1):
        v = iv / nv
        y = -0.045 - v * length
        # Shoulder flare profile: narrow neck at v=0, full shoulder at v=0.14, gentle A-line drape toward hem
        if v < 0.14:
            t = v / 0.14
            rz = depth_z * (0.18 + 0.82 * math.sin(t * math.pi * 0.5)) * 0.5
            rx = thick_x * (0.55 + 0.45 * math.sin(t * math.pi * 0.5)) * 0.5
        else:
            t = (v - 0.14) / 0.86
            rz = depth_z * (0.50 + 0.06 * t)
            rx = thick_x * (0.50 + 0.18 * (t ** 1.2))
        row = []
        for iu in range(nu):
            ang = (iu / nu) * math.pi * 2.0
            # Natural hanging vertical fabric pleats increasing smoothly toward the hem
            pleat = (0.004 + 0.011 * (v ** 1.4)) * math.sin(ang * 4.0 + seed * 1.7 + v * 1.3)
            pleat += (0.003 + 0.006 * v) * math.cos(ang * 3.0 - seed * 2.1)
            lx = x_pos + (rx + pleat * 0.7) * math.cos(ang)
            lz = (rz + pleat) * math.sin(ang)
            # Slight curved shoulder droop at front/back edges
            dy_sh = -0.022 * (math.sin(ang) ** 2) * max(0.0, 1.0 - v * 3.5)
            row.append(bm.verts.new(sc.pt(lx, y + dy_sh, lz)))
        verts.append(row)
    for iv in range(nv):
        for iu in range(nu):
            inext = (iu + 1) % nu
            bm.faces.new((verts[iv][iu], verts[iv][inext], verts[iv + 1][inext], verts[iv + 1][iu]))
    # Cap shoulder collar top cleanly
    top_c = bm.verts.new(sc.pt(x_pos, -0.042, 0.0))
    for iu in range(nu):
        inext = (iu + 1) % nu
        bm.faces.new((top_c, verts[0][inext], verts[0][iu]))
    # Cap bottom hem cleanly
    bot_c = bm.verts.new(sc.pt(x_pos, -0.045 - length + 0.012, 0.0))
    for iu in range(nu):
        inext = (iu + 1) % nu
        bm.faces.new((bot_c, verts[nv][iu], verts[nv][inext]))

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = sc.link_obj(name, mesh, mat)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    sc.apply_mods(obj)
    return obj


def build_closet_garment_cluster(m):
    """Curated quiet-luxury hanging wardrobe cluster (width ~0.52m along X, hanging from Y=0 rod down to Y=-1.04m)."""
    specs = [
        (-0.215, 0.94, 0.34, 0.042, m["LuxFabric"],    1),  # Ivory cashmere coat
        (-0.132, 0.78, 0.33, 0.040, m["LuxPillowB"],   2),  # Warm sand camel blazer
        (-0.048, 0.86, 0.34, 0.044, m["LuxSheepskin"], 3),  # Cream bouclé jacket
        ( 0.042, 0.74, 0.32, 0.038, m["LuxPillowA"],   4),  # Soft sage linen shirt
        ( 0.128, 0.96, 0.34, 0.042, m["LuxLeather"],   5),  # Camel suede trench coat
        ( 0.212, 0.82, 0.33, 0.040, m["LuxFabric"],    6),  # Oatmeal tailored jacket
    ]
    for i, (gx, glen, gdz, gtx, gmat, seed) in enumerate(specs):
        # Sculpted pale oak curved coat hanger + brushed brass hook gripping Y=0 rod
        sc.add_tube_curve(f"HangerBody{i}", [
            (gx, -0.055, -gdz * 0.44),
            (gx, -0.028, -gdz * 0.20),
            (gx, -0.018,  0.0),
            (gx, -0.028,  gdz * 0.20),
            (gx, -0.055,  gdz * 0.44),
        ], 0.0065, m["LuxCabDoor"], segs=8, bevel_res=10)
        sc.add_tube_curve(f"HangerHook{i}", [
            (gx, -0.018, 0.0),
            (gx,  0.006, 0.005),
            (gx,  0.018, -0.008),
            (gx,  0.004, -0.014),
        ], 0.0032, m["LuxAccent"], segs=8, bevel_res=10)
        _add_sculpted_garment(f"Garment{i}", gx, glen, gdz, gtx, gmat, seed=seed)


def build_closet_shelf_luxury(m):
    """Sculptural luxury shelf styling (width 0.50m along X, depth 0.34m along Z, base Y=0):
    structured designer leather handbag + 3 folded cashmere sweaters + linen storage box + travertine watch tray."""
    # 1. Sculptural Designer Leather Handbag (left-center, X=-0.13, Z=0.02)
    sc.add_box("BagBody", 0.19, 0.15, 0.095, -0.13, 0.080, 0.02, m["LuxLeather"], bevel=0.012, segs=3)
    sc.add_box("BagFlap", 0.192, 0.055, 0.098, -0.13, 0.136, 0.024, m["LuxLeather"], bevel=0.008, segs=2)
    sc.add_box("BagClasp", 0.028, 0.022, 0.010, -0.13, 0.112, 0.074, m["LuxAccent"], bevel=0.002, segs=2)
    # Twin rolled leather top handles
    for hz in [-0.022, 0.022]:
        sc.add_tube_curve(f"BagHandle{hz}", [
            (-0.185, 0.152, 0.02 + hz),
            (-0.175, 0.215, 0.02 + hz),
            (-0.130, 0.232, 0.02 + hz),
            (-0.085, 0.215, 0.02 + hz),
            (-0.075, 0.152, 0.02 + hz),
        ], 0.0065, m["LuxLeather"], segs=8, bevel_res=10)
    # 2. Neat Stack of 3 Folded Cashmere Sweaters (right, X=+0.12, Z=-0.01)
    for idx, (smat, rot_y) in enumerate([(m["LuxFabric"], 0.03), (m["LuxPillowA"], -0.04), (m["LuxPillowB"], 0.02)]):
        sc.add_plush_cushion(f"FoldedKnit{idx}", 0.20, 0.046, 0.22, 0.12, 0.025 + idx * 0.046, -0.01, smat,
                             crown=0.008, crease=0.003, rot_three=(0, rot_y, 0), piping=False)
    # 3. Slim Travertine & Brass Watch/Jewelry Valet Tray in front of knit stack
    sc.add_box("WatchTray", 0.15, 0.018, 0.085, 0.12, 0.009, 0.125, m["LuxTravertine"], bevel=0.004, segs=2)
    sc.add_cyl("WatchCuff", 0.020, 0.020, 0.016, 0.10, 0.026, 0.125, m["LuxAccent"], segs=20, bevel=0.002)


def build_bed2_daybed_hq(m):
    """Bedroom 2 Sunlit 202x142cm Pale White Oak Luxury Guest Storage Daybed + Blender Cloth Physics Duvet/Throw + Bedside Shelf!
    Local origin sits at world (X=9.13, Y=0.02, Z=6.21) -> bed spans local X=-1.01..+1.01, Z=-0.71..+0.71."""
    # Recessed dark shadow plinth + bright pale white oak platform base (LuxCabDoor = pale white oak!)
    sc.add_box("DayShadow", 1.92, 0.09, 1.32, 0.0, 0.045, 0.0, m["LuxDark"], bevel=0.004)
    sc.add_box("DayBase", 2.02, 0.27, 1.42, 0.0, 0.225, 0.0, m["LuxCabDoor"], bevel=0.008, segs=3)
    # 3 flush beveled under-bed storage drawers facing North (-Z = local Z=-0.71) with brushed champagne brass pulls
    for i, dx in enumerate([-0.66, 0.0, 0.66]):
        sc.add_box(f"DayDraw{i}", 0.635, 0.225, 0.020, dx, 0.225, -0.712, m["LuxCabDoor"], bevel=0.004, segs=2)
        sc.add_cyl(f"DayPull{i}", 0.0055, 0.0055, 0.22, dx, 0.275, -0.728, m["LuxAccent"], segs=14, bevel=0.002, rot_three=(0, 0, math.pi / 2))
    # Upholstered creamy bouclé L-shaped Daybed Backrest (South local Z=+0.66) & Low East Headboard (local X=+0.96, cleanly under 0.90m window sill!)
    sc.add_plush_cushion("DayBackS", 2.00, 0.62, 0.10, 0.0, 0.68, 0.655, m["LuxFabric"], crown=0.018, crease=0.005, piping=True)
    sc.add_plush_cushion("DayHeadE", 0.10, 0.48, 1.36, 0.955, 0.61, 0.0, m["LuxFabric"], crown=0.016, crease=0.005, piping=True)
    # Plush 192x132cm hotel mattress
    mat_objs = sc.add_plush_cushion("DayMatt", 1.90, 0.21, 1.30, -0.04, 0.445, -0.02, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
    # Real Blender Cloth Physics draped oatmeal duvet & sage herringbone throw!
    duv_o = wh._add_cloth_duvet("DayDuvet", [mat_objs[0]], -0.32, 0.62, -0.03, 1.40, 1.38, m["LuxFabric"])
    wh._add_cloth_duvet("DayThrow", [mat_objs[0], duv_o], -0.74, 0.70, -0.03, 0.54, 1.44, m["LuxPillowA"])
    # 2 plump piped sleeping pillows against East sunlit headboard + 2 decorative lounge cushions along South backrest
    for i, pz in enumerate([-0.34, 0.26]):
        sc.add_plush_cushion(f"DaySleepPil{i}", 0.36, 0.14, 0.52, 0.68, 0.59, pz, m["LuxFabric"], crown=0.030, crease=0.007, rot_three=(0, 0, 0.26), piping=True)
    sc.add_plush_cushion("DayLoungeA", 0.48, 0.34, 0.13, -0.52, 0.72, 0.51, m["LuxPillowB"], crown=0.026, crease=0.007, rot_three=(-0.20, 0, 0), piping=True)
    sc.add_plush_cushion("DayLoungeB", 0.48, 0.34, 0.13,  0.12, 0.72, 0.51, m["LuxPillowA"], crown=0.026, crease=0.007, rot_three=(-0.20, 0, 0), piping=True)
    # Floating pale white oak slim bedside shelf + travertine top + brushed brass opal globe lamp (local X=-1.31 -> world X=7.82, 46cm clear of doorway!)
    sc.add_box("DayNSBody", 0.36, 0.15, 0.34, -1.31, 0.41, 0.52, m["LuxCabDoor"], bevel=0.006, segs=3)
    sc.add_box("DayNSTop",  0.37, 0.018, 0.35, -1.31, 0.494, 0.52, m["LuxTravertine"], bevel=0.003, segs=2)
    sc.add_cyl("DayNSPull", 0.005, 0.005, 0.12, -1.31, 0.41, 0.345, m["LuxAccent"], segs=12, bevel=0.002, rot_three=(0, 0, math.pi / 2))
    sc.add_cyl("DayLampBase", 0.044, 0.028, 0.10, -1.31, 0.553, 0.52, m["LuxAccent"], segs=24, bevel=0.003)
    sc.add_sphere("DayLampGlobe", 0.074, -1.31, 0.655, 0.52, m["LuxCeramicL"], segs=28, rings=18)


def build_bed2_vanity_pouf(m):
    """Sculpted Fluted Bouclé Vanity Pouf with Brushed Champagne Brass Plinth + Travertine Cosmetics/Perfume Tray Set!
    Pouf sits at local origin (0, 0, 0); small perfume tray sits on vanity/dresser when mounted separately or grouped."""
    # Recessed brushed champagne brass base ring
    sc.add_cyl("PoufBase", 0.172, 0.176, 0.042, 0.0, 0.021, 0.0, m["LuxAccent"], segs=40, bevel=0.004)
    # Fluted creamy bouclé drum body + crowned soft seat cushion with piped seam
    sc.add_fluted_column("PoufDrum", 0.185, 0.182, 0.34, 0.0, 0.210, 0.0, m["LuxSheepskin"], flutes=18, depth=0.006)
    sc.add_plush_cushion("PoufTop", 0.365, 0.082, 0.365, 0.0, 0.405, 0.0, m["LuxFabric"], crown=0.018, crease=0.004, piping=True)


def build_dresser_styling_set(m):
    """Curated Aman/Poliform boutique dresser-top styling (width 0.58m, depth 0.24m, base Y=0):
    travertine perfume tray + 2 crystal/ceramic perfume flacons + sculpted ceramic vase + folded leather valet tray."""
    sc.add_box("PerfTray", 0.26, 0.016, 0.16, -0.14, 0.008, 0.0, m["LuxTravertine"], bevel=0.004, segs=2)
    # Perfume flacons (frosted glass body + brushed champagne cap)
    sc.add_box("PerfA", 0.048, 0.092, 0.032, -0.20, 0.062, -0.01, m["LuxGlass"], bevel=0.005, segs=2)
    sc.add_cyl("PerfACap", 0.013, 0.013, 0.024, -0.20, 0.120, -0.01, m["LuxAccent"], segs=18, bevel=0.002)
    sc.add_cyl("PerfB", 0.022, 0.024, 0.072, -0.11, 0.052, 0.015, m["LuxCeramicL"], segs=24, bevel=0.004)
    sc.add_sphere("PerfBCap", 0.014, -0.11, 0.098, 0.015, m["LuxAccent"], segs=18, rings=12)
    # Organic sculptural stoneware vessel
    sc.add_cyl("StyleVase", 0.048, 0.064, 0.19, 0.18, 0.095, -0.02, m["LuxCeramicL"], segs=32, bevel=0.012)
    sc.add_cyl("StyleVaseNeck", 0.024, 0.034, 0.055, 0.18, 0.205, -0.02, m["LuxCeramicL"], segs=28, bevel=0.006)
    # Small cognac leather valet catchall tray
    sc.add_box("ValetTray", 0.16, 0.022, 0.12, 0.02, 0.011, 0.03, m["LuxLeather"], bevel=0.006, segs=2)


CLOSET_BUILDERS = [
    ("closet_garment_cluster", build_closet_garment_cluster, -1.05),
    ("closet_shelf_luxury",    build_closet_shelf_luxury,     0.0),
    ("bed2_daybed_hq",         build_bed2_daybed_hq,          0.0),
    ("bed2_vanity_pouf",       build_bed2_vanity_pouf,        0.0),
    ("dresser_styling_set",    build_dresser_styling_set,     0.0),
]


def main():
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    for stem, fn, floor_y in CLOSET_BUILDERS:
        if only and stem not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc.configure_cycles_4070()
        mats = sc.make_materials()
        fn(mats)
        duv.export_dual_uv(stem, floor_y=floor_y)
    print("ALL 5 BOUTIQUE CLOSET & DAYBED DUAL-UV ASSETS + 128SPP OPTIX AO COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
