"""Seed U03 once in Blender 5.2 with -- --seed. Preserve Lids.blend thereafter.

Local visual checks only. WC06 undated Crown Jewelers, W06/W07 owner view
received 12 Dec 2026, AG10 owner view received Dec 2026. Capture dates and
rights unknown. Original geometry and texture. Hidden tread and finish
details are interpretations. No source pixels, logos or inferred text.
"""
from math import cos, hypot, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lids
import lids_texture

ROOT = lids.layout.ROOT
LIB = ROOT/'Art/Library/Streetscape'
QA = ROOT/'Saved/phase4a3/lids'


def materials(image, filename):
    result = []
    for name, rough, metal in (('Cast', .61, .48), ('Oxide', .74, .23),
                               ('Patch', .9, 0), ('Plate', .57, .52)):
        mat = bpy.data.materials.new('M_Fred_Lid'+name)
        mat['fred_texture'] = filename
        graph = mat.node_tree
        shader = graph.nodes['Principled BSDF']
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        tex = graph.nodes.new('ShaderNodeTexImage')
        tex.location = (-480, 210)
        tex.image = image
        graph.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
        result.append(mat)
    return result


def asset(scene, index, kind, obs, palette):
    name = 'SM_Fred_Lid'+kind
    width, depth, diameter = lids.PROFILES[kind]
    small = diameter < width
    count = 48 if small else 64
    # Preserve the four corner rays all the way through the rectangular
    # plate. The circular loops use unit vectors along those same rays.
    rays = []
    for i in range(count):
        x, y = width*cos(tau*i/count), depth*sin(tau*i/count)
        rays.append((x/hypot(x,y), y/hypot(x,y)))
    verts, faces, slots = [(0,0,0)], [], []
    rings = {}

    def ring(label, radius, z_mm, slot=0, rect=False):
        start = len(verts)
        rings[label] = list(range(start, start+count))
        for i, (x,y) in enumerate(rays):
            if rect:
                # Rectangular runs share true corners, preventing short
                # chamfers across the outside corners of the brick patch.
                full = .5/max(abs(x)/width, abs(y)/depth)
                px, py = x*full, y*full
                px *= 1-2*radius/width
                py *= 1-2*radius/depth
            else:
                px, py = x*radius*diameter/2, y*radius*diameter/2
            verts.append((px, py, z_mm/1000))
            a, b = start+i, start+(i+1)%count
            faces.append((0, a, b) if start==1 else (a-count, a, b, b-count))
            slots.append(slot)

    # A turned edge meets the pavement below grade. Even the deepest
    # joint between cover and frame stays above the retained walking skin.
    ring('Field', .77, 0)
    ring('Wear rim', .798, .58)
    ring('Roll', .818, .36)
    ring('Lid bevel', .839, -1.05)
    ring('Joint', .869, -1.12)
    ring('Seat', .889, .24)
    ring('Frame', .965, .24)
    ring('Outer bevel', .985, -.35)
    if small:
        ring('Outer joint', 1, -.96)
        ring('Surround', .009, -.23, 1, True)
        ring('Turn', .003, -.64, 1, True)
        ring('Buried edge', 0, -4.4, 1, True)
    else:
        ring('Buried edge', 1, -4.4)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    assert not mesh.validate()
    mesh.materials.append(palette[1 if kind=='Apron' else 0])
    if small:
        mesh.materials.append(palette[2 if kind=='Patch' else 3])
    for p, slot in zip(mesh.polygons, slots, strict=True):
        p.material_index = slot
    uv = mesh.uv_layers.new(name='Casting')
    scale = .5/lids_texture.span(kind)
    for loop in mesh.loops:
        x, y, _ = verts[loop.vertex_index]
        uv.uv[loop.index].vector = (.25+.5*(index%2)+scale*x, .25+.5*(index//2)+scale*y)
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    for label, ids in rings.items():
        obj.vertex_groups.new(name=label).add(ids, 1., 'REPLACE')
    obj.location = ((index%2-.5)*.76, (index//2-.5)*.77, 0)
    obj['fred_collision'] = 'none'
    obj['observation'] = obs
    obj.asset_mark()
    obj.asset_data.description = f'U03 | {obs} | Flush access cover. Centre field 2.5 mm over grade.'
    obj.asset_data.author = 'Fredericksburg'
    for tag in ('U03','Streetscape','Utilities'):
        obj.asset_data.tags.new(tag)


def seed(dest):
    blend, png = dest/'Lids.blend', dest/'T_Fred_Lids.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving authored lids and texture')
    dest.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'U03 | Street covers and valve frames'
    scene.unit_settings.system = 'METRIC'
    lids_texture.draw(png)
    image = bpy.data.images.load(str(png))
    image.filepath = '//'+png.name
    palette = materials(image,png.relative_to(ROOT).as_posix())
    for index, kind in enumerate(lids.PROFILES):
        obs, = [row[5] for row in lids.STATIONS if row[1]==kind]
        asset(scene, index, kind, obs, palette)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((0,.3,-1)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 2.18
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__=='__main__':
    if '--draft' in sys.argv:
        seed(QA/'draft')
    elif '--seed' in sys.argv:
        seed(LIB)
