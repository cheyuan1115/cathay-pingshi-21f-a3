"""Sculpt 6 additional Dual-UV high-poly Danish/Italian designer furniture icons for the rest of the 21F residence
(Master Bedroom x2 with Blender Cloth Physics duvets, 21F Balcony Lounge x2, Pullout Dining Stools x2)
with exact 1.0m UV0 + MikkTSpace tangents + 128-sample RTX 4070 Cycles OptiX AO on UV1!"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import sculpt_nordic_icons_4070 as sc  # noqa: E402
import bake_dual_uv_nordic_4070 as duv  # noqa: E402


def _add_cloth_duvet(name, collider_objs, x_center, y_start, z_center, wx, wz, mat):
    """Run real Blender Cloth Physics to drape a plush hotel duvet cleanly over a bed mattress."""
    bm = bmesh.new()
    nx, nz = 32, 32
    verts = []
    for ix in range(nx + 1):
        u = (ix / nx) - 0.5
        row = []
        for iz in range(nz + 1):
            v = (iz / nz) - 0.5
            rip = 0.008 * math.sin(u * math.pi * 5.0 + v * 3.0) + 0.005 * math.cos(v * math.pi * 6.0)
            row.append(bm.verts.new(sc.pt(x_center + u * wx, y_start + rip, z_center + v * wz)))
        verts.append(row)
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((verts[ix][iz], verts[ix + 1][iz], verts[ix + 1][iz + 1], verts[ix][iz + 1]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    cloth = sc.link_obj(name, mesh, mat)

    c_mods = []
    for col_o in collider_objs:
        cm = col_o.modifiers.new("BedCol", "COLLISION")
        col_o.collision.thickness_outer = 0.015
        col_o.collision.cloth_friction = 22.0
        c_mods.append((col_o, cm))

    cl = cloth.modifiers.new("Cloth", "CLOTH")
    cl.settings.quality = 6
    cl.settings.mass = 0.55
    cl.settings.tension_stiffness = 14.0
    cl.settings.compression_stiffness = 14.0
    cl.settings.bending_stiffness = 0.45
    cl.settings.air_damping = 1.6
    cl.collision_settings.use_collision = True
    cl.collision_settings.distance_min = 0.010

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 28
    for f in range(1, 25):
        scene.frame_set(f)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = cloth.evaluated_get(depsgraph)
    baked = bpy.data.meshes.new_from_object(eval_obj)
    for p in baked.polygons:
        p.use_smooth = True
    old = cloth.data
    cloth.modifiers.remove(cl)
    cloth.data = baked
    bpy.data.meshes.remove(old)
    for col_o, cm in c_mods:
        col_o.modifiers.remove(cm)
    scene.frame_set(1)

    sol = cloth.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.024
    sol.offset = 0.5
    sub = cloth.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    sc.apply_mods(cloth)
    return cloth


# =====================================================================
# 1. MASTER BEDROOM SUITES (local to Master Room anchor X=6.89, Y=0.02, Z=10.20)
# Master Bedroom spans X=6.75..10.30 (headboard flush East-facing at local X=0 -> world X=6.89!), Z=8.15..12.20
# =====================================================================

def build_masterbed_aman(m):
    """Aman Resort Floating Oiled-Walnut Twin/King Platform Suite + Bouclé Headboard + Cloth-Sim Linen Duvets + Sculpted Nightstands!"""
    # Wide architectural walnut headboard wall backing + upholstered creamy bouclé panels
    sc.add_box("HeadBack", 0.055, 1.32, 3.32, 0.04, 0.68, 0.0, m["LuxWood"], bevel=0.008, segs=3)
    for i, bz in enumerate([-0.90, 0.90]):
        sc.add_plush_cushion(f"HeadPad{i}", 0.085, 0.94, 1.18, 0.095, 0.86, bz, m["LuxFabric"], crown=0.020, crease=0.005, piping=True)
        # Floating solid walnut bed plinth + recessed shadow base
        sc.add_box(f"ShadowBase{i}", 1.72, 0.14, 0.92, 0.98, 0.07, bz, m["LuxDark"], bevel=0.004)
        sc.add_box(f"WalnutFrame{i}", 2.04, 0.14, 1.18, 1.06, 0.21, bz, m["LuxWood"], bevel=0.012, segs=3)
        # Plush hotel pocket-spring mattress
        mat_objs = sc.add_plush_cushion(f"Mattress{i}", 1.92, 0.24, 1.06, 1.06, 0.38, bz, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
        # Real Cloth-Sim draped woven duvet & folded herringbone cashmere bed runner (draped cleanly OVER the duvet!)
        duv_o = _add_cloth_duvet(f"Duvet{i}", [mat_objs[0]], 1.24, 0.56, bz, 1.56, 1.28, m["LuxFabric"])
        _add_cloth_duvet(f"Runner{i}", [mat_objs[0], duv_o], 1.78, 0.65, bz, 0.56, 1.36, m["LuxPillowB"])
        # Plump sleeping pillows + sage accent lumbar pillow
        sc.add_plush_cushion(f"SleepPilA{i}", 0.36, 0.14, 0.48, 0.34, 0.56, bz - 0.25, m["LuxFabric"], crown=0.032, crease=0.008, rot_three=(0, 0, -0.34), piping=True)
        sc.add_plush_cushion(f"SleepPilB{i}", 0.36, 0.14, 0.48, 0.34, 0.56, bz + 0.25, m["LuxFabric"], crown=0.032, crease=0.008, rot_three=(0, 0, -0.34), piping=True)
        sc.add_plush_cushion(f"Lumbar{i}", 0.14, 0.24, 0.56, 0.52, 0.59, bz, m["LuxPillowA"], crown=0.026, crease=0.006, rot_three=(0, 0, -0.26), piping=True)
    # Sculpted walnut nightstands + travertine top + brushed brass opal table lamps (center Z=0 & North Z=-1.68)
    for i, nz in enumerate([0.0, -1.68]):
        sc.add_box(f"NSBody{i}", 0.44, 0.28, 0.48, 0.28, 0.34, nz, m["LuxWood"], bevel=0.008, segs=3)
        sc.add_box(f"NSTop{i}", 0.45, 0.022, 0.49, 0.28, 0.49, nz, m["LuxTravertine"], bevel=0.004, segs=2)
        sc.add_cyl(f"NSPull{i}", 0.006, 0.006, 0.16, 0.51, 0.34, nz, m["LuxAccent"], segs=16, bevel=0.002, rot_three=(math.pi / 2, 0, 0))
        sc.add_cyl(f"LampBase{i}", 0.055, 0.032, 0.14, 0.28, 0.57, nz, m["LuxAccent"], segs=28, bevel=0.004)
        sc.add_sphere(f"LampDome{i}", 0.095, 0.28, 0.68, nz, m["LuxCeramicL"], segs=28, rings=18, hemi=True)


def build_masterbed_poliform(m):
    """Poliform Italian Low Cognac Saddle-Leather King/Twin Platform Bed + Wide Leather Headboard + Marble Nightstands!"""
    # Wide architectural cognac saddle-leather padded headboard + brushed bronze trim
    sc.add_box("HeadFrame", 0.04, 1.18, 3.24, 0.04, 0.61, 0.0, m["LuxMetal"], bevel=0.006, segs=3)
    sc.add_plush_cushion("HeadLeatherL", 0.10, 0.92, 1.48, 0.10, 0.72, -0.78, m["LuxLeather"], crown=0.024, crease=0.007, piping=True)
    sc.add_plush_cushion("HeadLeatherR", 0.10, 0.92, 1.48, 0.10, 0.72,  0.78, m["LuxLeather"], crown=0.024, crease=0.007, piping=True)
    # Unified Italian luxury platform wrapped in stitched cognac leather
    sc.add_box("BaseShadow", 1.98, 0.09, 2.28, 1.06, 0.045, 0.0, m["LuxDark"], bevel=0.004)
    sc.add_plush_cushion("LeatherDeck", 2.18, 0.20, 2.48, 1.12, 0.18, 0.0, m["LuxLeather"], crown=0.012, crease=0.004, piping=True)
    # Generous unified King luxury mattress (200×210cm!)
    mat_objs = sc.add_plush_cushion("KingMattress", 1.98, 0.25, 2.12, 1.10, 0.38, 0.0, m["LuxFabric"], crown=0.018, crease=0.005, piping=True)
    duv_k = _add_cloth_duvet("KingDuvet", [mat_objs[0]], 1.28, 0.56, 0.0, 1.62, 2.34, m["LuxFabric"])
    _add_cloth_duvet("KingThrow", [mat_objs[0], duv_k], 1.82, 0.65, 0.0, 0.60, 2.42, m["LuxPillowA"])
    for i, pz in enumerate([-0.64, -0.18, 0.28, 0.72]):
        sc.add_plush_cushion(f"KPil{i}", 0.36, 0.15, 0.44, 0.34, 0.56, pz, m["LuxFabric"], crown=0.032, crease=0.008, rot_three=(0, 0, -0.32), piping=True)
    sc.add_plush_cushion("KAccent1", 0.14, 0.28, 0.58, 0.54, 0.59, -0.38, m["LuxPillowB"], crown=0.028, crease=0.007, rot_three=(0, 0, -0.24), piping=True)
    sc.add_plush_cushion("KAccent2", 0.14, 0.28, 0.58, 0.54, 0.59,  0.38, m["LuxLeather"], crown=0.028, crease=0.007, rot_three=(0, 0, -0.24), piping=True)
    # Flanking monolithic Calacatta marble nightstands + smoked bronze dome lamps
    for i, nz in enumerate([-1.56, 1.56]):
        sc.add_box(f"MarbleNS{i}", 0.44, 0.42, 0.46, 0.30, 0.21, nz, m["LuxMarble"], bevel=0.008, segs=3)
        sc.add_cyl(f"SteelStem{i}", 0.042, 0.028, 0.16, 0.30, 0.50, nz, m["LuxSteel"], segs=24, bevel=0.003)
        sc.add_sphere(f"BrassDome{i}", 0.105, 0.30, 0.61, nz, m["LuxAccent"], segs=28, rings=18, hemi=True)


# =====================================================================
# 2. 21F SOUTH BALCONY OUTDOOR LOUNGE SETS (anchor X=2.10, Y=0.02, Z=12.90)
# =====================================================================

def build_balcony_skagerak(m):
    """Fritz Hansen Skagerak Solid Teak Slatted Lounge Armchairs (x2) + Round Roman Travertine Bistro Table + Brass Lantern!"""
    for side, (cx, cz, ry) in enumerate([(-0.88, -0.02, 0.24), (0.88, -0.02, -0.24)]):
        # Solid slatted Danish teak outdoor armchair frame
        for lx, lz in [(-0.28, -0.26), (0.28, -0.26), (-0.28, 0.26), (0.28, 0.26)]:
            rx = cx + lx * math.cos(ry) - lz * math.sin(ry)
            rz = cz + lx * math.sin(ry) + lz * math.cos(ry)
            sc.add_cyl(f"TLeg{side}_{lx}_{lz}", 0.018, 0.022, 0.54, rx, 0.27, rz, m["LuxWood"], segs=18, bevel=0.003)
        sc.add_box(f"TDeck{side}", 0.62, 0.042, 0.58, cx, 0.30, cz, m["LuxWood"], bevel=0.008, segs=2, rot_three=(0, ry, 0))
        for arm_s in [-0.29, 0.29]:
            ax = cx + arm_s * math.cos(ry)
            az = cz + arm_s * math.sin(ry)
            sc.add_box(f"TArm{side}_{arm_s}", 0.052, 0.032, 0.62, ax, 0.55, az, m["LuxWood"], bevel=0.008, segs=2, rot_three=(0, ry, 0))
        sc.add_plush_cushion(f"TSeat{side}", 0.56, 0.11, 0.56, cx, 0.38, cz, m["LuxFabric"], crown=0.018, crease=0.005, rot_three=(0, ry, 0), piping=True)
        bx = cx - 0.24 * math.sin(ry)
        bz = cz - 0.24 * math.cos(ry)
        sc.add_plush_cushion(f"TBack{side}", 0.54, 0.38, 0.12, bx, 0.61, bz, m["LuxFabric"], crown=0.022, crease=0.006, rot_three=(-0.22, ry, 0), piping=True)
        sc.add_plush_cushion(f"TPil{side}", 0.34, 0.24, 0.09, cx - 0.10 * math.sin(ry), 0.54, cz - 0.10 * math.cos(ry), m["LuxPillowA" if side == 0 else "LuxPillowB"], crown=0.022, crease=0.005, rot_three=(-0.18, ry, 0), piping=True)
    # Sculptural Roman Travertine outdoor round bistro table + brushed brass lantern
    sc.add_cyl("BalTop", 0.28, 0.28, 0.036, 0.0, 0.45, 0.04, m["LuxTravertine"], segs=48, bevel=0.008)
    sc.add_fluted_column("BalCol", 0.135, 0.115, 0.43, 0.0, 0.215, 0.04, m["LuxTravertine"], flutes=12, depth=0.007)
    sc.add_cyl("Lantern", 0.052, 0.052, 0.13, 0.04, 0.535, 0.02, m["LuxAccent"], segs=24, bevel=0.004)


def build_balcony_carlhansen(m):
    """Carl Hansen Modern Bronze-Frame & Cognac Leather/Bouclé Outdoor Lounge Chairs (x2) + Calacatta Marble Pedestal Table!"""
    for side, (cx, cz, ry) in enumerate([(-0.88, -0.02, 0.22), (0.88, -0.02, -0.22)]):
        # Sleek matte bronze architectural tubular sled frame
        for arm_s in [-0.28, 0.28]:
            pts = []
            for px, py, pz in [(arm_s, 0.02, 0.26), (arm_s, 0.54, 0.24), (arm_s, 0.54, -0.26), (arm_s, 0.02, -0.26), (arm_s, 0.02, 0.26)]:
                wx = cx + px * math.cos(ry) - pz * math.sin(ry)
                wz = cz + px * math.sin(ry) + pz * math.cos(ry)
                pts.append((wx, py, wz))
            sc.add_tube_curve(f"CHFrame{side}_{arm_s}", pts, 0.013, m["LuxMetal"], segs=12, bevel_res=16)
        # Cognac saddle-leather armrest straps
        for arm_s in [-0.28, 0.28]:
            ax = cx + arm_s * math.cos(ry)
            az = cz + arm_s * math.sin(ry)
            sc.add_box(f"CHStrap{side}_{arm_s}", 0.044, 0.014, 0.42, ax, 0.555, az, m["LuxLeather"], bevel=0.004, segs=2, rot_three=(0, ry, 0))
        sc.add_plush_cushion(f"CHSeat{side}", 0.54, 0.13, 0.58, cx, 0.34, cz, m["LuxLeather"], crown=0.020, crease=0.006, rot_three=(0.08, ry, 0), piping=True)
        bx = cx - 0.22 * math.sin(ry)
        bz = cz - 0.22 * math.cos(ry)
        sc.add_plush_cushion(f"CHBack{side}", 0.54, 0.40, 0.13, bx, 0.58, bz, m["LuxFabric"], crown=0.024, crease=0.006, rot_three=(-0.24, ry, 0), piping=True)
    sc.add_box("BalMarbleCube", 0.40, 0.44, 0.40, 0.0, 0.22, 0.04, m["LuxMarble"], bevel=0.008, segs=3)
    sc.add_cyl("BalVase", 0.055, 0.036, 0.16, -0.04, 0.52, 0.04, m["LuxCeramicL"], segs=28, bevel=0.008)


# =====================================================================
# 3. PULLOUT DINING / BAR STOOLS (local origin at stool base Y=0, height ~0.48m to fit under 0.77m table!)
# =====================================================================

def build_stool_afteroom(m):
    """Audo Copenhagen Afteroom Sculpted Bouclé Round Stool on Tapered Oiled Walnut Legs + Brushed Brass Footrest Ring!"""
    sc.add_cyl("BaseWood", 0.175, 0.170, 0.024, 0, 0.420, 0, m["LuxWood"], segs=40, bevel=0.005)
    sc.add_plush_cushion("SeatBoucle", 0.34, 0.068, 0.34, 0, 0.464, 0, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
    # Brushed champagne brass circular footrest ring
    pts = [(0.145 * math.cos(i / 24 * math.pi * 2), 0.16, 0.145 * math.sin(i / 24 * math.pi * 2)) for i in range(25)]
    sc.add_tube_curve("BrassRing", pts, 0.007, m["LuxAccent"], segs=10, bevel_res=12)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        sc.add_cyl(f"StoolLeg{i}", 0.011, 0.017, 0.415, 0.135 * math.cos(a), 0.210, 0.135 * math.sin(a), m["LuxWood"], segs=20, bevel=0.002, rot_three=(0.06 * math.sin(a), 0, -0.06 * math.cos(a)))


def build_stool_fritz_dot(m):
    """Fritz Hansen High Dot™ Cognac Saddle-Leather Sculpted Stool on Brushed Danish Stainless Steel Legs!"""
    sc.add_cyl("MetalRim", 0.172, 0.168, 0.020, 0, 0.422, 0, m["LuxSteel"], segs=40, bevel=0.004)
    sc.add_plush_cushion("SeatLeather", 0.34, 0.064, 0.34, 0, 0.462, 0, m["LuxLeather"], crown=0.015, crease=0.004, piping=True)
    pts = [(0.148 * math.cos(i / 24 * math.pi * 2), 0.16, 0.148 * math.sin(i / 24 * math.pi * 2)) for i in range(25)]
    sc.add_tube_curve("SteelRing", pts, 0.0065, m["LuxSteel"], segs=10, bevel_res=12)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        sc.add_tube_curve(f"DotLeg{i}", [
            (0.11 * math.cos(a), 0.415, 0.11 * math.sin(a)),
            (0.145 * math.cos(a), 0.16, 0.145 * math.sin(a)),
            (0.162 * math.cos(a), 0.012, 0.162 * math.sin(a)),
        ], 0.0095, m["LuxSteel"], segs=12, bevel_res=14)


EXTRA_BUILDERS = [
    ("masterbed_aman",     build_masterbed_aman,     0.0),
    ("masterbed_poliform", build_masterbed_poliform, 0.0),
    ("balcony_skagerak",   build_balcony_skagerak,   0.0),
    ("balcony_carlhansen", build_balcony_carlhansen, 0.0),
    ("stool_afteroom",     build_stool_afteroom,     0.0),
    ("stool_fritz_dot",    build_stool_fritz_dot,    0.0),
]


def main():
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    for stem, fn, floor_y in EXTRA_BUILDERS:
        if only and stem not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc.configure_cycles_4070()
        mats = sc.make_materials()
        fn(mats)
        duv.export_dual_uv(stem, floor_y=floor_y)
    print("ALL 6 WHOLE-HOME DUAL-UV DESIGNER ICONS + 128SPP OPTIX AO COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
