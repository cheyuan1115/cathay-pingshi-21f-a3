"""Sculpt 12 high-poly Danish designer furniture icons in Blender 4.2 and bake 2K Cycles OptiX AO maps on RTX 4070."""
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "assets" / "models" / "nordic_icons"
OUT_DIR.mkdir(parents=True, exist_ok=True)
AO_SIZE = 2048
AO_SAMPLES = 48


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
    scene.render.bake.margin = 4
    scene.render.bake.margin_type = "EXTEND"


def make_materials():
    specs = {
        "LuxFabric":   ((0.92, 0.89, 0.84), 0.92, 0.00),
        "LuxWood":     ((0.68, 0.56, 0.44), 0.50, 0.02),
        "LuxCabDoor":  ((0.82, 0.77, 0.70), 0.45, 0.02),
        "LuxStone":    ((0.92, 0.89, 0.84), 0.34, 0.02),
        "LuxLeather":  ((0.68, 0.44, 0.25), 0.36, 0.02),
        "LuxMetal":    ((0.38, 0.34, 0.30), 0.28, 0.84),
        "LuxAccent":   ((0.78, 0.65, 0.46), 0.24, 0.88),
        "LuxSteel":    ((0.82, 0.83, 0.85), 0.22, 0.92),
        "LuxDark":     ((0.20, 0.19, 0.18), 0.72, 0.10),
        "LuxPillowA":  ((0.58, 0.60, 0.54), 0.90, 0.00),
        "LuxPillowB":  ((0.78, 0.67, 0.55), 0.88, 0.00),
        "LuxCeramicL": ((0.94, 0.92, 0.88), 0.35, 0.04),
        "LuxCeramicD": ((0.38, 0.35, 0.32), 0.42, 0.08),
        "LuxGlass":    ((0.62, 0.66, 0.70), 0.06, 0.08),
    }
    mats = {}
    for name, (col, rough, metal) in specs.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        mats[name] = m
    return mats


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
    """Add beveled box using Three.js dimensions (w=X, h=Y, d=Z) and position (tx, ty, tz)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((w, d, h, 1.0)))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    # Three.js Euler (rx, ry, rz) -> Blender (rx, -rz, ry)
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


def add_plush_cushion(name, w, h, d, tx, ty, tz, mat, crown=0.022, crease=0.006, rot_three=(0, 0, 0), piping=False):
    """Sculpt a realistic organic plump upholstered cushion with natural crown puff, soft corner pinch & stitched seam."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0  # -1..1
        # Soft pillow puff: bulge faces outward cleanly, soften corners organically
        r2 = min(1.0, (nx * nx + ny * ny) * 0.5)
        puff_z = (1.0 - r2 * 0.85) * crown
        edge_pinch = 1.0 - 0.065 * (nx * nx * ny * ny)
        # Subtle organic seating depression & natural fabric ripples
        ripple = crease * math.sin(nx * 3.8 + ny * 2.1) * (1.0 - r2 * 0.5)
        v.co.x = (nx * 0.5) * w * edge_pinch * (1.0 + 0.04 * (1.0 - nz * nz))
        v.co.y = (ny * 0.5) * d * edge_pinch * (1.0 + 0.04 * (1.0 - nz * nz))
        z_sign = 1.0 if nz >= 0 else -1.0
        v.co.z = (nz * 0.5) * h + z_sign * (puff_z + (ripple if nz > 0.2 else 0.0))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    b_rot = (rot_three[0], -rot_three[2], rot_three[1])
    obj = link_obj(name, mesh, mat, pt(tx, ty, tz), b_rot)
    s = obj.modifiers.new("Subsurf", "SUBSURF")
    s.levels = 2
    s.render_levels = 2
    apply_mods(obj)
    objs = [obj]
    if piping:
        # Subtle top perimeter welting/piping cord for authentic luxury upholstery silhouette
        bm2 = bmesh.new()
        steps = 36
        ring_pts = []
        hw, hd = w * 0.485, d * 0.485
        for i in range(steps):
            a = (i / steps) * math.pi * 2.0
            ca, sa = math.cos(a), math.sin(a)
            px = hw * math.copysign(abs(ca) ** 0.42, ca)
            py = hd * math.copysign(abs(sa) ** 0.42, sa)
            ring_pts.append(Vector((px, py, h * 0.48)))
        rad = min(0.006, h * 0.05)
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


def add_cyl(name, r1, r2, h, tx, ty, tz, mat, segs=36, bevel=0.004, rot_three=(0, 0, 0)):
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


