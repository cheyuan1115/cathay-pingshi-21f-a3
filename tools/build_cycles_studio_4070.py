"""Build Commercial-Grade RTX 4070 Cycles AgX Studio Master Scene (tools/cycles_studio/studio_master.blend):
- 1:1 exported Option 10/11 apartment architecture + 4 live-switchable Pale White Oak wardrobe layouts
- ALL 29 sculpted high-poly furniture pieces upgraded to RAW 4K Poly Haven Triplanar PBR shaders
- Real CC0 Poly Haven 3D-scanned indoor botanical plants & curated ceramic/book styling props
- Millimeter architectural micro-details: recessed frameless deep-baffle downlights + IES-style wall-wash spots,
  linear black AC slot diffusers, recessed curtain cove pelmets, brushed-champagne wall switches,
  ShaderNodeBevel micro-chamfer catchlights & Venetian lime-plaster wall micro-bump!
- Golden slanted morning sun + cool sky window portals + Cycles Compositor FOG_GLOW lens bloom!"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
import sculpt_nordic_icons_4070 as sc  # noqa: E402

STUDIO_DIR = REPO_ROOT / "tools" / "cycles_studio"
ICONS_DIR = REPO_ROOT / "assets" / "models" / "nordic_icons"
COMM_DIR = REPO_ROOT / "assets" / "models" / "commercial_studio"
PROPS_DIR = REPO_ROOT / "tools" / "polyhaven_cache" / "models"
STUDIO_DIR.mkdir(parents=True, exist_ok=True)
AREA_SCALE = 0.9477
H_CEIL = 2.98

# All 18 swappable hero designer icons & exact local transforms inside aptGroup
SWAPPABLE_SPECS = [
    ("sofa_commercial_boucle", (0.0,  0.034, 0.0),   0.0),
    ("sofa_audo_eave",      (0.0,  0.034, 0.0),   0.0),
    ("sofa_fritz_lune",     (0.0,  0.034, 0.0),   0.0),
    ("sofa_tradition_fly",  (0.0,  0.034, 0.0),   0.0),
    ("table_gubi_epic",     (1.94, 0.034, 9.76),  0.0),
    ("table_fritz_pk61",    (1.94, 0.034, 9.76),  0.0),
    ("table_audo_plinth",   (1.94, 0.034, 9.76),  0.0),
    ("lounge_little_petra", (1.34, 0.034, 8.34),  0.72),
    ("lounge_fritz_pk22",   (1.34, 0.034, 8.34),  0.72),
    ("desk_gubi_private",   (4.64, 0.0,   9.83),  0.0),
    ("desk_ch110",          (4.64, 0.0,   9.83),  0.0),
    ("chair_audo_harbour",  (5.32, 0.023, 9.89),  0.0),
    ("chair_fritz_series7", (5.32, 0.023, 9.89),  0.0),
    ("masterbed_aman",      (6.89, 0.02,  10.20), 0.0),
    ("masterbed_poliform",  (6.89, 0.02,  10.20), 0.0),
    ("balcony_skagerak",    (2.10, 0.02,  12.90), 0.0),
    ("balcony_carlhansen",  (2.10, 0.02,  12.90), 0.0),
]
STOOL_STOWED_POSITIONS = [
    (3.81, 0.02, 5.34),
    (3.81, 0.02, 5.73),
    (4.21, 0.02, 5.34),
    (4.21, 0.02, 5.73),
]


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col:
        return col
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col


def move_objects_to_collection(objs, target_col):
    for obj in objs:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        target_col.objects.link(obj)


def upgrade_room_materials(objs):
    """Upgrade imported glTF architectural materials with real physical mirrors, shadow-transparent glass,
    ShaderNodeBevel micro-chamfer catchlights, and subtle Venetian lime-plaster micro-bump on walls!"""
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
            mlow = mat.name.lower()

            # 1. Pure physical Cycles silver mirror (reflects the REAL 3D apartment!)
            if ("cyclesrealmirror" in mlow or "bathmirror" in mlow) and out_n:
                nt.nodes.clear()
                out_n = nt.nodes.new("ShaderNodeOutputMaterial")
                gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
                gloss.inputs["Color"].default_value = (0.93, 0.95, 0.97, 1.0)
                gloss.inputs["Roughness"].default_value = 0.012
                nt.links.new(gloss.outputs["BSDF"], out_n.inputs["Surface"])
                continue

            # 2. Shadow-transparent architectural glass (100% daylight transmission + crisp subtle reflections!)
            alpha_val = bsdf.inputs["Alpha"].default_value if "Alpha" in bsdf.inputs else 1.0
            is_glass = (mat.blend_method == "BLEND") or (alpha_val < 0.72) or ("glass" in mlow)
            if is_glass and out_n:
                nt.nodes.clear()
                out_n = nt.nodes.new("ShaderNodeOutputMaterial")
                lp = nt.nodes.new("ShaderNodeLightPath")
                trans = nt.nodes.new("ShaderNodeBsdfTransparent")
                gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
                gloss.inputs["Color"].default_value = (0.94, 0.96, 1.0, 1.0)
                gloss.inputs["Roughness"].default_value = 0.03
                mix_fres = nt.nodes.new("ShaderNodeMixShader")
                mix_fres.inputs["Fac"].default_value = 0.08
                nt.links.new(trans.outputs["BSDF"], mix_fres.inputs[1])
                nt.links.new(gloss.outputs["BSDF"], mix_fres.inputs[2])
                mix_sh = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
                nt.links.new(mix_fres.outputs["Shader"], mix_sh.inputs[1])
                nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
                nt.links.new(mix_sh.outputs["Shader"], out_n.inputs["Surface"])
                continue

            # 3. Boost emissive LED coves/pendants so they cast real warm architectural glow
            em_str = bsdf.inputs["Emission Strength"].default_value if "Emission Strength" in bsdf.inputs else 0.0
            if em_str > 0.05:
                bsdf.inputs["Emission Strength"].default_value = max(4.2, em_str * 3.5)
                continue

            # 4. Subtle Venetian lime-plaster micro-bump + roughness variation on untextured painted white/cream walls!
            base_in = bsdf.inputs["Base Color"]
            met_val = bsdf.inputs["Metallic"].default_value
            norm_in = bsdf.inputs["Normal"]
            if (not base_in.is_linked) and met_val < 0.1 and (not norm_in.is_linked):
                c = base_in.default_value
                lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
                if lum > 0.55:
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    noise = nt.nodes.new("ShaderNodeTexNoise")
                    noise.inputs["Scale"].default_value = 18.0
                    noise.inputs["Detail"].default_value = 8.0
                    noise.inputs["Roughness"].default_value = 0.65
                    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
                    # Micro-roughness variation (0.76..0.90) so wall catches soft daylight sheen like real lime paint
                    mr = nt.nodes.new("ShaderNodeMapRange")
                    mr.inputs["From Min"].default_value = 0.30
                    mr.inputs["From Max"].default_value = 0.72
                    mr.inputs["To Min"].default_value = 0.76
                    mr.inputs["To Max"].default_value = 0.90
                    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
                    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
                    # Subtle trowel micro-bump chained with ShaderNodeBevel edge catchlight!
                    bev = nt.nodes.new("ShaderNodeBevel")
                    bev.samples = 4
                    bev.inputs["Radius"].default_value = 0.0028
                    bump = nt.nodes.new("ShaderNodeBump")
                    bump.inputs["Strength"].default_value = 0.045
                    bump.inputs["Distance"].default_value = 0.003
                    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
                    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
                    nt.links.new(bump.outputs["Normal"], norm_in)
                    continue

            # 5. Micro-bevel catchlight on cabinetry/wood/stone + refined clearcoat polish
            if not norm_in.is_linked:
                bev = nt.nodes.new("ShaderNodeBevel")
                bev.samples = 4
                bev.inputs["Radius"].default_value = 0.0024
                nt.links.new(bev.outputs["Normal"], norm_in)
            rough_in = bsdf.inputs["Roughness"]
            if not rough_in.is_linked:
                r = rough_in.default_value
                if r < 0.55 and met_val < 0.3 and "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.16
                    bsdf.inputs["Coat Roughness"].default_value = max(0.10, r * 0.60)


def import_sculpted_glb(stem, raw_mats, col, apt_root, placements):
    """Fast-import a pre-sculpted high-poly GLB and upgrade EVERY material slot to RAW 4K Poly Haven PBR shaders!"""
    glb_path = ICONS_DIR / f"{stem}.glb"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    # Collect root objects (no parent in imported) & swap materials to RAW 4K shaders
    roots = [o for o in imported if o.parent is None]
    for o in imported:
        if o.type == "MESH":
            for slot in o.material_slots:
                if slot.material:
                    base_name = slot.material.name.split(".")[0]
                    if base_name in raw_mats:
                        slot.material = raw_mats[base_name]
    move_objects_to_collection(imported, col)
    for idx, (tx, ty, tz, rot_y, sx, sy, sz) in enumerate(placements):
        anchor = bpy.data.objects.new(f"Anchor_{stem}_{idx}", None)
        col.objects.link(anchor)
        anchor.parent = apt_root
        anchor.location = sc.pt(tx, ty, tz)
        anchor.rotation_euler = (0.0, 0.0, rot_y)
        anchor.scale = (sx, sz, sy)
        if idx == 0:
            for r in roots:
                r.parent = anchor
        else:
            # Recursive hierarchy copy sharing mesh data (tiny memory, instant!)
            def _dup_tree(src, new_parent):
                d = src.copy()
                col.objects.link(d)
                d.parent = new_parent
                for ch in src.children:
                    _dup_tree(ch, d)
            for r in roots:
                _dup_tree(r, anchor)


def mount_polyhaven_props(apt_root):
    """Mount real CC0 Poly Haven 3D-scanned indoor botanical plants & ceramic/book styling props across the residence!"""
    pcol = ensure_collection("RealScannedProps")

    def place_ph_model(name, placements):
        adir = PROPS_DIR / name
        gltf_files = list(adir.glob("*.gltf"))
        if not gltf_files:
            print(f"SKIP missing Poly Haven prop: {name}", flush=True)
            return
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(gltf_files[0]))
        imported = [o for o in bpy.data.objects if o not in before]
        roots = [o for o in imported if o.parent is None]
        # Compute imported height so scaling is exact and bottoms sit flush at Y=0!
        min_z = 1e9
        max_z = -1e9
        for o in imported:
            if o.type == "MESH":
                for v in o.bound_box:
                    wz = (o.matrix_world @ Vector(v)).z
                    min_z = min(min_z, wz)
                    max_z = max(max_z, wz)
                # Add subtle leaf translucency on botanical foliage for sunlit realism!
                for slot in o.material_slots:
                    m = slot.material
                    if m and m.use_nodes and any(w in m.name.lower() for w in ("leaf", "plant", "foliage", "calathea", "frond")):
                        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                        if bsdf and "Subsurface Weight" in bsdf.inputs:
                            bsdf.inputs["Subsurface Weight"].default_value = 0.25
                            bsdf.inputs["Subsurface Scale"].default_value = 0.015
        cur_h = max(0.05, max_z - min_z)
        move_objects_to_collection(imported, pcol)

        for idx, (tx, ty, tz, rot_y, target_h) in enumerate(placements):
            s = target_h / cur_h
            anchor = bpy.data.objects.new(f"PH_{name}_{idx}", None)
            pcol.objects.link(anchor)
            anchor.parent = apt_root
            anchor.location = sc.pt(tx, ty - min_z * s, tz)
            anchor.rotation_euler = (0.0, 0.0, rot_y)
            anchor.scale = (s, s, s)
            if idx == 0:
                for r in roots:
                    r.parent = anchor
            else:
                def _dup_tree(src, new_parent):
                    d = src.copy()
                    pcol.objects.link(d)
                    d.parent = new_parent
                    for ch in src.children:
                        _dup_tree(ch, d)
                for r in roots:
                    _dup_tree(r, anchor)
        print(f"Mounted real CC0 3D-scanned {name} x{len(placements)} (orig H={cur_h:.2f}m)", flush=True)

    # Tall sculptural 1.35m indoor botanical plant (potted_plant_01!) in Living Room SW sunlit window corner (casts organic leaf shadows!)
    place_ph_model("potted_plant_01", [
        (0.76, 0.023, 11.45, 0.6, 1.48),
    ])
    # Architectural terracotta-potted indoor plants on 21F South Balcony, Bedroom 2, and Master Bedroom sunlit corner!
    place_ph_model("potted_plant_02", [
        (0.62, 0.020, 13.02, 0.4, 0.86),
        (9.78, 0.020, 5.18,  2.2, 0.64),
        (9.72, 0.020, 11.72, -0.8, 0.82),
    ])
    # Small sculptural tabletop succulent (potted_plant_04!) on Living Room TV Credenza!
    place_ph_model("potted_plant_04", [
        (0.38, 0.525, 11.10, 0.4, 0.24),
    ])
    # Real photogrammetry ceramics & encyclopedic art books on Wet Bar & Living TV Credenza!
    place_ph_model("ceramic_vase_01", [
        (4.18, 0.902, 5.65, 0.5, 0.28),
    ])
    place_ph_model("ceramic_vase_03", [
        (0.38, 0.525, 10.75, 1.3, 0.24),
    ])
    place_ph_model("wooden_bowl_01", [
        (4.12, 0.902, 6.18, 0.2, 0.11),
    ])
    place_ph_model("book_encyclopedia_set_01", [
        (0.38, 0.525, 8.28, math.pi / 2, 0.24),
    ])


def build_arch_micro_details(apt_root):
    """Build millimeter commercial archviz details:
    - Recessed frameless deep-baffle anti-glare ceiling downlights + focused warm IES-style wall-wash spots
    - Linear black recessed AC slot diffusers in Living, Study, Master & Bed 2 ceilings
    - Recessed curtain cove pelmets with warm 2700K LED wash along every exterior window
    - Brushed-champagne architectural wall switch plates beside doorways"""
    dcol = ensure_collection("ArchMicroDetails")

    # Materials for architectural details
    def mk_simple(name, color, rough, met=0.0, emit=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met
        if emit > 0:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
        return m

    baffle_black = mk_simple("ArchBaffleBlack", (0.04, 0.04, 0.045), 0.55, 0.2)
    champ_plate  = mk_simple("ArchChampagneSwitch", (0.80, 0.72, 0.58), 0.26, 0.88)
    led_warm_mat = mk_simple("ArchDownlightLED", (1.0, 0.86, 0.66), 0.2, 0.0, emit=14.0)
    cove_led_mat = mk_simple("ArchCurtainCoveLED", (1.0, 0.84, 0.62), 0.2, 0.0, emit=7.5)

    def add_prim_box(name, w, h, d, tx, ty, tz, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.active_object
        o.name = name
        o.scale = (w, d, h)
        bpy.ops.object.transform_apply(scale=True)
        o.data.materials.append(mat)
        move_objects_to_collection([o], dcol)
        o.parent = apt_root
        o.location = sc.pt(tx, ty, tz)
        return o

    # 1. Recessed Frameless Deep-Baffle Ceiling Downlights + Focused Warm 2900K Spot Wall-Washers!
    downlights = [
        # Living room perimeter & coffee table accent
        (0.75, 8.35, 36.0), (0.75, 9.65, 36.0), (0.75, 10.95, 36.0),
        (2.15, 9.65, 32.0), (3.15, 8.65, 28.0), (3.15, 10.65, 28.0),
        # Study & bookcase wash
        (5.55, 8.95, 34.0), (5.55, 10.45, 34.0), (4.65, 9.85, 28.0),
        # Wet Bar & dining corridor
        (3.40, 4.15, 34.0), (3.40, 5.55, 34.0), (3.40, 6.65, 32.0),
        (1.65, 1.95, 30.0), (1.65, 4.50, 26.0), (5.05, 7.55, 28.0),
        # Master Bedroom & Foyer & Walk-In Closet
        (7.90, 9.25, 28.0), (7.90, 11.05, 28.0), (9.55, 7.58, 32.0),
        (11.15, 7.88, 30.0),
        # Bedroom 2 Dressing & Guest Suite
        (7.55, 4.95, 32.0), (8.95, 4.95, 32.0), (8.65, 6.05, 24.0),
    ]
    for idx, (dx, dz, watts) in enumerate(downlights):
        # Matte-black frameless deep baffle trim ring + recessed glowing optic
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.044, depth=0.018)
        cup = bpy.context.active_object
        cup.name = f"DownlightCup_{idx}"
        cup.data.materials.append(baffle_black)
        move_objects_to_collection([cup], dcol)
        cup.parent = apt_root
        cup.location = sc.pt(dx, H_CEIL - 0.004, dz)

        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.032, depth=0.006)
        lens = bpy.context.active_object
        lens.name = f"DownlightLED_{idx}"
        lens.data.materials.append(led_warm_mat)
        move_objects_to_collection([lens], dcol)
        lens.parent = apt_root
        lens.location = sc.pt(dx, H_CEIL - 0.010, dz)

        # Focused IES-style warm architectural spotlight (casts crisp scallops & sculptural highlights!)
        ld = bpy.data.lights.new(f"IES_Spot_{idx}", type="SPOT")
        ld.energy = watts
        ld.color = (1.0, 0.89, 0.74)
        ld.spot_size = math.radians(64.0)
        ld.spot_blend = 0.68
        ld.shadow_soft_size = 0.06
        lo = bpy.data.objects.new(f"IES_Spot_{idx}", ld)
        dcol.objects.link(lo)
        lo.parent = apt_root
        lo.location = sc.pt(dx, H_CEIL - 0.045, dz)
        lo.rotation_euler = (0.0, 0.0, 0.0)  # Points straight down (-Z in Blender!)

    # 2. Recessed Linear Black AC Slot Diffusers (double-slot architectural supply/return vents!)
    ac_slots = [
        ("AC_Living", 2.05, 7.65, 2.10, 0.075),
        ("AC_Study",  5.25, 8.38, 1.35, 0.065),
        ("AC_Master", 8.55, 8.35, 1.50, 0.070),
        ("AC_Bed2",   8.10, 6.72, 1.20, 0.060),
    ]
    for aname, ax, az, aw, ad in ac_slots:
        add_prim_box(aname, aw, 0.014, ad, ax, H_CEIL - 0.004, az, baffle_black)

    # 3. Recessed Curtain Cove Pelmets + Warm 2700K Curtain Wash LED Strips!
    curtain_coves = [
        ("Cove_LivingS", 2.05, 12.06, 3.60, 0.020),
        ("Cove_StudyS",  5.25, 12.06, 1.85, 0.020),
        ("Cove_MasterS", 8.55, 12.06, 2.25, 0.020),
        ("Cove_Bed2E",  10.12, 5.55,  0.020, 1.95),
    ]
    for cname, cx, cz, cw, cd in curtain_coves:
        add_prim_box(cname, cw, 0.012, cd, cx, H_CEIL - 0.018, cz, cove_led_mat)

    # 4. Brushed-Champagne Wall Switch Plates beside primary doorways (Y=1.22m!)
    switches = [
        ("Switch_MasterEntry", 7.68, 1.22, 8.22, 0.008, 0.086, 0.086),
        ("Switch_Bed2Entry",   7.46, 1.22, 6.94, 0.086, 0.086, 0.008),
        ("Switch_Entryway",    0.58, 1.22, 1.32, 0.008, 0.086, 0.086),
    ]
    for sname, sx, sy, sz, sw, sh, sd in switches:
        add_prim_box(sname, sw, sh, sd, sx, sy, sz, champ_plate)
    print(f"Built ArchMicroDetails: {len(downlights)} frameless IES downlights, {len(ac_slots)} AC linear slots, {len(curtain_coves)} curtain coves!", flush=True)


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
    mp_cam.inputs["Rotation"].default_value = (0.0, 0.0, (0.48 - 0.75) * math.pi * 2.0)
    nt.links.new(tc.outputs["Generated"], mp_cam.inputs["Vector"])
    env_cam = nt.nodes.new("ShaderNodeTexEnvironment")
    pano_path = REPO_ROOT / "renders" / "real_21f_360.jpg"
    env_cam.image = bpy.data.images.load(str(pano_path), check_existing=True)
    env_cam.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp_cam.outputs["Vector"], env_cam.inputs["Vector"])
    nt.links.new(env_cam.outputs["Color"], bg_cam.inputs["Color"])
    bg_cam.inputs["Strength"].default_value = 1.05

    # 2. Lighting / Reflection Rays: Sunlit architectural studio HDRI!
    mp_env = nt.nodes.new("ShaderNodeMapping")
    mp_env.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(35))
    nt.links.new(tc.outputs["Generated"], mp_env.inputs["Vector"])
    env_hdri = nt.nodes.new("ShaderNodeTexEnvironment")
    hdri_path = REPO_ROOT / "tools" / "polyhaven_cache" / "arch_interior_2k.hdr"
    env_hdri.image = bpy.data.images.load(str(hdri_path), check_existing=True)
    nt.links.new(mp_env.outputs["Vector"], env_hdri.inputs["Vector"])
    nt.links.new(env_hdri.outputs["Color"], bg_env.inputs["Color"])
    bg_env.inputs["Strength"].default_value = 1.35

    nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_n.inputs["Surface"])

    lcol = ensure_collection("StudioLights")

    def add_area(name, tx, ty, tz, sx, sy, energy, color, rot_euler=(0, 0, 0), spread_deg=110.0):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(name, ld)
        lo.location = sc.pt(tx * AREA_SCALE, ty, tz * AREA_SCALE)
        lo.rotation_euler = rot_euler
        lo.visible_camera = False
        lo.visible_glossy = False
        lo.visible_transmission = False
        lcol.objects.link(lo)
        return lo

    # Controlled architectural ceiling bounce (keeps rich shadows & lets IES spots + slanted sun shine!)
    add_area("LivingSoftFill",     2.45, 2.92, 9.75, 2.4, 2.4, 30.0, (1.0, 0.96, 0.90), spread_deg=135)
    add_area("StudySoftFill",      5.10, 2.92, 9.85, 1.8, 2.2, 26.0, (1.0, 0.95, 0.88), spread_deg=135)
    add_area("KitchenSoftFill",    2.35, 2.92, 5.20, 2.0, 2.0, 28.0, (1.0, 0.96, 0.90), spread_deg=135)
    add_area("EntrySoftFill",      1.55, 2.88, 2.00, 1.4, 1.6, 24.0, (1.0, 0.95, 0.88), spread_deg=135)
    add_area("MasterSoftFill",     8.55, 2.88, 10.15, 2.2, 2.4, 30.0, (1.0, 0.96, 0.90), spread_deg=135)
    add_area("MasterWicSoftFill", 11.15, 2.78, 7.88, 1.3, 1.0, 26.0, (1.0, 0.95, 0.86), spread_deg=130)
    add_area("Bed2SoftFill",       8.25, 2.88, 5.55, 2.2, 1.8, 20.0, (1.0, 0.96, 0.90), spread_deg=135)

    # Strong, crisp cool-blue daylight sky portals outside ALL exterior windows (invisible to glossy/glass rays -> 100% clean skyline!)
    add_area("SouthBalconyDaylight", 2.15, 1.65, 12.65, 3.2, 2.5, 210.0, (0.85, 0.93, 1.0), rot_euler=(-math.pi * 0.5, 0, 0), spread_deg=95)
    add_area("StudySouthWindow",     5.25, 1.65, 12.25, 1.5, 1.9, 130.0, (0.86, 0.93, 1.0), rot_euler=(-math.pi * 0.5, 0, 0), spread_deg=95)
    add_area("MasterSouthWindow",    8.55, 1.65, 12.28, 1.8, 1.9, 145.0, (0.86, 0.93, 1.0), rot_euler=(-math.pi * 0.5, 0, 0), spread_deg=95)
    add_area("Bed2EastWindow",      10.35, 1.65, 5.55,  1.5, 1.6, 105.0, (0.87, 0.94, 1.0), rot_euler=(0, math.pi * 0.5, 0), spread_deg=95)

    # Dramatic Golden Morning Slanted Sun streaming deep across the living room floor, sofa & oak!
    sd = bpy.data.lights.new("WarmSun", type="SUN")
    sd.energy = 5.4
    sd.angle = math.radians(2.2)
    sd.color = (1.0, 0.91, 0.78)
    so = bpy.data.objects.new("WarmSun", sd)
    so.rotation_euler = (math.radians(-62), math.radians(16), math.radians(26))
    lcol.objects.link(so)


def setup_compositor():
    """Enable subtle commercial archviz photographic lens bloom (FOG_GLOW) in Blender Compositor!"""
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.65
    glare.mix = -0.82
    glare.size = 7
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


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
    scene.cycles.sample_clamp_indirect = 10.0
    # Filmic AgX commercial archviz color management!
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.22

    # 1. Import fresh Option 10 & Option 11 exported architectural room shells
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

    # 2. Build RAW 4K Poly Haven PBR material library:
    # - Swap LuxFabric from plaid wool_boucle to fine creamy curly_teddy_natural bouclé (zero plaid grid!)
    # - Lighten LuxCabDoor to bright Scandinavian Pale White Oak!
    mats = sc.make_materials()
    if "LuxSheepskin" in mats and "LuxFabric" in mats:
        fine_boucle = mats["LuxSheepskin"].copy()
        fine_boucle.name = "LuxFabric_CreamBoucle"
        for n in fine_boucle.node_tree.nodes:
            if n.type == "MAPPING":
                n.inputs["Scale"].default_value = (4.8, 4.8, 4.8)
            elif n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.32
        mats["LuxFabric"] = fine_boucle
    if "LuxCabDoor" in mats and mats["LuxCabDoor"].use_nodes:
        nt = mats["LuxCabDoor"].node_tree
        for n in nt.nodes:
            if n.type == "MIX" and n.data_type == "RGBA":
                n.inputs["B"].default_value = (0.96, 0.93, 0.88, 1.0)
    # Add micro-bevel catchlights to rigid furniture wood/stone/metal shaders too!
    for mname in ("LuxWood", "LuxCabDoor", "LuxTravertine", "LuxMarble", "LuxStone", "LuxMetal", "LuxAccent", "LuxSteel"):
        m = mats.get(mname)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and not bsdf.inputs["Normal"].is_linked:
                bev = m.node_tree.nodes.new("ShaderNodeBevel")
                bev.samples = 4
                bev.inputs["Radius"].default_value = 0.0022
                m.node_tree.links.new(bev.outputs["Normal"], bsdf.inputs["Normal"])

    apt_root = bpy.data.objects.new("AptRoot", None)
    apt_root.scale = (AREA_SCALE, AREA_SCALE, 1.0)
    bpy.context.scene.collection.objects.link(apt_root)

    # 3. Fast-import ALL 18 swappable hero designer icons + re-assign RAW 4K Poly Haven shaders!
    for stem, (tx, ty, tz), rot_y in SWAPPABLE_SPECS:
        fcol = ensure_collection(f"Furn_{stem}")
        import_sculpted_glb(stem, mats, fcol, apt_root, [(tx, ty, tz, rot_y, 1, 1, 1)])
    for s_stem in ("stool_afteroom", "stool_fritz_dot"):
        fcol = ensure_collection(f"Furn_{s_stem}")
        import_sculpted_glb(s_stem, mats, fcol, apt_root, [(x, y, z, 0.0, 1, 1, 1) for x, y, z in STOOL_STOWED_POSITIONS])
    print("Mounted all 18 swappable raw-4K Cycles designer icons!", flush=True)

    # 3B. Import ALL Wave 1 + Wave 2 real external commercial studio GLBs (keeping their native 2K PBR textures!)
    comm_swappable = [
        ("sofa_velvet_glam",         [(0.0,  0.034, 0.0,   0.0)]),
        ("chair_midcentury_leather", [(5.32, 0.023, 9.89,  0.0)]),
        ("lounge_walnut_leather",    [(1.34, 0.034, 8.34,  0.72)]),
        ("lounge_terracotta_sheen",  [(1.34, 0.034, 8.34,  0.72)]),
        ("table_marble_ribbon",      [(1.94, 0.034, 9.76,  0.0)]),
        ("table_stone_chevron",      [(1.94, 0.034, 9.76,  0.0)]),
        ("table_spiral_walnut",      [(1.94, 0.034, 9.76,  0.0)]),
        ("balcony_teak_bistro",      [(2.10, 0.02,  12.90, 0.0)]),
        ("stool_iron_leather",       [(x, y, z, 0.0) for x, y, z in STOOL_STOWED_POSITIONS]),
    ]
    for stem, placements in comm_swappable:
        glb_path = COMM_DIR / f"{stem}.glb"
        if not glb_path.exists():
            continue
        fcol = ensure_collection(f"Furn_{stem}")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        imported = [o for o in bpy.data.objects if o not in before]
        roots = [o for o in imported if o.parent is None]
        move_objects_to_collection(imported, fcol)
        for idx, (tx, ty, tz, rot_y) in enumerate(placements):
            anchor = bpy.data.objects.new(f"Anchor_{stem}_{idx}", None)
            fcol.objects.link(anchor)
            anchor.parent = apt_root
            anchor.location = sc.pt(tx, ty, tz)
            anchor.rotation_euler = (0.0, 0.0, rot_y)
            if idx == 0:
                for r in roots:
                    r.parent = anchor
            else:
                def _dup_tree(src, new_parent):
                    d = src.copy()
                    fcol.objects.link(d)
                    d.parent = new_parent
                    for ch in src.children:
                        _dup_tree(ch, d)
                for r in roots:
                    _dup_tree(r, anchor)
    # Frosted opal globe pendants over Wet Bar (always visible in Cycles!)
    pendant_glb = COMM_DIR / "pendant_opal_globe.glb"
    if pendant_glb.exists():
        pcol = ensure_collection("FurnStatic_Always")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(pendant_glb))
        imported = [o for o in bpy.data.objects if o not in before]
        roots = [o for o in imported if o.parent is None]
        move_objects_to_collection(imported, pcol)
        for idx, pz in enumerate((4.35, 5.85)):
            anchor = bpy.data.objects.new(f"Anchor_pendant_opal_globe_{idx}", None)
            pcol.objects.link(anchor)
            anchor.parent = apt_root
            anchor.location = sc.pt(3.72, 2.98, pz)
            if idx == 0:
                for r in roots:
                    r.parent = anchor
            else:
                def _dup_tree(src, new_parent):
                    d = src.copy()
                    pcol.objects.link(d)
                    d.parent = new_parent
                    for ch in src.children:
                        _dup_tree(ch, d)
                for r in roots:
                    _dup_tree(r, anchor)
    print("Mounted all Wave 1 + Wave 2 commercial studio models!", flush=True)

    # 4. Fast-import ALL 11 boutique wardrobe, daybed, vanity & final room sculpted assets!
    static_col = ensure_collection("FurnStatic_Always")
    import_sculpted_glb("living_arc_lamp_hq", mats, static_col, apt_root, [(3.56, 0.034, 8.12, 0.0, 1, 1, 1)])
    import_sculpted_glb("study_desktop_hq",   mats, static_col, apt_root, [(4.64, 0.0,   9.83, 0.0, 1, 1, 1)])
    import_sculpted_glb("entry_bench_hq",     mats, static_col, apt_root, [(0.335, 0.44, 1.95, 0.0, 1, 1, 1)])
    import_sculpted_glb("wetbar_coffee_hq",   mats, static_col, apt_root, [(4.16, 0.902, 4.28, 0.0, 1, 1, 1)])
    import_sculpted_glb("closet_garment_cluster", mats, static_col, apt_root, [
        (10.693, 2.03, 7.31, 0.0, 1.03, 1.0, 1.0),
        (11.320, 2.03, 7.31, 0.0, 1.03, 1.0, 1.0),
        (11.947, 2.03, 7.31, 0.0, 1.03, 1.0, 1.0),
        (12.030, 2.03, 7.83, -math.pi / 2, 0.87, 1.0, 1.0),
        (12.030, 2.03, 8.37, -math.pi / 2, 0.87, 1.0, 1.0),
    ])
    import_sculpted_glb("closet_shelf_luxury", mats, static_col, apt_root, [
        (10.693, 0.752, 7.31, 0.0, 1.0, 1.0, 0.95),
        (11.947, 0.752, 7.31, 0.0, 1.0, 1.0, 0.95),
        (12.030, 0.752, 7.83, -math.pi / 2, 0.94, 1.0, 0.95),
        (12.030, 0.752, 8.37, -math.pi / 2, 0.94, 1.0, 0.95),
    ])

    # Closet-layout toggled sculpted collections
    import_sculpted_glb("dresser_styling_set", mats, ensure_collection("ClosetAsset_FoyerLow"), apt_root, [(9.58, 0.858, 7.24, 0.0, 1, 1, 1)])
    c_ft = ensure_collection("ClosetAsset_FoyerTall")
    import_sculpted_glb("closet_garment_cluster", mats, c_ft, apt_root, [(9.935, 2.03, 7.28, 0.0, 1.0, 1.0, 0.89)])
    import_sculpted_glb("closet_shelf_luxury",    mats, c_ft, apt_root, [(9.935, 0.752, 7.28, 0.0, 1.0, 1.0, 0.89)])
    import_sculpted_glb("closet_garment_cluster", mats, ensure_collection("ClosetAsset_BedFoot"), apt_root, [(10.03, 2.03, 11.16, -math.pi / 2, 1.03, 1.0, 0.78)])

    c_b2b = ensure_collection("ClosetAsset_Bed2Boutique")
    import_sculpted_glb("bed2_daybed_hq",         mats, c_b2b, apt_root, [(9.13, 0.02, 6.21, 0.0, 1, 1, 1)])
    import_sculpted_glb("bed2_vanity_pouf",       mats, c_b2b, apt_root, [(9.77, 0.02, 4.82, 0.0, 1, 1, 1)])
    import_sculpted_glb("dresser_styling_set",    mats, c_b2b, apt_root, [(9.77, 0.758, 4.43, 0.0, 0.84, 0.84, 0.84)])
    import_sculpted_glb("closet_garment_cluster", mats, c_b2b, apt_root, [
        (7.322, 2.03, 4.43, 0.0, 0.96, 1.0, 1.0),
        (7.910, 2.03, 4.43, 0.0, 0.96, 1.0, 1.0),
        (8.498, 2.03, 4.43, 0.0, 0.96, 1.0, 1.0),
    ])
    import_sculpted_glb("closet_shelf_luxury",    mats, c_b2b, apt_root, [(7.910, 0.752, 4.43, 0.0, 1.0, 1.0, 0.95)])

    c_b2g = ensure_collection("ClosetAsset_Bed2Guest")
    import_sculpted_glb("bed2_guestbed_hq",       mats, c_b2g, apt_root, [(8.48, 0.02, 5.20, 0.0, 1, 1, 1)])
    import_sculpted_glb("closet_garment_cluster", mats, c_b2g, apt_root, [(6.64, 2.03, 5.19, math.pi / 2, 1.07, 1.0, 1.0)])
    print("Mounted all 11 boutique closet, daybed, vanity & final room sculpted collections!", flush=True)

    # 5. Mount real 3D-scanned CC0 Poly Haven indoor botanical plants & ceramic/book props!
    mount_polyhaven_props(apt_root)

    # 6. Build millimeter architectural micro-details (recessed frameless IES downlights, AC slots, curtain coves, switches)!
    build_arch_micro_details(apt_root)

    # 7. Studio World, Golden Slanted Sunlight, Cool Window Portals, Compositor Bloom & Architectural Camera!
    setup_world_and_lights()
    setup_compositor()

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.clip_start = 0.08
    cam_data.clip_end = 500.0
    cam_data.sensor_fit = "VERTICAL"
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 6.3
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    out_blend = STUDIO_DIR / "studio_master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED COMMERCIAL-GRADE RTX 4070 CYCLES STUDIO MASTER: {out_blend} ({out_blend.stat().st_size // 1024} KB)", flush=True)


if __name__ == "__main__":
    main()
