"""N06 AG07. Run once in Blender 5.2 background mode with -- --seed.

Edit LaneNotice.blend after initial seeding. See lane_notice.py for sources.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lane_notice import FILE, FIXING, OFFSET, PLATE, PNG, check_atlas
from reg_seed import blank, finishes
from signs_mount import Mount


def seed():
    check_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    p = Mount()
    blank(p,PLATE)
    for side,z in [('Upper',FIXING),('Lower',-FIXING)]:
        # Washer and lag head on the painted side. Short spacers seat into
        # the timber's irregular taper behind the sheet, at the two heights.
        p.part(side+' seat')
        p.pin(0,z,[(.0028,.011),(.004,.013),(.014+.006*z,.013)],16)
        p.part(side+' washer')
        p.pin(0,z,[(-.0058,.011),(-.0049,.012),(-.0028,.012)],16)
        p.part(side+' head')
        p.pin(0,z,[(-.012,.006),(-.010,.008),(-.0056,.008)],6)
    p.publish('LaneNotice',(0,0,0),'AG07 • inferred wording • George lane',
              finishes('LaneNotice',PNG))
    obj = bpy.data.objects['SM_Fred_SignLaneNotice']
    mesh = obj.data
    obj.name = mesh.name = 'SM_Fred_LaneNotice'
    obj['fred_id'] = 'N06'
    obj['host'] = 'SM_Fred_TimberPole'
    obj['reference'] = 'AG07'
    obj['street_offset_m'] = OFFSET
    obj['artwork'] = 'tools/phase4a/lane_notice.py'
    obj.asset_data.tags.remove(obj.asset_data.tags['N02'])
    obj.asset_data.tags.new('N06')
    uv = mesh.uv_layers.new(name='LaneNotice')
    assert mesh.polygons[0].normal.y < -.999
    for face in mesh.polygons:
        axis = max(range(3),key=lambda i: abs(face.normal[i]))
        for k in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[k].vertex_index].co
            if face.index == 0:
                uv.data[k].uv = (.5+x/PLATE.width,.5+z/PLATE.height)
            else:
                a,b = [(y,z),(x,z),(x,y)][axis]
                uv.data[k].uv = (.5+a,.5+b)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_distance = 1.16
            view.region_3d.view_rotation = Vector((0,1,0)).to_track_quat('-Z','Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False


if __name__ == '__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Seed only in Blender background mode with -- --seed')
    if FILE.exists():
        raise FileExistsError(f'Preserving {FILE}')
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True,relative_remap=False)
