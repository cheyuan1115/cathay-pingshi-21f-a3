"""Normalize all downloaded BlenderKit master .blend files in tools/blenderkit_vault/ into:
  1. Categorized, WebGL-fast GLBs in assets/furniture_library/<slot>/<key>.glb (<=1024px textures, <=65K tris)
  2. Lossless full-res normalized Cycles .blend masters in tools/blenderkit_vault/<slot>/<key>_norm.blend
  3. Master catalog manifest: assets/furniture_library/manifest.json (auto-loaded by index.html & render_cycles_4070.py!)
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

REPO = Path(r"C:\Users\user\APP\cathay-pingshi-21f-a3")
VAULT = REPO / "tools" / "blenderkit_vault"
LIB = REPO / "assets" / "furniture_library"
SELECTION = VAULT / "selection.json"

STUDIO_JUNK_WORDS = ("studio", "backdrop", "cyclorama", "floor", "ground", "shadow", "camera", "light", "plane_bg", "wall_bg", "stage")


def get_kept_meshes():
    """Remove studio lights/cameras/backdrops and return real furniture mesh objects."""
    # Make all objects/collections selectable & visible so bounding boxes compute properly
    for col in bpy.data.collections:
        col.hide_viewport = False
        col.hide_render = False
    for obj in list(bpy.data.objects):
        obj.hide_viewport = False
        obj.hide_render = False
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER"):
            bpy.data.objects.remove(obj, do_unlink=True)
    # Realize any collection instances so geometry is editable/measurable
    bpy.context.view_layer.update()
    insts = [o for o in bpy.data.objects if o.instance_type == "COLLECTION" and o.instance_collection]
    if insts:
        bpy.ops.object.select_all(action="DESELECT")
        for o in insts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = insts[0]
        try:
            bpy.ops.object.duplicates_make_real(use_base_parent=True, use_hierarchy=True)
            for o in insts:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
        except Exception as e:
            print("  warn make_real:", e, flush=True)

    bpy.context.view_layer.update()
    kept = []
    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            continue
        if len(obj.data.vertices) == 0:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        nl = obj.name.lower()
        # Check world dimensions
        mn = Vector((1e9, 1e9, 1e9))
        mx = Vector((-1e9, -1e9, -1e9))
        for v in obj.bound_box:
            w = obj.matrix_world @ Vector(v)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
        dx, dy, dz = mx.x - mn.x, mx.y - mn.y, mx.z - mn.z
        is_flat_backdrop = (max(dx, dy) > 5.0 and dz < 0.15) or (max(dx, dy, dz) > 7.5)
        is_named_junk = any(w in nl for w in STUDIO_JUNK_WORDS) and (max(dx, dy) > 2.8 or dz < 0.05)
        if is_flat_backdrop or is_named_junk:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        kept.append(obj)
    return kept


def measure_meshes(meshes):
    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for v in o.bound_box:
            w = o.matrix_world @ Vector(v)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx, mx - mn


def sample_world_verts(meshes, max_per_mesh=600):
    bpy.context.view_layer.update()
    pts = []
    for o in meshes:
        vs = o.data.vertices
        n = len(vs)
        step = max(1, n // max_per_mesh)
        mw = o.matrix_world
        for i in range(0, n, step):
            pts.append(mw @ vs[i].co)
    return pts


def top_z_mean(zs):
    if not zs:
        return 0.0
    zs.sort(reverse=True)
    k = max(5, len(zs) // 10)
    return sum(zs[:k]) / k


def side_top_heights(pts, mn, mx):
    cx = 0.5 * (mn.x + mx.x)
    cy = 0.5 * (mn.y + mx.y)
    xm = top_z_mean([p.z for p in pts if p.x < cx])
    xp = top_z_mean([p.z for p in pts if p.x >= cx])
    ym = top_z_mean([p.z for p in pts if p.y < cy])
    yp = top_z_mean([p.z for p in pts if p.y >= cy])
    return xm, xp, ym, yp


def normalize_one(entry):
    slot = entry["slot"]
    key = entry["key"]
    blend_src = Path(entry["blend"])
    norm_blend = VAULT / slot / f"{key}_norm.blend"
    glb_out = LIB / slot / f"{key}.glb"
    glb_out.parent.mkdir(parents=True, exist_ok=True)

    # Skip already-packed models cleanly if both norm_blend and glb_out exist!
    if norm_blend.exists() and glb_out.exists():
        glb_kb = glb_out.stat().st_size // 1024
        return {
            "slot": slot,
            "key": key,
            "label": entry["label"],
            "orig_name": entry["orig_name"],
            "dims_m": entry.get("orig_dims", [1, 1, 1]),
            "orig_polys": entry.get("orig_faces", 0),
            "glb": entry["glb_rel"],
            "thumb": entry["thumb_rel"],
            "glb_kb": glb_kb,
        }

    src_gltf = entry.get("src_gltf")
    if src_gltf and Path(src_gltf).exists():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(src_gltf))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(blend_src))
    meshes = get_kept_meshes()
    if not meshes:
        print(f"SKIP {key}: no meshes found!", flush=True)
        return None

    # Wrap all top-level objects under one clean normalization Empty
    roots = [o for o in bpy.data.objects if o.parent is None]
    wrapper = bpy.data.objects.new(f"BK_{key}", None)
    bpy.context.scene.collection.objects.link(wrapper)
    for r in roots:
        r.parent = wrapper

    mn, mx, dims = measure_meshes(meshes)
    pts = sample_world_verts(meshes)
    xm, xp, ym, yp = side_top_heights(pts, mn, mx)

    rot_z = 0.0
    # 1. Determine clean canonical orientation per slot (Blender Z-up: +X=East, +Y=North/-Z_three, +Z=Up)
    if slot == "sofa":
        # Long axis MUST be along Y (North-South)
        if dims.x > dims.y * 1.12:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)
            mn, mx, dims = measure_meshes(meshes)
            pts = sample_world_verts(meshes)
            xm, xp, ym, yp = side_top_heights(pts, mn, mx)
        # Tall backrest must be on +X (East), facing West (-X) toward TV!
        if xm > xp + 0.02:
            rot_z += math.pi
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    elif slot == "masterbed":
        # Headboard-to-footboard axis has the largest height asymmetry!
        asym_x = abs(xp - xm)
        asym_y = abs(yp - ym)
        if asym_y > asym_x + 0.02:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)
            mn, mx, dims = measure_meshes(meshes)
            pts = sample_world_verts(meshes)
            xm, xp, ym, yp = side_top_heights(pts, mn, mx)
        # Headboard must sit at -X (West wall) so bed extends into +X (East)!
        if xp > xm + 0.02:
            rot_z += math.pi
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    elif slot == "lounge":
        # Backrest must sit at +Y (Three.js -Z) so chair faces -Y (Three.js +Z)!
        asym_x = abs(xp - xm)
        asym_y = abs(yp - ym)
        if asym_x > asym_y + 0.02:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)
            mn, mx, dims = measure_meshes(meshes)
            pts = sample_world_verts(meshes)
            xm, xp, ym, yp = side_top_heights(pts, mn, mx)
        if ym > yp + 0.02:
            rot_z += math.pi
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    elif slot == "chair":
        # Study chair backrest must sit at +X (East), facing -X (West toward desk)!
        asym_x = abs(xp - xm)
        asym_y = abs(yp - ym)
        if asym_y > asym_x + 0.02:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)
            mn, mx, dims = measure_meshes(meshes)
            pts = sample_world_verts(meshes)
            xm, xp, ym, yp = side_top_heights(pts, mn, mx)
        if xm > xp + 0.02:
            rot_z += math.pi
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    elif slot == "desk":
        # Long desk axis along Y (North-South)
        if dims.x > dims.y * 1.10:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    elif slot == "table":
        # Long coffee table axis along Y (parallel to sofa)
        if dims.x > dims.y * 1.15:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    elif slot == "balcony":
        # Long balcony set axis along X (East-West along 21F balcony!)
        if dims.y > dims.x * 1.10:
            rot_z = math.pi / 2
            wrapper.rotation_euler = (0.0, 0.0, rot_z)

    mn, mx, dims = measure_meshes(meshes)

    # 2. Scale cleanly within architectural slot envelope
    sx = sy = sz = 1.0
    if slot == "sofa":
        s = 1.0
        if dims.y > 3.05:
            s = min(s, 3.05 / dims.y)
        if dims.y < 2.35:
            s = max(s, 2.40 / dims.y)
        if dims.x * s > 1.72:
            s = min(s, 1.72 / dims.x)
        if dims.z * s > 0.96:
            s = min(s, 0.96 / dims.z)
        sx = sy = sz = s
    elif slot == "masterbed":
        s = 1.0
        if dims.x > 2.24:
            s = min(s, 2.24 / dims.x)
        if dims.y > 2.14:
            s = min(s, 2.14 / dims.y)
        if dims.z * s > 1.25:
            s = min(s, 1.25 / dims.z)
        sx = sy = sz = s
    elif slot == "table":
        s = 1.0
        if dims.y > 1.22:
            s = min(s, 1.22 / dims.y)
        if dims.x * s > 1.04:
            s = min(s, 1.04 / dims.x)
        if dims.z * s > 0.44:
            s = min(s, 0.44 / dims.z)
        sx = sy = sz = s
    elif slot == "lounge":
        s = 1.0
        if max(dims.x, dims.y) > 0.94:
            s = min(s, 0.94 / max(dims.x, dims.y))
        sx = sy = sz = s
    elif slot == "desk":
        # Scale height to 0.75m so desktop items sit cleanly, and cap length/depth
        sz = 0.75 / max(0.3, dims.z)
        sy = min(1.88 / max(0.3, dims.y), max(1.52 / max(0.3, dims.y), sz))
        sx = min(0.74 / max(0.3, dims.x), sz)
    elif slot == "chair":
        s = 1.0
        if max(dims.x, dims.y) > 0.72:
            s = min(s, 0.72 / max(dims.x, dims.y))
        if dims.z * s > 1.12:
            s = min(s, 1.12 / dims.z)
        sx = sy = sz = s
    elif slot == "stool":
        sz = 0.46 / max(0.2, dims.z)
        horiz = max(dims.x, dims.y)
        sh = min(sz, 0.36 / max(0.1, horiz))
        sx, sy = sh, sh
    elif slot == "balcony":
        s = 1.0
        if dims.x > 2.30:
            s = min(s, 2.30 / dims.x)
        if dims.y * s > 0.96:
            s = min(s, 0.96 / dims.y)
        sx = sy = sz = s

    wrapper.scale = (sx, sy, sz)
    mn, mx, dims = measure_meshes(meshes)

    # 3. Ground & align anchor cleanly!
    cx = 0.5 * (mn.x + mx.x)
    cy = 0.5 * (mn.y + mx.y)
    if slot == "sofa":
        # Align East back edge cleanly to X=3.80 (zero study sliding-door clash!) and center N-S at Three.js Z=9.90 (Blender Y=-9.90)
        wrapper.location = (3.80 - mx.x, -9.90 - cy, -mn.z)
    elif slot == "masterbed":
        # Align West headboard flush to local X=0.0, centered on Y=0, grounded at Z=0!
        wrapper.location = (-mn.x, -cy, -mn.z)
    else:
        wrapper.location = (-cx, -cy, -mn.z)

    mn, mx, dims = measure_meshes(meshes)

    # Move ALL objects into a single named collection "BK_<key>" so render_cycles_4070.py can append it cleanly!
    col_name = f"BK_{key}"
    norm_col = bpy.data.collections.new(col_name)
    bpy.context.scene.collection.children.link(norm_col)
    for o in list(bpy.data.objects):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        norm_col.objects.link(o)

    # Save LOSSLESS FULL-RES normalized Cycles master .blend!
    bpy.ops.wm.save_as_mainfile(filepath=str(norm_blend))

    # 4. Optimize ONLY for WebGL GLB export (<=1024px textures + gentle decimate if > 65K tris!)
    total_polys = sum(len(o.data.polygons) for o in meshes)
    if total_polys > 65000:
        ratio = max(0.18, 65000.0 / total_polys)
        for o in meshes:
            if len(o.data.polygons) > 3000:
                dec = o.modifiers.new("WebGLDecimate", "DECIMATE")
                dec.ratio = ratio

    for img in bpy.data.images:
        try:
            w, h = img.size[0], img.size[1]
            if max(w, h) > 1024:
                scale_f = 1024.0 / max(w, h)
                img.scale(max(64, int(w * scale_f)), max(64, int(h * scale_f)))
        except Exception:
            pass

    bpy.ops.export_scene.gltf(
        filepath=str(glb_out),
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_jpeg_quality=84,
        export_yup=True,
    )
    glb_kb = glb_out.stat().st_size // 1024
    print(f"PACKED [{slot:9s}] {key:18s} | dims=({dims.x:.2f},{dims.y:.2f},{dims.z:.2f}) | polys={total_polys:6d} | glb={glb_kb:5d} KB", flush=True)
    return {
        "slot": slot,
        "key": key,
        "label": entry["label"],
        "orig_name": entry["orig_name"],
        "dims_m": [round(dims.x, 2), round(dims.y, 2), round(dims.z, 2)],
        "orig_polys": total_polys,
        "glb": entry["glb_rel"],
        "thumb": entry["thumb_rel"],
        "glb_kb": glb_kb,
    }


def main():
    sel = json.loads(SELECTION.read_text(encoding="utf-8"))
    manifest = {"version": 1, "categories": {}}
    ok_count = 0
    for entry in sel:
        try:
            res = normalize_one(entry)
            if res:
                manifest["categories"].setdefault(res["slot"], []).append(res)
                ok_count += 1
        except Exception as e:
            print(f"ERR packing {entry['key']}: {e}", flush=True)

    LIB.mkdir(parents=True, exist_ok=True)
    (LIB / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nPACKING COMPLETE: {ok_count}/{len(sel)} models normalized into {LIB} + {VAULT}!", flush=True)


if __name__ == "__main__":
    main()
