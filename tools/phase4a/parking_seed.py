"""Seed N06 once in Blender background mode with -- --seed. See parking.md."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parking import FILE, LIB, PNG, PLATES, SIZE, CONFIG, ROOT, check_atlas
from reg_seed import blank, finishes
from signs_mount import Mount, finish


def face_uv(obj, slots):
    mesh = obj.data
    uv = mesh.uv_layers.new(name='Parking')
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
    obj['artwork'] = CONFIG.relative_to(ROOT).as_posix()


def publish(mount, key, loc, desc, materials, slots=None):
    mount.publish(key,loc,desc,materials)
    obj = bpy.data.objects['SM_Fred_Sign'+key]
    identify(obj,key,desc)
    if slots:
        face_uv(obj,slots)
    return obj


def identify(obj, key, desc):
    obj.name = obj.data.name = 'SM_Fred_'+key
    obj['fred_id'] = 'N06'
    obj['fred_collision'] = 'none'
    if not obj.asset_data:
        obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = desc
    for tag in list(obj.asset_data.tags):
        obj.asset_data.tags.remove(tag)
    for tag in ('Streetscape','N06','Signs','Parking'):
        obj.asset_data.tags.new(tag)


def overhead(palette):
    p = Mount()
    key = 'ParkingRight'
    plate = PLATES[key]
    blank(p,plate)
    for x in plate.rails:
        p.part(f'Rail {round(x*1000):+d} mm')
        section = [(-.019,.0028),(.019,.0028),(.019,.007),(.014,.010),
                   (.014,.026),(.012,.028),(-.012,.028),(-.014,.026),
                   (-.014,.010),(-.019,.007)]
        p.loft([[(x+u,y,z) for u,y in section] for z in (-.275,.275)],1)
        p.part(f'Center head {round(x*1000):+d} mm')
        p.pin(x,0,[(-.009,.0038),(-.007,.007),(-.005,.008),(-.0028,.008)])
    obj = publish(p,key,(-.61,0,0),'WP04 • right toward George • S02 arm',palette,{0:key})
    obj['rail_x_m'] = list(plate.rails)
    obj['standoff_contact_y_m'] = .028


def plaza(palette):
    p = Mount()
    slots = {}
    for key in ('ParkingLeft','ArrowLeft'):
        plate = PLATES[key]
        first = len(p.faces)
        slots[first] = key
        blank(p,plate)
        # The common blank helper sets the first face of the whole mesh.
        p.slots[first] = 0
        p.groups[key] = p.groups.pop('Aluminum sheet')
        p.part(key+' buttons')
        for z in (plate.center-.163,plate.center+.163):
            p.pin(0,z,[(-.008,.003),(-.006,.006),(-.003,.007),(-.0028,.007)])
    obj = publish(p,'ParkingLeft',(0,-.121,0),'WP05 • blue parking plates facing Princess Anne',
                  palette,slots)
    obj['pole_offset_m'] = [0,-.121,2.404]


def bracket(iron, alloy):
    p = Mount()
    # SM_Fred_RoadwayPost tapers between .134 and 7.61 m. The third saddle
    # secures the upper notice above the paired parking plates.
    taper = (.096-.047)/(7.61-.134)
    radius = .096 - taper*(2.404-.134)
    p.part('Shared upright')
    section = [(-.019,-.118),(.019,-.118),(.019,-.113),(.014,-.111),
               (.014,-.100),(.012,-.098),(-.012,-.098),(-.014,-.100),
               (-.014,-.111),(-.019,-.113)]
    p.loft([[(x,y,z) for x,y in section] for z in (-.373,.95)],1)
    for z in (-.293,.282,.845):
        r = radius - z*taper
        p.part(f'Strap {round(z*1000):+d} mm')
        p.strap(radius,z,.011,32,1,taper)
        p.part(f'Saddle {round(z*1000):+d} mm')
        p.loft([[(x*w,y,z+h) for x,y in [(-1,-.099),(1,-.099),(1,-r-.001),(-1,-r-.001)]]
                for h,w in [(-.021,.017),(-.016,.022),(.016,.022),(.021,.017)]])
        # Buckle opposite the plate.
        p.loft([[(x*w,r+y,z+h) for x,y in [(-1,.001),(1,.001),(1,.013),(-1,.013)]]
                for h,w in [(-.01,.011),(-.007,.014),(.007,.014),(.01,.011)]])
    obj = publish(p,'ParkingPoleBracket',(0,0,0),'WP05 • RoadwayPost shared parking and restriction rail',
                  [iron,alloy])
    obj['mount_above_base_m'] = 2.404
    obj['parking_offset_m'] = [0,-.121,0]
    obj['upper_offset_m'] = [0,-.121,.695]


def preview(palette):
    # Append a local copy to retain the original 4 mm plate and fasteners.
    with bpy.data.libraries.load(str(LIB/'SignHardware.blend'),link=False) as (_,load):
        load.objects = ['SM_Fred_SignBlank']
    obj, = load.objects
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (.50,0,0)
    key = 'ParkingTwoHour'
    identify(obj,key,'P02 • interpreted heading only • verify wording and hours')
    obj['preview'] = True
    mesh = obj.data
    front, = [f for f in mesh.polygons if f.material_index == 1]
    assert front.normal.y < -.999 and abs(front.center.y+.002)<1e-6
    mesh.materials[0],mesh.materials[1] = palette[1],palette[0]
    face_uv(obj,{front.index:key})


def seed():
    check_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    palette = finishes('Parking',PNG)
    overhead(palette)
    plaza(palette)
    bracket(finish('ParkingIron',(.03,.034,.038),.405,.35),palette[1])
    preview(palette)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (-.10,0,.23)
            view.region_3d.view_distance = 2.18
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
