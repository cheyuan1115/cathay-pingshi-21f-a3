"""RTX 4070 Sculpted Dual-UV Assets for Option 11 Custom Layout:
1. study_daybed_hq.glb  + _ao.webp: Built-in Italian Single Window Daybed (2.14m x 0.98m) along Study South Window
   with floating recessed plinth, 3 beveled cashmere storage drawers, brushed-champagne pulls,
   cloth-inflated 195x92cm mattress, folded linen duvet, cashmere runner & layered bolster/accent pillows!
2. bed2_twinbeds_hq.glb + _ao.webp: 5-Star Hotel Twin Guest Suite (2 x 104x196cm Single Beds flanking
   a shared 52cm travertine & pale-oak nightstand with sculptural brass lamp + 2.72m full-width fluted headboard!)
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import sculpt_nordic_icons_4070 as sc  # noqa: E402
import bake_dual_uv_nordic_4070 as duv  # noqa: E402

OUT_DIR = REPO_ROOT / "assets" / "models" / "nordic_icons"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def add_cloth_pillow(name, wx, hy, dz, cx, cy, cz, mat, rot_three=(0, 0, 0), crown=0.032, pinch=0.14):
    """Sculpted pillow with crisp piped seams & soft organic center chop."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=10, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        r = math.sqrt(min(1.0, (nx * nx + nz * nz) * 0.5))
        bulge = math.cos(r * math.pi * 0.46)
        chop = -0.012 * math.exp(-((nx * 2.4) ** 2)) * max(0.0, ny)
        seam = 1.0 - pinch * (1.0 - bulge)
        x = nx * 0.5 * wx * (0.94 + 0.06 * bulge)
        y = ny * 0.5 * hy * (0.38 + 0.62 * bulge) + crown * bulge * (1 if ny >= 0 else -0.6) + chop
        z = nz * 0.5 * dz * seam
        v.co = sc.pt(x, y, z)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = sc.link_obj(name, mesh, mat)
    obj.location = sc.pt(cx, cy, cz)
    obj.rotation_euler = (rot_three[0], rot_three[2], rot_three[1])
    return obj