def add_tube_curve(name, three_points, radius, mat, segs=12, bevel_res=24):
    curve = bpy.data.curves.new(name + "_Curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = max(3, segs // 3)
    curve.resolution_u = max(8, bevel_res // 2)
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


def add_sphere(name, r, tx, ty, tz, mat, segs=28, rings=18, hemi=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    if hemi:
        to_del = [v for v in bm.verts if v.co.z < -0.02 * r]
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat, pt(tx, ty, tz))
    return obj


def add_draped_throw(name, x_top, x_edge, y_top, z_center, width_z, drop_h, mat):
    """Sculpt a natural soft folded cashmere throw blanket draped over a sofa chaise edge."""
    bm = bmesh.new()
    nu, nv = 24, 18
    verts = []
    for iu in range(nu + 1):
        u = iu / nu  # 0 (inner top) -> 0.58 (edge corner) -> 1.0 (bottom hanging edge)
        row = []
        for iv in range(nv + 1):
            v = (iv / nv) - 0.5  # -0.5..0.5 along Z
            fold = 0.008 * math.sin(v * math.pi * 6.0 + u * 2.5) * (0.3 + 0.7 * u)
            if u < 0.55:
                t = u / 0.55
                tx = x_top + (x_edge - x_top) * t
                ty = y_top + 0.006 * math.sin(t * math.pi) + fold * 0.5
            elif u < 0.68:
                t = (u - 0.55) / 0.13
                ang = t * math.pi * 0.5
                r = 0.032
                tx = x_edge - r * math.sin(ang)
                ty = y_top - r * (1.0 - math.cos(ang))
            else:
                t = (u - 0.68) / 0.32
                tx = x_edge - 0.032 - 0.012 * t + fold
                ty = y_top - 0.032 - drop_h * t
            tz = z_center + v * width_z + 0.012 * math.sin(u * 4.0) * (0.2 + abs(v))
            row.append(bm.verts.new(pt(tx, ty, tz)))
        verts.append(row)
    for iu in range(nu):
        for iv in range(nv):
            bm.faces.new((verts[iu][iv], verts[iu + 1][iv], verts[iu + 1][iv + 1], verts[iu][iv + 1]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = link_obj(name, mesh, mat)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.011
    sol.offset = 0.0
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    apply_mods(obj)
    return obj


def bake_and_export(stem, floor_y=0.0):
    """Box-project UV0, Smart-project UV1, bake 2K Cycles OptiX AO on RTX 4070 with floor contact plane, export GLB + WebP."""
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes for {stem}")

    # Create real-world box UV0 (Appearance) on each object so tiled fabric/wood/marble textures look crisp
    for obj in meshes:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        if not obj.data.uv_layers:
            obj.data.uv_layers.new(name="UVMap")
        else:
            obj.data.uv_layers[0].name = "UVMap"
        obj.data.uv_layers.active_index = 0
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=1.0)
        bpy.ops.object.mode_set(mode="OBJECT")

    # Join a temporary copy? Even cleaner: join all meshes of this single furniture icon into ONE clean multi-material mesh!
    # Preserving ALL semantic materials (LuxFabric, LuxWood, LuxStone, etc.) makes Three.js draw calls super fast AND UV1 AO atlas seamless!
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = stem
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Create UV1 (BakedAO) non-overlapping atlas
    uv_ao = hero.data.uv_layers.new(name="BakedAO")
    hero.data.uv_layers.active = uv_ao
    uv_ao.active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(64), island_margin=0.004, area_weight=0.08)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Add temporary floor occluder for realistic bottom contact shadows!
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=6.0)
    f_mesh = bpy.data.meshes.new("_FloorOcc")
    bm_f.to_mesh(f_mesh)
    bm_f.free()
    floor_occ = bpy.data.objects.new("_FloorOcc", f_mesh)
    scene.collection.objects.link(floor_occ)
    floor_occ.location = Vector((hero.location.x, hero.location.y, floor_y))

    # Temporarily swap materials to AO Bake shader -> bake 2K Cycles OptiX AO -> restore semantic materials
    orig_mats = list(hero.data.materials)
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
    ao_n.inputs["Distance"].default_value = 0.42
    # Slight gamma lift so crevices look rich and soft, never muddy black
    gamma_n = nt.nodes.new("ShaderNodeGamma")
    gamma_n.inputs["Gamma"].default_value = 0.85
    nt.links.new(ao_n.outputs["AO"], gamma_n.inputs["Color"])
    nt.links.new(gamma_n.outputs["Color"], em_n.inputs["Color"])
    nt.links.new(em_n.outputs["Emission"], out_n.inputs["Surface"])
    img_n = nt.nodes.new("ShaderNodeTexImage")
    img_n.image = ao_img
    nt.nodes.active = img_n

    # Save polygon material indices and assign bake mat
    mat_idx = [p.material_index for p in hero.data.polygons]
    hero.data.materials.clear()
    hero.data.materials.append(bake_mat)

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    print(f"Baking {stem} ({len(hero.data.polygons)} polys) on RTX 4070...", flush=True)
    bpy.ops.object.bake(type="EMIT")

    # Save 2K Cycles OptiX AO PNG (batch-converted to WebP after Blender exits)
    png_path = OUT_DIR / f"{stem}_ao.png"
    ao_img.filepath_raw = str(png_path)
    ao_img.file_format = "PNG"
    ao_img.save()

    # Restore original semantic materials & UV0 active render
    bpy.data.objects.remove(floor_occ, do_unlink=True)
    hero.data.materials.clear()
    for m in orig_mats:
        hero.data.materials.append(m)
    for p, idx in zip(hero.data.polygons, mat_idx):
        p.material_index = idx
    hero.data.uv_layers["UVMap"].active_render = True
    hero.data.uv_layers.active = hero.data.uv_layers["UVMap"]

    # Export clean GLB with both UV0 and UV1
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
        export_materials="EXPORT",
    )
    print(f"  -> Saved {glb_path.name} ({glb_path.stat().st_size // 1024} KB) + {png_path.name}", flush=True)


