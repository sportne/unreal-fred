"""Seed the WC11 blade once with -- --seed. Repaint separately with shops.py."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shops import CONFIG, FILE, PLATES, PNG, RECT, SIZE, check_atlas
from signs import ROOT, SIDE
from signs_seed import plate


def seed():
    check_atlas(PNG)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mat = bpy.data.materials.new('M_Fred_Shops')
    mat.use_nodes = True
    mat['fred_texture'] = PNG.relative_to(ROOT).as_posix()
    mat.diffuse_color = (.125,.026,.01,1)
    nodes = mat.node_tree.nodes
    shader = nodes.get('Principled BSDF')
    shader.inputs['Metallic'].default_value = .045
    shader.inputs['Roughness'].default_value = .395
    tex = nodes.new('ShaderNodeTexImage')
    tex.location = (-610,250)
    tex.image = bpy.data.images.load(str(PNG))
    tex.image.filepath = '//' + PNG.name
    nodes.active = tex
    mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])

    # Same rounded extrusion and center pivot as William. Move the two
    # readable faces and metal return islands onto an independent sheet.
    plate('William',(0,0,0),mat)
    obj = bpy.data.objects['SM_Fred_StreetWilliam']
    mesh = obj.data
    obj.name = mesh.name = 'SM_Fred_Shops'
    uv = mesh.uv_layers.active
    uv.name = 'Shops'
    x,y,w,h = PLATES['William'][0]
    left,top,width,height = RECT
    for p in mesh.polygons:
        for i in p.loop_indices:
            u,v = uv.data[i].uv
            if abs(p.normal.y) > .999:
                u = (left + width*(SIDE*u-x)/w)/SIZE[0]
                v = 1 - (top + height*(SIDE*(1-v)-y)/h)/SIZE[1]
            else:
                v -= .45
            uv.data[i].uv = u,v
    obj['fred_id'] = 'N08'
    obj['legend_slot'] = 'Shops'
    obj['artwork'] = CONFIG.relative_to(ROOT).as_posix()
    obj.asset_data.description = 'WC11 • double-sided visitor blade below William'
    obj.asset_data.tags.remove(obj.asset_data.tags['N01'])
    obj.asset_data.tags.new('N08')
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (0,0,0)
            view.region_3d.view_distance = 1.44
            view.region_3d.view_rotation = Vector((0,1,0)).to_track_quat('-Z','Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False


if __name__ == '__main__':
    if '--seed' not in sys.argv or not bpy.app.background:
        raise SystemExit('Seed only in background mode with -- --seed')
    if FILE.exists():
        raise FileExistsError(f'Preserving {FILE}')
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True, relative_remap=False)
