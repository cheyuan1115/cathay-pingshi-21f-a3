"""Sculpt & RTX-4070 OptiX-bake the FINAL 6 Dual-UV high-poly furniture pieces so 100% of every room in Options 10 & 11
uses sculpted Blender 4.2 geometry + 2K Photometric-Stereo PBR (UV0) + 128-sample Cycles OptiX AO (UV1):
1. living_arc_lamp_hq: Sculptural Travertine/Marble-base cantilevered arc floor lamp + perforated brass dome shade
2. study_desktop_hq: Apple Studio Display + stitched cognac leather blotter + wireless keyboard + Louis Poulsen Panthella 320 lamp
3. study_murphy_bedding_hq: Cloth-Physics draped hotel duvet, cashmere runner, piped mattress & pillows for animated Murphy Bed
4. entry_bench_hq: Sculpted piped bouclé/leather entryway bench cushion + sculptural ceramic & brass valet tray
5. wetbar_coffee_hq: Sculpted La Marzocco espresso machine + ceramic cups + travertine pour-over coffee set for Wet Bar
6. bed2_guestbed_hq: 5ft Pale White Oak & Bouclé Double Guest Bed (Cloth-Physics duvet & throw) + twin travertine nightstands & lamps
"""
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


def _add_lathe(name, profile_rz, x, y, z, mat, segs=36):
    """Build a smooth lathe-revolved mesh from [(radius, local_y), ...] points."""
    bm = bmesh.new()
    rings = []
    for r, ly in profile_rz:
        ring = []
        for i in range(segs):
            a = (i / segs) * math.pi * 2.0
            ring.append(bm.verts.new(sc.pt(x + r * math.cos(a), y + ly, z + r * math.sin(a))))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(segs):
            inext = (i + 1) % segs
            bm.faces.new((rings[j][i], rings[j][inext], rings[j + 1][inext], rings[j + 1][i]))
    # Cap bottom & top
    bot_c = bm.verts.new(sc.pt(x, y + profile_rz[0][1], z))
    top_c = bm.verts.new(sc.pt(x, y + profile_rz[-1][1], z))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((bot_c, rings[0][inext], rings[0][i]))
        bm.faces.new((top_c, rings[-1][i], rings[-1][inext]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return sc.link_obj(name, mesh, mat)


# =====================================================================
# 1. LIVING ROOM SCULPTURAL ARC FLOOR LAMP (anchor X=3.56, Y=0.034, Z=8.12)
# =====================================================================
def build_living_arc_lamp_hq(m):
    """Flos Arco / GUBI-inspired sculptural cantilevered floor lamp: monolithic beveled marble plinth + brushed champagne arc + spun dome!"""
    # Monolithic beveled Calacatta marble plinth with brass foot ring
    sc.add_cyl("ArcFoot", 0.165, 0.172, 0.016, 0.0, 0.008, 0.0, m["LuxAccent"], segs=40, bevel=0.003)
    sc.add_box("ArcMarble", 0.24, 0.34, 0.24, 0.0, 0.185, 0.0, m["LuxMarble"], bevel=0.014, segs=3)
    sc.add_cyl("ArcCollar", 0.032, 0.042, 0.055, 0.0, 0.375, 0.0, m["LuxAccent"], segs=28, bevel=0.004)
    # Graceful continuous circular Flos Arco swept brushed-champagne arch (50 smooth samples — zero polygonal kinks!)
    arc_pts = []
    dx_end, dz_end = -0.52, 0.50
    horiz_span = math.hypot(dx_end, dz_end)  # ~0.721m
    ux, uz = dx_end / horiz_span, dz_end / horiz_span
    # Lower gentle sweep (14 pts) from marble collar Y=0.36 up to Y=1.52 with vertical tangent
    for i in range(14):
        t = i / 14.0
        s = (t ** 2) * 0.02
        y = 0.36 + t * 1.16
        arc_pts.append((ux * s, y, uz * s))
    # Smooth continuous elliptical rainbow arch (36 pts): starts vertical at (s=0.02, y=1.52), peaks at Y=2.24m, arrives at (-0.52, 2.07, 0.50)
    ang_start = math.pi
    ang_end = 0.84  # sin=0.745 -> y = 1.52 + 0.72*0.745 = 2.056m, cos=0.667
    rx_s = (horiz_span - 0.02) / (1.0 + math.cos(ang_end))
    cx_s = 0.02 + rx_s
    cy_y, ry_y = 1.52, 0.72
    for i in range(36):
        u = i / 35.0
        ang = ang_start + (ang_end - ang_start) * u
        s = cx_s + rx_s * math.cos(ang)
        y = cy_y + ry_y * math.sin(ang)
        arc_pts.append((ux * s, y, uz * s))
    end_x, end_y, end_z = arc_pts[-1]
    sc.add_tube_curve("ArcStem", arc_pts, 0.0115, m["LuxAccent"], segs=18, bevel_res=24)
    # Sculpted spun metal hemisphere shade + top brass finial + inner opal glass diffuser meeting arch tip cleanly!
    sc.add_sphere("ArcShade", 0.155, end_x, end_y - 0.145, end_z, m["LuxAccent"], segs=40, rings=24, hemi=True)
    sc.add_cyl("ArcNeck", 0.022, 0.028, 0.042, end_x, end_y + 0.012, end_z, m["LuxAccent"], segs=24, bevel=0.004)
    sc.add_sphere("ArcDiffuser", 0.115, end_x, end_y - 0.155, end_z, m["LuxCeramicL"], segs=28, rings=16)


# =====================================================================
# 2. STUDY DESKTOP SUITE (anchor = desk group X=4.64, Y=0, Z=9.83)
# =====================================================================
def build_study_desktop_hq(m):
    """Apple Studio Display + stitched cognac leather desk blotter + machined wireless keyboard & mouse + Louis Poulsen Panthella 320 Lamp!"""
    # 1. Stitched cognac saddle-leather desk blotter (top of desk = Y=0.761)
    sc.add_box("Blotter", 0.38, 0.008, 0.76, 0.08, 0.765, 0.04, m["LuxLeather"], bevel=0.003, segs=2)
    # 2. Ultra-thin Apple Studio Display (machined brushed aluminum back/stand + obsidian glass display)
    sc.add_box("MonFoot", 0.145, 0.008, 0.22, -0.13, 0.765, 0.04, m["LuxSteel"], bevel=0.003, segs=2)
    sc.add_box("MonArm", 0.014, 0.19, 0.048, -0.175, 0.855, 0.04, m["LuxSteel"], bevel=0.003, segs=2, rot_three=(0, 0, -0.14))
    sc.add_box("MonBack", 0.016, 0.365, 0.625, -0.155, 1.035, 0.04, m["LuxSteel"], bevel=0.005, segs=3)
    sc.add_box("MonScreen", 0.005, 0.345, 0.605, -0.144, 1.035, 0.04, m["LuxDark"], bevel=0.002, segs=2)
    # 3. Sculpted aluminum wireless keyboard + low-profile mouse
    sc.add_box("Keyboard", 0.115, 0.010, 0.31, 0.10, 0.774, 0.00, m["LuxSteel"], bevel=0.003, segs=2, rot_three=(0, 0, -0.04))
    sc.add_box("KeyCaps", 0.095, 0.005, 0.285, 0.10, 0.781, 0.00, m["LuxCeramicL"], bevel=0.001, segs=1, rot_three=(0, 0, -0.04))
    sc.add_plush_cushion("Mouse", 0.105, 0.024, 0.060, 0.11, 0.778, 0.24, m["LuxCeramicL"], crown=0.008, crease=0.001, piping=False)
    # 4. Authentic Louis Poulsen Panthella 320 Table Lamp (lathe-turned organic trumpet base + opal hemisphere + brass finial!)
    _add_lathe("PanthellaBase", [
        (0.088, 0.000), (0.085, 0.012), (0.064, 0.032), (0.038, 0.075),
        (0.022, 0.140), (0.016, 0.230), (0.015, 0.295), (0.026, 0.315)
    ], -0.08, 0.761, -0.60, m["LuxAccent"], segs=36)
    sc.add_sphere("PanthellaShade", 0.152, -0.08, 1.045, -0.60, m["LuxCeramicL"], segs=40, rings=24, hemi=True)
    sc.add_sphere("PanthellaFinial", 0.015, -0.08, 1.202, -0.60, m["LuxAccent"], segs=20, rings=14)
    # 5. Sculpted stoneware pen cup + stacked design monographs on opposite desk corner
    sc.add_box("DeskBookA", 0.22, 0.024, 0.28, -0.04, 0.773, 0.62, m["LuxFabric"], bevel=0.003, segs=2, rot_three=(0, 0.06, 0))
    sc.add_box("DeskBookB", 0.19, 0.020, 0.25, -0.04, 0.795, 0.62, m["LuxPillowB"], bevel=0.003, segs=2, rot_three=(0, -0.05, 0))
    sc.add_cyl("PenCup", 0.034, 0.038, 0.095, 0.08, 0.809, -0.44, m["LuxCeramicD"], segs=28, bevel=0.004)


# =====================================================================
# 3. STUDY ANIMATED MURPHY BED CLOTH-PHYSICS BEDDING (anchor = bedPivot)
# =====================================================================
def build_study_murphy_bedding_hq(m):
    """High-poly piped single mattress + real Blender Cloth Physics duvet & runner + plump pillows inside study bedPivot!
    Local origin = bedPivot; bed stretches local X=-1.98..0, Z=-0.49..+0.49, resting on panel top Y=-0.02."""
    mat_objs = sc.add_plush_cushion("MurphyMatt", 1.94, 0.18, 0.94, -0.99, 0.082, 0.0, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
    duv_m = wh._add_cloth_duvet("MurphyDuvet", [mat_objs[0]], -1.24, 0.24, 0.0, 1.46, 1.04, m["LuxFabric"])
    wh._add_cloth_duvet("MurphyRunner", [mat_objs[0], duv_m], -1.72, 0.31, 0.0, 0.48, 1.08, m["LuxPillowB"])
    sc.add_plush_cushion("MurphyPilA", 0.34, 0.13, 0.58, -0.24, 0.22, 0.0, m["LuxFabric"], crown=0.028, crease=0.007, rot_three=(0, 0, 0.24), piping=True)
    sc.add_plush_cushion("MurphyPilB", 0.20, 0.11, 0.44, -0.42, 0.23, 0.0, m["LuxPillowA"], crown=0.024, crease=0.006, rot_three=(0, 0, 0.18), piping=True)


# =====================================================================
# 4. ENTRYWAY SCULPTED BENCH CUSHION + VALET TRAY (anchor X=0.335, Y=0.44, Z=1.95)
# =====================================================================
def build_entry_bench_hq(m):
    """Sculpted piped creamy bouclé/leather bench seat cushion + cognac throw bolster + travertine & brass entryway valet tray on key ledge!"""
    sc.add_plush_cushion("EntryBenchPad", 0.45, 0.068, 0.76, 0.0, 0.034, 0.0, m["LuxFabric"], crown=0.018, crease=0.005, piping=True)
    sc.add_plush_cushion("EntryBolster", 0.13, 0.13, 0.38, -0.13, 0.125, -0.16, m["LuxLeather"], crown=0.024, crease=0.005, piping=True)
    # Key ledge styling (world X=0.19 -> local X=-0.145, world Y=1.062 -> local Y=0.622)
    sc.add_box("EntryValet", 0.11, 0.018, 0.22, -0.145, 0.632, 0.14, m["LuxTravertine"], bevel=0.004, segs=2)
    sc.add_cyl("EntryDiffuser", 0.028, 0.032, 0.082, -0.145, 0.664, -0.14, m["LuxCeramicL"], segs=28, bevel=0.006)
    for rx, rz in [(-0.01, -0.01), (0.012, 0.005), (-0.005, 0.014)]:
        sc.add_cyl(f"Reed{rx}_{rz}", 0.0022, 0.0022, 0.16, -0.145 + rx, 0.74, -0.14 + rz, m["LuxWood"], segs=8, rot_three=(rz * 6.0, 0, -rx * 6.0))


# =====================================================================
# 5. WET BAR ESPRESSO & TEA STUDIO SET (anchor X=4.16, Y=0.896, Z=4.12)
# =====================================================================
def build_wetbar_coffee_hq(m):
    """Sculpted La Marzocco Linea Micra-inspired espresso machine (brushed stainless steel + walnut paddles + cups) + travertine pour-over tea set!"""
    # Espresso machine facing West (-X) on Wet Bar countertop
    sc.add_box("EspBase", 0.34, 0.038, 0.28, 0.02, 0.019, -0.16, m["LuxSteel"], bevel=0.005, segs=2)
    sc.add_box("EspBody", 0.26, 0.30, 0.27, 0.06, 0.185, -0.16, m["LuxCeramicL"], bevel=0.010, segs=3)
    sc.add_box("EspHead", 0.12, 0.12, 0.25, -0.08, 0.265, -0.16, m["LuxSteel"], bevel=0.008, segs=3)
    # Brushed steel grouphead + sculpted walnut portafilter handle
    sc.add_cyl("EspGroup", 0.044, 0.044, 0.055, -0.09, 0.190, -0.16, m["LuxSteel"], segs=28, bevel=0.003)
    sc.add_cyl("Portafilter", 0.013, 0.018, 0.135, -0.17, 0.178, -0.16, m["LuxWood"], segs=20, bevel=0.004, rot_three=(0, 0, math.pi / 2 - 0.12))
    # Steam wand + brass gauge dial
    sc.add_tube_curve("SteamWand", [(-0.08, 0.22, -0.08), (-0.12, 0.16, -0.05), (-0.13, 0.09, -0.06)], 0.0045, m["LuxSteel"], segs=8, bevel_res=10)
    sc.add_cyl("GaugeDial", 0.022, 0.022, 0.008, -0.142, 0.275, -0.22, m["LuxAccent"], segs=24, bevel=0.002, rot_three=(0, 0, math.pi / 2))
    # Stacked porcelain espresso cups on top warmer tray
    for cz in [-0.21, -0.11]:
        sc.add_cyl(f"EspCup{cz}", 0.028, 0.022, 0.052, 0.06, 0.362, cz, m["LuxCeramicL"], segs=24, bevel=0.004)
    # Travertine coffee/tea tray + sculptural matte ceramic kettle + ceramic mugs (Z=+0.22)
    sc.add_box("BarTray", 0.26, 0.018, 0.34, -0.02, 0.009, 0.24, m["LuxTravertine"], bevel=0.005, segs=2)
    _add_lathe("Kettle", [
        (0.068, 0.00), (0.066, 0.02), (0.056, 0.10), (0.044, 0.145), (0.046, 0.155), (0.018, 0.170)
    ], 0.01, 0.018, 0.18, m["LuxCeramicD"], segs=32)
    sc.add_tube_curve("KettleSpout", [(-0.04, 0.05, 0.18), (-0.085, 0.09, 0.18), (-0.105, 0.155, 0.18)], 0.006, m["LuxCeramicD"], segs=10, bevel_res=12)
    sc.add_tube_curve("KettleHandle", [(0.052, 0.13, 0.18), (0.098, 0.12, 0.18), (0.092, 0.05, 0.18), (0.062, 0.045, 0.18)], 0.0065, m["LuxWood"], segs=10, bevel_res=12)
    for i, (mx, mz) in enumerate([(-0.06, 0.32), (0.04, 0.34)]):
        sc.add_cyl(f"TeaMug{i}", 0.032, 0.028, 0.072, mx, 0.054, mz, m["LuxCeramicL"], segs=24, bevel=0.004)


# =====================================================================
# 6. BEDROOM 2 PURE 5FT GUEST DOUBLE BED SUITE (anchor X=8.48, Y=0.02, Z=5.20)
# Used when user toggles Closet Mode to 'master_full' or 'corridor' (keeps Bed 2 as a 5ft guest room!)
# =====================================================================
def build_bed2_guestbed_hq(m):
    """5ft (152x192cm) Pale White Oak & Bouclé Luxury Guest Double Bed (Cloth-Physics duvet & throw) + Twin Travertine Nightstands & Opal Lamps!"""
    # Recessed dark plinth + Pale White Oak floating platform frame (facing South +Z, headboard against North wall local Z=-0.96!)
    sc.add_box("G2Shadow", 1.46, 0.12, 1.82, 0.0, 0.06, 0.0, m["LuxDark"], bevel=0.004)
    sc.add_box("G2Frame", 1.64, 0.17, 2.00, 0.0, 0.21, 0.0, m["LuxCabDoor"], bevel=0.010, segs=3)
    # Piped creamy bouclé upholstered headboard + wide Pale White Oak trim backing
    sc.add_box("G2HeadBack", 1.72, 0.96, 0.045, 0.0, 0.68, -0.97, m["LuxCabDoor"], bevel=0.006, segs=2)
    sc.add_plush_cushion("G2HeadPad", 1.62, 0.86, 0.095, 0.0, 0.70, -0.91, m["LuxFabric"], crown=0.020, crease=0.005, piping=True)
    # Plush 5ft pocket-spring mattress + Blender Cloth Physics draped duvet & sage runner
    mat_objs = sc.add_plush_cushion("G2Matt", 1.52, 0.23, 1.88, 0.0, 0.405, 0.02, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
    duv_g2 = wh._add_cloth_duvet("G2Duvet", [mat_objs[0]], 0.0, 0.58, 0.24, 1.66, 1.48, m["LuxFabric"])
    wh._add_cloth_duvet("G2Runner", [mat_objs[0], duv_g2], 0.0, 0.66, 0.74, 1.72, 0.54, m["LuxPillowA"])
    # 2 plump piped sleeping pillows + terracotta herringbone lumbar cushion
    for i, px in enumerate([-0.36, 0.36]):
        sc.add_plush_cushion(f"G2Pil{i}", 0.58, 0.14, 0.36, px, 0.58, -0.66, m["LuxFabric"], crown=0.032, crease=0.008, rot_three=(0.30, 0, 0), piping=True)
    sc.add_plush_cushion("G2Lumbar", 0.64, 0.24, 0.13, 0.0, 0.60, -0.48, m["LuxPillowB"], crown=0.026, crease=0.006, rot_three=(0.22, 0, 0), piping=True)
    # Twin matching floating Pale White Oak nightstands + travertine tops + brushed champagne brass opal globe lamps
    for i, nx in enumerate([-1.08, 1.08]):
        sc.add_box(f"G2NSBody{i}", 0.44, 0.22, 0.40, nx, 0.38, -0.78, m["LuxCabDoor"], bevel=0.008, segs=3)
        sc.add_box(f"G2NSTop{i}",  0.45, 0.020, 0.41, nx, 0.50, -0.78, m["LuxTravertine"], bevel=0.004, segs=2)
        sc.add_cyl(f"G2NSPull{i}", 0.0055, 0.0055, 0.14, nx, 0.38, -0.575, m["LuxAccent"], segs=14, bevel=0.002, rot_three=(0, 0, math.pi / 2))
        sc.add_cyl(f"G2LampBase{i}", 0.044, 0.028, 0.11, nx, 0.565, -0.78, m["LuxAccent"], segs=24, bevel=0.003)
        sc.add_sphere(f"G2LampDome{i}", 0.078, nx, 0.675, -0.78, m["LuxCeramicL"], segs=28, rings=18)


FINAL_BUILDERS = [
    ("living_arc_lamp_hq",      build_living_arc_lamp_hq,      0.0),
    ("study_desktop_hq",        build_study_desktop_hq,        0.761),
    ("study_murphy_bedding_hq", build_study_murphy_bedding_hq, -0.02),
    ("entry_bench_hq",          build_entry_bench_hq,          0.0),
    ("wetbar_coffee_hq",        build_wetbar_coffee_hq,        0.0),
    ("bed2_guestbed_hq",        build_bed2_guestbed_hq,        0.0),
]


def main():
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    for stem, fn, floor_y in FINAL_BUILDERS:
        if only and stem not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc.configure_cycles_4070()
        mats = sc.make_materials()
        fn(mats)
        duv.export_dual_uv(stem, floor_y=floor_y)
    print("ALL 6 FINAL WHOLE-HOME FURNITURE DUAL-UV ASSETS + 128SPP OPTIX AO COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
