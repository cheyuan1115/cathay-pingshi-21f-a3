"""Bake 4K (4096x4096) Cycles OptiX Ambient Occlusion atlases for Option 10 & Option 11 millwork on RTX 4070."""
from pathlib import Path
import sys
import bpy

REPO_ROOT = Path(__file__).resolve().parent.parent
BAKED_DIR = REPO_ROOT / "assets" / "baked"
BAKED_DIR.mkdir(parents=True, exist_ok=True)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STEM = ARGS[0] if ARGS else "option10-millwork"
SRC_GLB = Path(ARGS[1]) if len(ARGS) > 1 else (BAKED_DIR / f"{STEM}-source.glb")
SIZE = 4096


def configure():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    used = False
    for dev in prefs.devices:
        dev.use = (dev.type == "OPTIX" and "4070" in dev.name)
        if dev.use:
            print("Baking 4K millwork AO on", dev.name, flush=True)
            used = True
    if not used:
        raise RuntimeError("RTX 4070 OptiX device unavailable")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.bake.target = "IMAGE_TEXTURES"
    scene.render.bake.margin = 4
    scene.render.bake.margin_type = "EXTEND"
    return scene


def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = configure()
    bpy.ops.import_scene.gltf(filepath=str(SRC_GLB))
    meshes = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("L10_")]
    if not meshes:
        raise RuntimeError("No L10_ millwork meshes found in source GLB")
    transforms = {}
    image = bpy.data.images.new(f"{STEM}_ao", width=SIZE, height=SIZE, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    mat = bpy.data.materials.new("Lux4KAO")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em_n = nt.nodes.new("ShaderNodeEmission")
    ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_n.samples = 16
    ao_n.inputs["Distance"].default_value = 0.45
    gamma_n = nt.nodes.new("ShaderNodeGamma")
    gamma_n.inputs["Gamma"].default_value = 0.86
    nt.links.new(ao_n.outputs["AO"], gamma_n.inputs["Color"])
    nt.links.new(gamma_n.outputs["Color"], em_n.inputs["Color"])
    nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])
    img_n = nt.nodes.new("ShaderNodeTexImage")
    img_n.image = image
    nt.nodes.active = img_n

    for idx, obj in enumerate(meshes):
        uvs = obj.data.uv_layers
        if not uvs:
            uvs.new(name="Appearance")
        else:
            uvs[0].name = "Appearance"
        uvs.active = uvs.new(name="Baked AO", do_init=False)
        uvs.active.active_render = True
        part = obj.data.attributes.new("LuxPart", "INT", "FACE")
        part.data.foreach_set("value", [idx] * len(obj.data.polygons))
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    bpy.context.view_layer.update()
    for obj in meshes:
        transforms[obj.name] = obj.matrix_world.copy()

    select(meshes)
    bpy.ops.object.join()
    combined = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.00001)
    bpy.ops.uv.smart_project(angle_limit=1.12, island_margin=0.0012, area_weight=0.06)
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"Baking {len(meshes)} meshes for {STEM} into {SIZE}x{SIZE} Cycles OptiX atlas...", flush=True)
    bpy.ops.object.bake(type="EMIT")

    png_path = BAKED_DIR / f"{STEM}-ao.png"
    image.filepath_raw = str(png_path)
    image.file_format = "PNG"
    image.save()

    names = list(transforms)
    indices = [0] * len(combined.data.polygons)
    combined.data.attributes["LuxPart"].data.foreach_get("value", indices)
    combined.data.materials.clear()
    for name in names:
        combined.data.materials.append(bpy.data.materials.new(name))
    combined.data.polygons.foreach_set("material_index", indices)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    exp_mat = bpy.data.materials.new("LuxMillworkBaked")
    for obj in parts:
        midx = obj.data.polygons[0].material_index
        name = obj.data.materials[midx].name
        matrix = transforms[name]
        obj.data.transform(matrix.inverted() @ obj.matrix_world)
        obj.matrix_world = matrix
        obj.name = name
        obj.data.uv_layers["Appearance"].active_render = True
        obj.data.materials.clear()
        obj.data.materials.append(exp_mat)
    bpy.ops.export_scene.gltf(
        filepath=str(BAKED_DIR / f"{STEM}.glb"),
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
    )
    print(f"Finished 4K bake for {STEM}!", flush=True)


if __name__ == "__main__":
    bake()
