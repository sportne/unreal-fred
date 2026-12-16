"""Seed Caroline alley standard N15 in Blender 5.2 with -- --seed.

Local visual guides AC08 (Wiley, 2018) and press0 (Brown, published
9 June 2026). Original geometry with estimated dimensions, no textiles.
Edit BannerStandard.blend directly after the initial seed.
"""
from math import cos, radians, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / 'Art/Library/Streetscape/BannerStandard.blend'
NAME = 'SM_Fred_BannerStandard'
ARMS = (2.90, 5.08)


def enamel(name, rgb, rough, metal):
    mat = bpy.data.materials.new('M_Fred_Standard' + name)
    mat.diffuse_color = (*rgb, 1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes['Principled BSDF'].inputs
    pins['Base Color'].default_value = mat.diffuse_color
    pins['Roughness'].default_value = rough
    pins['Metallic'].default_value = metal
    return mat


def arm(p, z):
    # The circular socket and its small end button face local -Y.
    def rail(profile, slot=0, n=12):
        p.loft([[(r*cos(tau*i/n), -d, z+r*sin(tau*i/n)) for i in range(n)]
                for d, r in profile], slot)

    p.turn([(.058,z-.044),(.066,z-.038),(.066,z+.038),(.058,z+.044)],24,slot=1)
    rail([(.052,.028),(.08,.028),(.087,.032),(.094,.032),(.1,.025)],1,16)
    rail([(.098,.018),(.718,.018)])
    rail([(.714,.02),(.722,.024),(.73,.024),(.738,.016),
          (.747,.021),(.755,.021),(.763,.017),(.77,.006)],1)
    p.loft([[(x,-.074+.008*cos(tau*i/6),z+.008*sin(tau*i/6))
             for i in range(6)] for x in (-.031,.031)],1)


def standard():
    p = Casting()
    p.part('Anchor flange')
    p.turn([(.112,-.065),(.115,.042),(.112,.05),(.102,.054),
            (.091,.055),(.082,.069),(.078,.089),(.078,.111)],28)
    for i in range(4):
        t = (i+.5)*tau/4
        p.turn([(.011,.05),(.011,.064),(.009,.067)],6,
               .098*cos(t),.098*sin(t),1)
    p.part('Cast foot')
    p.turn([(.079,.106),(.084,.111),(.084,.135),(.079,.141),
            (.076,.164),(.073,.457),(.078,.473),(.081,.48),
            (.081,.501),(.074,.509),(.067,.511),(.063,.529),(.061,.561)],24,slot=1)
    p.part('Shaft')
    p.turn([(.059,.54),(.059,5.17)],24)
    for height, name in zip(ARMS, ('Lower crossarm','Upper crossarm')):
        p.part(name)
        arm(p,height)
    p.part('Finial collar')
    p.turn([(.06,5.156),(.065,5.162),(.065,5.183),(.059,5.19),
            (.05,5.193),(.04,5.202),(.037,5.218),(.041,5.226)],24,slot=1)
    p.part('Ball')
    p.turn([(.069*cos(t),5.281+.069*sin(t)) for t in
            map(radians,(-56,-42,-28,-14,0,14,28,42,56,70,83))]+[(.003,5.35)],24)
    return p


def seed(dest):
    if dest.exists():
        raise FileExistsError(f'Preserving editable library at {dest}')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.name = 'AC08 | Caroline alley standard'
    p = standard()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz, [], p.faces)
    mesh.materials.append(enamel('Black',(.015,.02,.025),.29,.36))
    mesh.materials.append(enamel('Cast',(.026,.031,.036),.395,.31))
    mesh.polygons.foreach_set('material_index',p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(38))
    mesh.update()
    assert not mesh.validate()
    ob = bpy.data.objects.new(NAME,mesh)
    scene.collection.objects.link(ob)
    ends = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        ob.vertex_groups.new(name=name).add(list(range(ends[i],ends[i+1])),1.,'REPLACE')
    ob['fred_id'] = 'N15'
    ob['fred_collision'] = 'none'
    ob['observation'] = 'AC08'
    ob['crossarm_z_m'] = list(ARMS)
    ob.asset_mark()
    ob.asset_data.author = 'Fredericksburg'
    ob.asset_data.description = 'N15 • Caroline alley standard. Crossarms toward -Y. Pivot on grade. No textile.'
    for tag in ('Streetscape','Signs','N15'):
        ob.asset_data.tags.new(tag)
    scene.view_layers[0].objects.active = ob
    ob.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (0,-.27,2.645)
            view.region_3d.view_distance = 7.3
            view.region_3d.view_rotation = Vector((.96,.39,-.09)).to_track_quat('-Z','Y')
            view.shading.color_type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':
    if '--seed' not in sys.argv or not bpy.app.background:
        raise SystemExit('Seed once in background mode with -- --seed')
    seed(FILE)
