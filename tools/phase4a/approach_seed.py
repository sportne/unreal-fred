"""PV03. Seed once in Blender 5.2 with -- --seed. Edit Approach.blend thereafter.

CG04 from the undated Apartment List 900 Caroline view and 8 June 2026 ARB
packet (capture unknown). Local visual reference only, rights unverified.
All geometry and grain are original. No source pixels or tactile relief.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from approach import DEPTH, MESH, WIDTH, layout

LIB = layout.ROOT / 'Art/Library/Streetscape'
FILE = LIB / 'Approach.blend'
PNG = LIB / 'T_Fred_ApproachBuff.png'


def grain(path):
    n = 512
    rng = np.random.default_rng(40003)
    y, x = np.mgrid[0:n, 0:n]

    def noise(step):
        a = rng.standard_normal((n//step+1, n//step+1))
        i, j = y//step, x//step
        u, v = x%step/step, y%step/step
        return ((1-v)*((1-u)*a[i,j]+u*a[i,j+1]) + v*((1-u)*a[i+1,j]+u*a[i+1,j+1]))

    # Ochre matrix with fine pale grit, a few darker grains and weathered edges.
    edge = np.minimum.reduce([x, y, n-1-x, n-1-y])
    grit = noise(2)
    tone = 4*noise(64) + 5*noise(8) + 7*grit + 9*noise(1)
    tone += 24*(grit>1.35) - 33*(grit < -1.45) - 43*np.exp(-edge/3.8)
    rgb = (tone[...,None]+[188, 155, 106]).clip(0,255)/255
    rgba = np.ones((n,n,4), dtype='f')
    rgba[:,:,:3] = rgb
    image = bpy.data.images.new('Buff', width=n, height=n, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.file_format = 'PNG'
    image.filepath_raw = str(path)
    image.save()
    bpy.data.images.remove(image)


def seed():
    if FILE.exists() or PNG.exists():
        raise FileExistsError('Preserving the authored approach and finish')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'PV03 | Buff crossing approach'
    scene.unit_settings.system = 'METRIC'
    grain(PNG)
    mat = bpy.data.materials.new('M_Fred_ApproachBuff')
    mat['fred_texture'] = PNG.relative_to(layout.ROOT).as_posix()
    mat.diffuse_color = (.50, .33, .145, 1)
    graph = mat.node_tree
    shader = graph.nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = .87
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.location = (-480, 220)
    tex.image = bpy.data.images.load(str(PNG))
    tex.image.filepath = '//' + PNG.name
    graph.links.new(tex.outputs['Color'], shader.inputs['Base Color'])

    # Single planar field with a narrow turned edge that intersects the
    # underlying concrete. The centre of the field is the placement pivot.
    xyz = [(x*(DEPTH/2-d), y*(WIDTH/2-d), z) for d,z in ((.003, 0), (0, -.004))
           for x,y in [(-1,-1), (1,-1), (1,1), (-1,1)]]
    faces = [(0,1,2,3)] + [(i, i+4, (i+1)%4+4, (i+1)%4) for i in range(4)]
    mesh = bpy.data.meshes.new(MESH)
    mesh.from_pydata(xyz, [], faces)
    mesh.update()
    assert not mesh.validate()
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name='Buff')
    for loop in mesh.loops:
        x, y, z = xyz[loop.vertex_index]
        # Match the edge of the top field to a whole texel.
        margin = 3/512 if not z else 0
        uv.uv[loop.index].vector = (1-margin if x>0 else margin, 1-margin if y>0 else margin)
    obj = bpy.data.objects.new(MESH, mesh)
    scene.collection.objects.link(obj)
    obj['fred_collision'] = 'none'
    obj['source'] = 'CG04 | Original procedural grain. Geometry and finish estimated.'
    obj.asset_mark()
    obj.asset_data.description = 'PV03 | X across ramp, Y along curb. Centre field 2 mm above grade.'
    obj.asset_data.author = 'Fredericksburg'
    for tag in ('PV03', 'Streetscape', 'Paving'):
        obj.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((1, .2, -1.65)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 1.45
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), relative_remap=False, compress=True)


if __name__ == '__main__' and '--seed' in sys.argv:
    seed()
