"""Seed N01 once. Do not run to change text. See signs.md."""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signs import LIB, PLATES, PNG, ROOT, SIDE

FILE = LIB / 'StreetNames.blend'


def finish():
    mat = bpy.data.materials.new('M_Fred_StreetNames')
    mat.use_nodes = True
    mat['fred_texture'] = PNG.relative_to(ROOT).as_posix()
    mat.diffuse_color = (.18, .04, .01, 1)
    graph = mat.node_tree
    shader = graph.nodes.get('Principled BSDF')
    shader.inputs['Metallic'].default_value = .045
    shader.inputs['Roughness'].default_value = .395
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.location = (-610, 250)
    tex.image = bpy.data.images.load(str(PNG))
    tex.image.filepath = '//' + PNG.name
    graph.nodes.active = tex
    graph.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    return mat


def plate(key, at, mat):
    rect, w, h = PLATES[key]
    overhead = key.endswith('Overhead')
    radius = .029 if overhead else .006
    center = -.136 if key == 'District' else 0
    xyz, faces = [], []
    # Rounded corners with a narrow break at both faces of the bare metal edge.
    for depth, inset in [(-.003, .00085), (-.00215, 0), (.00215, 0), (.003, .00085)]:
        start = len(xyz)
        for quadrant, (sx, sz) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
            for step in range(5):
                angle = pi/2 * (quadrant + step/4)
                x = sx*(w/2-radius) + (radius-inset)*cos(angle)
                z = sz*(h/2-radius) + (radius-inset)*sin(angle)
                xyz.append((x, depth, z+center))
        n = len(xyz)-start
        if start:
            for i in range(n):
                a, b = start+i, start+(i+1)%n
                faces.append((a-n, a, b, b-n))
    faces.extend([tuple(range(n)), tuple(reversed(range(start, start+n)))])
    mesh = bpy.data.meshes.new('SM_Fred_Street' + key)
    mesh.from_pydata(xyz, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name='StreetNames')
    x0, y0, width, height = rect
    for poly in mesh.polygons:
        for j, idx in enumerate(poly.loop_indices):
            if poly.index < len(faces)-2:
                u = .89 + .01 * (j in (1, 2))
                v = .49 + .01 * (j in (2, 3))
            else:
                x, y, z = xyz[mesh.loops[idx].vertex_index]
                # Read left to right walking either way.
                u = (x0 + width*(.5 + (x if y < 0 else -x)/w)) / SIDE
                v = 1 - (y0 + height*(.5 - (z-center)/h)) / SIDE
            uv.data[idx].uv = u, v
    ob = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    for sign, side in [(-1, 'Left end'), (1, 'Right end')]:
        indices = [i for i, (x,y,z) in enumerate(xyz) if sign*x > 0]
        ob.vertex_groups.new(name=side).add(indices, 1, 'REPLACE')
    ob['fred_collision'] = 'none'
    ob['legend_slot'] = key.removesuffix('Overhead')
    ob['artwork'] = 'tools/phase4a/signs.json'
    ob.asset_mark()
    ob.asset_data.description = ('Separate rider with main blade pivot' if key == 'District'
                                 else 'Double-sided street name • center attachment')
    ob.asset_data.author = 'Fredericksburg'
    for tag in ['Streetscape', 'N01', 'Signs', 'Overhead' if overhead else 'Local']:
        ob.asset_data.tags.new(tag)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    material = finish()
    for key, x, z in [('William', -.54, 1.16), ('District', -.54, 1.16),
                      ('Caroline', .55, 1.16), ('George', -.54, .81),
                      ('PrincessAnne', .55, .81), ('WilliamOverhead', 0, .36),
                      ('PrincessAnneOverhead', 0, -.19)]:
        plate(key, (x, 0, z), material)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (0, 0, .42)
            view.region_3d.view_distance = 3.35
            view.region_3d.view_rotation = Vector((0, 1, 0)).to_track_quat('-Z', 'Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False


if __name__ == '__main__':
    if '--seed' not in sys.argv or not bpy.app.background:
        raise SystemExit('Seed only in background mode with -- --seed')
    if FILE.exists():
        raise FileExistsError(f'Preserving {FILE}')
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True, relative_remap=False)
