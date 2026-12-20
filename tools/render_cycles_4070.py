"""Fast on-demand Commercial-Grade RTX 4070 Cycles AgX renderer invoked by tools/serve_local.py (/api/render4070).
Supports:
- Exact active style (aman / italian)
- All 8 swappable hero furniture slots (sofa/table/lounge/desk/chair/masterbed/balcony/stool)
- All 4 live-switchable Pale White Oak wardrobe layouts (boutique_bed2 / master_full / all_max / corridor)
- True Architectural Tilt-Shift Lens (verticals 100% plumb & straight like a magazine photograph!)
- Bright balanced AgX exposure + Cycles Compositor FOG_GLOW subtle bloom!"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SLOT_MAP = {
    "sofa":      {"studio_boucle": "sofa_commercial_boucle", "studio_velvet": "sofa_velvet_glam", "eave": "sofa_audo_eave", "lune": "sofa_fritz_lune", "fly": "sofa_tradition_fly"},
    "table":     {"studio_marble": "table_marble_ribbon", "studio_stone": "table_stone_chevron", "studio_spiral": "table_spiral_walnut", "epic": "table_gubi_epic", "pk61": "table_fritz_pk61", "plinth": "table_audo_plinth"},
    "lounge":    {"studio_walnut": "lounge_walnut_leather", "studio_terracotta": "lounge_terracotta_sheen", "petra": "lounge_little_petra", "pk22": "lounge_fritz_pk22"},
    "desk":      {"private": "desk_gubi_private", "ch110": "desk_ch110"},
    "chair":     {"studio_midcentury": "chair_midcentury_leather", "harbour": "chair_audo_harbour", "series7": "chair_fritz_series7"},
    "masterbed": {"aman": "masterbed_aman", "poliform": "masterbed_poliform"},
    "balcony":   {"studio_bistro": "balcony_teak_bistro", "skagerak": "balcony_skagerak", "carlhansen": "balcony_carlhansen"},
    "stool":     {"studio_iron": "stool_iron_leather", "afteroom": "stool_afteroom", "dot": "stool_fritz_dot"},
}

VAULT_DIR = Path(__file__).resolve().parent / "blenderkit_vault"
MASTER_VAULT_DIR = Path(__file__).resolve().parent.parent.parent / "3D_Asset_Vault"
SLOT_ANCHORS = {
    "sofa":      [(0.0,  0.034, 0.0,   0.0)],
    "table":     [(1.94, 0.034, 9.76,  0.0)],
    "lounge":    [(1.34, 0.034, 8.34,  0.72)],
    "desk":      [(4.64, 0.0,   9.83,  0.0)],
    "chair":     [(5.32, 0.023, 9.89,  0.0)],
    "masterbed": [(6.89, 0.02,  10.20, 0.0)],
    "balcony":   [(2.10, 0.02,  12.90, 0.0)],
    "stool":     [(3.81, 0.02, 5.34, 0.0), (3.81, 0.02, 5.73, 0.0), (4.21, 0.02, 5.34, 0.0), (4.21, 0.02, 5.73, 0.0)],
}


def append_vault_model(slot, key, apt_root):
    """Dynamically append a lossless 4K BlenderKit master .blend from local hard-drive vault at render time (~0.5s!)."""
    norm_blend = VAULT_DIR / slot / f"{key}_norm.blend"
    col_name = f"BK_{key}"
    if not norm_blend.exists():
        return False
    placements = SLOT_ANCHORS.get(slot)
    if not placements:
        return False
    with bpy.data.libraries.load(str(norm_blend), link=False) as (data_from, data_to):
        if col_name in data_from.collections:
            data_to.collections = [col_name]
        else:
            return False
    col = data_to.collections[0]
    bpy.context.scene.collection.children.link(col)
    roots = [o for o in col.objects if o.parent is None]
    for idx, (tx, ty, tz, rot_y) in enumerate(placements):
        anchor = bpy.data.objects.new(f"VaultAnchor_{key}_{idx}", None)
        col.objects.link(anchor)
        anchor.parent = apt_root
        anchor.location = pt(tx, ty, tz)
        anchor.rotation_euler = (0.0, 0.0, rot_y)
        if idx == 0:
            for r in roots:
                r.parent = anchor
        else:
            def _dup_tree(src, new_parent):
                d = src.copy()
                col.objects.link(d)
                d.parent = new_parent
                for ch in src.children:
                    _dup_tree(ch, d)
            for r in roots:
                _dup_tree(r, anchor)
    print(f"APPENDED_VAULT_4K: {slot}/{key} ({len(col.objects)} objs x {len(placements)})", flush=True)
    return True


def mount_custom_studio_items(custom_vault, apt_root):
    """Import arbitrary 3D_Asset_Vault models placed/replaced in /studio at exact 1:1 pos/rot/scale!"""
    items = (custom_vault or {}).get("items") or []
    if not items or not apt_root:
        return
    base = MASTER_VAULT_DIR.resolve()
    ccol = bpy.data.collections.new("StudioCustomVault")
    bpy.context.scene.collection.children.link(ccol)
    for idx, it in enumerate(items):
        if it.get("curated_slot") and it.get("curated_key"):
            append_vault_model(it["curated_slot"], it["curated_key"], apt_root)
            continue
        rel = (it.get("rel_model") or "").lstrip("./\\")
        if not rel:
            continue
        mpath = (base / rel).resolve()
        try:
            mpath.relative_to(base)
        except ValueError:
            continue
        if not mpath.exists() or mpath.suffix.lower() not in (".glb", ".gltf"):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(mpath))
        except Exception as exc:
            print(f"WARN studio import {mpath.name}: {exc}", flush=True)
            continue
        imported = [o for o in bpy.data.objects if o not in before]
        roots = [o for o in imported if o.parent is None]
        meshes = [o for o in imported if o.type == "MESH"]
        if not meshes:
            continue
        for o in imported:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            ccol.objects.link(o)

        # Center XZ & ground minZ=0 (1:1 identical to studio-editor.js loadNormalizedVaultGLB!)
        bpy.context.view_layer.update()
        mn = Vector((1e9, 1e9, 1e9))
        mx = Vector((-1e9, -1e9, -1e9))
        for o in meshes:
            for v in o.bound_box:
                w = o.matrix_world @ Vector(v)
                for i in range(3):
                    mn[i] = min(mn[i], w[i])
                    mx[i] = max(mx[i], w[i])
        cx = 0.5 * (mn.x + mx.x)
        cy = 0.5 * (mn.y + mx.y)
        inner = bpy.data.objects.new(f"StudioInner_{idx}", None)
        ccol.objects.link(inner)
        for r in roots:
            r.parent = inner
        inner.location = (-cx, -cy, -mn.z)

        anchor = bpy.data.objects.new(f"StudioAnchor_{idx}", None)
        ccol.objects.link(anchor)
        anchor.parent = apt_root
        pos = it.get("pos", [2.2, 0.03, 9.6])
        anchor.location = pt(float(pos[0]), float(pos[1]), float(pos[2]))
        anchor.rotation_euler = (0.0, 0.0, float(it.get("rot_y", 0.0)))
        s = float(it.get("scale", 1.0))
        anchor.scale = (s, s, s)
        inner.parent = anchor
        print(f"STUDIO_CUSTOM_MOUNTED[{idx}]: {rel} @ {pos} rot={it.get('rot_y',0):.2f} s={s:.2f}", flush=True)


def pt(tx, ty, tz):
    return Vector((tx, -tz, ty))


def set_subtree_hidden(root_obj, hidden):
    root_obj.hide_render = hidden
    root_obj.hide_viewport = hidden
    for ch in root_obj.children:
        set_subtree_hidden(ch, hidden)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    job = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    out_path = Path(args[1])

    scene = bpy.context.scene
    # Ensure RTX 4070 OptiX GPU is active
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = (dev.type == "OPTIX" and "4070" in dev.name)
    scene.cycles.device = "GPU"

    style = job.get("style", "aman")
    furn = job.get("furniture", {})
    custom_vault = job.get("custom_vault") or {}
    hidden_custom_slots = set(custom_vault.get("hidden_slots") or [])
    apt_root = bpy.data.objects.get("AptRoot")
    active_furn_cols = set()
    for slot, key in furn.items():
        if slot in hidden_custom_slots:
            continue
        stem = SLOT_MAP.get(slot, {}).get(key)
        if stem:
            active_furn_cols.add(f"Furn_{stem}")
        elif apt_root and slot in SLOT_ANCHORS and key:
            # Dynamically load lossless 4K BlenderKit vault model on demand!
            append_vault_model(slot, key, apt_root)
    if custom_vault and apt_root:
        mount_custom_studio_items(custom_vault, apt_root)

    # Toggle exact room & all 8 swappable furniture collections
    for col in bpy.data.collections:
        if col.name.startswith("Room_"):
            hide = (col.name != f"Room_{style}")
            col.hide_render = hide
            col.hide_viewport = hide
        elif col.name.startswith("Furn_"):
            hide = (col.name not in active_furn_cols)
            col.hide_render = hide
            col.hide_viewport = hide

    # Toggle exact active wardrobe layout inside Room_{style} + matching sculpted ClosetAsset_* collections!
    closet_key = furn.get("closet", "boutique_bed2")
    has_bed_foot = closet_key in ("master_full", "all_max")
    has_boutique = closet_key in ("boutique_bed2", "all_max")
    has_tall_foyer = (closet_key == "all_max")
    closet_vis = {
        "CLOSET_FoyerLow":     not has_tall_foyer,
        "CLOSET_FoyerTall":    has_tall_foyer,
        "CLOSET_BedFoot":      has_bed_foot,
        "CLOSET_Bed2Boutique": has_boutique,
        "CLOSET_Bed2Guest":    not has_boutique,
        "CLOSET_MasterScarf":  not has_bed_foot,
    }
    active_room_col = bpy.data.collections.get(f"Room_{style}")
    if active_room_col:
        for obj in list(active_room_col.objects):
            base_name = obj.name.split(".")[0]
            if base_name in closet_vis:
                set_subtree_hidden(obj, not closet_vis[base_name])

    for suffix, vis in [
        ("FoyerLow",     not has_tall_foyer),
        ("FoyerTall",    has_tall_foyer),
        ("BedFoot",      has_bed_foot),
        ("Bed2Boutique", has_boutique),
        ("Bed2Guest",    not has_boutique),
    ]:
        col = bpy.data.collections.get(f"ClosetAsset_{suffix}")
        if col:
            col.hide_render = not vis
            col.hide_viewport = not vis

    # Option 11 custom Study Single Window Daybed + Guest Room Two Twin Beds (Option 10 stays untouched!)
    c_sday = bpy.data.collections.get("Opt11_StudyDaybed")
    if c_sday:
        hide_sd = (style != "italian")
        c_sday.hide_render = hide_sd
        c_sday.hide_viewport = hide_sd
    c_twin = bpy.data.collections.get("Opt11_Bed2TwinBeds")
    if c_twin:
        hide_tw = (style != "italian") or has_boutique
        c_twin.hide_render = hide_tw
        c_twin.hide_viewport = hide_tw
    # When Option 11 shows Twin Beds in Bed 2, hide the single 5ft guest bed anchor inside ClosetAsset_Bed2Guest!
    c_b2g = bpy.data.collections.get("ClosetAsset_Bed2Guest")
    if c_b2g:
        hide_5ft = (style == "italian") and (not has_boutique)
        for obj in list(c_b2g.objects):
            if obj.name.startswith("Anchor_bed2_guestbed_hq"):
                set_subtree_hidden(obj, hide_5ft)

    # Position physical Cycles camera 1:1 with Three.js camera + Architectural Tilt-Shift Vertical Correction!
    cam_info = job.get("camera", {})
    pos = pt(*cam_info.get("pos", [0.85, 1.35, 10.65]))
    tgt = pt(*cam_info.get("target", [3.2, 0.72, 9.55]))
    fov_deg = float(cam_info.get("fov", 55.0))
    fov_rad = math.radians(max(20.0, min(95.0, fov_deg)))

    cam_obj = scene.camera
    cam_obj.location = pos
    direction = tgt - pos
    dist = max(0.3, direction.length)
    horiz = math.hypot(direction.x, direction.y)
    pitch = math.atan2(direction.z, max(1e-4, horiz))

    cam_obj.data.sensor_fit = "VERTICAL"
    cam_obj.data.angle_y = fov_rad
    # For normal architectural eye-level shots (|pitch| < 22°), apply true Architectural Tilt-Shift so all walls stay 100% plumb vertical!
    if abs(pitch) < math.radians(22.0) and horiz > 0.25:
        horiz_dir = Vector((direction.x, direction.y, 0.0))
        cam_obj.rotation_euler = horiz_dir.to_track_quat("-Z", "Y").to_euler()
        # Shift lens vertically to match the user's exact look elevation without tipping vertical lines!
        cam_obj.data.shift_y = max(-0.32, min(0.32, math.tan(pitch) / (2.0 * math.tan(fov_rad * 0.5))))
    else:
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam_obj.data.shift_y = 0.0

    cam_obj.data.dof.use_dof = True
    cam_obj.data.dof.focus_distance = dist
    cam_obj.data.dof.aperture_fstop = 6.3

    # Configure resolution & samples
    scene.render.resolution_x = min(2560, max(640, int(job.get("width", 1440))))
    scene.render.resolution_y = min(1600, max(400, int(job.get("height", 900))))
    scene.render.resolution_percentage = 100
    scene.cycles.samples = min(512, max(32, int(job.get("samples", 96))))
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(out_path)

    bpy.ops.render.render(write_still=True)
    print(f"RENDER4070_OK:{out_path}", flush=True)


if __name__ == "__main__":
    main()
