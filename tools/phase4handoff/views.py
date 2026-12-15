"""Reread exported meshes in fresh Blender scenes to inspect the actual triangle transfer."""
from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import WORK, object_in, read
from crossing import RUN as CROSSING

CAMERAS = {
    'W1': ((-1499.65427,201.51888,35.62422), (-1500.8495,199.1395,35.981), 42),
    'W2': ((-1497.28102,266.44651,31.23319), (-1499.303,264.714,31.731), 42),
    'edge': ((-1422,244,84), (-1507,181,41), 42),
    'river': ((-1600,1410,295), (-1260,1750,15), 29),
}


def render(stage, cameras, run=WORK):
    data = read(run/'export'/f'{stage}.json')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.render.resolution_x = 864
    scene.render.resolution_y = 486
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new('Sky')
    scene.world.color = (.42, .54, .75)
    if run == CROSSING:
        scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.60, .74, .95, 1)
    light = bpy.data.lights.new('Sun', 'SUN')
    light.energy = 4.0
    light.angle = .05
    sun = object_in(scene.collection, 'Sun', light)
    sun.rotation_euler = Vector((-1,-1.35,-1.1)).to_track_quat('-Z','Y').to_euler()
    scene.camera = object_in(scene.collection, 'Inspection', bpy.data.cameras.new('Camera'))
    scene.camera.data.clip_end = 3500
    mats = {}
    for name, (r,g,b,rough,metal) in data['materials'].items():
        mat = bpy.data.materials.new(name)
        shader = mat.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = (r,g,b,1)
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        mats[name] = mat
    meshes = {}
    for m in data['meshes']:
        if not m['visible']:
            continue
        mesh = bpy.data.meshes.new(m['name'])
        mesh.from_pydata(m['vertices'], [], m['faces'])
        mesh.update()
        for mat in m['materials']:
            mesh.materials.append(mats[mat])
        for face, idx in zip(mesh.polygons, m['slots'], strict=True):
            face.material_index = idx
        meshes[m['name']] = mesh
    for i in data['instances']:
        if i['mesh'] in meshes:
            obj = object_in(scene.collection, i['name'], meshes[i['mesh']])
            obj.location = i['position']
            obj.rotation_euler.z = math.radians(i['yaw'])
    for key in cameras:
        if key == 'alternate':
            sun.rotation_euler = Vector((-1,.32,-.7)).to_track_quat('-Z','Y').to_euler()
        eye, target, lens = CAMERAS['W1' if key == 'alternate' else key]
        scene.camera.location = eye
        scene.camera.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        scene.camera.data.lens = lens
        scene.render.filepath = str(run/'renders'/f'{key}_{stage}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__' and '--crossing' in sys.argv:
    views = read(CROSSING/'probes.json')['views']
    views['piers'] = dict(eye=[-2125.6,-912.0,37.9], target=[-2122.4,-895.8,38.0], fov=72)
    for key, camera in views.items():
        CAMERAS[key] = (camera['eye'], camera['target'], 18/math.tan(math.radians(camera['fov']/2)))
    render('base', ['piers'] if '--piers-only' in sys.argv else views, CROSSING)
elif __name__ == '__main__':
    render('base', ['W1', 'W2', 'edge'])
    render('shared', ['W1', 'W2'])
    render('variant', ['W1', 'W2', 'edge', 'river'])
    render('shared2', ['W1', 'W2'])
    render('finish', ['W1', 'W2', 'alternate'])
