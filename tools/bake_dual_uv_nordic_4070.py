"""Build all 12 high-poly Danish designer furniture GLBs with AAA Dual-UV architecture:
- UV0 (UVMap): Exact 1.0m real-world Cube Projection + MikkTSpace tangents for 10x sharper shared 2K
  photometric-stereo macro PBR textures (wool_boucle, curly_teddy, herringbone, marble, travertine, walnut, leather)!
- UV1 (BakedAO): Non-overlapping Smart UV atlas with 128-sample RTX 4070 Cycles OptiX denoised crevice & floor AO!
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import sculpt_nordic_icons_4070 as sc  # noqa: E402

OUT_DIR = REPO_ROOT / "assets" / "models" / "nordic_icons"
AO_SIZE = 1024
AO_SAMPLES = 128


def export_dual_uv(stem, floor_y=0.0):
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes for {stem}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = stem
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Triangulate ngons so MikkTSpace tangents compute cleanly for UV0 photometric-stereo normal maps!
    tri = hero.modifiers.new("Triangulate", "TRIANGULATE")
    tri.min_vertices = 5
    sc.apply_mods(hero)

    # Clear existing UVs
    while len(hero.data.uv_layers) > 0:
        hero.data.uv_layers.remove(hero.data.uv_layers[0])

    # 1. UV0 = Exact 1.0 meter real-world Cube Projection for ultra-sharp tiled macro PBR textures!
    uv0 = hero.data.uv_layers.new(name="UVMap")
    hero.data.uv_layers.active = uv0
    uv0.active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 2. UV1 = Clean non-overlapping Smart UV atlas for 128-sample Cycles OptiX AO!
    uv1 = hero.data.uv_layers.new(name="BakedAO")
    hero.data.uv_layers.active = uv1
    uv1.active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.005, area_weight=0.10)
    bpy.ops.object.mode_set(mode="OBJECT")

    orig_mats = list(hero.data.materials)
    mat_idx = [p.material_index for p in hero.data.polygons]

    # Floor contact occluder plane
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=6.0)
    f_mesh = bpy.data.meshes.new("_FloorOcc")
    bm_f.to_mesh(f_mesh)
    bm_f.free()
    floor_occ = bpy.data.objects.new("_FloorOcc", f_mesh)
    scene.collection.objects.link(floor_occ)
    floor_occ.location = Vector((hero.location.x, hero.location.y, floor_y))

    # Bake 128-sample RTX 4070 OptiX denoised crevice & floor contact AO on UV1
    ao_img = bpy.data.images.new(f"{stem}_ao", width=AO_SIZE, height=AO_SIZE, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    bake_mat = bpy.data.materials.new("_AOBakeMat")
    bake_mat.use_nodes = True
    nt = bake_mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em_n = nt.nodes.new("ShaderNodeEmission")
    ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_n.samples = 16
    ao_n.inputs["Distance"].default_value = 0.50
    gamma_n = nt.nodes.new("ShaderNodeGamma")
    gamma_n.inputs["Gamma"].default_value = 0.88
    nt.links.new(ao_n.outputs["AO"], gamma_n.inputs["Color"])
    nt.links.new(gamma_n.outputs["Color"], em_n.inputs["Color"])
    nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])
    img_n = nt.nodes.new("ShaderNodeTexImage")
    img_n.image = ao_img
    nt.nodes.active = img_n

    hero.data.materials.clear()
    hero.data.materials.append(bake_mat)
    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    scene.cycles.samples = AO_SAMPLES
    scene.cycles.use_denoising = True
    print(f"Dual-UV + 128spp OptiX AO: {stem} ({len(hero.data.polygons)} polys)...", flush=True)
    bpy.ops.object.bake(type="EMIT")

    ao_png = OUT_DIR / f"{stem}_ao.png"
    ao_img.filepath_raw = str(ao_png)
    ao_img.file_format = "PNG"
    ao_img.save()

    # Restore clean semantic material slots and set UV0 active so glTF exports MikkTSpace tangents for UV0!
    bpy.data.objects.remove(floor_occ, do_unlink=True)
    clean_mats = []
    for om in orig_mats:
        cm = bpy.data.materials.new(om.name)
        cm.use_nodes = True
        clean_mats.append(cm)
    hero.data.materials.clear()
    for cm in clean_mats:
        hero.data.materials.append(cm)
    for p, idx in zip(hero.data.polygons, mat_idx):
        p.material_index = idx
    hero.data.uv_layers["UVMap"].active = True
    hero.data.uv_layers["UVMap"].active_render = True

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    glb_path = OUT_DIR / f"{stem}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        use_selection=True,
        export_format="GLB",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
    )
    print(f"  -> Saved Dual-UV {glb_path.name} ({glb_path.stat().st_size // 1024} KB) + {ao_png.name}", flush=True)


def main():
    for stem, fn, floor_y in sc.BUILDERS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc.configure_cycles_4070()
        mats = sc.make_materials()
        fn(mats)
        export_dual_uv(stem, floor_y=floor_y)
    print("ALL 12 DUAL-UV HIGH-POLY GLBS + 128SPP OPTIX AO COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
