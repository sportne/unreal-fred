"""N18 one-time Blender seed. Edit Accessible.blend after the first save."""
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from accessible import CONFIG, FILE, LIB, PLATES, PNG, ROOT, SIZE, check_atlas
from reg_seed import finishes
from signs_mount import Mount


def mark(obj, key, slots, height):
    mesh = obj.data
    obj.name = mesh.name = 'SM_Fred_Accessible' + key
    obj.location = (0,0,height-2.12)
    obj['fred_id'] = 'N18'
    obj['fred_collision'] = 'none'
    obj['artwork'] = CONFIG.relative_to(ROOT).as_posix()
    obj['post_offset_m'] = [0,-.052,height]
    obj['bracket_scale_z'] = 1 if key == 'Parking' else .8
    if not obj.asset_data:
        obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = ('P21 • reserved parking' if key == 'Parking' else
                                  'P21 • two notices • text unresolved')
    for tag in list(obj.asset_data.tags):
        obj.asset_data.tags.remove(tag)
    for tag in ('Streetscape','N18','Signs','Parking'):
        obj.asset_data.tags.new(tag)
    uv = mesh.uv_layers.new(name='Accessible')
    for poly in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(poly.normal[i]))
        for idx in poly.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[idx].vertex_index].co
            if poly.index in slots:
                plate = PLATES[slots[poly.index]]
                x0,y0,w,h = plate.rect
                uv.data[idx].uv = ((x0+w*(.5+x/plate.width))/SIZE[0],
                                   1-(y0+h*(.5-(z-plate.center)/plate.height))/SIZE[1])
            else:
                a,b = [(y,z),(x,z),(x,y)][axis]
                uv.data[idx].uv = (.5+a,.5+b)


def main_plate(materials):
    with bpy.data.libraries.load(str(LIB/'SignHardware.blend'),link=False) as (_,load):
        load.objects = ['SM_Fred_SignBlank']
    obj, = load.objects
    bpy.context.scene.collection.objects.link(obj)
    front, = [f for f in obj.data.polygons if f.material_index == 1]
    assert front.normal.y < -.999 and abs(front.center.y+.002)<1e-6
    obj.data.materials[0],obj.data.materials[1] = materials[1],materials[0]
    mark(obj,'Parking',{front.index:'Main'},2.32)


def notices(materials):
    p,slots = Mount(),{}
    for key in ('Upper','Lower'):
        p.part(key+' plate')
        plate = PLATES[key]
        r = plate.radius
        def corners(depth, radius):
            return [(sx*(plate.width/2-r)+radius*cos(t),depth,
                     plate.center+sz*(plate.height/2-r)-radius*sin(t))
                    for q,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
                    for t in (pi/2*(q+j/5) for j in range(6))]
        first = len(p.faces)
        slots[first] = key
        p.loft([corners(y,r-d) for y,d in [(-.002,.0007),(-.0013,0),(.0013,0),(.002,.0007)]],1)
        p.slots[first] = 0
        p.part(key+' buttons')
        for z in ((.138,.062) if key=='Upper' else (-.138,-.015)):
            p.pin(0,z,[(-.007,.003),(-.006,.006),(-.004,.008),(-.0019,.008)])
    p.publish('AccessibleNotices',(0,0,0),'P21',materials)
    mark(bpy.data.objects['SM_Fred_SignAccessibleNotices'],'Notices',slots,1.9045)


def seed():
    check_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    materials = finishes('Accessible',PNG)
    main_plate(materials)
    notices(materials)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_distance = 1.42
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
