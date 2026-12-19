"""Build reusable RTX 4070 Cycles AgX Studio Master Scene (tools/cycles_studio/studio_master.blend)
combining 1:1 exported Option 10/11 apartment architecture + all 12 raw photoscanned high-poly furniture pieces
+ real 21F Tainan skyline + sunlit architectural HDRI + warm interior area lighting."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import sculpt_nordic_icons_4070 as sc  # noqa: E402

STUDIO_DIR = REPO_ROOT / "tools" / "cycles_studio"
STUDIO_DIR.mkdir(parents=True, exist_ok=True)
AREA_SCALE = 0.9477

# Exact local transforms inside aptGroup (Three.js X, Y-up, Z + rotY)
SLOT_TRANSFORMS = {
    "sofa":   ((0.0,  0.034, 0.0),  0.0),
    "table":  ((1.94, 0.034, 9.76), 0.0),
    "lounge": ((1.34, 0.034, 8.34), 0.72),
    "desk":   ((4.64, 0.0,   9.83), 0.0),
    "chair":  ((5.32, 0.023, 9.89), 0.0),
}


def ensure_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def move_objects_to_collection(objs, target_col):
    for obj in objs:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        target_col.objects.link(obj)


def upgrade_room_materials(objs):
    """Upgrade imported glTF architectural materials for photorealistic Cycles AgX rendering."""
    seen = set()
    for obj in objs:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or mat.name in seen or not mat.use_nodes:
                continue
            seen.add(mat.name)
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf:
                continue
            out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            alpha_val = bsdf.inputs["Alpha"].default_value if "Alpha" in bsdf.inputs else 1.0
            # Blender 4.2 glTF importer defaults opaque materials to blend_method='HASHED', so check real Alpha or BLEND only!
            is_glass = (mat.blend_method == "BLEND") or (alpha_val < 0.72) or ("glass" in mat.name.lower())
            if is_glass and out_n:
                # Architectural Cycles shadow-transparent glass: 100% daylight passes cleanly + subtle reflections!
                nt.nodes.clear()
                out_n = nt.nodes.new("ShaderNodeOutputMaterial")
                lp = nt.nodes.new("ShaderNodeLightPath")
                trans = nt.nodes.new("ShaderNodeBsdfTransparent")
                gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
                gloss.inputs["Color"].default_value = (0.92, 0.96, 1.0, 1.0)
                gloss.inputs["Roughness"].default_value = 0.04
                mix_fres = nt.nodes.new("ShaderNodeMixShader")
                mix_fres.inputs["Fac"].default_value = 0.07
                nt.links.new(trans.outputs["BSDF"], mix_fres.inputs[1])
                nt.links.new(gloss.outputs["BSDF"], mix_fres.inputs[2])
                mix_sh = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
                nt.links.new(mix_fres.outputs["Shader"], mix_sh.inputs[1])
                nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
                nt.links.new(mix_sh.outputs["Shader"], out_n.inputs["Surface"])
                continue
            # Slight subtle specular/coat polish on non-metallic architectural wood/stone/lacquer
            rough_in = bsdf.inputs["Roughness"]
            if not rough_in.is_linked:
                r = rough_in.default_value
                if r < 0.55 and bsdf.inputs["Metallic"].default_value < 0.3 and "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.14
                    bsdf.inputs["Coat Roughness"].default_value = max(0.12, r * 0.65)
            # Boost emissive LED coves/pendants gently so they cast real warm glow in Cycles
            if "Emission Strength" in bsdf.inputs and bsdf.inputs["Emission Strength"].default_value > 0.05:
                bsdf.inputs["Emission Strength"].default_value = max(3.5, bsdf.inputs["Emission Strength"].default_value * 3.0)


def setup_world_and_lights():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_env = nt.nodes.new("ShaderNodeBackground")

    # 1. Camera Rays: Real 21F Tainan 360° skyline panorama!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_cam = nt.nodes.new("ShaderNodeMapping")
    # Match Three.js backgroundRotation.y = (0.48 - 0.75) * 2pi so South (-Y in Blender) shows green park + open city horizon!
    mp_cam.inputs["Rotation"].default_value = (0.0, 0.0, (0.48 - 0.75) * math.pi * 2.0)
    nt.links.new(tc.outputs["Generated"], mp_cam.inputs["Vector"])
    env_cam = nt.nodes.new("ShaderNodeTexEnvironment")
    pano_path = REPO_ROOT / "renders" / "real_21f_360.jpg"
    env_cam.image = bpy.data.images.load(str(pano_path), check_existing=True)
    env_cam.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp_cam.outputs["Vector"], env_cam.inputs["Vector"])
    nt.links.new(env_cam.outputs["Color"], bg_cam.inputs["Color"])
    bg_cam.inputs["Strength"].default_value = 1.25

    # 2. Lighting / Reflection Rays: Sunlit architectural studio HDRI!
    mp_env = nt.nodes.new("ShaderNodeMapping")
    mp_env.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(35))
    nt.links.new(tc.outputs["Generated"], mp_env.inputs["Vector"])
    env_hdri = nt.nodes.new("ShaderNodeTexEnvironment")
    hdri_path = REPO_ROOT / "tools" / "polyhaven_cache" / "arch_interior_2k.hdr"
    env_hdri.image = bpy.data.images.load(str(hdri_path), check_existing=True)
    nt.links.new(mp_env.outputs["Vector"], env_hdri.inputs["Vector"])
    nt.links.new(env_hdri.outputs["Color"], bg_env.inputs["Color"])
    bg_env.inputs["Strength"].default_value = 1.15

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_n.inputs["Surface"])

    lcol = ensure_collection("StudioLights")

    def add_area(name, tx, ty, tz, sx, sy, energy, color, rot_euler=(0, 0, 0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = sc.pt(tx * AREA_SCALE, ty, tz * AREA_SCALE)
        lo.rotation_euler = rot_euler
        lo.visible_camera = False
        lo.visible_glossy = True
        lcol.objects.link(lo)
        return lo

    # Warm soft architectural ceiling fill lights (invisible to camera rays)
    add_area("LivingSoftFill",  2.45, 2.94, 9.75, 2.8, 2.6, 46.0, (1.0, 0.95, 0.87))
    add_area("StudySoftFill",   5.10, 2.94, 9.85, 2.0, 2.5, 42.0, (1.0, 0.93, 0.83))
    add_area("KitchenSoftFill", 2.35, 2.94, 5.20, 2.2, 2.2, 36.0, (1.0, 0.94, 0.86))
    # Cool natural daylight sky portal outside south balcony glass facing North (+Y in Blender!)
    add_area("SouthBalconyDaylight", 2.15, 1.65, 12.65, 3.1, 2.5, 95.0, (0.88, 0.94, 1.0), rot_euler=(-math.pi * 0.5, 0, 0))
    # Secondary east window daylight portal for study room
    add_area("StudySouthWindow", 5.25, 1.65, 12.25, 1.4, 1.9, 55.0, (0.89, 0.94, 1.0), rot_euler=(-math.pi * 0.5, 0, 0))

    # Warm late-morning directional sun streaming cleanly into the living room & study
    sd = bpy.data.lights.new("WarmSun", type="SUN")
    sd.energy = 2.6
    sd.angle = math.radians(3.5)
    sd.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("WarmSun", sd)
    so.rotation_euler = (math.radians(-42), math.radians(18), math.radians(24))
    lcol.objects.link(so)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc.configure_cycles_4070()
    scene = bpy.context.scene
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0
    # Filmic AgX luxury archviz color management!
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25

    # 1. Import Option 10 & Option 11 exported architectural room shells
    for mode in ("aman", "italian"):
        glb = STUDIO_DIR / f"room_{mode}.glb"
        if not glb.exists():
            raise FileNotFoundError(f"Missing {glb} — export from Three.js first!")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        imported = [o for o in bpy.data.objects if o not in before]
        rcol = ensure_collection(f"Room_{mode}")
        move_objects_to_collection(imported, rcol)
        upgrade_room_materials(imported)
        print(f"Imported Room_{mode}: {len(imported)} objects", flush=True)

    # 2. Build ALL 12 high-poly furniture pieces directly with RAW Poly Haven photoscanned PBR shaders!
    mats = sc.make_materials()
    apt_root = bpy.data.objects.new("AptRoot", None)
    apt_root.scale = (AREA_SCALE, AREA_SCALE, 1.0)
    bpy.context.scene.collection.objects.link(apt_root)

    for stem, fn, _ in sc.BUILDERS:
        slot = stem.split("_")[0]  # sofa, table, lounge, desk, chair
        before = set(bpy.data.objects)
        fn(mats)
        created = [o for o in bpy.data.objects if o not in before]
        fcol = ensure_collection(f"Furn_{stem}")
        move_objects_to_collection(created, fcol)
        # Group under a slot anchor parented to AptRoot so scale (0.9477, 0.9477, 1.0) matches Three.js 1:1!
        (tx, ty, tz), rot_y = SLOT_TRANSFORMS[slot]
        anchor = bpy.data.objects.new(f"Anchor_{stem}", None)
        fcol.objects.link(anchor)
        anchor.parent = apt_root
        anchor.location = sc.pt(tx, ty, tz)
        anchor.rotation_euler = (0.0, 0.0, rot_y)
        for o in created:
            o.parent = anchor
        print(f"Built raw-4K Cycles collection Furn_{stem}: {len(created)} meshes", flush=True)

    # 3. Studio World & Physical Lighting + Default Camera
    setup_world_and_lights()
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.clip_start = 0.08
    cam_data.clip_end = 500.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 5.6
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Pack external relative paths cleanly & save studio_master.blend!
    out_blend = STUDIO_DIR / "studio_master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED RTX 4070 CYCLES STUDIO MASTER: {out_blend} ({out_blend.stat().st_size // 1024} KB)", flush=True)


if __name__ == "__main__":
    main()