# =====================================================================
# 12 SCULPTED ICONIC DANISH DESIGNER FURNITURE BUILDERS
# =====================================================================

def build_sofa_audo_eave(m):
    # Centered around local origin -> placed at (0, 0.034, 0) matching Three.js sofa coordinates!
    # Floor is at Y=0.034 (on rug), so build relative to Y=0 (rug top)!
    add_box("PlinthA", 0.88, 0.045, 2.94, 3.36, 0.022, 9.90, m["LuxDark"], bevel=0.004)
    add_box("PlinthB", 1.44, 0.045, 0.96, 3.06, 0.022, 10.90, m["LuxDark"], bevel=0.004)
    # Deep floor-hugging plush seat modules with stitched welting
    for i, (sx, sz, sw, sd) in enumerate([(3.32, 8.95, 0.94, 0.95), (3.32, 9.92, 0.94, 0.95), (3.00, 10.92, 1.56, 1.03)]):
        add_plush_cushion(f"Seat{i}", sw, 0.32, sd, sx, 0.21, sz, m["LuxFabric"], crown=0.026, crease=0.007)
    # Iconic Eave curved inward-leaning architectural backrest & bolster overhang
    add_box("BackShell", 0.22, 0.56, 3.06, 3.74, 0.36, 9.90, m["LuxFabric"], bevel=0.065, segs=4, subsurf=1)
    add_cyl("BackEaveRoll", 0.108, 0.108, 3.00, 3.65, 0.59, 9.90, m["LuxFabric"], segs=32, bevel=0.045, rot_three=(math.pi / 2, 0, 0))
    # Iconic Eave curved North armrest overhang
    add_box("ArmShell", 0.96, 0.52, 0.22, 3.34, 0.34, 8.44, m["LuxFabric"], bevel=0.065, segs=4, subsurf=1)
    add_cyl("ArmEaveRoll", 0.102, 0.102, 0.90, 3.32, 0.55, 8.52, m["LuxFabric"], segs=32, bevel=0.042, rot_three=(0, 0, math.pi / 2))
    # Sculpted soft accent pillows + draped cashmere throw
    add_plush_cushion("Pill1", 0.11, 0.34, 0.44, 3.43, 0.52, 8.86, m["LuxPillowA"], crown=0.032, crease=0.008, rot_three=(0.06, 0.26, -0.24), piping=False)
    add_plush_cushion("Pill2", 0.10, 0.32, 0.40, 3.44, 0.51, 9.92, m["LuxPillowB"], crown=0.030, crease=0.008, rot_three=(-0.05, -0.18, -0.22), piping=False)
    add_plush_cushion("Pill3", 0.11, 0.34, 0.42, 3.43, 0.52, 11.02, m["LuxPillowA"], crown=0.032, crease=0.008, rot_three=(0.05, 0.16, -0.24), piping=False)
    add_draped_throw("Throw", 2.72, 2.18, 0.405, 10.92, 0.86, 0.25, m["LuxPillowB"])


