"""F01. One-time Blender 5.2 background seed with -- --seed.

Adapted from tools/phase3i/iron.py, the two StreetLife court stands.
For provenance and the placement contract see panels.md. Edit Panels.blend
directly after the initial save. Painting the artwork never runs this seed.
"""
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lights import Casting
from panels import FILE, HEIGHT, PNG, ROOT, SIZE, SLOTS, WIDTH, check_atlas

ANGLE = radians(24)
C,S = cos(ANGLE),sin(ANGLE)
Z = .943


def incline(x,y,z):
    return (x,y*C-z*S,Z+y*S+z*C)


def finish(key,color,rough,metal):
    mat = bpy.data.materials.new('M_Fred_Panel'+key)
    mat.use_nodes = True
    mat.diffuse_color = (*color,1.)
    inputs = mat.node_tree.nodes['Principled BSDF'].inputs
    inputs['Base Color'].default_value = mat.diffuse_color
    inputs['Roughness'].default_value = rough
    inputs['Metallic'].default_value = metal
    if key == 'Enamel':
        mat['fred_texture'] = PNG.relative_to(ROOT).as_posix()
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(PNG))
        tex.image.filepath = '//'+PNG.name
        tex.location = (-620,230)
        mat.node_tree.links.new(tex.outputs['Color'],inputs['Base Color'])
    return mat


class Panel(Casting):
    def bar(self,x,y,w,h,a,b,r,slot=0,flat=False,cut=False):
        # Clipped corners and chamfered ends. Trim the posts to the inclined tray.
        loops = []
        for z,d in ((a,r*.6),(a+r,0),(b-r,0),(b,r*.6)):
            u,v = w/2-d,h/2-d
            t = r-d*.5
            ring = []
            for dx,dy in ((u-t,v),(-u+t,v),(-u,v-t),(-u,-v+t),
                          (-u+t,-v),(u-t,-v),(u,-v+t),(u,v-t)):
                if flat:
                    ring.append((x+dx,y+dy,z+(dy*S/C if cut and z>.8 else 0)))
                else:
                    ring.append(incline(x+dx,y+dy,z))
            loops.append(ring)
        self.loft(loops,slot)

    def publish(self,key,mats,location,face=None):
        mesh = bpy.data.meshes.new('SM_Fred_Panel'+key)
        mesh.from_pydata(self.xyz,[],self.faces)
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',self.slots)
        mesh.update()
        assert not mesh.validate()
        uv = mesh.uv_layers.new(name='Panel')
        for poly in mesh.polygons:
            axis = max(range(3),key=lambda i:abs(poly.normal[i]))
            for k in poly.loop_indices:
                x,y,z = self.xyz[mesh.loops[k].vertex_index]
                if face is not None and poly.index==face:
                    u,v = SLOTS[key]
                    t = y*C+(z-Z)*S
                    uv.data[k].uv = ((u+WIDTH*(.5+x))/SIZE,1-(v+HEIGHT*(.5-t/.58))/SIZE)
                else:
                    a,b = [(y,z),(x,z),(x,y)][axis]
                    uv.data[k].uv = (.5+a/2,.22+b/2)
        obj = bpy.data.objects.new(mesh.name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        stops = [*self.groups.values(),len(self.xyz)]
        for i,name in enumerate(self.groups):
            obj.vertex_groups.new(name=name).add(list(range(stops[i],stops[i+1])),1.,'REPLACE')
        obj.location = location
        obj['fred_id'] = 'F01'
        obj['fred_collision'] = 'complex' if face is None else 'none'
        obj['reader'] = '-Y'
        obj['incline_deg'] = 24
        if face is None:
            obj['post_center_x_m'] = [-.434,.434]
            obj['source'] = 'StreetLife 3I • WC03 AC04 WP11 SQ02'
        else:
            obj['host'] = 'SM_Fred_PanelStand'
            obj['artwork'] = 'tools/phase4a/panels.json'
            obj['legend_slot'] = key
        obj.asset_mark()
        obj.asset_data.author = 'Fredericksburg'
        obj.asset_data.description = ('F01 • paired legs, seat one insert at origin' if face is None else
                                      f'F01 • {key} • seat at PanelStand origin')
        for tag in ('Streetscape','Furniture','F01'):
            obj.asset_data.tags.new(tag)


def frame(iron,edge):
    p = Panel()
    for side,x in (('Left',-.434),('Right',.434)):
        p.part(side+' post')
        p.bar(x,0,.072,.116,-.109,Z-.033,.003,flat=True,cut=True)
        p.part(side+' ground sleeve')
        p.bar(x,0,.088,.128,-.140,.078,.004,flat=True)
        p.bar(x,0,.082,.124,.074,.085,.002,1,flat=True)
        p.part(side+' sloping saddle')
        p.bar(x,0,.086,.224,-.062,-.036,.003)
        # A narrow triangular return stiffens the high side of each saddle.
        p.loft([[(x+dx,y,z) for y,z in [(.056,.733),(.176,.982),(.056,.920)]]
                for dx in (-.008,.008)],1)
    p.part('Tray')
    p.bar(0,0,1.040,.606,-.038,.010,.004)
    for sign in (-1,1):
        p.part(('Left' if sign<0 else 'Right')+' cast edge')
        p.bar(sign*.530,0,.056,.610,-.051,.036,.004)
        p.part(('Near' if sign<0 else 'Far')+' lip')
        p.bar(0,sign*.299,1.007,.020,.008,.029,.003)
        p.part(('Left' if sign<0 else 'Right')+' seal')
        p.bar(sign*.502,0,.008,.583,.009,.024,.0015,1)
    for x in (-.530,.530):
        for y in (-.265,.265):
            p.part(f'Retainer {x:+.2f} {y:+.2f}')
            first = len(p.xyz)
            p.turn([(.005,.035),(.005,.037),(.0035,.038)],10,x,y,1)
            p.xyz[first:] = [incline(*pt) for pt in p.xyz[first:]]
    p.publish('Stand',[iron,edge],(0,0,0))


def seed():
    check_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    iron = finish('Iron',(.054,.052,.049),.47,.36)
    edge = finish('Trim',(.105,.103,.093),.37,.55)
    enamel = finish('Enamel',(.21,.33,.41),.54,.02)
    frame(iron,edge)
    for i,key in enumerate(SLOTS):
        p = Panel()
        p.part(key+' insert')
        p.bar(0,0,1.,.580,.009,.019,.0015)
        p.slots[-1] = 1
        p.publish(key,[iron,enamel],((i%3)*1.2,i//3*1.04,0),len(p.faces)-1)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_distance = 3.7
            view.region_3d.view_location = (1.15,.35,.67)
            view.region_3d.view_rotation = Vector((.20,1,-.76)).to_track_quat('-Z','Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False


if __name__ == '__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Seed only in Blender background with -- --seed')
    if FILE.exists():
        raise FileExistsError(f'Preserving {FILE}')
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True,relative_remap=False)
