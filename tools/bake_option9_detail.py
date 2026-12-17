"""Bake option 9's interactive furniture atlas with Cycles on the RTX 4070."""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
BACKEND = 'CUDA' if 'cuda' in ARGS else 'OPTIX'
SIZE = 2048 if 'preview' in ARGS else 4096
SUFFIX = '-preview' if 'preview' in ARGS else ''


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
    scene.cycles.samples = 24
    scene.render.bake.target = 'IMAGE_TEXTURES'
    scene.render.bake.margin = 3
    scene.render.bake.margin_type = 'EXTEND'
    return scene


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = configure()
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'option9-detail-source.glb'))
    meshes = [obj for obj in scene.objects if obj.type == 'MESH' and obj.name.startswith('A9_')]
    if not meshes:
        raise RuntimeError('No option 9 furniture was exported')
    transforms = {}
    image = bpy.data.images.new('Option9 ambient occlusion', width=SIZE, height=SIZE, alpha=False)
    image.colorspace_settings.name = 'Non-Color'
    material = bpy.data.materials.new('AO source')
    material.use_nodes = True
    tree = material.node_tree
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
    print('Baking', len(meshes), 'furniture components into a', SIZE, 'atlas', flush=True)
    bpy.ops.object.bake(type='EMIT')
    image.filepath_raw = str(ROOT / f'option9-ao{SUFFIX}.png')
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
    bpy.ops.export_scene.gltf(filepath=str(ROOT / f'option9-detail{SUFFIX}.glb'), use_selection=True,
                              export_texcoords=True, export_normals=True)
    print('Finished option 9 furniture baking', flush=True)


if __name__ == '__main__':
    bake()
