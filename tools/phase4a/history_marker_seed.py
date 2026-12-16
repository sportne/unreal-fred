"""N09. Seed in Blender 5.2 background mode once with -- --seed.

GP09 street-side silhouette in 2017 and 2022 DHR photographs. Dimensions,
fittings and sidewalk-facing decoration are estimates. Credit and artwork
checks in history_marker.py. Preserve subsequent HistoryMarker.blend edits.
"""
from math import radians, cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from history_marker import FILE, PNG, ROOT, check_atlas
from lights import Casting

NAME = 'SM_Fred_HistoryMarker'
FIELD = (.384,1.86,2.27)


def material(name,rgb,rough,metal):
    m = bpy.data.materials.new('M_Fred_Marker'+name)
    m.diffuse_color = (*rgb,1.)
    m.use_nodes = True
    pins = m.node_tree.nodes['Principled BSDF'].inputs
    pins['Base Color'].default_value = m.diffuse_color
    pins['Roughness'].default_value = rough
    pins['Metallic'].default_value = metal
    return m


class Marker(Casting):
    def extrusion(self,points,half,slot=0):
        self.loft([[(x,y,z) for x,z in points] for y in (half,-half)],slot)

    def bar(self,width,b,t,half,slot=0):
        self.extrusion([(-width,b),(width,b),(width,t),(-width,t)],half,slot)

    def band(self,path,width,half,slot=0):
        # Hand-shaped edge of a solid strip, lower edge first (+X).
        self.extrusion(path+[(x,z+width) for x,z in reversed(path)],half,slot)

    def make(self):
        self.part('Foot and anchor studs')
        # Horizontal seat. The skirt extends 35 mm into the 3M4 concrete
        # to accommodate local crossfall without tilting the post.
        self.turn([(.077,-.035),(.077,.015),(.073,.021),(.056,.022),
                   (.054,.031),(.051,.035)],28)
        for i in range(4):
            a = i*tau/4+tau/8
            self.turn([(.007,.019),(.007,.029),(.006,.031)],6,.064*cos(a),.064*sin(a),1)
        self.part('Post and socket')
        self.turn([(.049,.029),(.049,.054),(.047,.061),(.046,1.65),
                   (.051,1.652),(.056,1.66),(.056,1.682),(.061,1.691),
                   (.061,1.703),(.055,1.708),(.053,1.73),(.046,1.759)],24)
        self.turn([(.054,1.665),(.057,1.668),(.057,1.676),(.054,1.679)],24,slot=1)
        self.part('Cast yoke')
        edge = [(0,1.706),(.039,1.706),(.06,1.717),(.087,1.746),(.119,1.769),
                (.163,1.79),(.211,1.804),(.265,1.813),(.283,1.813)]
        curve = [(-x,z) for x,z in reversed(edge[1:])]+edge
        self.extrusion(curve+[(.283,1.844),(-.283,1.844)],.029)
        self.band(curve,.012,.035)
        self.bar(.295,1.823,1.839,.037)
        self.part('Bottom rail and lip')
        self.bar(.406,1.835,1.867,.031)
        self.bar(.398,1.844,1.852,.036,1)
        self.part('Street back and church face')
        self.bar(*FIELD,.019,2)
        self.part('Crown and rolled edge')
        upper = [(x/1000,2.471-.129*(x/390)**2) for x in range(-390,391,26)]
        self.extrusion([(-.39,2.264),(.39,2.264)]+upper[::-1],.025)
        self.band([(x,z-.012) for x,z in upper],.016,.033)
        self.band([(x,z-.029) for x,z in upper],.005,.027,1)
        self.bar(.399,2.264,2.284,.033)
        self.bar(.397,2.284,2.292,.03,1)
        for sign,side in [(-1,'Left'),(1,'Right')]:
            self.part(side+' stile and finial')
            x = sign*.398
            self.turn([(.021,1.819),(.027,1.825),(.027,1.86),(.024,1.863),
                       (.023,2.378),(.027,2.383),(.027,2.395),(.021,2.4),
                       (.018,2.416),(.02,2.421),(.022,2.432),(.022,2.441),
                       (.016,2.452),(.011,2.457),(.006,2.487)],16,x)
            self.turn([(.024,2.377),(.029,2.383),(.029,2.389),
                       (.027,2.392)],16,x,slot=1)
            self.part(side+' field pins')
            for z in (1.886,2.244):
                for d in (-1,1):
                    loop = [(cos(tau*i/10)*.0065,sin(tau*i/10)*.0065) for i in range(10)]
                    self.loft([[(sign*.36+i,y,z+j) for i,j in loop]
                               for y in sorted((d*.016,d*.023),reverse=True)],1)


def seed(dest):
    check_atlas()
    if dest.exists():
        raise FileExistsError(f'Preserving editable source at {dest}')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'GP09 | George and Princess Anne'
    scene.unit_settings.system = 'METRIC'
    p = Marker()
    p.make()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz,[],p.faces)
    mesh.materials.append(material('Cast',(.017,.018,.022),.42,.34))
    mesh.materials.append(material('Edge',(.055,.052,.045),.36,.46))
    enamel = material('Field',(.22,.041,.033),.49,.15)
    graph = enamel.node_tree
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(PNG))
    tex.location = (-515,197)
    if dest==FILE:
        tex.image.filepath = '//'+PNG.name
    enamel['fred_texture'] = PNG.relative_to(ROOT).as_posix()
    graph.links.new(tex.outputs['Color'],graph.nodes['Principled BSDF'].inputs['Base Color'])
    mesh.materials.append(enamel)
    mesh.polygons.foreach_set('material_index',p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(40))
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name='Marker')
    half,bottom,top = FIELD
    for face in mesh.polygons:
        axis = max(range(3),key=lambda a:abs(face.normal[a]))
        for index in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[index].vertex_index].co
            if face.material_index==2 and axis==1:
                u = .5+.465*x/half
                v = (.75 if face.normal.y<0 else .25) + .455*((z-bottom)/(top-bottom)-.5)
            else:
                a,b = [(y,z),(x,z),(x,y)][axis]
                u,v = .5+a,.135+.08*b
            uv.uv[index].vector = (u,v)
    obj = bpy.data.objects.new(NAME,mesh)
    scene.collection.objects.link(obj)
    ends = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        obj.vertex_groups.new(name=name).add(list(range(ends[i],ends[i+1])),1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['fred_id'] = 'N09'
    obj['observation'] = 'GP09'
    obj['artwork'] = 'tools/phase4a/history_marker.py'
    obj['proxy_m'] = [.08,2.10]
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = 'N09 • GP09 • red side toward George. Sidewalk face inferred. Pivot at grade.'
    for tag in ('N09','Streetscape','Signs'):
        obj.asset_data.tags.new(tag)
    scene.view_layers[0].objects.active = obj
    obj.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((-.25,1,-.06)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 3.96
            view.region_3d.view_location = (0,0,1.31)
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)


if __name__=='__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Seed once in background mode with -- --seed')
    seed(FILE)
