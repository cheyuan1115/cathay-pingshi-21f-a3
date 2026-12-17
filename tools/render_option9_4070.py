"""Render option 9's room and furniture views using Blender Cycles and OptiX."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
SCALE = .9477

# X and Z refer to the drawing axes. The second coordinate is eye height.
VIEWS = {
    "open": [
        ("overview", (.40, 1.58, 7.06), (4.90, 1.35, 7.25), 20),
        ("bar", (1.32, 1.72, 7.17), (4.12, .99, 6.02), 28),
        ("study", (3.08, 1.57, 8.00), (5.72, 1.37, 10.49), 23),
    ],
    "guest": [
        ("guest", (4.79, 1.62, 8.52), (5.60, 1.10, 11.20), 21),
        ("dining", (1.23, 1.57, 8.01), (3.86, 1.02, 10.77), 24),
        ("table", (1.13, 1.60, 7.20), (3.53, .99, 5.91), 24),
    ],
}


def point(x, y, z):
    return Vector((x * SCALE, -z * SCALE, y))


def material_details():
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        tree = material.node_tree
        nodes, links = tree.nodes, tree.links
        bsdf = next((node for node in nodes if node.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            continue
        name = material.name.lower()
        if name.startswith(('option9 oak', 'oak6')):
            nor = ROOT / 'pbr_tex' / 'oak_veneer_01' / 'nor_gl.jpg'
            if not nor.exists():
                continue
            tex = nodes.new('ShaderNodeTexImage')
            tex.image = bpy.data.images.load(str(nor), check_existing=True)
            tex.image.colorspace_settings.name = 'Non-Color'
            normal = nodes.new('ShaderNodeNormalMap')
            normal.inputs['Strength'].default_value = .23
            links.new(tex.outputs['Color'], normal.inputs['Color'])
            links.new(normal.outputs['Normal'], bsdf.inputs['Normal'])
            bsdf.inputs['Roughness'].default_value = .52
            bsdf.inputs['Coat Weight'].default_value = .11
        elif name.startswith(('option9 mineral', 'stone6', 'option9 linen', 'option9 ceramic')):
            linen = name.startswith('option9 linen')
            ceramic = name.startswith('option9 ceramic')
            coord = nodes.new('ShaderNodeTexCoord')
            noise = nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value = 260 if linen else 180
            noise.inputs['Detail'].default_value = 2
            bump = nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value = .19 if linen else .12
            bump.inputs['Distance'].default_value = .002 if linen else .0008
            links.new(coord.outputs['Object'], noise.inputs['Vector'])
            links.new(noise.outputs['Fac'], bump.inputs['Height'])
            links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
            if linen:
                bsdf.inputs['Sheen Weight'].default_value = .30
                bsdf.inputs['Sheen Roughness'].default_value = .57
            elif ceramic:
                bsdf.inputs['Coat Weight'].default_value = .16
                bsdf.inputs['Coat Roughness'].default_value = .32
        elif name.startswith('option9 brushed'):
            anisotropic = bsdf.inputs.get('Anisotropic IOR Level') or bsdf.inputs.get('Anisotropic')
            if anisotropic is not None:
                anisotropic.default_value = .38


def area_light(name, at, target, power, size, color=(1., .96, .91)):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.shape, light.size, light.color = power, 'DISK', size, color
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = point(*at)
    obj.rotation_euler = (point(*target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def setup(layout, preview):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX' and '4070' in device.name
        if device.use:
            print('Cycles OptiX device:', device.name, flush=True)
    if not any(device.use for device in prefs.devices):
        raise RuntimeError('The RTX 4070 OptiX device is unavailable')
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 32 if preview else 320
    scene.cycles.adaptive_threshold = .038 if preview else .008
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 9
    scene.cycles.sample_clamp_indirect = 4.0
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = .32
    scene.render.resolution_x, scene.render.resolution_y = (1152, 720) if preview else (3840, 2400)
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94

    bpy.ops.import_scene.gltf(filepath=str(ROOT / f'option9-{layout}.glb'))
    material_details()
    glass = bpy.data.materials.new('Clear architectural glass')
    glass.use_nodes = True
    tree = glass.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    clear = tree.nodes.new('ShaderNodeBsdfTransparent')
    reflection = tree.nodes.new('ShaderNodeBsdfGlossy')
    reflection.inputs['Roughness'].default_value = .033
    fresnel = tree.nodes.new('ShaderNodeFresnel')
    fresnel.inputs['IOR'].default_value = 1.43
    mix = tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(fresnel.outputs['Fac'], mix.inputs[0])
    tree.links.new(clear.outputs[0], mix.inputs[1])
    tree.links.new(reflection.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], output.inputs['Surface'])
    for obj in bpy.data.objects:
        if obj.type == 'MESH' and obj.name.startswith('GLASS_'):
            obj.data.materials.clear()
            obj.data.materials.append(glass)
    studio_world = bpy.data.worlds.new('Warm daylight')
    scene.world = studio_world
    studio_world.use_nodes = True
    nodes = studio_world.node_tree.nodes
    background = nodes.get('Background')
    panorama = ROOT / 'real_21f_360.jpg'
    if panorama.exists():
        env = nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(str(panorama), check_existing=True)
        studio_world.node_tree.links.new(env.outputs['Color'], background.inputs['Color'])
    else:
        background.inputs['Color'].default_value = (.86, .91, 1., 1.)
    background.inputs['Strength'].default_value = .43

    area_light('Living window bounce', (2.77, 2.26, 11.79), (2.10, .54, 8.70), 360, 3.30, (.92, .95, 1.))
    area_light('Study window bounce', (5.72, 2.20, 11.91), (5.25, .62, 9.45), 120, 1.60, (.94, .97, 1.))
    area_light('Bar fill', (2.48, 2.88, 5.37), (4.23, .89, 5.75), 105, 1.67)
    area_light('Kitchen fill', (3.66, 2.85, 2.75), (4.77, .64, 3.00), 70, 1.25)
    area_light('Study ceiling bounce', (5.32, 2.97, 9.59), (5.73, .56, 10.45), 58, 1.30)
    area_light('Corridor fill', (5.17, 2.91, 7.81), (5.75, .20, 7.72), 23, .7)
    camera = bpy.data.objects.new('Option 9 camera', bpy.data.cameras.new('Option 9 camera'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    return scene


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    layout = args[0]
    preview = 'preview' in args
    scene = setup(layout, preview)
    output = ROOT / ('option9-preview' if preview else 'option9-4k')
    output.mkdir(exist_ok=True)
    for name, origin, target, lens in VIEWS[layout]:
        scene.camera.location = point(*origin)
        scene.camera.rotation_euler = (point(*target) - scene.camera.location).to_track_quat('-Z', 'Y').to_euler()
        scene.camera.data.lens = lens
        scene.render.filepath = str(output / f'{name}.jpg')
        print('Rendering option 9:', name, flush=True)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
