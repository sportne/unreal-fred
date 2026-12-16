"""SQ11, U14. Seed ServiceBank.blend once in background mode with -- --seed.

Tyrone Brown / Fredericksburg Free Press, published 9 June 2026. Compare
press0.jpg locally only. Hardware, exact depths and wall mounts inferred.
Original panel geometry, blank markings and procedural surface colors.
Continue editing the saved Blender asset after seeding.
"""
from pathlib import Path
from math import radians, sin, cos, tau
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

LIB = ROOT/'Art/Library/Streetscape'
NAME = 'SM_Fred_ServiceBank'
ENAMEL, SEAM, DARK, ZINC, GREEN, BLUE, PALE = range(7)
# Lower half of the atlas is a single enamel sweep. The other patches
# hold subdued metal edges, recesses and the three observed accents.
COLORS = [(99,105,111),(68,76,81),(42,46,49),(137,144,148),
          (20,125,76),(29,94,156),(192,197,191)]
WALL = .116


def finish(png):
    rng = np.random.default_rng(414)
    sheet = np.ones((512,512,4),dtype='f')
    for index,color in enumerate(COLORS):
        x = 0 if not index else ((index-1)%4)*128
        z = 0 if not index else 256+128*((index-1)//4)
        w,h = (128,128) if index else (512,256)
        grain = rng.normal(size=(h,w))*3.2 + rng.normal(size=(1,w))*.9
        grain += rng.normal(size=(h//8,w//8)).repeat(8,axis=0).repeat(8,axis=1)*.8
        sheet[z:z+h,x:x+w,:3] = (np.array(color)+grain[...,None])/255
    image = bpy.data.images.new('Cabinets',width=512,height=512,alpha=False)
    image.pixels.foreach_set(sheet.ravel())
    image.file_format = 'PNG'
    image.filepath_raw = str(png)
    image.save()
    bpy.data.images.remove(image)
    mat = bpy.data.materials.new('M_Fred_ServiceBank')
    mat.use_nodes = True
    graph = mat.node_tree
    pins = graph.nodes['Principled BSDF'].inputs
    pins['Roughness'].default_value = .435
    pins['Metallic'].default_value = .23
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.location = (-520,210)
    tex.image = bpy.data.images.load(str(png))
    tex.image.filepath = '//'+png.name
    mat['fred_texture'] = png.relative_to(ROOT).as_posix()
    graph.links.new(tex.outputs['Color'],pins['Base Color'])
    return mat


class Bank(Casting):
    """Welded and folded components in XZ, depths measured from the infill."""
    def sheet(self,left,right,bottom,top,back,front,paint=ENAMEL,roll=.004):
        assert left<right and bottom<top and back<front
        def loop(d,r):
            return [(x,WALL-d,z) for x,z in ((left+r,bottom+r),(right-r,bottom+r),
                                            (right-r,top-r),(left+r,top-r))]
        rings = [loop(back,0)]
        if roll:
            rings.append(loop(front-roll,0))
        rings.append(loop(front,roll))
        self.loft(rings,paint)

    def ring(self,x,z,profile,paint,n=20):
        self.loft([[(x+r*cos(tau*j/n),WALL-d,z+r*sin(tau*j/n))
                    for j in range(n)] for d,r in profile],paint)

    def cover(self,x,z,d,angle=None):
        self.ring(x,z,[(d-.003,.102),(d+.008,.104),(d+.014,.098),
                        (d+.015,.088)],SEAM)
        if angle is not None:
            self.ring(x,z,[(d+.012,.087),(d+.033,.088),(d+.038,.083)],GREEN)
            # Pale marks on the discs vary in bearing. No lettering.
            c,s = cos(radians(angle)),sin(radians(angle))
            self.loft([[(x+a*c-b*s,WALL-d-t,z+a*s+b*c) for a,b in
                        ((-.041,-.009),(.041,-.009),(.041,.009),(-.041,.009))]
                       for t in (.036,.0395)],PALE)
            self.sheet(x-.193,x-.109,z-.049,z+.053,d-.004,d+.028,SEAM)
            self.sheet(x-.172,x-.127,z-.018,z+.025,d+.019,d+.044,DARK)
        else:
            self.ring(x,z,[(d+.012,.083),(d+.034,.086),(d+.038,.079)],DARK)
            self.ring(x,z,[(d+.036,.059),(d+.043,.051)],SEAM)

    def cabinet(self,left,right,bottom,top,d):
        self.sheet(left,right,bottom,top,.024,d-.011,SEAM)
        self.sheet(left-.005,right+.005,top-.016,top+.012,.011,d+.018,ZINC)
        self.sheet(left+.006,right-.006,bottom+.009,top-.022,d-.018,d)
        for z in (bottom+.044,top-.063):
            self.ring(left+.03,z,[(d-.002,.011),(d+.008,.009)],ZINC,8)

    def make(self):
        self.part('Upper and lower mounting rails')
        # Two narrow returns on the 3B infill. The smaller end panel
        # overhangs the patch, clear of the alley-side corner.
        for z in (.73,1.55):
            self.sheet(-1.069,.826,z,z+.062,-.008,.048,SEAM)
            self.sheet(.815,1.105,z+.007,z+.055,.003,.052,SEAM)
        self.part('Upright with four caps')
        self.cabinet(-1.151,-.796,.654,2.078,.152)
        for z,a in ((.984,8),(1.232,-79),(1.480,42),(1.728,-5)):
            self.cover(-.903,z,.152,a)
        self.sheet(-1.094,-1.03,.738,.804,.149,.158,PALE,.001)
        self.part('Wide central double panel')
        self.cabinet(-.785,.008,.637,2.080,.195)
        self.sheet(-.792,.014,1.144,1.166,.189,.216,ZINC)
        self.sheet(-.566,-.292,1.148,1.493,.191,.224,SEAM)
        self.sheet(-.548,-.31,1.18,1.478,.222,.243,ENAMEL)
        self.sheet(-.552,-.301,1.172,1.211,.209,.258,BLUE)
        self.sheet(-.452,-.399,1.192,1.293,.232,.263,BLUE)
        for z in (.938,1.77):
            self.sheet(-.478,-.365,z,z+.036,.192,.225,ZINC)
        self.sheet(-.437,-.386,1.824,1.906,.192,.201,PALE,.001)
        self.sheet(-.248,-.133,1.374,1.421,.192,.2,PALE,.001)
        self.part('Stepped upright with three caps')
        self.cabinet(.009,.514,.627,1.887,.156)
        for z,a in ((.815,-62),(1.208,-14),(1.601,7)):
            self.cover(.362,z,.156,a)
        self.part('Narrow return and end cover')
        self.cabinet(.515,1.141,.562,1.719,.137)
        self.sheet(.822,.833,.58,1.699,.133,.144,SEAM,.002)
        self.sheet(.856,1.122,.629,1.233,.133,.162,ENAMEL)
        self.cover(.988,1.094,.162)
        self.sheet(.634,.796,1.054,1.155,.131,.179,SEAM)
        self.sheet(.622,.809,1.146,1.168,.13,.198,ZINC)
        for x in (.666,.974):
            self.ring(x,1.294,[(.134,.013),(.148,.012)],ZINC,8)


def seed(dest):
    blend,png = dest/'ServiceBank.blend',dest/'T_Fred_ServiceBank.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving editable ServiceBank and texture')
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.name = 'U14 | 922 Caroline rear service bank'
    p = Bank()
    p.make()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz,[],p.faces)
    mesh.materials.append(finish(png))
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(35))
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name='Cabinet coating')
    for face,m in zip(mesh.polygons,p.slots,strict=True):
        a,b = sorted(sorted(range(3),key=lambda i:abs(face.normal[i]))[:2])
        for index in face.loop_indices:
            point = mesh.vertices[mesh.loops[index].vertex_index].co
            if m:
                x = .125+.25*((m-1)%4)+.083*point[a]
                y = .625+.25*((m-1)//4)+.083*(point[b]-(1 if b==2 else 0))
            else:
                x = .50+.36*point[a]
                y = .25+.19*(point[b]-(1 if b==2 else 0))
            uv.uv[index].vector = (x,y)
    obj = bpy.data.objects.new(NAME,mesh)
    scene.collection.objects.link(obj)
    ends = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        obj.vertex_groups.new(name=name).add(list(range(ends[i],ends[i+1])),1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['fred_id'] = 'U14'
    obj['observation'] = 'SQ11'
    obj['infill_y'] = WALL
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = 'SQ11 • court-facing panels at 922. Pivot at grade 116 mm out from loading infill.'
    for tag in ('Streetscape','Utilities','U14'):
        obj.asset_data.tags.new(tag)
    scene.view_layers[0].objects.active = obj
    obj.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((-.39,1,-.13)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 3.28
            view.region_3d.view_location = (0,0,1.28)
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__=='__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Use Blender background mode with -- --seed')
    seed(LIB)
