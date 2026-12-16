import bpy, os, math, sys, time

# 立體 360 環景：左右眼各算一張 equirect。頭盔只負責顯示，不負責運算，
# 所以 Quest 1 的 GPU 不再是瓶頸，畫質上限由 Cycles 決定。
# 用法: blender -b -P render_stereo360_4070.py -- [room ...]   不給房間就全部算
ARGS = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []

WORK_DIR = r"C:\antigravity\bake_21f_a3"
IN_GLB = os.path.join(WORK_DIR, "option8-stereo.glb")
PANO_JPG = os.path.join(WORK_DIR, "real_21f_360.jpg")
OUT_DIR = os.path.join(WORK_DIR, "tour_stereo8")
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# 1. Configure Cycles + OptiX RTX 4070 GPU + Intel OIDN Denoiser + AgX Filmic Tone Mapping!
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX' and '4070' in d.name
assert any(d.use for d in prefs.devices)
scene.cycles.device = 'GPU'
scene.cycles.samples = 96
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.006
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
scene.cycles.max_bounces = 10
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 6
scene.cycles.transparent_max_bounces = 6
scene.cycles.sample_clamp_indirect = 5.0

scene.render.resolution_x = 6144
scene.render.resolution_y = 3072
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 95
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'
scene.view_settings.exposure = 0.25

# 2. Import Full Textured Scene GLB
bpy.ops.import_scene.gltf(filepath=IN_GLB)
all_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
print(f"Imported {len(all_meshes)} meshes for 4K Cycles 360 Tour")

# Upgrade physical shaders for true Path-Traced reflections (Glass, Mirrors, Marble, Wood, Emissives!)
arch_glass_mat = bpy.data.materials.new("Cycles_ArchGlass")
arch_glass_mat.use_nodes = True
gn = arch_glass_mat.node_tree.nodes; gl = arch_glass_mat.node_tree.links
gn.clear()
lp = gn.new("ShaderNodeLightPath")
transp = gn.new("ShaderNodeBsdfTransparent")
transp.inputs["Color"].default_value = (0.96, 0.99, 1.0, 1.0)
glossy = gn.new("ShaderNodeBsdfGlossy")
glossy.inputs["Color"].default_value = (0.95, 0.98, 1.0, 1.0)
glossy.inputs["Roughness"].default_value = 0.02
fresnel = gn.new("ShaderNodeFresnel")
fresnel.inputs["IOR"].default_value = 1.45
mix1 = gn.new("ShaderNodeMixShader")
gl.new(fresnel.outputs["Fac"], mix1.inputs["Fac"])
gl.new(transp.outputs["BSDF"], mix1.inputs[1])
gl.new(glossy.outputs["BSDF"], mix1.inputs[2])
mix_sh = gn.new("ShaderNodeMixShader")
gl.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
gl.new(mix1.outputs["Shader"], mix_sh.inputs[1])
gl.new(transp.outputs["BSDF"], mix_sh.inputs[2])
gout = gn.new("ShaderNodeOutputMaterial")
gl.new(mix_sh.outputs["Shader"], gout.inputs["Surface"])

mirror_mat = bpy.data.materials.new("Cycles_TrueMirror")
mirror_mat.use_nodes = True
mb = mirror_mat.node_tree.nodes.get("Principled BSDF")
mb.inputs["Base Color"].default_value = (0.95, 0.96, 0.98, 1.0)
mb.inputs["Metallic"].default_value = 1.0
mb.inputs["Roughness"].default_value = 0.015

emissive_mat = bpy.data.materials.new("Cycles_WarmLED")
emissive_mat.use_nodes = True
en = emissive_mat.node_tree.nodes; el = emissive_mat.node_tree.links
en.clear()
em = en.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1.0, 0.89, 0.72, 1.0)
em.inputs["Strength"].default_value = 3.8
eout = en.new("ShaderNodeOutputMaterial")
el.new(em.outputs["Emission"], eout.inputs["Surface"])

for o in all_meshes:
    if o.name.startswith("GLASS_"):
        o.data.materials.clear()
        o.data.materials.append(arch_glass_mat)
    elif o.name.startswith("MIRROR_"):
        o.data.materials.clear()
        o.data.materials.append(mirror_mat)
    elif o.name.startswith("EMISSIVE_"):
        o.data.materials.clear()
        o.data.materials.append(emissive_mat)

# Enhance floor & marble clearcoat reflections for photorealistic sheen
for mat in bpy.data.materials:
    if not mat.use_nodes: continue
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if not bsdf: continue
    mn = mat.name.lower()
    if "livingfloor" in mn or "woodfloor" in mn:
        bsdf.inputs["Roughness"].default_value = 0.32
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.35
        if "Coat Roughness" in bsdf.inputs: bsdf.inputs["Coat Roughness"].default_value = 0.18
    elif "marble" in mn or "counter" in mn:
        bsdf.inputs["Roughness"].default_value = 0.14
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.75
        if "Coat Roughness" in bsdf.inputs: bsdf.inputs["Coat Roughness"].default_value = 0.08

# 3. Real 21F 4K 360° Drone Panorama World (EXACT compass alignment to Three.js!)
world = bpy.data.worlds.new("World21F")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 1.65
wout = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs["Background"], wout.inputs["Surface"])
if os.path.exists(PANO_JPG):
    env_tex = wn.new("ShaderNodeTexEnvironment")
    env_tex.image = bpy.data.images.load(PANO_JPG)
    mapping = wn.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0, 0, (0.48 - 0.25) * math.pi * 2)
    tc = wn.new("ShaderNodeTexCoord")
    wl.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    wl.new(mapping.outputs["Vector"], env_tex.inputs["Vector"])
    wl.new(env_tex.outputs["Color"], bg.inputs["Color"])

