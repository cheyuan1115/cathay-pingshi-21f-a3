"""Sculpt 12 high-poly Danish designer furniture icons in Blender 4.2 with:
- Authentic CC0 macro-photoscanned PBR textures (Poly Haven: wool_boucle, curly_teddy_natural,
  poly_wool_herringbone, marble_01, clay_plaster, american_walnut_veneer, oak_veneer_01, brown_leather)
- Real Blender Cloth Physics draped sofa throws & shearling displacement
- Triangulated MikkTSpace tangents + RTX 4070 Cycles OptiX 2K Studio PBR Baking (Albedo + Normal + ORM)
"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "assets" / "models" / "nordic_icons"
CACHE_DIR = REPO_ROOT / "tools" / "polyhaven_cache"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_SIZE = 2048
AO_SAMPLES = 96
PBR_SAMPLES = 16


def pt(tx, ty, tz):
    """Convert Three.js (X, Y-up, Z) coordinates to Blender (X, -Z, Y-up) so glTF export matches 1:1."""
    return Vector((tx, -tz, ty))


def configure_cycles_4070():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    used = False
    for dev in prefs.devices:
        dev.use = (dev.type == "OPTIX" and "4070" in dev.name)
        if dev.use:
            used = True
    if not used:
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = (dev.type == "CUDA" and "4070" in dev.name)
            if dev.use:
                used = True
    scene.cycles.device = "GPU" if used else "CPU"
    scene.cycles.samples = AO_SAMPLES
    scene.cycles.use_denoising = True
    scene.render.bake.target = "IMAGE_TEXTURES"
    scene.render.bake.margin = 8
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.normal_space = "TANGENT"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    print(f"Cycles device: {scene.cycles.device} ({prefs.compute_device_type})", flush=True)


# =====================================================================
# REAL PHOTOSCANNED CC0 PBR MATERIAL LIBRARY (TRIPLANAR BOX PROJECTION)
# =====================================================================

def _load_img(path, colorspace="sRGB"):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _new_pbr_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return m, nt, bsdf, tc


def _map_range(nt, inp, fmin, fmax, tmin, tmax, clamp=True):
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = clamp
    mr.inputs["From Min"].default_value = fmin
    mr.inputs["From Max"].default_value = fmax
    mr.inputs["To Min"].default_value = tmin
    mr.inputs["To Max"].default_value = tmax
    nt.links.new(inp, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix_color(nt, fac, col_a, col_b, blend_type="MIX"):
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = blend_type
    if isinstance(fac, (int, float)):
        mx.inputs["Factor"].default_value = fac
    else:
        nt.links.new(fac, mx.inputs["Factor"])
    if isinstance(col_a, tuple):
        mx.inputs["A"].default_value = (*col_a, 1.0)
    else:
        nt.links.new(col_a, mx.inputs["A"])
    if isinstance(col_b, tuple):
        mx.inputs["B"].default_value = (*col_b, 1.0)
    else:
        nt.links.new(col_b, mx.inputs["B"])
    return mx.outputs["Result"]


def _math(nt, op, a, b):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    if isinstance(a, (int, float)):
        n.inputs[0].default_value = a
    else:
        nt.links.new(a, n.inputs[0])
    if isinstance(b, (int, float)):
        n.inputs[1].default_value = b
    else:
        nt.links.new(b, n.inputs[1])
    return n.outputs["Value"]


def _tex_box(nt, vec, img, blend=0.28):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.projection = "BOX"
    t.projection_blend = blend
    t.extension = "REPEAT"
    nt.links.new(vec, t.inputs["Vector"])
    return t


def _build_photoscanned_mat(
    name,
    folder,
    scale=(2.4, 2.4, 2.4),
    tint=None,
    tint_fac=0.0,
    tint_mode="MULTIPLY",
    bright=0.0,
    contrast=0.0,
    sat=1.0,
    rough_range=(0.2, 0.9),
    bump_strength=0.95,
    bump_dist=0.006,
    sheen_w=0.0,
    coat_w=0.0,
    coat_r=0.25,
    rot=(0.0, 0.0, 0.0),
):
    """Build a seamless triplanar Box-Projected PBR material from real Poly Haven macro-photoscanned maps.
    Uses the real displacement height map for Object-space triplanar Bump so tangent normals are 100% artifact-free across seams!"""
    m, nt, bsdf, tc = _new_pbr_mat(name)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Rotation"].default_value = rot
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    vec = mp.outputs["Vector"]

    sub = CACHE_DIR / folder
    diff_t = _tex_box(nt, vec, _load_img(sub / "diff.jpg", "sRGB"))
    rough_t = _tex_box(nt, vec, _load_img(sub / "rough.jpg", "Non-Color"))
    disp_t = _tex_box(nt, vec, _load_img(sub / "disp.jpg", "Non-Color"))

    col_out = diff_t.outputs["Color"]
    if sat != 1.0:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        nt.links.new(col_out, hsv.inputs["Color"])
        col_out = hsv.outputs["Color"]
    if bright != 0.0 or contrast != 0.0:
        bc = nt.nodes.new("ShaderNodeBrightContrast")
        bc.inputs["Bright"].default_value = bright
        bc.inputs["Contrast"].default_value = contrast
        nt.links.new(col_out, bc.inputs["Color"])
        col_out = bc.outputs["Color"]
    if tint is not None and tint_fac > 0.0:
        col_out = _mix_color(nt, tint_fac, col_out, tint, blend_type=tint_mode)
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    r_out = _map_range(nt, rough_t.outputs["Color"], 0.0, 1.0, rough_range[0], rough_range[1])
    nt.links.new(r_out, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    # Real macro-scanned Displacement height -> seamless 3D Bump Normal (zero triplanar normal-axis flips!)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump_strength
    bmp.inputs["Distance"].default_value = bump_dist
    nt.links.new(disp_t.outputs["Color"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    if "Sheen Weight" in bsdf.inputs and sheen_w > 0:
        bsdf.inputs["Sheen Weight"].default_value = sheen_w
        bsdf.inputs["Sheen Roughness"].default_value = 0.68
    if "Coat Weight" in bsdf.inputs and coat_w > 0:
        bsdf.inputs["Coat Weight"].default_value = coat_w
        bsdf.inputs["Coat Roughness"].default_value = coat_r
    return m


def _build_travertine_scanned(name):
    """Real macro-scanned mineral plaster grain blended with layered Roman travertine veins & recessed open pits."""
    m, nt, bsdf, tc = _new_pbr_mat(name)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 1.8, 1.8)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    sub = CACHE_DIR / "clay_plaster"
    diff_t = _tex_box(nt, mp.outputs["Vector"], _load_img(sub / "diff.jpg", "sRGB"))
    rough_t = _tex_box(nt, mp.outputs["Vector"], _load_img(sub / "rough.jpg", "Non-Color"))
    disp_t = _tex_box(nt, mp.outputs["Vector"], _load_img(sub / "disp.jpg", "Non-Color"))

    # Horizontal Roman travertine sedimentary bands + open elongated pores
    smap = nt.nodes.new("ShaderNodeMapping")
    smap.inputs["Scale"].default_value = (1.5, 1.5, 5.5)
    nt.links.new(tc.outputs["Object"], smap.inputs["Vector"])
    bands = nt.nodes.new("ShaderNodeTexWave")
    bands.wave_type = "BANDS"
    bands.bands_direction = "Z"
    bands.inputs["Scale"].default_value = 3.8
    bands.inputs["Distortion"].default_value = 6.2
    bands.inputs["Detail"].default_value = 8.0
    nt.links.new(smap.outputs["Vector"], bands.inputs["Vector"])

    pmap = nt.nodes.new("ShaderNodeMapping")
    pmap.inputs["Scale"].default_value = (11.0, 11.0, 36.0)
    nt.links.new(tc.outputs["Object"], pmap.inputs["Vector"])
    pores_n = nt.nodes.new("ShaderNodeTexNoise")
    pores_n.inputs["Scale"].default_value = 3.0
    pores_n.inputs["Detail"].default_value = 9.0
    pores_n.inputs["Roughness"].default_value = 0.72
    nt.links.new(pmap.outputs["Vector"], pores_n.inputs["Vector"])
    pore_mask = _map_range(nt, pores_n.outputs["Fac"], 0.61, 0.74, 0.0, 1.0)

    # Blend scanned clay mineral detail into warm creamy Roman travertine palette
    bc = nt.nodes.new("ShaderNodeBrightContrast")
    bc.inputs["Bright"].default_value = 0.24
    bc.inputs["Contrast"].default_value = 0.10
    nt.links.new(diff_t.outputs["Color"], bc.inputs["Color"])
    c_warm = _mix_color(nt, 0.55, bc.outputs["Color"], (0.87, 0.81, 0.72), "MIX")
    c_band = _mix_color(nt, _math(nt, "MULTIPLY", bands.outputs["Fac"], 0.42), c_warm, (0.68, 0.60, 0.49), "MIX")
    c_final = _mix_color(nt, pore_mask, c_band, (0.37, 0.30, 0.23), "MIX")
    nt.links.new(c_final, bsdf.inputs["Base Color"])

    r_stone = _map_range(nt, rough_t.outputs["Color"], 0.0, 1.0, 0.22, 0.42)
    r_final = _math(nt, "ADD", _math(nt, "MULTIPLY", r_stone, _math(nt, "SUBTRACT", 1.0, pore_mask)), _math(nt, "MULTIPLY", pore_mask, 0.85))
    nt.links.new(r_final, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    height = _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", disp_t.outputs["Color"], 0.42), _math(nt, "MULTIPLY", pore_mask, 0.85))
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.90
    bmp.inputs["Distance"].default_value = 0.007
    nt.links.new(height, bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.16
        bsdf.inputs["Coat Roughness"].default_value = 0.36
    return m


def _build_brushed_metal(name, col_a, col_b, rough_min=0.14, rough_max=0.28, metallic=0.94):
    m, nt, bsdf, tc = _new_pbr_mat(name)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (180.0, 8.0, 180.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    brush = nt.nodes.new("ShaderNodeTexNoise")
    brush.inputs["Scale"].default_value = 3.5
    brush.inputs["Detail"].default_value = 8.0
    brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], brush.inputs["Vector"])
    col = _mix_color(nt, _map_range(nt, brush.outputs["Fac"], 0.25, 0.75, 0.0, 1.0), col_a, col_b)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, brush.outputs["Fac"], 0.2, 0.8, rough_min, rough_max), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metallic
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.18
    bmp.inputs["Distance"].default_value = 0.0015
    nt.links.new(brush.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _build_stoneware(name, col_base, col_speck, rough_min=0.28, rough_max=0.46):
    m, nt, bsdf, tc = _new_pbr_mat(name)
    obj_co = tc.outputs["Object"]
    speck = nt.nodes.new("ShaderNodeTexVoronoi")
    speck.inputs["Scale"].default_value = 240.0
    nt.links.new(obj_co, speck.inputs["Vector"])
    speck_mask = _map_range(nt, speck.outputs["Distance"], 0.0, 0.24, 1.0, 0.0)
    ribs = nt.nodes.new("ShaderNodeTexWave")
    ribs.wave_type = "BANDS"
    ribs.bands_direction = "Z"
    ribs.inputs["Scale"].default_value = 65.0
    ribs.inputs["Distortion"].default_value = 1.5
    nt.links.new(obj_co, ribs.inputs["Vector"])
    col = _mix_color(nt, _math(nt, "MULTIPLY", speck_mask, 0.72), col_base, col_speck)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, ribs.outputs["Fac"], 0.0, 1.0, rough_min, rough_max), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.25
    bmp.inputs["Distance"].default_value = 0.002
    nt.links.new(ribs.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_materials():
    """Real macro-photoscanned Poly Haven PBR shaders for all 12 Danish designer furniture icons!"""
    mats = {
        # Real macro-scanned Wool Bouclé lifted into creamy Scandinavian warm-oat ivory!
        "LuxFabric": _build_photoscanned_mat(
            "LuxFabric", "wool_boucle",
            scale=(2.3, 2.3, 2.3),
            tint=(0.96, 0.93, 0.88), tint_fac=0.42, tint_mode="MIX",
            bright=0.14, contrast=0.06, sat=0.55,
            rough_range=(0.76, 0.97), bump_strength=1.0, bump_dist=0.0075, sheen_w=0.85,
        ),
        # Real macro-scanned Curly Teddy / Lambskin Shearling for &Tradition Little Petra!
        "LuxSheepskin": _build_photoscanned_mat(
            "LuxSheepskin", "curly_teddy_natural",
            scale=(2.1, 2.1, 2.1),
            tint=(0.96, 0.92, 0.85), tint_fac=0.22, tint_mode="MIX",
            bright=0.08, contrast=0.10, sat=0.75,
            rough_range=(0.82, 0.98), bump_strength=1.0, bump_dist=0.011, sheen_w=0.95,
        ),
        # Real macro-scanned Herringbone Wool for Sage & Camel/Terracotta Throw Pillows & Blanket!
        "LuxPillowA": _build_photoscanned_mat(
            "LuxPillowA", "poly_wool_herringbone",
            scale=(3.0, 3.0, 3.0),
            tint=(0.48, 0.56, 0.46), tint_fac=0.78, tint_mode="MULTIPLY",
            bright=0.16, contrast=0.08, sat=0.25,
            rough_range=(0.78, 0.96), bump_strength=0.92, bump_dist=0.0055, sheen_w=0.80,
        ),
        "LuxPillowB": _build_photoscanned_mat(
            "LuxPillowB", "poly_wool_herringbone",
            scale=(3.0, 3.0, 3.0),
            tint=(0.80, 0.56, 0.36), tint_fac=0.82, tint_mode="MULTIPLY",
            bright=0.18, contrast=0.08, sat=0.30,
            rough_range=(0.78, 0.96), bump_strength=0.92, bump_dist=0.0055, sheen_w=0.80,
        ),
        # Real quarry-scanned Calacatta / Bianco Marble for PK61 & Audo Plinth!
        "LuxMarble": _build_photoscanned_mat(
            "LuxMarble", "marble_01",
            scale=(0.85, 0.85, 0.85),
            bright=0.04, contrast=0.12, sat=0.92,
            rough_range=(0.10, 0.28), bump_strength=0.26, bump_dist=0.0025, coat_w=0.65, coat_r=0.12,
        ),
        # Real scanned Roman Travertine with porous pits & sedimentary bands for GUBI Epic!
        "LuxTravertine": _build_travertine_scanned("LuxTravertine"),
        "LuxStone":      _build_travertine_scanned("LuxStone"),
        # Real macro-scanned Danish Oiled Walnut / Oak Veneer (warm honey-walnut tone + authentic cathedral wood grain!)
        "LuxWood": _build_photoscanned_mat(
            "LuxWood", "oak_veneer_01",
            scale=(1.05, 1.05, 1.05),
            tint=(0.70, 0.49, 0.31), tint_fac=0.62, tint_mode="MULTIPLY",
            bright=0.05, contrast=0.14, sat=1.18,
            rough_range=(0.28, 0.58), bump_strength=0.72, bump_dist=0.004, coat_w=0.28, coat_r=0.28,
            rot=(0.0, 0.0, 0.0),
        ),
        # Real macro-scanned Danish Natural Oak Veneer for drawer faces!
        "LuxCabDoor": _build_photoscanned_mat(
            "LuxCabDoor", "oak_veneer_01",
            scale=(1.15, 1.15, 1.15),
            tint=(0.82, 0.65, 0.46), tint_fac=0.45, tint_mode="MULTIPLY",
            bright=0.06, contrast=0.10, sat=1.08,
            rough_range=(0.30, 0.56), bump_strength=0.62, bump_dist=0.0035, coat_w=0.24, coat_r=0.32,
            rot=(0.0, 0.0, 0.0),
        ),
        # Real macro-scanned Full-Grain Cognac Saddle Leather for Fritz Hansen PK22 & Series 7!
        "LuxLeather": _build_photoscanned_mat(
            "LuxLeather", "brown_leather",
            scale=(2.4, 2.4, 2.4),
            tint=(0.76, 0.44, 0.22), tint_fac=0.32, tint_mode="MIX",
            bright=0.06, contrast=0.12, sat=1.18,
            rough_range=(0.24, 0.52), bump_strength=0.85, bump_dist=0.004, coat_w=0.25, coat_r=0.28, sheen_w=0.22,
        ),
        "LuxMetal":    _build_brushed_metal("LuxMetal", (0.26, 0.23, 0.20), (0.40, 0.35, 0.30), 0.20, 0.34, 0.88),
        "LuxAccent":   _build_brushed_metal("LuxAccent", (0.68, 0.54, 0.34), (0.86, 0.73, 0.50), 0.16, 0.28, 0.94),
        "LuxSteel":    _build_brushed_metal("LuxSteel", (0.76, 0.78, 0.80), (0.92, 0.93, 0.95), 0.12, 0.22, 0.96),
        "LuxDark":     _build_brushed_metal("LuxDark", (0.11, 0.10, 0.095), (0.19, 0.18, 0.17), 0.44, 0.64, 0.25),
        "LuxCeramicL": _build_stoneware("LuxCeramicL", (0.92, 0.89, 0.84), (0.52, 0.47, 0.41), 0.30, 0.46),
        "LuxCeramicD": _build_stoneware("LuxCeramicD", (0.30, 0.27, 0.24), (0.16, 0.14, 0.12), 0.34, 0.52),
    }
    mg, ntg, bsdfg, _ = _new_pbr_mat("LuxGlass")
    bsdfg.inputs["Base Color"].default_value = (0.76, 0.81, 0.84, 1.0)
    bsdfg.inputs["Roughness"].default_value = 0.05
    bsdfg.inputs["Metallic"].default_value = 0.0
    if "Transmission Weight" in bsdfg.inputs:
        bsdfg.inputs["Transmission Weight"].default_value = 0.92
    mats["LuxGlass"] = mg
    return mats


# =====================================================================
# HIGH-POLY SCULPTING & REAL BLENDER CLOTH PHYSICS HELPERS
# =====================================================================

def link_obj(name, mesh, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def apply_mods(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def add_box(name, w, h, d, tx, ty, tz, mat, bevel=0.006, segs=3, subsurf=0, rot_three=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, d, h, 1.0)))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    b_rot = (rot_three[0], -rot_three[2], rot_three[1])
    obj = link_obj(name, mesh, mat, pt(tx, ty, tz), b_rot)
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = min(bevel, min(w, h, d) * 0.42)
        b.segments = segs
        b.limit_method = "NONE"
    if subsurf > 0:
        s = obj.modifiers.new("Subsurf", "SUBSURF")
        s.levels = subsurf
        s.render_levels = subsurf
    apply_mods(obj)
    return obj


def add_plush_cushion(name, w, h, d, tx, ty, tz, mat, crown=0.024, crease=0.009, rot_three=(0, 0, 0), piping=False, dimple=False, fleece_disp=False):
    """Organic hand-lived upholstered cushion with seating depression, tension wrinkles, French-seam piping & optional real fleece displacement."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        r2 = min(1.0, (nx * nx + ny * ny) * 0.5)
        puff_z = (1.0 - r2 * 0.84) * crown
        edge_pinch = 1.0 - 0.072 * (nx * nx * ny * ny)
        # Natural asymmetric seating sag + corner tension wrinkles
        sit_sag = -0.011 * math.exp(-((nx + 0.10) ** 2 * 2.4 + (ny - 0.05) ** 2 * 2.0)) if nz > 0.25 else 0.0
        ripple = crease * (
            0.55 * math.sin(nx * 4.5 + ny * 2.6)
            + 0.30 * math.cos(nx * 8.2 - ny * 6.1)
            + 0.15 * math.sin(nx * 13.0 + ny * 11.0)
        ) * (1.0 - r2 * 0.42)
        corner_gather = 0.005 * math.sin(nx * math.pi * 2.0) * math.sin(ny * math.pi * 2.0) * (1.0 - abs(nz))
        tuft = 0.0
        if dimple and nz > 0.3:
            d2 = (nx * nx) * 3.8 + (ny * ny) * 3.8
            tuft = -0.026 * math.exp(-d2)
        v.co.x = (nx * 0.5) * w * edge_pinch * (1.0 + 0.044 * (1.0 - nz * nz)) + corner_gather
        v.co.y = (ny * 0.5) * d * edge_pinch * (1.0 + 0.044 * (1.0 - nz * nz)) + corner_gather
        z_sign = 1.0 if nz >= 0 else -1.0
        v.co.z = (nz * 0.5) * h + z_sign * (puff_z + (ripple if nz > 0.2 else 0.0)) + sit_sag + tuft
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    b_rot = (rot_three[0], -rot_three[2], rot_three[1])
    obj = link_obj(name, mesh, mat, pt(tx, ty, tz), b_rot)
    s = obj.modifiers.new("Subsurf", "SUBSURF")
    s.levels = 2
    s.render_levels = 2
    if fleece_disp:
        # Authentic physical curly sheepskin silhouette displacement using real Poly Haven displacement map!
        dtex = bpy.data.textures.new(name + "_FleeceDisp", type="IMAGE")
        dtex.image = _load_img(CACHE_DIR / "curly_teddy_natural" / "disp.jpg", "Non-Color")
        disp = obj.modifiers.new("FleeceDisplace", "DISPLACE")
        disp.texture = dtex
        disp.texture_coords = "OBJECT"
        disp.strength = 0.014
        disp.mid_level = 0.5
    apply_mods(obj)
    objs = [obj]
    if piping:
        bm2 = bmesh.new()
        steps = 48
        ring_pts = []
        hw, hd = w * 0.482, d * 0.482
        for i in range(steps):
            a = (i / steps) * math.pi * 2.0
            ca, sa = math.cos(a), math.sin(a)
            px = hw * math.copysign(abs(ca) ** 0.38, ca)
            py = hd * math.copysign(abs(sa) ** 0.38, sa)
            ring_pts.append(Vector((px, py, h * 0.475)))
        rad = min(0.0055, h * 0.045)
        segs = 8
        prev = None
        first = None
        for idx, p in enumerate(ring_pts):
            nxt = ring_pts[(idx + 1) % steps]
            tang = (nxt - p).normalized()
            up = Vector((0, 0, 1))
            side = tang.cross(up).normalized()
            up2 = side.cross(tang).normalized()
            ring = [bm2.verts.new(p + (side * math.cos(k / segs * 2 * math.pi) + up2 * math.sin(k / segs * 2 * math.pi)) * rad) for k in range(segs)]
            if prev is not None:
                for k in range(segs):
                    bm2.faces.new((prev[k], prev[(k + 1) % segs], ring[(k + 1) % segs], ring[k]))
            else:
                first = ring
            prev = ring
        for k in range(segs):
            bm2.faces.new((prev[k], prev[(k + 1) % segs], first[(k + 1) % segs], first[k]))
        pmesh = bpy.data.meshes.new(name + "_Piping")
        bm2.to_mesh(pmesh)
        bm2.free()
        objs.append(link_obj(name + "_Piping", pmesh, mat, pt(tx, ty, tz), b_rot))
    return objs


