"""Bake option 9's interactive furniture atlas with Cycles on the RTX 4070."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
BACKEND = 'CUDA' if 'cuda' in ARGS else 'OPTIX'
SIZE = 2048 if 'preview' in ARGS else 4096
SUFFIX = '-preview' if 'preview' in ARGS else ''
ZONE = next((zone for zone in ('architecture', 'furniture') if zone in ARGS), None)


def configure():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = BACKEND
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == BACKEND and '4070' in device.name
        if device.use:
            print('Baking option 9 on', device.name, flush=True)
    if not any(device.use for device in prefs.devices):
        raise RuntimeError(f'The RTX 4070 {BACKEND} device is unavailable')
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 64 if ZONE else 24
    scene.cycles.max_bounces = 7
    scene.cycles.diffuse_bounces = 5
    scene.render.bake.target = 'IMAGE_TEXTURES'
    scene.render.bake.margin = 3
    scene.render.bake.margin_type = 'EXTEND'
    return scene


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def light_room(scene):
    world = bpy.data.worlds.new('Option nine daylight')
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (.81, .89, 1.0, 1.0)
    background.inputs['Strength'].default_value = .35

    def point(x, y, z):
        return Vector((x*.9477, -z*.9477, y))

    def area(name, at, target, energy, size, color):
        light = bpy.data.lights.new(name, 'AREA')
        light.energy, light.shape, light.size, light.color = energy, 'DISK', size, color
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = point(*at)
        obj.rotation_euler = (point(*target)-obj.location).to_track_quat('-Z','Y').to_euler()

    room_lights = [
        ('Entry', (1.75,2.82,2.10), (1.95,.55,2.85), 67, 1.25),
        ('Kitchen', (4.24,2.88,2.50), (4.95,.65,2.29), 88, 1.65),
        ('Bar', (2.66,2.84,5.39), (4.12,.82,5.25), 100, 1.70),
        ('Guest bathroom', (5.45,2.86,5.11), (5.45,.60,5.11), 65, 1.25),
        ('Corridor', (5.11,2.84,7.82), (5.79,.52,7.81), 49, .95),
        ('Living', (2.40,2.86,9.15), (2.66,.60,9.46), 75, 1.9),
        ('Study', (5.43,2.81,9.75), (5.65,.71,10.10), 61, 1.50),
        ('Bedroom two', (8.59,2.86,5.91), (8.63,.62,5.95), 82, 1.75),
        ('Main bedroom', (8.74,2.86,9.95), (8.81,.60,10.13), 88, 1.75),
        ('Main bathroom', (11.17,2.86,9.50), (11.22,.58,9.48), 69, 1.45)
    ]
    for name,at,target,energy,size in room_lights:
        area(name,at,target,energy,size,(1.,.96,.90))
    area('Living window', (2.36,2.20,11.90), (2.24,.56,8.74), 170, 2.8, (.87,.94,1.))
    area('Study window', (5.59,2.20,11.89), (5.63,.64,9.26), 101, 1.65, (.89,.95,1.))


def bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = configure()
    stem = f'option9-room-{ZONE}' if ZONE else 'option9-detail'
    bpy.ops.import_scene.gltf(filepath=str(ROOT / f'{stem}-source.glb'))
    prefix = 'R9_' if ZONE else 'A9_'
    meshes = [obj for obj in scene.objects if obj.type == 'MESH' and obj.name.startswith(prefix)]
    if not meshes:
        raise RuntimeError('No option 9 furniture was exported')
    transforms = {}
    image = bpy.data.images.new('Option9 baked lighting', width=SIZE, height=SIZE, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    material = bpy.data.materials.new('AO source')
    material.use_nodes = True
    tree = material.node_tree
    if ZONE:
        light_room(scene)
        tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.78,.78,.78,1.)
    else:
        ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
        ao.samples = 12
        ao.inputs['Distance'].default_value = .36
        emission = tree.nodes.new('ShaderNodeEmission')
        tree.links.new(ao.outputs['AO'], emission.inputs['Color'])
        tree.links.new(emission.outputs['Emission'], tree.nodes.get('Material Output').inputs['Surface'])
    target = tree.nodes.new('ShaderNodeTexImage')
    target.image = image
    tree.nodes.active = target

    for index,obj in enumerate(meshes):
        # Moving assemblies receive self-shadowing without nearby static furniture.
        if obj.get('assembly', -1) >= 0:
            obj.location.x += 12 + obj['assembly'] * 4.5
        uv = obj.data.uv_layers
        uv[0].name = 'Appearance'
        uv.active = uv.new(name='Baked AO', do_init=False)
        uv.active.active_render = True
        part = obj.data.attributes.new('Option9 part', 'INT', 'FACE')
        part.data.foreach_set('value', [index]*len(obj.data.polygons))
        obj.data.materials.clear()
        obj.data.materials.append(material)
    bpy.context.view_layer.update()
    for obj in meshes:
        transforms[obj.name] = obj.matrix_world.copy()

    select(meshes)
    bpy.ops.object.join()
    combined = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.00001)
    bpy.ops.uv.smart_project(angle_limit=1.12, island_margin=.0008, area_weight=.05)
    bpy.ops.object.mode_set(mode='OBJECT')
    print('Baking', len(meshes), ZONE or 'furniture components', 'into a', SIZE, 'atlas', flush=True)
    if ZONE:
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT','INDIRECT'})
    else:
        bpy.ops.object.bake(type='EMIT')
    image_stem = stem if ZONE else 'option9-ao'
    image.filepath_raw = str(ROOT / f'{image_stem}{SUFFIX}.png')
    image.file_format = 'PNG'
    image.save()

    names = list(transforms)
    indices = [0]*len(combined.data.polygons)
    combined.data.attributes['Option9 part'].data.foreach_get('value', indices)
    combined.data.materials.clear()
    for name in names:
        combined.data.materials.append(bpy.data.materials.new(name))
    combined.data.polygons.foreach_set('material_index', indices)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='MATERIAL')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
    export_material = bpy.data.materials.new('Furniture detail')
    for obj in parts:
        material_index = obj.data.polygons[0].material_index
        name = obj.data.materials[material_index].name
        matrix = transforms[name]
        obj.data.transform(matrix.inverted() @ obj.matrix_world)
        obj.matrix_world = matrix
        obj.name = name
        obj.data.uv_layers['Appearance'].active_render = True
        obj.data.materials.clear()
        obj.data.materials.append(export_material)
    if len(parts) != len(transforms):
        raise RuntimeError(f'Expected {len(transforms)} baked meshes, got {len(parts)}')
    bpy.ops.export_scene.gltf(filepath=str(ROOT / f'{stem}{SUFFIX}.glb'), use_selection=True,
                              export_texcoords=True, export_normals=True)
    print('Finished option 9 furniture baking', flush=True)


if __name__ == '__main__':
    bake()