def build_sofa_fritz_lune(m):
    # Jaime Hayon Lune: soft organic rounded platform + tapered brushed aluminum legs + plush double cushions
    add_box("BaseA", 0.96, 0.11, 3.04, 3.35, 0.185, 9.90, m["LuxFabric"], bevel=0.044, segs=4, subsurf=1)
    add_box("BaseB", 1.56, 0.11, 1.06, 3.05, 0.185, 10.90, m["LuxFabric"], bevel=0.044, segs=4, subsurf=1)
    for i, (lx, lz) in enumerate([(2.96, 8.50), (3.74, 8.50), (2.96, 10.30), (3.74, 11.34), (2.36, 10.48), (2.36, 11.34)]):
        add_cyl(f"Leg{i}", 0.010, 0.016, 0.15, lx, 0.075, lz, m["LuxSteel"], segs=20, bevel=0.002)
    # Soft curved wrap-around Lune backrest & armrest
    add_box("LuneBack", 0.20, 0.48, 3.02, 3.74, 0.44, 9.90, m["LuxFabric"], bevel=0.082, segs=4, subsurf=1)
    add_box("LuneArm", 0.94, 0.38, 0.22, 3.35, 0.40, 8.46, m["LuxFabric"], bevel=0.082, segs=4, subsurf=1)
    for i, (sx, sz, sw, sd) in enumerate([(3.28, 8.96, 0.90, 0.93), (3.28, 9.92, 0.90, 0.93), (2.98, 10.90, 1.52, 1.01)]):
        add_plush_cushion(f"Seat{i}", sw, 0.17, sd, sx, 0.315, sz, m["LuxFabric"], crown=0.025, crease=0.006)
        add_plush_cushion(f"Back{i}", 0.21, 0.39, sd - 0.08, 3.54, 0.565, sz, m["LuxFabric"], crown=0.028, crease=0.007, rot_three=(0, 0, -0.16))
    add_plush_cushion("Pill1", 0.10, 0.33, 0.42, 3.38, 0.52, 8.80, m["LuxPillowA"], crown=0.028, crease=0.007, rot_three=(0.06, 0.22, -0.22), piping=False)
    add_plush_cushion("Pill2", 0.095, 0.31, 0.38, 3.40, 0.51, 9.88, m["LuxPillowB"], crown=0.026, crease=0.007, rot_three=(-0.05, -0.18, -0.20), piping=False)
    add_plush_cushion("Pill3", 0.10, 0.33, 0.40, 3.38, 0.52, 11.00, m["LuxPillowA"], crown=0.028, crease=0.007, rot_three=(0.05, 0.15, -0.22), piping=False)
    add_draped_throw("Throw", 2.70, 2.17, 0.432, 10.90, 0.84, 0.24, m["LuxPillowB"])


def build_sofa_tradition_fly(m):
    # &Tradition Fly SC12: hand-beveled solid oak slatted back + integrated overhanging side shelf + soft loose linen cushions
    add_box("OakDeckA", 0.92, 0.062, 3.24, 3.36, 0.18, 9.86, m["LuxWood"], bevel=0.012, segs=3)
    add_box("OakDeckB", 1.50, 0.062, 1.02, 3.07, 0.18, 10.94, m["LuxWood"], bevel=0.012, segs=3)
    for i, (lx, lz) in enumerate([(2.96, 8.32), (3.76, 8.32), (2.96, 10.34), (3.76, 11.38), (2.38, 10.50), (2.38, 11.38)]):
        add_cyl(f"OakLeg{i}", 0.016, 0.024, 0.16, lx, 0.08, lz, m["LuxWood"], segs=20, bevel=0.003)
    # Sculpted slatted oak backrest & arm rail
    add_box("TopRail", 0.052, 0.046, 2.76, 3.79, 0.69, 10.08, m["LuxWood"], bevel=0.014, segs=3)
    for i in range(26):
        sz = 8.76 + i * (2.64 / 25.0)
        add_box(f"Slat{i}", 0.024, 0.49, 0.030, 3.79, 0.44, sz, m["LuxWood"], bevel=0.006, segs=2)
    add_box("ArmRail", 0.88, 0.044, 0.052, 3.36, 0.59, 8.74, m["LuxWood"], bevel=0.012, segs=3)
    for i in range(8):
        add_box(f"ArmSlat{i}", 0.028, 0.39, 0.024, 2.98 + i * 0.11, 0.39, 8.74, m["LuxWood"], bevel=0.005, segs=2)
    # Ceramic tea cup on integrated side-table wing
    add_cyl("TeaCup", 0.032, 0.036, 0.072, 3.26, 0.246, 8.46, m["LuxCeramicL"], segs=24, bevel=0.004)
    # Plush relaxed Fly cushions
    for i, (sx, sz, sw, sd) in enumerate([(3.30, 9.20, 0.86, 0.86), (3.30, 10.08, 0.86, 0.86), (3.02, 10.96, 1.44, 0.92)]):
        add_plush_cushion(f"Seat{i}", sw, 0.17, sd, sx, 0.295, sz, m["LuxFabric"], crown=0.026, crease=0.007)
        add_plush_cushion(f"Back{i}", 0.20, 0.42, sd - 0.08, 3.57, 0.555, sz, m["LuxFabric"], crown=0.030, crease=0.008, rot_three=(0, 0, -0.18))
    add_plush_cushion("Pill1", 0.10, 0.34, 0.42, 3.41, 0.53, 9.08, m["LuxPillowA"], crown=0.028, crease=0.007, rot_three=(0.06, 0.22, -0.22), piping=False)
    add_plush_cushion("Pill2", 0.10, 0.32, 0.40, 3.41, 0.52, 10.12, m["LuxPillowB"], crown=0.026, crease=0.007, rot_three=(-0.06, -0.20, -0.20), piping=False)