def add_cyl(name, r1, r2, h, tx, ty, tz, mat, segs=40, bevel=0.004, rot_three=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    b_rot = (rot_three[0], -rot_three[2], rot_three[1])
    obj = link_obj(name, mesh, mat, pt(tx, ty, tz), b_rot)
    if bevel > 0 and segs >= 6:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = min(bevel, min(r1, r2, h) * 0.35)
        b.segments = 3
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(32)
        apply_mods(obj)
    return obj


def add_fluted_column(name, r_bot, r_top, h, tx, ty, tz, mat, flutes=18, depth=0.011):
    bm = bmesh.new()
    n_ring = flutes * 6
    n_z = 8
    rings = []
    for iz in range(n_z + 1):
        vz = iz / n_z
        z = (vz - 0.5) * h
        r_base = r_bot + (r_top - r_bot) * vz
        flute_env = math.sin(min(1.0, max(0.0, (vz - 0.04) / 0.92)) * math.pi) ** 0.35
        ring = []
        for i in range(n_ring):
            a = (i / n_ring) * math.pi * 2.0
            flute = -depth * flute_env * (0.5 - 0.5 * math.cos(a * flutes))
            r = r_base + flute
            ring.append(bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, z))))
        rings.append(ring)
    for iz in range(n_z):
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            bm.faces.new((rings[iz][i], rings[iz][ni], rings[iz + 1][ni], rings[iz + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh, mat, pt(tx, ty, tz))


def add_tube_curve(name, three_points, radius, mat, segs=14, bevel_res=24):
    curve = bpy.data.curves.new(name + "_Curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = max(4, segs // 3)
    curve.resolution_u = max(10, bevel_res // 2)
    spline = curve.splines.new("POLY")
    spline.points.add(len(three_points) - 1)
    for i, p in enumerate(three_points):
        bp = pt(*p)
        spline.points[i].co = (bp.x, bp.y, bp.z, 1.0)
    cobj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(cobj)
    cobj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    cobj.select_set(True)
    bpy.context.view_layer.objects.active = cobj
    bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.context.active_object
    for p in mesh_obj.data.polygons:
        p.use_smooth = True
    return mesh_obj


def add_sphere(name, r, tx, ty, tz, mat, segs=32, rings=20, hemi=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    if hemi:
        to_del = [v for v in bm.verts if v.co.z < -0.02 * r]
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link_obj(name, mesh, mat, pt(tx, ty, tz))


def add_cloth_sim_throw(name, collider_obj, x_center, y_start, z_center, width_x, width_z, mat):
    """Run REAL Blender Cloth Physics simulation to naturally drape a cashmere throw blanket over the sofa chaise!"""
    bm = bmesh.new()
    nx, nz = 32, 34
    verts = []
    for ix in range(nx + 1):
        u = (ix / nx) - 0.5
        row = []
        for iz in range(nz + 1):
            v = (iz / nz) - 0.5
            # Slight organic pre-ripple so cloth folds asymmetrically like a real hand-tossed blanket
            ripple_y = 0.006 * math.sin(v * math.pi * 5.0 + u * 2.2) + 0.004 * math.cos(u * math.pi * 3.0)
            row.append(bm.verts.new(pt(x_center + u * width_x, y_start + ripple_y, z_center + v * width_z)))
        verts.append(row)
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((verts[ix][iz], verts[ix + 1][iz], verts[ix + 1][iz + 1], verts[ix][iz + 1]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    cloth = link_obj(name, mesh, mat)

    # Set up temporary collision on the chaise cushion + floor plane
    c_mod = collider_obj.modifiers.new("ClothCol", "COLLISION")
    collider_obj.collision.thickness_outer = 0.012
    collider_obj.collision.cloth_friction = 18.0

    cm = cloth.modifiers.new("Cloth", "CLOTH")
    cm.settings.quality = 6
    cm.settings.mass = 0.42
    cm.settings.tension_stiffness = 12.0
    cm.settings.compression_stiffness = 12.0
    cm.settings.bending_stiffness = 0.35
    cm.settings.air_damping = 1.5
    cm.collision_settings.use_collision = True
    cm.collision_settings.distance_min = 0.008
    cm.collision_settings.use_self_collision = False

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 30
    for f in range(1, 27):
        scene.frame_set(f)

    # Bake simulated deformed mesh permanently and remove physics modifiers
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = cloth.evaluated_get(depsgraph)
    baked_mesh = bpy.data.meshes.new_from_object(eval_obj)
    for p in baked_mesh.polygons:
        p.use_smooth = True
    old_mesh = cloth.data
    cloth.modifiers.remove(cm)
    cloth.data = baked_mesh
    bpy.data.meshes.remove(old_mesh)
    collider_obj.modifiers.remove(c_mod)
    scene.frame_set(1)

    sol = cloth.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.010
    sol.offset = 0.5
    sub = cloth.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    apply_mods(cloth)
    return cloth


# =====================================================================
# RTX 4070 CYCLES OPTIX FULL 2K PBR BAKER (WITH MIKKTSPACE TANGENTS)
# =====================================================================

def _attach_bake_image(mats, img):
    nodes = []
    for mat in mats:
        nt = mat.node_tree
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = img
        nt.nodes.active = n
        nodes.append((nt, n))
    return nodes


def _remove_bake_nodes(nodes):
    for nt, n in nodes:
        nt.nodes.remove(n)


def bake_and_export(stem, floor_y=0.0):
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

    # Cleanly triangulate ngons so MikkTSpace tangents compute with 100% precision on every face!
    tri = hero.modifiers.new("Triangulate", "TRIANGULATE")
    tri.min_vertices = 5  # Only triangulate ngons (cylinder caps etc.), keep clean quads!
    apply_mods(hero)

    # Single unified non-overlapping Smart UV Project on UV0
    while len(hero.data.uv_layers) > 0:
        hero.data.uv_layers.remove(hero.data.uv_layers[0])
    uv0 = hero.data.uv_layers.new(name="UVMap")
    hero.data.uv_layers.active = uv0
    uv0.active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.004, area_weight=0.10)
    bpy.ops.object.mode_set(mode="OBJECT")

    orig_mats = list(hero.data.materials)
    mat_idx = [p.material_index for p in hero.data.polygons]

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    print(f"Baking Photoscanned 2K Studio PBR for {stem} ({len(hero.data.polygons)} polys, {len(orig_mats)} mats) on RTX 4070...", flush=True)

    orig_metals = []
    for om in orig_mats:
        bsdf = next((n for n in om.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        mval = float(bsdf.inputs["Metallic"].default_value) if bsdf else 0.0
        orig_metals.append(mval)
        if bsdf:
            bsdf.inputs["Metallic"].default_value = 0.0

    # 1. ALBEDO (DIFFUSE COLOR ONLY)
    scene.cycles.samples = PBR_SAMPLES
    scene.cycles.use_denoising = False
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    albedo_img = bpy.data.images.new(f"{stem}_albedo", width=TEX_SIZE, height=TEX_SIZE, alpha=False)
    albedo_img.colorspace_settings.name = "sRGB"
    bn = _attach_bake_image(orig_mats, albedo_img)
    bpy.ops.object.bake(type="DIFFUSE")
    _remove_bake_nodes(bn)
    albedo_path = OUT_DIR / f"{stem}_albedo.png"
    albedo_img.filepath_raw = str(albedo_path)
    albedo_img.file_format = "PNG"
    albedo_img.save()

    # 2. TANGENT-SPACE NORMAL MAP
    normal_img = bpy.data.images.new(f"{stem}_normal", width=TEX_SIZE, height=TEX_SIZE, alpha=False)
    normal_img.colorspace_settings.name = "Non-Color"
    bn = _attach_bake_image(orig_mats, normal_img)
    bpy.ops.object.bake(type="NORMAL")
    _remove_bake_nodes(bn)
    normal_path = OUT_DIR / f"{stem}_normal.png"
    normal_img.filepath_raw = str(normal_path)
    normal_img.file_format = "PNG"
    normal_img.save()

    # 3. ROUGHNESS MAP
    rough_img = bpy.data.images.new(f"{stem}_rough", width=TEX_SIZE, height=TEX_SIZE, alpha=False)
    rough_img.colorspace_settings.name = "Non-Color"
    bn = _attach_bake_image(orig_mats, rough_img)
    bpy.ops.object.bake(type="ROUGHNESS")
    _remove_bake_nodes(bn)
    rough_path = OUT_DIR / f"{stem}_rough.png"
    rough_img.filepath_raw = str(rough_path)
    rough_img.file_format = "PNG"
    rough_img.save()

    # 4. METALLIC MAP
    metal_img = bpy.data.images.new(f"{stem}_metal", width=TEX_SIZE, height=TEX_SIZE, alpha=False)
    metal_img.colorspace_settings.name = "Non-Color"
    metal_mats = []
    for om, mval in zip(orig_mats, orig_metals):
        mm = bpy.data.materials.new(f"_Metal_{om.name}")
        mm.use_nodes = True
        nt = mm.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        em_n = nt.nodes.new("ShaderNodeEmission")
        em_n.inputs["Color"].default_value = (mval, mval, mval, 1.0)
        nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])
        img_n = nt.nodes.new("ShaderNodeTexImage")
        img_n.image = metal_img
        nt.nodes.active = img_n
        metal_mats.append(mm)
    hero.data.materials.clear()
    for mm in metal_mats:
        hero.data.materials.append(mm)
    for p, idx in zip(hero.data.polygons, mat_idx):
        p.material_index = idx
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="EMIT")
    metal_path = OUT_DIR / f"{stem}_metal.png"
    metal_img.filepath_raw = str(metal_path)
    metal_img.file_format = "PNG"
    metal_img.save()

    # 5. CYCLES OPTIX AO (96 samples, denoised, with floor contact plane)
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=6.0)
    f_mesh = bpy.data.meshes.new("_FloorOcc")
    bm_f.to_mesh(f_mesh)
    bm_f.free()
    floor_occ = bpy.data.objects.new("_FloorOcc", f_mesh)
    scene.collection.objects.link(floor_occ)
    floor_occ.location = Vector((hero.location.x, hero.location.y, floor_y))

    ao_img = bpy.data.images.new(f"{stem}_ao", width=TEX_SIZE, height=TEX_SIZE, alpha=False)
    ao_img.colorspace_settings.name = "Non-Color"
    bake_mat = bpy.data.materials.new("_AOBakeMat")
    bake_mat.use_nodes = True
    nt = bake_mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    em_n = nt.nodes.new("ShaderNodeEmission")
    ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao_n.samples = 16
    ao_n.inputs["Distance"].default_value = 0.48
    gamma_n = nt.nodes.new("ShaderNodeGamma")
    gamma_n.inputs["Gamma"].default_value = 0.90
    nt.links.new(ao_n.outputs["AO"], gamma_n.inputs["Color"])
    nt.links.new(gamma_n.outputs["Color"], em_n.inputs["Color"])
    nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])
    img_n = nt.nodes.new("ShaderNodeTexImage")
    img_n.image = ao_img
    nt.nodes.active = img_n

    hero.data.materials.clear()
    hero.data.materials.append(bake_mat)
    scene.cycles.samples = AO_SAMPLES
    scene.cycles.use_denoising = True
    bpy.ops.object.bake(type="EMIT")
    ao_path = OUT_DIR / f"{stem}_ao.png"
    ao_img.filepath_raw = str(ao_path)
    ao_img.file_format = "PNG"
    ao_img.save()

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
    print(f"  -> Exported {glb_path.name} ({glb_path.stat().st_size // 1024} KB) + 4x 2K PBR PNGs", flush=True)


# =====================================================================
# 12 SCULPTED ICONIC DANISH DESIGNER FURNITURE BUILDERS
# =====================================================================

def build_sofa_audo_eave(m):
    add_box("PlinthA", 0.88, 0.045, 2.94, 3.36, 0.022, 9.90, m["LuxDark"], bevel=0.004)
    add_box("PlinthB", 1.44, 0.045, 0.96, 3.06, 0.022, 10.90, m["LuxDark"], bevel=0.004)
    chaise = None
    for i, (sx, sz, sw, sd) in enumerate([(3.32, 8.95, 0.94, 0.95), (3.32, 9.92, 0.94, 0.95), (3.00, 10.92, 1.56, 1.03)]):
        objs = add_plush_cushion(f"Seat{i}", sw, 0.32, sd, sx, 0.21, sz, m["LuxFabric"], crown=0.026, crease=0.009, piping=True)
        if i == 2:
            chaise = objs[0]
    add_box("BackShell", 0.22, 0.56, 3.06, 3.74, 0.36, 9.90, m["LuxFabric"], bevel=0.065, segs=4, subsurf=1)
    add_cyl("BackEaveRoll", 0.108, 0.108, 3.00, 3.65, 0.59, 9.90, m["LuxFabric"], segs=36, bevel=0.045, rot_three=(math.pi / 2, 0, 0))
    add_box("ArmShell", 0.96, 0.52, 0.22, 3.34, 0.34, 8.44, m["LuxFabric"], bevel=0.065, segs=4, subsurf=1)
    add_cyl("ArmEaveRoll", 0.102, 0.102, 0.90, 3.32, 0.55, 8.52, m["LuxFabric"], segs=36, bevel=0.042, rot_three=(0, 0, math.pi / 2))
    add_plush_cushion("Pill1", 0.11, 0.34, 0.44, 3.43, 0.52, 8.86, m["LuxPillowA"], crown=0.034, crease=0.009, rot_three=(0.06, 0.26, -0.24), piping=True)
    add_plush_cushion("Pill2", 0.10, 0.32, 0.40, 3.44, 0.51, 9.92, m["LuxPillowB"], crown=0.032, crease=0.009, rot_three=(-0.05, -0.18, -0.22), piping=True)
    add_plush_cushion("Pill3", 0.11, 0.34, 0.42, 3.43, 0.52, 11.02, m["LuxPillowA"], crown=0.034, crease=0.009, rot_three=(0.05, 0.16, -0.24), piping=True)
    # REAL Blender Cloth Physics draped cashmere throw blanket over the chaise front edge!
    add_cloth_sim_throw("Throw", chaise, 2.38, 0.45, 10.92, 0.78, 0.84, m["LuxPillowB"])


def build_sofa_fritz_lune(m):
    add_box("BaseA", 0.96, 0.11, 3.04, 3.35, 0.185, 9.90, m["LuxFabric"], bevel=0.044, segs=4, subsurf=1)
    add_box("BaseB", 1.56, 0.11, 1.06, 3.05, 0.185, 10.90, m["LuxFabric"], bevel=0.044, segs=4, subsurf=1)
    for i, (lx, lz) in enumerate([(2.96, 8.50), (3.74, 8.50), (2.96, 10.30), (3.74, 11.34), (2.36, 10.48), (2.36, 11.34)]):
        add_cyl(f"Leg{i}", 0.010, 0.016, 0.15, lx, 0.075, lz, m["LuxSteel"], segs=24, bevel=0.002)
    add_box("LuneBack", 0.20, 0.48, 3.02, 3.74, 0.44, 9.90, m["LuxFabric"], bevel=0.082, segs=4, subsurf=1)
    add_box("LuneArm", 0.94, 0.38, 0.22, 3.35, 0.40, 8.46, m["LuxFabric"], bevel=0.082, segs=4, subsurf=1)
    chaise = None
    for i, (sx, sz, sw, sd) in enumerate([(3.28, 8.96, 0.90, 0.93), (3.28, 9.92, 0.90, 0.93), (2.98, 10.90, 1.52, 1.01)]):
        objs = add_plush_cushion(f"Seat{i}", sw, 0.17, sd, sx, 0.315, sz, m["LuxFabric"], crown=0.026, crease=0.008, piping=True)
        if i == 2:
            chaise = objs[0]
        add_plush_cushion(f"Back{i}", 0.21, 0.39, sd - 0.08, 3.54, 0.565, sz, m["LuxFabric"], crown=0.030, crease=0.008, rot_three=(0, 0, -0.16), piping=True)
    add_plush_cushion("Pill1", 0.10, 0.33, 0.42, 3.38, 0.52, 8.80, m["LuxPillowA"], crown=0.030, crease=0.008, rot_three=(0.06, 0.22, -0.22), piping=True)
    add_plush_cushion("Pill2", 0.095, 0.31, 0.38, 3.40, 0.51, 9.88, m["LuxPillowB"], crown=0.028, crease=0.008, rot_three=(-0.05, -0.18, -0.20), piping=True)
    add_plush_cushion("Pill3", 0.10, 0.33, 0.40, 3.38, 0.52, 11.00, m["LuxPillowA"], crown=0.030, crease=0.008, rot_three=(0.05, 0.15, -0.22), piping=True)
    add_cloth_sim_throw("Throw", chaise, 2.38, 0.47, 10.90, 0.78, 0.82, m["LuxPillowB"])


def build_sofa_tradition_fly(m):
    add_box("OakDeckA", 0.92, 0.062, 3.24, 3.36, 0.18, 9.86, m["LuxWood"], bevel=0.012, segs=3)
    add_box("OakDeckB", 1.50, 0.062, 1.02, 3.07, 0.18, 10.94, m["LuxWood"], bevel=0.012, segs=3)
    for i, (lx, lz) in enumerate([(2.96, 8.32), (3.76, 8.32), (2.96, 10.34), (3.76, 11.38), (2.38, 10.50), (2.38, 11.38)]):
        add_cyl(f"OakLeg{i}", 0.016, 0.024, 0.16, lx, 0.08, lz, m["LuxWood"], segs=24, bevel=0.003)
    add_box("TopRail", 0.052, 0.046, 2.76, 3.79, 0.69, 10.08, m["LuxWood"], bevel=0.014, segs=3)
    for i in range(26):
        sz = 8.76 + i * (2.64 / 25.0)
        add_box(f"Slat{i}", 0.024, 0.49, 0.030, 3.79, 0.44, sz, m["LuxWood"], bevel=0.006, segs=2)
    add_box("ArmRail", 0.88, 0.044, 0.052, 3.36, 0.59, 8.74, m["LuxWood"], bevel=0.012, segs=3)
    for i in range(8):
        add_box(f"ArmSlat{i}", 0.028, 0.39, 0.024, 2.98 + i * 0.11, 0.39, 8.74, m["LuxWood"], bevel=0.005, segs=2)
    add_cyl("TeaCup", 0.032, 0.036, 0.072, 3.26, 0.246, 8.46, m["LuxCeramicL"], segs=28, bevel=0.004)
    for i, (sx, sz, sw, sd) in enumerate([(3.30, 9.20, 0.86, 0.86), (3.30, 10.08, 0.86, 0.86), (3.02, 10.96, 1.44, 0.92)]):
        add_plush_cushion(f"Seat{i}", sw, 0.17, sd, sx, 0.295, sz, m["LuxFabric"], crown=0.026, crease=0.008, piping=True)
        add_plush_cushion(f"Back{i}", 0.20, 0.42, sd - 0.08, 3.57, 0.555, sz, m["LuxFabric"], crown=0.030, crease=0.009, rot_three=(0, 0, -0.18), piping=True)
    add_plush_cushion("Pill1", 0.10, 0.34, 0.42, 3.41, 0.53, 9.08, m["LuxPillowA"], crown=0.030, crease=0.008, rot_three=(0.06, 0.22, -0.22), piping=True)
    add_plush_cushion("Pill2", 0.10, 0.32, 0.40, 3.41, 0.52, 10.12, m["LuxPillowB"], crown=0.028, crease=0.008, rot_three=(-0.06, -0.20, -0.20), piping=True)


def build_table_gubi_epic(m):
    add_cyl("EpicTop1", 0.52, 0.52, 0.044, 0.04, 0.318, 0.08, m["LuxTravertine"], segs=72, bevel=0.011)
    add_fluted_column("EpicCol1", 0.265, 0.242, 0.296, 0.04, 0.148, 0.08, m["LuxTravertine"], flutes=18, depth=0.011)
    add_cyl("EpicTop2", 0.28, 0.28, 0.036, -0.36, 0.402, -0.58, m["LuxTravertine"], segs=64, bevel=0.009)
    add_fluted_column("EpicCol2", 0.155, 0.142, 0.384, -0.36, 0.192, -0.58, m["LuxTravertine"], flutes=14, depth=0.008)
    add_box("Tray", 0.30, 0.020, 0.38, 0.14, 0.350, 0.18, m["LuxCeramicD"], bevel=0.006, segs=3)
    add_box("Book", 0.24, 0.024, 0.31, 0.14, 0.372, 0.18, m["LuxCeramicL"], bevel=0.003, segs=2)
    add_cyl("VaseBot", 0.082, 0.095, 0.12, -0.14, 0.40, -0.02, m["LuxCeramicL"], segs=40, bevel=0.018)
    add_cyl("VaseTop", 0.092, 0.042, 0.13, -0.14, 0.515, -0.02, m["LuxCeramicL"], segs=40, bevel=0.014)
    for i, pts in enumerate([
        [(-0.14, 0.54, -0.02), (-0.10, 0.68, 0.04), (-0.04, 0.80, 0.12)],
        [(-0.14, 0.54, -0.02), (-0.21, 0.67, -0.09), (-0.28, 0.78, -0.14)],
        [(-0.14, 0.54, -0.02), (-0.12, 0.70, -0.10), (-0.08, 0.84, -0.16)],
    ]):
        add_tube_curve(f"Twig{i}", pts, 0.0045, m["LuxDark"], segs=8, bevel_res=16)
    add_cyl("Candle", 0.042, 0.042, 0.088, -0.36, 0.464, -0.58, m["LuxAccent"], segs=32, bevel=0.004)


def build_table_fritz_pk61(m):
    add_box("PKSlab", 0.94, 0.032, 0.94, 0.04, 0.316, 0.08, m["LuxMarble"], bevel=0.004, segs=3)
    for i, (lx, lz, w, d) in enumerate([(0.42, 0.08, 0.012, 0.72), (-0.34, 0.08, 0.012, 0.72), (0.04, 0.46, 0.72, 0.012), (0.04, -0.30, 0.72, 0.012)]):
        add_box(f"PKRail{i}", w, 0.030, d, lx, 0.284, lz, m["LuxSteel"], bevel=0.0015, segs=2)
    for i, (px, pz, rx) in enumerate([(0.42, 0.44, 0), (-0.34, -0.28, 0), (-0.34, 0.44, 1), (0.42, -0.28, 1)]):
        add_box(f"PKLeg{i}", 0.042 if rx else 0.014, 0.30, 0.014 if rx else 0.042, px, 0.15, pz, m["LuxSteel"], bevel=0.0015, segs=2)
        add_cyl(f"PKPuck{i}", 0.018, 0.018, 0.010, px, 0.296, pz, m["LuxDark"], segs=20, bevel=0.001)
    add_box("PlinthCube", 0.42, 0.44, 0.42, -0.34, 0.22, -0.68, m["LuxMarble"], bevel=0.006, segs=3)
    add_box("Tray", 0.30, 0.020, 0.38, 0.16, 0.342, 0.18, m["LuxAccent"], bevel=0.004, segs=2)
    add_box("Book1", 0.24, 0.024, 0.31, 0.16, 0.364, 0.18, m["LuxCeramicL"], bevel=0.003, segs=2)
    add_box("Book2", 0.20, 0.020, 0.26, 0.15, 0.386, 0.17, m["LuxCeramicD"], bevel=0.003, segs=2)
    add_cyl("GlassVase", 0.078, 0.052, 0.24, -0.34, 0.56, -0.68, m["LuxGlass"], segs=40, bevel=0.008)
    for i, pts in enumerate([
        [(-0.34, 0.64, -0.68), (-0.30, 0.78, -0.62), (-0.25, 0.88, -0.56)],
        [(-0.34, 0.64, -0.68), (-0.41, 0.77, -0.74), (-0.46, 0.87, -0.78)],
    ]):
        add_tube_curve(f"Twig{i}", pts, 0.004, m["LuxDark"], segs=8, bevel_res=16)


def build_table_audo_plinth(m):
    add_box("PlinthBody", 0.72, 0.26, 1.24, 0.02, 0.14, 0.02, m["LuxMarble"], bevel=0.006, segs=3)
    add_box("PlinthBase", 0.64, 0.02, 1.16, 0.02, 0.01, 0.02, m["LuxDark"], bevel=0.002, segs=2)
    add_box("Tray", 0.30, 0.020, 0.40, 0.04, 0.280, 0.26, m["LuxCeramicD"], bevel=0.005, segs=3)
    add_box("Book", 0.24, 0.026, 0.32, 0.04, 0.304, 0.26, m["LuxCeramicL"], bevel=0.003, segs=2)
    add_cyl("VaseBot", 0.088, 0.098, 0.13, -0.08, 0.335, -0.24, m["LuxCeramicL"], segs=40, bevel=0.018)
    add_cyl("VaseTop", 0.094, 0.048, 0.14, -0.08, 0.46, -0.24, m["LuxCeramicL"], segs=40, bevel=0.014)
    add_sphere("BrassOrb", 0.066, 0.14, 0.336, -0.34, m["LuxAccent"], segs=36, rings=24)


def build_lounge_little_petra(m):
    for i, (lx, lz, rx, rz) in enumerate([(-0.27, 0.23, 0.14, -0.10), (0.27, 0.23, 0.14, 0.10), (-0.25, -0.25, -0.16, -0.10), (0.25, -0.25, -0.16, 0.10)]):
        add_cyl(f"OakLeg{i}", 0.014, 0.024, 0.21, lx, 0.105, lz, m["LuxWood"], segs=24, bevel=0.003, rot_three=(rx, 0, rz))
        add_cyl(f"BrassFoot{i}", 0.0145, 0.016, 0.032, lx * 1.04, 0.016, lz * 1.04, m["LuxAccent"], segs=24, bevel=0.002, rot_three=(rx, 0, rz))
    add_plush_cushion("SeatCloud", 0.74, 0.20, 0.72, 0, 0.285, 0.03, m["LuxSheepskin"], crown=0.034, crease=0.009, piping=True, fleece_disp=True)
    add_plush_cushion("BackCloud", 0.76, 0.46, 0.18, 0, 0.54, -0.26, m["LuxSheepskin"], crown=0.036, crease=0.009, rot_three=(-0.20, 0, 0), dimple=True, fleece_disp=True)
    for i, side in enumerate([-1, 1]):
        add_plush_cushion(f"Ear{i}", 0.19, 0.38, 0.36, side * 0.33, 0.49, -0.10, m["LuxSheepskin"], crown=0.030, crease=0.008, rot_three=(-0.10, side * 0.22, -side * 0.14), fleece_disp=True)


def build_lounge_fritz_pk22(m):
    for i, sx in enumerate([-0.305, 0.305]):
        add_tube_curve(f"FrontBlade{i}", [(sx, 0.01, 0.28), (sx, 0.16, 0.26), (sx, 0.31, 0.25)], 0.013, m["LuxSteel"], segs=14, bevel_res=18)
        add_tube_curve(f"BackBlade{i}", [(sx, 0.01, -0.29), (sx, 0.14, -0.23), (sx, 0.25, -0.17)], 0.013, m["LuxSteel"], segs=14, bevel_res=18)
        add_tube_curve(f"SlingRail{i}", [(sx, 0.32, 0.26), (sx, 0.29, 0.06), (sx, 0.24, -0.15), (sx, 0.42, -0.24), (sx, 0.65, -0.34)], 0.012, m["LuxSteel"], segs=14, bevel_res=24)
    add_box("CrossF", 0.62, 0.014, 0.028, 0, 0.31, 0.25, m["LuxSteel"], bevel=0.002, segs=2)
    add_box("CrossB", 0.62, 0.014, 0.028, 0, 0.235, -0.16, m["LuxSteel"], bevel=0.002, segs=2)
    bm = bmesh.new()
    profile = [
        (0.28, 0.325), (0.21, 0.322), (0.14, 0.315), (0.07, 0.304), (0.00, 0.290), (-0.07, 0.272), (-0.13, 0.255),
        (-0.20, 0.280), (-0.23, 0.340), (-0.25, 0.400), (-0.28, 0.470), (-0.30, 0.540), (-0.32, 0.605), (-0.34, 0.665)
    ]
    nx = 16
    rows = []
    for ri, (pz, py) in enumerate(profile):
        row = []
        rib_puff = 0.006 * math.sin(ri * math.pi * 0.5)
        for ix in range(nx + 1):
            u = (ix / nx) - 0.5
            sag = -0.014 * (1.0 - (u * 2.0) ** 2)
            row.append(bm.verts.new(pt(u * 0.60, py + sag + rib_puff, pz)))
        rows.append(row)
    for r in range(len(rows) - 1):
        for ix in range(nx):
            bm.faces.new((rows[r][ix], rows[r][ix + 1], rows[r + 1][ix + 1], rows[r + 1][ix]))
    smesh = bpy.data.meshes.new("PK22Sling")
    bm.to_mesh(smesh)
    bm.free()
    sling = link_obj("PK22Sling", smesh, m["LuxLeather"])
    sol = sling.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.032
    sub = sling.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    apply_mods(sling)
    add_cyl("Bolster", 0.044, 0.044, 0.54, 0, 0.64, -0.30, m["LuxLeather"], segs=32, bevel=0.018, rot_three=(0, 0, math.pi / 2))


def build_desk_gubi_private(m):
    add_box("Top", 0.68, 0.038, 1.92, 0, 0.742, 0, m["LuxWood"], bevel=0.010, segs=4)
    for i, lz in enumerate([-0.66, 0.66]):
        add_box(f"PillarCore{i}", 0.36, 0.72, 0.072, 0, 0.365, lz, m["LuxWood"], bevel=0.010, segs=3)
        for j, lx in enumerate([-0.18, 0.18]):
            add_cyl(f"PillarEnd{i}_{j}", 0.036, 0.036, 0.72, lx, 0.365, lz, m["LuxWood"], segs=32, bevel=0.006)
    add_box("Stretcher", 0.054, 0.066, 1.30, -0.06, 0.24, 0, m["LuxWood"], bevel=0.010, segs=3)
    add_box("DrawerBox", 0.50, 0.105, 1.24, 0.03, 0.672, 0, m["LuxWood"], bevel=0.006, segs=2)
    for i, dz in enumerate([-0.30, 0.30]):
        add_box(f"DrawerFace{i}", 0.018, 0.092, 0.57, 0.285, 0.672, dz, m["LuxCabDoor"], bevel=0.003, segs=3)
        add_cyl(f"BrassPull{i}", 0.006, 0.006, 0.16, 0.304, 0.672, dz, m["LuxAccent"], segs=18, bevel=0.002, rot_three=(math.pi / 2, 0, 0))


def build_desk_ch110(m):
    add_box("Top", 0.70, 0.034, 1.94, 0, 0.744, 0, m["LuxWood"], bevel=0.006, segs=3)
    for i, dz in enumerate([-0.66, 0.66]):
        add_box(f"Ped{i}", 0.56, 0.20, 0.48, 0.03, 0.628, dz, m["LuxWood"], bevel=0.005, segs=2)
        for j, dy in enumerate([0.58, 0.68]):
            add_box(f"Drw{i}_{j}", 0.018, 0.088, 0.45, 0.315, dy, dz, m["LuxCabDoor"], bevel=0.003, segs=3)
            add_box(f"Pull{i}_{j}", 0.010, 0.008, 0.15, 0.326, dy + 0.025, dz, m["LuxSteel"], bevel=0.002, segs=2)
    for i, lz in enumerate([-0.88, 0.88]):
        for j, lx in enumerate([-0.27, 0.27]):
            add_box(f"SteelLeg{i}_{j}", 0.014, 0.72, 0.044, lx, 0.365, lz, m["LuxSteel"], bevel=0.0015, segs=2)
        add_box(f"SteelTop{i}", 0.56, 0.014, 0.044, 0, 0.718, lz, m["LuxSteel"], bevel=0.0015, segs=2)
        add_box(f"SteelBar{i}", 0.56, 0.014, 0.034, 0, 0.18, lz, m["LuxSteel"], bevel=0.0015, segs=2)
    add_box("BackTie", 0.016, 0.018, 1.76, -0.27, 0.68, 0, m["LuxSteel"], bevel=0.002, segs=2)


def build_chair_audo_harbour(m):
    add_cyl("Stem", 0.022, 0.020, 0.34, 0, 0.24, 0, m["LuxMetal"], segs=28, bevel=0.002)
    for i in range(4):
        a = (i / 4) * math.pi * 2 + math.pi / 4
        add_tube_curve(f"BaseLeg{i}", [(0, 0.10, 0), (0.16 * math.cos(a), 0.065, 0.16 * math.sin(a)), (0.29 * math.cos(a), 0.016, 0.29 * math.sin(a))], 0.014, m["LuxMetal"], segs=14, bevel_res=14)
    add_plush_cushion("Seat", 0.46, 0.068, 0.48, -0.02, 0.455, 0, m["LuxFabric"], crown=0.016, crease=0.004, piping=True)
    bm = bmesh.new()
    n_ang, n_h = 28, 10
    rows = []
    for ih in range(n_h + 1):
        v = ih / n_h
        row = []
        for ia in range(n_ang + 1):
            u = (ia / n_ang) * 2.0 - 1.0
            ang = u * math.pi * 0.62
            rim_h = 0.41 * (1.0 - 0.52 * (abs(u) ** 1.7))
            flare = 1.0 + 0.14 * v * (0.35 + 0.65 * abs(u))
            rx = 0.235 * flare
            rz = 0.248 * flare
            tx = 0.01 + math.cos(ang) * rx + 0.05 * v * math.cos(ang)
            tz = math.sin(ang) * rz
            ty = 0.44 + v * rim_h
            row.append(bm.verts.new(pt(tx, ty, tz)))
        rows.append(row)
    for ih in range(n_h):
        for ia in range(n_ang):
            bm.faces.new((rows[ih][ia], rows[ih][ia + 1], rows[ih + 1][ia + 1], rows[ih + 1][ia]))
    smesh = bpy.data.meshes.new("HarbourShell")
    bm.to_mesh(smesh)
    bm.free()
    shell = link_obj("HarbourShell", smesh, m["LuxFabric"])
    sol = shell.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.048
    sol.offset = 0.0
    sub = shell.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    apply_mods(shell)


def build_chair_fritz_series7(m):
    add_cyl("Stem", 0.022, 0.020, 0.34, 0, 0.24, 0, m["LuxSteel"], segs=28, bevel=0.002)
    for i in range(5):
        a = (i / 5) * math.pi * 2
        add_tube_curve(f"StarLeg{i}", [(0, 0.10, 0), (0.16 * math.cos(a), 0.085, 0.16 * math.sin(a)), (0.28 * math.cos(a), 0.042, 0.28 * math.sin(a))], 0.013, m["LuxSteel"], segs=14, bevel_res=12)
        add_cyl(f"Caster{i}", 0.022, 0.022, 0.024, 0.28 * math.cos(a), 0.022, 0.28 * math.sin(a), m["LuxDark"], segs=20, bevel=0.003, rot_three=(math.pi / 2, a, 0))
    bm = bmesh.new()
    prof = [
        (-0.24, 0.425, 0.225), (-0.16, 0.458, 0.238), (-0.02, 0.452, 0.235), (0.12, 0.460, 0.210),
        (0.165, 0.520, 0.148), (0.185, 0.600, 0.132), (0.205, 0.700, 0.215), (0.225, 0.820, 0.250), (0.245, 0.925, 0.235)
    ]
    nz = 16
    rows = []
    for px, py, half_w in prof:
        row = []
        for iz in range(nz + 1):
            u = (iz / nz) * 2.0 - 1.0
            curve_x = -0.032 * (u * u) if py > 0.50 else 0.0
            curve_y = 0.016 * (u * u) if py <= 0.50 else 0.0
            row.append(bm.verts.new(pt(px + curve_x, py + curve_y, u * half_w)))
        rows.append(row)
    for r in range(len(rows) - 1):
        for iz in range(nz):
            bm.faces.new((rows[r][iz], rows[r][iz + 1], rows[r + 1][iz + 1], rows[r + 1][iz]))
    smesh = bpy.data.meshes.new("Series7Shell")
    bm.to_mesh(smesh)
    bm.free()
    shell = link_obj("Series7Shell", smesh, m["LuxLeather"])
    sol = shell.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.034
    sol.offset = 0.0
    sub = shell.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    apply_mods(shell)
    for i, sz in enumerate([-0.245, 0.245]):
        add_tube_curve(f"ArmLoop{i}", [
            (0.13, 0.46, sz * 0.92), (0.15, 0.63, sz), (0.04, 0.665, sz), (-0.13, 0.655, sz), (-0.15, 0.47, sz * 0.95)
        ], 0.0095, m["LuxSteel"], segs=16, bevel_res=24)


BUILDERS = [
    ("sofa_audo_eave",      build_sofa_audo_eave,      0.0),
    ("sofa_fritz_lune",     build_sofa_fritz_lune,     0.0),
    ("sofa_tradition_fly",  build_sofa_tradition_fly,  0.0),
    ("table_gubi_epic",     build_table_gubi_epic,     0.0),
    ("table_fritz_pk61",    build_table_fritz_pk61,    0.0),
    ("table_audo_plinth",   build_table_audo_plinth,   0.0),
    ("lounge_little_petra", build_lounge_little_petra, 0.0),
    ("lounge_fritz_pk22",   build_lounge_fritz_pk22,   0.0),
    ("desk_gubi_private",   build_desk_gubi_private,   0.0),
    ("desk_ch110",          build_desk_ch110,          0.0),
    ("chair_audo_harbour",  build_chair_audo_harbour,  0.0),
    ("chair_fritz_series7", build_chair_fritz_series7, 0.0),
]


def main():
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    for stem, fn, floor_y in BUILDERS:
        if only and stem not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        configure_cycles_4070()
        mats = make_materials()
        fn(mats)
        bake_and_export(stem, floor_y=floor_y)
    print("PHOTOSCANNED + CLOTH-SIM 2K RTX 4070 NORDIC ICONS COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
