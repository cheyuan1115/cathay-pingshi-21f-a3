"""Fast on-demand RTX 4070 Cycles AgX renderer invoked by tools/serve_local.py (/api/render4070)."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SLOT_MAP = {
    "sofa":   {"eave": "sofa_audo_eave", "lune": "sofa_fritz_lune", "fly": "sofa_tradition_fly"},
    "table":  {"epic": "table_gubi_epic", "pk61": "table_fritz_pk61", "plinth": "table_audo_plinth"},
    "lounge": {"petra": "lounge_little_petra", "pk22": "lounge_fritz_pk22"},
    "desk":   {"private": "desk_gubi_private", "ch110": "desk_ch110"},
    "chair":  {"harbour": "chair_audo_harbour", "series7": "chair_fritz_series7"},
}


def pt(tx, ty, tz):
    return Vector((tx, -tz, ty))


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
    active_furn_cols = set()
    for slot, key in furn.items():
        stem = SLOT_MAP.get(slot, {}).get(key)
        if stem:
            active_furn_cols.add(f"Furn_{stem}")

    # Toggle exact room & 5 furniture collections
    for col in bpy.data.collections:
        if col.name.startswith("Room_"):
            hide = (col.name != f"Room_{style}")
            col.hide_render = hide
            col.hide_viewport = hide
        elif col.name.startswith("Furn_"):
            hide = (col.name not in active_furn_cols)
            col.hide_render = hide
            col.hide_viewport = hide

    # Position physical Cycles camera 1:1 with Three.js camera (pos, target, vertical FOV)!
    cam_info = job.get("camera", {})
    pos = pt(*cam_info.get("pos", [0.85, 1.35, 10.65]))
    tgt = pt(*cam_info.get("target", [3.2, 0.72, 9.55]))
    fov_deg = float(cam_info.get("fov", 55.0))

    cam_obj = scene.camera
    cam_obj.location = pos
    direction = tgt - pos
    dist = max(0.3, direction.length)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.sensor_fit = "VERTICAL"
    cam_obj.data.angle_y = math.radians(max(20.0, min(95.0, fov_deg)))
    cam_obj.data.dof.use_dof = True
    cam_obj.data.dof.focus_distance = dist
    cam_obj.data.dof.aperture_fstop = 5.6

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