def build_table_gubi_epic(m):
    # GUBI Epic Coffee Table Duo (Circular chamfered travertine slabs on hexagonal classical columns!)
    add_cyl("EpicTop1", 0.52, 0.52, 0.044, 0.04, 0.318, 0.08, m["LuxStone"], segs=64, bevel=0.010)
    add_cyl("EpicCol1", 0.265, 0.24, 0.296, 0.04, 0.148, 0.08, m["LuxStone"], segs=6, bevel=0.014)
    add_cyl("EpicTop2", 0.28, 0.28, 0.036, -0.36, 0.402, -0.58, m["LuxStone"], segs=56, bevel=0.008)
    add_cyl("EpicCol2", 0.155, 0.14, 0.384, -0.36, 0.192, -0.58, m["LuxStone"], segs=6, bevel=0.010)
    # Sculptural stoneware tray, art monograph, organic vase & curved branches
    add_box("Tray", 0.30, 0.020, 0.38, 0.14, 0.350, 0.18, m["LuxCeramicD"], bevel=0.006, segs=3)
    add_box("Book", 0.24, 0.024, 0.31, 0.14, 0.372, 0.18, m["LuxCeramicL"], bevel=0.003, segs=2)
    # Lathe-sculpted sculptural stoneware vase
    add_cyl("VaseBot", 0.082, 0.095, 0.12, -0.14, 0.40, -0.02, m["LuxCeramicL"], segs=36, bevel=0.018)
    add_cyl("VaseTop", 0.092, 0.042, 0.13, -0.14, 0.515, -0.02, m["LuxCeramicL"], segs=36, bevel=0.014)
    for i, pts in enumerate([
        [(-0.14, 0.54, -0.02), (-0.10, 0.68, 0.04), (-0.04, 0.80, 0.12)],
        [(-0.14, 0.54, -0.02), (-0.21, 0.67, -0.09), (-0.28, 0.78, -0.14)],
        [(-0.14, 0.54, -0.02), (-0.12, 0.70, -0.10), (-0.08, 0.84, -0.16)],
    ]):
        add_tube_curve(f"Twig{i}", pts, 0.0045, m["LuxDark"], segs=8, bevel_res=16)
    add_cyl("Candle", 0.042, 0.042, 0.088, -0.36, 0.464, -0.58, m["LuxAccent"], segs=28, bevel=0.004)


def build_table_fritz_pk61(m):
    # Fritz Hansen PK61 (1956 Poul Kjærholm): Square marble slab + folded brushed steel pinwheel frame + Audo Plinth Cubic
    add_box("PKSlab", 0.94, 0.032, 0.94, 0.04, 0.316, 0.08, m["LuxStone"], bevel=0.004, segs=3)
    for i, (lx, lz, w, d) in enumerate([(0.42, 0.08, 0.012, 0.72), (-0.34, 0.08, 0.012, 0.72), (0.04, 0.46, 0.72, 0.012), (0.04, -0.30, 0.72, 0.012)]):
        add_box(f"PKRail{i}", w, 0.030, d, lx, 0.284, lz, m["LuxSteel"], bevel=0.0015, segs=2)
    for i, (px, pz, rx) in enumerate([(0.42, 0.44, 0), (-0.34, -0.28, 0), (-0.34, 0.44, 1), (0.42, -0.28, 1)]):
        add_box(f"PKLeg{i}", 0.042 if rx else 0.014, 0.30, 0.014 if rx else 0.042, px, 0.15, pz, m["LuxSteel"], bevel=0.0015, segs=2)
        add_cyl(f"PKPuck{i}", 0.018, 0.018, 0.010, px, 0.296, pz, m["LuxDark"], segs=18, bevel=0.001)
    # Companion Audo Plinth Cubic Marble Pedestal
    add_box("PlinthCube", 0.42, 0.44, 0.42, -0.34, 0.22, -0.68, m["LuxStone"], bevel=0.006, segs=3)
    add_box("Tray", 0.30, 0.020, 0.38, 0.16, 0.342, 0.18, m["LuxAccent"], bevel=0.004, segs=2)
    add_box("Book1", 0.24, 0.024, 0.31, 0.16, 0.364, 0.18, m["LuxCeramicL"], bevel=0.003, segs=2)
    add_box("Book2", 0.20, 0.020, 0.26, 0.15, 0.386, 0.17, m["LuxCeramicD"], bevel=0.003, segs=2)
    add_cyl("GlassVase", 0.078, 0.052, 0.24, -0.34, 0.56, -0.68, m["LuxGlass"], segs=36, bevel=0.008)
    for i, pts in enumerate([
        [(-0.34, 0.64, -0.68), (-0.30, 0.78, -0.62), (-0.25, 0.88, -0.56)],
        [(-0.34, 0.64, -0.68), (-0.41, 0.77, -0.74), (-0.46, 0.87, -0.78)],
    ]):
        add_tube_curve(f"Twig{i}", pts, 0.004, m["LuxDark"], segs=8, bevel_res=16)