def add_draped_duvet(name, wx, hy, dz, cx, cy, cz, mat, seed=0.0):
    """Sculpted hotel duvet with soft gravity drape & subtle organic cloth folds."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=16, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        edge_drop = -0.028 * (max(0.0, abs(nx) - 0.72) ** 2 + max(0.0, abs(nz) - 0.75) ** 2) * 3.5
        ripple = 0.008 * math.sin(nx * 5.2 + seed) * math.cos(nz * 4.1 - seed * 0.7) * (0.4 + 0.6 * max(0.0, ny))
        puff = 0.016 * math.cos(min(1.0, abs(nx)) * math.pi * 0.42) * math.cos(min(1.0, abs(nz)) * math.pi * 0.42)
        x = nx * 0.5 * wx
        y = ny * 0.5 * hy + (puff + ripple if ny > 0 else 0.0) + edge_drop
        z = nz * 0.5 * dz
        v.co = sc.pt(x, y, z)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = sc.link_obj(name, mesh, mat)
    obj.location = sc.pt(cx, cy, cz)
    return obj


def build_study_daybed_hq(m):
    """Built-In Italian Single Window Daybed (local origin = center of daybed at X=5.31, Y=0.02, Z=11.61;
    spans X=-1.07..+1.07 [2.14m], Z=-0.49..+0.49 [0.98m], front faces North -Z into Study!)."""
    # 1. Floating recessed plinth base (Y=0..0.09)
    sc.add_box("Plinth", 2.06, 0.09, 0.86, 0.0, 0.045, 0.03, m["LuxDark"], bevel=0.004, segs=2)
    # 2. Main pale-oak/walnut platform carcass (Y=0.09..0.33) + mitered deck rim
    sc.add_box("Carcass", 2.14, 0.23, 0.96, 0.0, 0.205, 0.0, m["LuxWood"], bevel=0.006, segs=3)
    sc.add_box("TopDeck", 2.15, 0.024, 0.98, 0.0, 0.332, 0.0, m["LuxWood"], bevel=0.005, segs=3)
    # 3. Three seamless beveled cashmere storage drawers facing North (-Z) + champagne recessed pulls
    for i, dx in enumerate([-0.68, 0.0, 0.68]):
        sc.add_box(f"DrawerFront{i}", 0.655, 0.205, 0.022, dx, 0.205, -0.486, m["LuxCabDoor"], bevel=0.004, segs=3)
        sc.add_box(f"DrawerPull{i}", 0.22, 0.010, 0.014, dx, 0.285, -0.500, m["LuxAccent"], bevel=0.002, segs=2)
    # 4. Integrated East & West architectural walnut/travertine end-ledges (book/coffee ledge!)
    sc.add_box("WestEndPanel", 0.095, 0.44, 0.96, -1.022, 0.54, 0.0, m["LuxWood"], bevel=0.008, segs=3)
    sc.add_box("WestLedgeStone", 0.11, 0.022, 0.97, -1.022, 0.768, 0.0, m["LuxTravertine"], bevel=0.004, segs=3)
    sc.add_box("EastBackPad", 0.08, 0.52, 0.94, 1.03, 0.59, 0.0, m["LuxLeather"], bevel=0.024, segs=4)
    # 5. Low upholstered South-window back rail (stays below 0.85m window sill!)
    sc.add_box("SouthBackRail", 1.98, 0.34, 0.085, 0.02, 0.51, 0.445, m["LuxFabric"], bevel=0.028, segs=4)
    # 6. Tailored Single Mattress (1.94m x 0.90m x 0.15m) with piped seams!
    sc.add_plush_cushion("SingleMattress", 1.93, 0.15, 0.89, 0.02, 0.415, -0.02, m["LuxFabric"], crown=0.016, crease=0.005, piping=True)
    # 7. Neatly folded hotel duvet & textured cashmere throw runner across West foot half!
    add_draped_duvet("DaybedDuvet", 1.24, 0.055, 0.92, -0.32, 0.505, -0.02, m["LuxFabric"], seed=1.1)
    add_draped_duvet("DaybedRunner", 0.52, 0.028, 0.95, -0.68, 0.532, -0.02, m["LuxPillowB"], seed=2.4)
    # 8. Layered bolster + lumbar + square throw pillows along East & South edges!
    sc.add_cyl("EastBolster", 0.095, 0.095, 0.78, 0.88, 0.58, -0.02, m["LuxPillowA"], segs=28, bevel=0.020, rot_three=(math.pi / 2, 0, 0))
    add_cloth_pillow("PillowMain", 0.44, 0.13, 0.62, 0.74, 0.62, -0.02, m["LuxFabric"], rot_three=(0.0, 0.0, 0.48), crown=0.028)
    add_cloth_pillow("PillowBack1", 0.52, 0.12, 0.36, 0.18, 0.64, 0.32, m["LuxPillowA"], rot_three=(-0.38, 0.10, 0.0), crown=0.024)
    add_cloth_pillow("PillowBack2", 0.46, 0.11, 0.34, -0.36, 0.63, 0.33, m["LuxPillowB"], rot_three=(-0.35, -0.14, 0.0), crown=0.022)
    # Small minimalist ceramic mug & monograph book on West travertine side ledge
    sc.add_box("LedgeBook", 0.08, 0.022, 0.24, -1.02, 0.790, -0.18, m["LuxCeramicD"], bevel=0.003, segs=2)
    sc.add_cyl("LedgeMug", 0.032, 0.028, 0.075, -1.02, 0.816, 0.16, m["LuxCeramicL"], segs=20, bevel=0.003)


def build_bed2_twinbeds_hq(m):
    """5-Star Hotel Twin Guest Suite (local origin = center of twin suite at X=8.72, Y=0.02, Z=5.18;
    West Twin at local X=-0.80 [world 7.92], Center Nightstand X=0.00 [world 8.72], East Twin X=+0.80 [world 9.52],
    Headboard against North Wall local Z=-0.98 [world 4.20], beds extend South to local Z=+0.98 [world 6.16]!)."""
    # 1. Full-width 2.72m architectural hotel headboard (fluted oak frame + twin padded cashmere-linen panels + champagne inlay!)
    sc.add_box("HeadboardBack", 2.72, 1.12, 0.055, 0.0, 0.62, -0.975, m["LuxWood"], bevel=0.006, segs=3)
    sc.add_box("HeadboardTrimTop", 2.74, 0.018, 0.068, 0.0, 1.185, -0.972, m["LuxAccent"], bevel=0.003, segs=2)
    for side_idx, bx in enumerate([-0.80, 0.80]):
        # Softly upholstered 5-flute headboard cushion behind each twin bed
        for fi in range(5):
            fx = bx + (fi - 2) * 0.212
            sc.add_box(f"HbFlute_{side_idx}_{fi}", 0.202, 0.90, 0.055, fx, 0.70, -0.925, m["LuxFabric"], bevel=0.018, segs=4)

        # 2. Floating Pale White Oak Bed Platform (1.04m x 1.96m) + Recessed Dark Plinth
        sc.add_box(f"Plinth_{side_idx}", 0.92, 0.10, 1.82, bx, 0.05, 0.02, m["LuxDark"], bevel=0.004, segs=2)
        sc.add_box(f"BedFrame_{side_idx}", 1.06, 0.16, 1.96, bx, 0.18, 0.00, m["LuxCabDoor"], bevel=0.012, segs=3)

        # 3. Plush 3.5ft Single Mattress (1.00m x 1.88m x 0.20m)
        sc.add_plush_cushion(f"Mattress_{side_idx}", 1.00, 0.20, 1.88, bx, 0.36, 0.01, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)

        # 4. Sculpted Hotel Folded Duvet + Cashmere Bed Runner
        add_draped_duvet(f"Duvet_{side_idx}", 1.05, 0.075, 1.38, bx, 0.485, 0.27, m["LuxFabric"], seed=side_idx * 1.9 + 0.5)
        add_draped_duvet(f"Runner_{side_idx}", 1.07, 0.032, 0.46, bx, 0.525, 0.72, m["LuxPillowA"] if side_idx == 0 else m["LuxPillowB"], seed=side_idx * 2.1 + 1.3)

        # 5. Layered Hotel Pillows (back sleeping pillow + front decorative accent pillow)
        add_cloth_pillow(f"SleepPillow_{side_idx}", 0.68, 0.15, 0.42, bx, 0.54, -0.66, m["LuxFabric"], rot_three=(0.30, 0.0, 0.0), crown=0.032)
        add_cloth_pillow(f"AccentPillow_{side_idx}", 0.46, 0.12, 0.32, bx + (0.04 if side_idx == 0 else -0.04), 0.53, -0.44, m["LuxPillowB"] if side_idx == 0 else m["LuxPillowA"], rot_three=(0.46, 0.06 if side_idx == 0 else -0.06, 0.0), crown=0.025)

    # 6. Shared Center Travertine & Pale Oak Floating Nightstand (0.50m wide between the two twin beds!)
    sc.add_box("CenterStandBody", 0.48, 0.24, 0.42, 0.0, 0.36, -0.74, m["LuxCabDoor"], bevel=0.006, segs=3)
    sc.add_box("CenterStandTop", 0.50, 0.028, 0.44, 0.0, 0.494, -0.74, m["LuxTravertine"], bevel=0.004, segs=3)
    sc.add_box("CenterStandDrawer", 0.44, 0.19, 0.018, 0.0, 0.36, -0.525, m["LuxWood"], bevel=0.003, segs=2)
    sc.add_box("CenterStandPull", 0.16, 0.010, 0.014, 0.0, 0.38, -0.512, m["LuxAccent"], bevel=0.002, segs=2)
    # Sculptural Brushed-Brass Mushroom Bedside Lamp on shared center nightstand
    sc.add_cyl("LampBase", 0.068, 0.075, 0.022, 0.0, 0.520, -0.76, m["LuxAccent"], segs=28, bevel=0.004)
    sc.add_cyl("LampStem", 0.014, 0.018, 0.22, 0.0, 0.635, -0.76, m["LuxAccent"], segs=20, bevel=0.002)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.125)
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z *= 0.22
        else:
            v.co.z *= 0.72
    lmesh = bpy.data.meshes.new("LampShade")
    bm.to_mesh(lmesh)
    bm.free()
    for p in lmesh.polygons:
        p.use_smooth = True
    lobj = sc.link_obj("LampShade", lmesh, m["LuxCeramicL"])
    lobj.location = sc.pt(0.0, 0.745, -0.76)


def main():
    assets = [
        ("study_daybed_hq", build_study_daybed_hq),
        ("bed2_twinbeds_hq", build_bed2_twinbeds_hq),
    ]
    for stem, builder in assets:
        print(f"=== Sculpting + Dual-UV 128spp OptiX Baking {stem} ===", flush=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc.configure_cycles_4070()
        mats = sc.make_materials()
        builder(mats)
        duv.export_dual_uv(stem, floor_y=0.0)
    print("OPTION 11 STUDY DAYBED + BED2 TWIN BEDS HQ COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