# 4. Physical Tainan Sunlight + Boutique Architectural Interior Area Lights
sun_data = bpy.data.lights.new("TainanSun", type='SUN')
sun_data.energy = 4.6
sun_data.color = (1.0, 0.95, 0.87)
sun_data.angle = math.radians(2.5)
sun_obj = bpy.data.objects.new("TainanSun", sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(52), math.radians(-18), math.radians(165))

def add_area_light(name, tx, ty, tz, energy, sx, sy, color=(1.0, 0.93, 0.84)):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
    ld.energy = energy; ld.color = color; ld.spread = math.radians(125)
    lo = bpy.data.objects.new(name, ld)
    lo.location = (tx, -tz, ty)
    scene.collection.objects.link(lo)

add_area_light("L_Living",    2.1, 2.82,  9.5, 62, 2.2, 2.8)
add_area_light("L_Dining",    2.1, 2.82,  4.8, 58, 1.8, 2.4)
add_area_light("L_Entry",     1.6, 2.82,  1.5, 36, 1.4, 1.6)
add_area_light("L_Kitchen",   4.2, 2.82,  1.4, 52, 2.0, 1.4, (1.0, 0.96, 0.92))
add_area_light("L_Corridor",  5.7, 2.82,  7.2, 34, 2.2, 0.8)
add_area_light("L_Master",    8.8, 2.82,  9.6, 58, 2.2, 2.8)
add_area_light("L_MasterFoy", 9.0, 2.82,  7.3, 32, 1.8, 1.0)
add_area_light("L_Bed1",      5.7, 2.82, 10.0, 48, 2.0, 2.4)
add_area_light("L_Bed2",      7.7, 2.82,  5.2, 44, 2.0, 1.8)
add_area_light("L_MBath",    11.3, 2.82, 10.2, 44, 1.1, 2.4, (1.0, 0.97, 0.93))
add_area_light("L_GBath",     5.3, 2.82,  5.3, 36, 1.1, 1.8, (1.0, 0.97, 0.93))

# Warm flickering campfire fill light right in front of Sony 80" OLED TV!
fire_d = bpy.data.lights.new("FireGlow", type='POINT')
fire_d.energy = 18; fire_d.color = (1.0, 0.48, 0.14); fire_d.shadow_soft_size = 0.35
fire_o = bpy.data.objects.new("FireGlow", fire_d)
fire_o.location = (0.55, -9.5, 1.32)
scene.collection.objects.link(fire_o)

# 5. Panoramic 360° Equirectangular Camera
cam_data = bpy.data.cameras.new("Pano360Cam")
cam_data.type = 'PANO'
cam_data.panorama_type = 'EQUIRECTANGULAR'
cam_obj = bpy.data.objects.new("Pano360Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
# Point camera South (-Y in Blender -> rot_x=90deg, rot_z=180deg) so center of 360 image = South!
cam_obj.rotation_euler = (math.radians(90), 0, math.radians(180))

# 球面立體：equirect 的左右眼視差必須隨視角繞行，單純把兩台相機平移會在側面崩掉。
# 天頂與天底附近視差會發散，用 pole merge 在 60~75 度間收斂回單眼避免撕裂。
cam_data.stereo.use_spherical_stereo = True
cam_data.stereo.interocular_distance = 0.064
cam_data.stereo.use_pole_merge = True
cam_data.stereo.pole_merge_angle_from = math.radians(60)
cam_data.stereo.pole_merge_angle_to = math.radians(75)

scene.render.use_multiview = True
scene.render.views_format = 'STEREO_3D'
scene.render.image_settings.views_format = 'INDIVIDUAL'
scene.render.views["left"].file_suffix = "_L"
scene.render.views["right"].file_suffix = "_R"

ROOMS = [
 ("entry_a", (1.51, 1.62, 1.68)),
 ("entry_b", (1.53, 1.62, 1.96)),
 ("dining_a", (2.12, 1.62, 4.11)),
 ("dining_b", (2.12, 1.62, 4.39)),
 ("living_a", (2.06, 1.62, 7.84)),
 ("living_b", (2.06, 1.62, 8.12)),
 ("kitchen", (3.67, 1.62, 1.86)),
 ("balcony", (1.61, 1.62, 12.57)),
 ("workroom", (5.37, 1.62, 8.91)),
 ("bedroom", (6.78, 1.62, 5.66)),
 ("master", (8.22, 1.62, 7.84)),
 ("masterbath", (10.54, 1.62, 9.36)),
 ("guestbath", (5.48, 1.62, 5.85)),
]

unknown_rooms = set(ARGS) - {name for name, _ in ROOMS}
if unknown_rooms:
    raise ValueError(f"Unknown viewpoints: {sorted(unknown_rooms)}")
todo = [r for r in ROOMS if not ARGS or r[0] in ARGS]
print(f"Stereo queue: {[r[0] for r in todo]} @ {scene.render.resolution_x}x{scene.render.resolution_y}/eye, {scene.cycles.samples} samples", flush=True)
for name, (tx, ty, tz) in todo:
    cam_obj.location = (tx, -tz, ty)
    scene.render.filepath = os.path.join(OUT_DIR, f"stereo_{name}")
    t0 = time.time()
    print(f"Rendering STEREO 360: {name} at ({tx}, {ty}, {tz})...", flush=True)
    bpy.ops.render.render(write_still=True)
    for eye in ("_L", "_R"):
        p = os.path.join(OUT_DIR, f"stereo_{name}{eye}.jpg")
        print(f"  -> {p} ({os.path.getsize(p) if os.path.exists(p) else 'MISSING'})", flush=True)
    print(f"  {name} done in {time.time()-t0:.0f}s", flush=True)
print("ALL DONE", flush=True)