def build_table_audo_plinth(m):
    # Audo Copenhagen Plinth Low (Monolithic chamfered architectural stone podium!)
    add_box("PlinthBody", 0.72, 0.26, 1.24, 0.02, 0.14, 0.02, m["LuxStone"], bevel=0.006, segs=3)
    add_box("PlinthBase", 0.64, 0.02, 1.16, 0.02, 0.01, 0.02, m["LuxDark"], bevel=0.002, segs=2)
    add_box("Tray", 0.30, 0.020, 0.40, 0.04, 0.280, 0.26, m["LuxCeramicD"], bevel=0.005, segs=3)
    add_box("Book", 0.24, 0.026, 0.32, 0.04, 0.304, 0.26, m["LuxCeramicL"], bevel=0.003, segs=2)
    add_cyl("VaseBot", 0.088, 0.098, 0.13, -0.08, 0.335, -0.24, m["LuxCeramicL"], segs=36, bevel=0.018)
    add_cyl("VaseTop", 0.094, 0.048, 0.14, -0.08, 0.46, -0.24, m["LuxCeramicL"], segs=36, bevel=0.014)
    add_sphere("BrassOrb", 0.066, 0.14, 0.336, -0.34, m["LuxAccent"], segs=32, rings=20)


def build_lounge_little_petra(m):
    # &Tradition Little Petra VB1: Sculpted enveloping SubSurf cloud lounge chair with iconic rounded "ears" & oak legs!
    for i, (lx, lz, rx, rz) in enumerate([(-0.27, 0.23, 0.14, -0.10), (0.27, 0.23, 0.14, 0.10), (-0.25, -0.25, -0.16, -0.10), (0.25, -0.25, -0.16, 0.10)]):
        add_cyl(f"OakLeg{i}", 0.014, 0.024, 0.21, lx, 0.105, lz, m["LuxWood"], segs=22, bevel=0.003, rot_three=(rx, 0, rz))
    # Deep rounded cloud seat cushion
    add_plush_cushion("SeatCloud", 0.74, 0.20, 0.72, 0, 0.285, 0.03, m["LuxFabric"], crown=0.032, crease=0.007)
    # Sculpted enveloping backrest + iconic rounded ears (SubSurf organic contour!)
    add_plush_cushion("BackCloud", 0.76, 0.46, 0.18, 0, 0.54, -0.26, m["LuxFabric"], crown=0.034, crease=0.008, rot_three=(-0.20, 0, 0), piping=False)
    for i, side in enumerate([-1, 1]):
        add_plush_cushion(f"Ear{i}", 0.19, 0.38, 0.36, side * 0.33, 0.49, -0.10, m["LuxFabric"], crown=0.028, crease=0.006, rot_three=(-0.10, side * 0.22, -side * 0.14), piping=False)


