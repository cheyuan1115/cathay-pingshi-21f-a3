"""RTX 4070 Sculpted Dual-UV Asset for Option 11 Bedroom 2:
bed2_single_suite_hq.glb + _ao.webp:
  - Real 3.5ft Hotel Single Bed (1.98m x 1.06m) tucked cleanly in SE sunlit corner (local origin at X=9.07, Y=0.02, Z=6.37)
  - Full-length fluted upholstered South backrest + East headboard panel (doubles as luxe single bed & reading lounge!)
  - Sculpted hotel duvet, cashmere runner, layered pillows + matching travertine/oak floating nightstand & brass mushroom lamp at West head/foot!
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
import sculpt_opt11_custom_4070 as o11  # noqa: E402


def build_bed2_single_suite_hq(m):
    """Local origin = (9.07, 0.02, 6.37):
    Single bed spans X=-0.99..+0.99 [world 8.08..10.06], Z=-0.53..+0.53 [world 5.84..6.90].
    East end (+X) = headboard against East wall pier; South side (+Z) = upholstered bolster rail against South wall!"""
    # 1. Floating Pale White Oak Bed Platform (1.98m x 1.06m) + recessed dark plinth
    sc.add_box("Plinth", 1.84, 0.10, 0.92, 0.0, 0.05, 0.0, m["LuxDark"], bevel=0.004, segs=2)
    sc.add_box("BedFrame", 1.98, 0.17, 1.06, 0.0, 0.185, 0.0, m["LuxCabDoor"], bevel=0.012, segs=3)
    # 2. Architectural L-Corner Upholstered Headboard (East wall + South wall wrap!)
    sc.add_box("EastHbBack", 0.055, 1.06, 1.08, 0.99, 0.60, 0.0, m["LuxWood"], bevel=0.006, segs=3)
    sc.add_box("EastHbTrim", 0.068, 0.018, 1.10, 0.985, 1.135, 0.0, m["LuxAccent"], bevel=0.003, segs=2)
    for fi in range(5):
        fz = (fi - 2) * 0.205
        sc.add_box(f"EastFlute{fi}", 0.052, 0.86, 0.195, 0.94, 0.68, fz, m["LuxFabric"], bevel=0.016, segs=4)
    # Sleek low South wall upholstered rail (Y=0.28..0.88) so sitting against South wall feels like a designer sofa!
    sc.add_box("SouthRailWood", 1.98, 0.56, 0.045, 0.0, 0.56, 0.525, m["LuxWood"], bevel=0.005, segs=3)
    for si in range(7):
        sx = (si - 3) * 0.275
        sc.add_box(f"SouthPad{si}", 0.265, 0.46, 0.048, sx, 0.59, 0.482, m["LuxFabric"], bevel=0.014, segs=4)
    # 3. Plush 3.5ft Single Mattress (1.90m x 0.98m x 0.20m)
    sc.add_plush_cushion("Mattress", 1.90, 0.20, 0.98, -0.02, 0.37, -0.02, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
    # 4. Draped Hotel Duvet + Warm Camel Cashmere Bed Runner
    o11.add_draped_duvet("Duvet", 1.38, 0.072, 1.02, -0.26, 0.495, -0.02, m["LuxFabric"], seed=0.9)
    o11.add_draped_duvet("Runner", 0.48, 0.030, 1.05, -0.70, 0.532, -0.02, m["LuxPillowB"], seed=2.2)
    # 5. Layered Hotel Sleeping Pillow + Bolster + Accent Pillows
    o11.add_cloth_pillow("SleepPillow", 0.42, 0.15, 0.68, 0.66, 0.55, -0.02, m["LuxFabric"], rot_three=(0.0, 0.0, 0.32), crown=0.032)
    o11.add_cloth_pillow("AccentPillow1", 0.32, 0.12, 0.44, 0.44, 0.54, 0.06, m["LuxPillowA"], rot_three=(0.0, 0.0, 0.48), crown=0.024)
    o11.add_cloth_pillow("BackCushion", 0.52, 0.12, 0.34, -0.10, 0.61, 0.32, m["LuxPillowB"], rot_three=(-0.38, -0.08, 0.0), crown=0.024)
    # 6. Matching Floating Travertine & Pale Oak Bedside Table + Brass Mushroom Lamp at West end (local X=-1.24 -> world X=7.83!)
    sc.add_box("NightBody", 0.42, 0.24, 0.44, -1.24, 0.36, 0.28, m["LuxCabDoor"], bevel=0.006, segs=3)
    sc.add_box("NightTop", 0.44, 0.028, 0.46, -1.24, 0.494, 0.28, m["LuxTravertine"], bevel=0.004, segs=3)
    sc.add_box("NightDrawer", 0.38, 0.19, 0.018, -1.24, 0.36, 0.055, m["LuxWood"], bevel=0.003, segs=2)
    sc.add_box("NightPull", 0.14, 0.010, 0.014, -1.24, 0.38, 0.042, m["LuxAccent"], bevel=0.002, segs=2)
    sc.add_cyl("LampBase", 0.064, 0.070, 0.020, -1.24, 0.518, 0.30, m["LuxAccent"], segs=28, bevel=0.004)
    sc.add_cyl("LampStem", 0.013, 0.016, 0.21, -1.24, 0.630, 0.30, m["LuxAccent"], segs=20, bevel=0.002)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.118)
    for v in bm.verts:
        v.co.z *= (0.22 if v.co.z < 0 else 0.72)
    lmesh = bpy.data.meshes.new("LampShade")
    bm.to_mesh(lmesh)
    bm.free()
    for p in lmesh.polygons:
        p.use_smooth = True
    lobj = sc.link_obj("LampShade", lmesh, m["LuxCeramicL"])
    lobj.location = sc.pt(-1.24, 0.738, 0.30)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc.configure_cycles_4070()
    mats = sc.make_materials()
    build_bed2_single_suite_hq(mats)
    duv.export_dual_uv("bed2_single_suite_hq", floor_y=0.0)
    print("bed2_single_suite_hq DONE!", flush=True)


if __name__ == "__main__":
    main()
