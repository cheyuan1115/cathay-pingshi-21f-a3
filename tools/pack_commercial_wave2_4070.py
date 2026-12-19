"""Wave 2 Commercial Studio Models Pack (Poly Haven 2K + Khronos/Wayfair Official GLBs):
- sofa_velvet_glam.glb          (Wayfair GlamVelvetSofa -> midnight-navy curved chaise sofa facing West -X at X=3.16, Z=9.90!)
- lounge_terracotta_sheen.glb   (Wayfair SheenChair 40K-poly terracotta velvet & walnut lounge chair!)
- table_spiral_walnut.glb       (Poly Haven modern_coffee_table_02 -> 1.01m spiral-walnut & black-oak coffee table!)
- stool_iron_leather.glb        (Poly Haven metal_stool_01 -> 47cm stitched cognac-leather & iron dining stool!)
- balcony_teak_bistro.glb       (Poly Haven outdoor_table_chair_set_01 -> East-West aligned slatted teak bistro set!)
- plant_caladium_pot.glb        (Khronos 68K-poly DiffuseTransmissionPlant w/ fireflies stripped -> terracotta-potted plant!)"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
PH_DIR = REPO_ROOT / "tools" / "polyhaven_cache" / "models"
COMM_OUT = REPO_ROOT / "assets" / "models" / "commercial_studio"
COMM_OUT.mkdir(parents=True, exist_ok=True)


def pack_one(out_stem, src_dir, scale_xyz, rot_z, world_offset_three=(0.0, 0.0, 0.0), strip_prefixes=()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = next((PH_DIR / src_dir).glob("*.gl*"))
    bpy.ops.import_scene.gltf(filepath=str(src))

    if strip_prefixes:
        for o in list(bpy.data.objects):
            if any(o.name.lower().startswith(p) for p in strip_prefixes):
                bpy.data.objects.remove(o, do_unlink=True)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    roots = [o for o in bpy.data.objects if o.parent is None]
    wrapper = bpy.data.objects.new(out_stem, None)
    bpy.context.scene.collection.objects.link(wrapper)
    for r in roots:
        r.parent = wrapper
    wrapper.scale = scale_xyz
    wrapper.rotation_euler = (0.0, 0.0, rot_z)
    bpy.context.view_layer.update()

    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    cx = (mn.x + mx.x) * 0.5
    cy = (mn.y + mx.y) * 0.5
    ox, oy, oz = world_offset_three  # Three.js (X, Y-up, Z) -> Blender (X, -Z, Y)
    wrapper.location = (-cx + ox, -cy - oz, -mn.z + oy)
    bpy.context.view_layer.update()

    out_glb = COMM_OUT / f"{out_stem}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
    )
    print(f"Packed {out_glb.name}: {out_glb.stat().st_size // 1024} KB", flush=True)


def main():
    # 1. Wayfair Midnight-Navy Velvet Curved Chaise Sofa (aligned in world Living Room X=3.26, Z=9.90 facing West -X!)
    pack_one("sofa_velvet_glam", "GlamVelvetSofa", (1.22, 1.15, 1.10), -math.pi / 2, world_offset_three=(3.26, 0.0, 9.90))
    # 2. Wayfair 40K-poly Terracotta Velvet & Walnut Designer Lounge Chair (local origin, faces +Z!)
    pack_one("lounge_terracotta_sheen", "SheenChair", (1.04, 1.04, 1.04), 0.0)
    # 3. Poly Haven 13K-poly Spiral-Walnut & Black-Oak Designer Coffee Table (1.01m x 1.01m x 0.31m!)
    pack_one("table_spiral_walnut", "modern_coffee_table_02", (0.84, 0.84, 0.88), 0.0)
    # 4. Poly Haven Stitched Cognac Leather & Iron Dining Stool (scaled cleanly to 47cm height to fit under pullout table!)
    pack_one("stool_iron_leather", "metal_stool_01", (0.96, 0.96, 0.53), 0.0)
    # 5. Poly Haven Slatted Teak & Matte-Black Outdoor Bistro Table + 2 Folding Chairs (rotated E-W along 21F balcony!)
    pack_one("balcony_teak_bistro", "outdoor_table_chair_set_01", (0.92, 0.92, 0.92), math.pi / 2)
    # 6. Khronos 68K-poly Terracotta-Potted Caladium Plant (fireflies stripped, crisp 0.72m botanical accent!)
    pack_one("plant_caladium_pot", "DiffuseTransmissionPlant", (0.86, 0.86, 0.86), 0.0, strip_prefixes=("firefly",))
    print("WAVE 2 COMMERCIAL STUDIO MODELS PACK COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