def build_lounge_fritz_pk22(m):
    # Fritz Hansen PK22 (1956 Poul Kjærholm): Cantilevered arched brushed steel blades + organically draped taut leather sling!
    for i, sx in enumerate([-0.305, 0.305]):
        # Swept flat-bar brushed steel sled rails (smooth continuous curved bars!)
        add_tube_curve(f"FrontBlade{i}", [(sx, 0.01, 0.28), (sx, 0.16, 0.26), (sx, 0.31, 0.25)], 0.013, m["LuxSteel"], segs=12, bevel_res=16)
        add_tube_curve(f"BackBlade{i}", [(sx, 0.01, -0.29), (sx, 0.14, -0.23), (sx, 0.25, -0.17)], 0.013, m["LuxSteel"], segs=12, bevel_res=16)
        add_tube_curve(f"SlingRail{i}", [(sx, 0.32, 0.26), (sx, 0.29, 0.06), (sx, 0.24, -0.15), (sx, 0.42, -0.24), (sx, 0.65, -0.34)], 0.012, m["LuxSteel"], segs=12, bevel_res=24)
    add_box("CrossF", 0.62, 0.014, 0.028, 0, 0.31, 0.25, m["LuxSteel"], bevel=0.002, segs=2)
    add_box("CrossB", 0.62, 0.014, 0.028, 0, 0.235, -0.16, m["LuxSteel"], bevel=0.002, segs=2)
    # Sculpted curved continuous full-grain cognac leather sling!
    bm = bmesh.new()
    profile = [
        (0.28, 0.325), (0.14, 0.315), (0.00, 0.290), (-0.13, 0.255),
        (-0.20, 0.280), (-0.25, 0.400), (-0.30, 0.540), (-0.34, 0.665)
    ]
    nx = 14
    rows = []
    for pz, py in profile:
        row = []
        for ix in range(nx + 1):
            u = (ix / nx) - 0.5
            sag = -0.014 * (1.0 - (u * 2.0) ** 2)
            row.append(bm.verts.new(pt(u * 0.60, py + sag, pz)))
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
    # Signature stitched cylindrical neck bolster
    add_cyl("Bolster", 0.044, 0.044, 0.54, 0, 0.64, -0.30, m["LuxLeather"], segs=28, bevel=0.018, rot_three=(0, 0, math.pi / 2))


def build_desk_gubi_private(m):
    # GUBI Private Desk by Space Copenhagen: Sculpted elliptical solid-oak monolith column legs + crossbar + flush brass-pull drawers
    add_box("Top", 0.68, 0.038, 1.92, 0, 0.742, 0, m["LuxWood"], bevel=0.010, segs=3)
    for i, lz in enumerate([-0.66, 0.66]):
        add_box(f"PillarCore{i}", 0.36, 0.72, 0.072, 0, 0.365, lz, m["LuxWood"], bevel=0.010, segs=3)
        for j, lx in enumerate([-0.18, 0.18]):
            add_cyl(f"PillarEnd{i}_{j}", 0.036, 0.036, 0.72, lx, 0.365, lz, m["LuxWood"], segs=28, bevel=0.006)
    add_box("Stretcher", 0.054, 0.066, 1.30, -0.06, 0.24, 0, m["LuxWood"], bevel=0.010, segs=3)
    add_box("DrawerBox", 0.50, 0.105, 1.24, 0.03, 0.672, 0, m["LuxWood"], bevel=0.006, segs=2)
    for i, dz in enumerate([-0.30, 0.30]):
        add_box(f"DrawerFace{i}", 0.018, 0.092, 0.58, 0.285, 0.672, dz, m["LuxCabDoor"], bevel=0.003, segs=2)
        add_cyl(f"BrassPull{i}", 0.006, 0.006, 0.16, 0.304, 0.672, dz, m["LuxAccent"], segs=16, bevel=0.002, rot_three=(math.pi / 2, 0, 0))


def build_desk_ch110(m):
    # Carl Hansen & Søn CH110 (Hans J. Wegner 1970): Mitered floating oak cabinet body + 4 recessed drawers + flat-bar steel sled legs!
    add_box("Top", 0.70, 0.034, 1.94, 0, 0.744, 0, m["LuxWood"], bevel=0.006, segs=3)
    for i, dz in enumerate([-0.66, 0.66]):
        add_box(f"Ped{i}", 0.56, 0.20, 0.48, 0.03, 0.628, dz, m["LuxWood"], bevel=0.005, segs=2)
        for j, dy in enumerate([0.58, 0.68]):
            add_box(f"Drw{i}_{j}", 0.018, 0.088, 0.45, 0.315, dy, dz, m["LuxCabDoor"], bevel=0.003, segs=2)
            add_box(f"Pull{i}_{j}", 0.010, 0.008, 0.15, 0.326, dy + 0.025, dz, m["LuxSteel"], bevel=0.002, segs=2)
    for i, lz in enumerate([-0.88, 0.88]):
        for j, lx in enumerate([-0.27, 0.27]):
            add_box(f"SteelLeg{i}_{j}", 0.014, 0.72, 0.044, lx, 0.365, lz, m["LuxSteel"], bevel=0.0015, segs=2)
        add_box(f"SteelTop{i}", 0.56, 0.014, 0.044, 0, 0.718, lz, m["LuxSteel"], bevel=0.0015, segs=2)
        add_box(f"SteelBar{i}", 0.56, 0.014, 0.034, 0, 0.18, lz, m["LuxSteel"], bevel=0.0015, segs=2)
    add_box("BackTie", 0.016, 0.018, 1.76, -0.27, 0.68, 0, m["LuxSteel"], bevel=0.002, segs=2)


def build_chair_audo_harbour(m):
    # Audo Copenhagen Harbour Swivel Chair: True continuous organic SubSurf wrap-around shell + 4-star swivel base!
    add_cyl("Stem", 0.022, 0.020, 0.34, 0, 0.24, 0, m["LuxMetal"], segs=24, bevel=0.002)
    for i in range(4):
        a = (i / 4) * math.pi * 2 + math.pi / 4
        add_tube_curve(f"BaseLeg{i}", [(0, 0.10, 0), (0.16 * math.cos(a), 0.065, 0.16 * math.sin(a)), (0.29 * math.cos(a), 0.016, 0.29 * math.sin(a))], 0.014, m["LuxMetal"], segs=12, bevel_res=12)
    # Plush rounded seat pad
    add_plush_cushion("Seat", 0.46, 0.068, 0.48, -0.02, 0.455, 0, m["LuxFabric"], crown=0.016, crease=0.003)
    # True continuous sweeping Harbour curved shell wrapping behind +X and curving smoothly into flared side arms!
    bm = bmesh.new()
    n_ang, n_h = 26, 8
    rows = []
    for ih in range(n_h + 1):
        v = ih / n_h  # 0 (seat rim) -> 1 (top rim)
        row = []
        for ia in range(n_ang + 1):
            u = (ia / n_ang) * 2.0 - 1.0  # -1 (left arm front) -> 0 (center back +X) -> +1 (right arm front)
            ang = u * math.pi * 0.62  # wraps around +X
            # Height tapers gently down from high backrest (center u=0) to graceful flared armrests (|u|=1)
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
    # Fritz Hansen Series 7 / Oxford Cognac Leather Swivel Chair: Iconic pinched-waist curved shell + chrome loop arms + 5-star casters!
    add_cyl("Stem", 0.022, 0.020, 0.34, 0, 0.24, 0, m["LuxSteel"], segs=24, bevel=0.002)
    for i in range(5):
        a = (i / 5) * math.pi * 2
        add_tube_curve(f"StarLeg{i}", [(0, 0.10, 0), (0.16 * math.cos(a), 0.085, 0.16 * math.sin(a)), (0.28 * math.cos(a), 0.042, 0.28 * math.sin(a))], 0.013, m["LuxSteel"], segs=12, bevel_res=10)
        add_cyl(f"Caster{i}", 0.022, 0.022, 0.024, 0.28 * math.cos(a), 0.022, 0.28 * math.sin(a), m["LuxDark"], segs=18, bevel=0.003, rot_three=(math.pi / 2, a, 0))
    # Iconic Arne Jacobsen Series 7 single continuous curved pinched-waist hourglass shell!
    bm = bmesh.new()
    # Profile from front waterfall seat lip -> seat pan -> pinched waist -> broad curved upper shoulder back
    prof = [
        (-0.24, 0.425, 0.225), (-0.16, 0.458, 0.238), (-0.02, 0.452, 0.235), (0.12, 0.460, 0.210),
        (0.165, 0.520, 0.148), (0.185, 0.600, 0.132), (0.205, 0.700, 0.215), (0.225, 0.820, 0.250), (0.245, 0.925, 0.235)
    ]
    nz = 14
    rows = []
    for px, py, half_w in prof:
        row = []
        for iz in range(nz + 1):
            u = (iz / nz) * 2.0 - 1.0  # -1..1 across Z
            # Gentle concave ergonomic wrap around the sitter!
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
    # Sleek bent tubular chrome loop armrests
    for i, sz in enumerate([-0.245, 0.245]):
        add_tube_curve(f"ArmLoop{i}", [
            (0.13, 0.46, sz * 0.92), (0.15, 0.63, sz), (0.04, 0.665, sz), (-0.13, 0.655, sz), (-0.15, 0.47, sz * 0.95)
        ], 0.0095, m["LuxSteel"], segs=14, bevel_res=24)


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
    import sys
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    for stem, fn, floor_y in BUILDERS:
        if only and stem not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        configure_cycles_4070()
        mats = make_materials()
        fn(mats)
        bake_and_export(stem, floor_y=floor_y)
    print("HIGH-POLY NORDIC ICON GLBS + 4070 AO MAPS COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
