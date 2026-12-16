"""N10, GP10. Seed once in background mode with -- --seed.

2017 and 2022 DHR views from George and Princess Anne. Positions, roof
courses and post inferred. Preserve later ChurchDisplay.blend edits.
The original paper artwork and receipt live in church_display.py.
"""
from math import radians, cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from church_display import FILE, PNG, check_atlas
from lights import Casting, ROOT

NAME = 'SM_Fred_ChurchDisplay'
VERT, HORIZ, PAPER, METAL, PANE = 0,1,2,7,8


def finish(name,rgb,rough,metal=0.):
    mat = bpy.data.materials.new('M_Fred_Display'+name)
    mat.diffuse_color = (*rgb,1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes['Principled BSDF'].inputs
    pins['Base Color'].default_value = mat.diffuse_color
    pins['Metallic'].default_value = metal
    pins['Roughness'].default_value = rough
    return mat


def materials(mesh,dest):
    timber = finish('WoodAndSlate',(.16,.06,.03),.63)
    graph = timber.node_tree
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(PNG))
    tex.location = (-530,180)
    if dest==FILE:
        tex.image.filepath = '//'+PNG.name
    timber['fred_texture'] = PNG.relative_to(ROOT).as_posix()
    graph.links.new(tex.outputs['Color'],graph.nodes['Principled BSDF'].inputs['Base Color'])
    iron = finish('Hardware',(.053,.046,.037),.42,.48)
    pane = finish('Pane',(.21,.266,.33),.18)
    pane['fred_opacity'] = .112
    pane['fred_two_sided'] = True
    pane.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .112
    for mat in (timber,iron,pane):
        mesh.materials.append(mat)


class Case(Casting):
    def prism(self,profile,back,front,tile):
        self.loft([[(x,y,z) for x,z in profile] for y in (back,front)],tile)

    def box(self,x,w,b,t,back,front,tile=VERT,r=.004):
        assert t>b+2*r and back>front+2*r and w>2*r
        def ring(y,m):
            a = w/2-m
            return [(x-a,y,b+m),(x+a,y,b+m),(x+a,y,t-m),(x-a,y,t-m)]
        self.loft([ring(back,r),ring(back-r,0),ring(front+r,0),ring(front,r)],tile)

    def pin(self,x,z,y,r):
        self.loft([[(x+s*cos(tau*i/10),d,z+s*sin(tau*i/10)) for i in range(10)]
                   for d,s in ((y+.004,r),(y-.001,r),(y-.004,r*.8))],METAL)

    def make(self):
        self.part('Buried shoe and timber support')
        self.box(0,.142,-.077,.145,.069,-.069,METAL)
        self.box(0,.158,.122,.159,.08,-.08,METAL)
        self.box(0,.118,.15,1.287,.059,-.059)
        self.box(0,.154,1.139,1.247,.071,-.071,HORIZ)
        self.box(0,.225,1.221,1.269,.087,-.087,HORIZ)
        self.part('Moulded sill')
        self.box(0,.528,1.256,1.298,.106,-.113,HORIZ)
        self.box(0,.603,1.289,1.335,.131,-.15,HORIZ)
        self.box(0,.564,1.326,1.364,.118,-.124,HORIZ)
        self.part('Recessed back')
        self.box(0,.517,1.351,2.129,.096,.044)
        self.box(0,.418,1.393,2.079,.05,-.03,METAL)
        self.part('Door stiles and returns')
        for sign in (-1,1):
            self.box(sign*.227,.087,1.351,2.135,.102,-.118)
            self.box(sign*.184,.023,1.408,2.08,-.071,-.124)
        self.box(0,.371,1.354,1.435,.073,-.116,HORIZ)
        self.box(0,.372,2.044,2.131,.074,-.117,HORIZ)
        self.box(0,.357,1.421,1.445,-.073,-.123,HORIZ)
        self.box(0,.357,2.035,2.058,-.073,-.123,HORIZ)
        self.part('Illustrated sheet')
        self.box(0,.319,1.456,2.024,-.028,-.036,PAPER,.0009)
        for x in (-.149,.149):
            for z in (1.466,2.014):
                self.pin(x,z,-.036,.004)
        self.part('Glazing')
        # Single two-sided pane, captured at the edges by the inner stops.
        start = len(self.xyz)
        self.xyz.extend([(-.178,-.09,1.44),(.178,-.09,1.44),
                         (.178,-.09,2.04),(-.178,-.09,2.04)])
        self.faces.append(tuple(range(start,start+4)))
        self.slots.append(PANE)
        self.part('Door hardware')
        for z in (1.484,1.997):
            self.box(-.241,.048,z-.042,z+.042,-.114,-.126,METAL,.002)
            self.turn([(.01,z-.049),(.01,z+.049)],12,-.265,-.124,METAL)
            self.pin(-.228,z,-.126,.006)
        self.box(.226,.026,1.685,1.783,-.113,-.128,METAL,.002)
        self.pin(.226,1.735,-.129,.011)
        self.part('Gable and upper cornice')
        self.box(0,.562,2.112,2.158,.129,-.132,HORIZ)
        self.box(0,.598,2.148,2.183,.14,-.141,HORIZ)
        self.prism([(-.314,2.174),(.314,2.174),(0,2.408)],.127,-.126,HORIZ)
        for sign in (-1,1):
            def run(a,b,lo,hi,back,front,tile):
                profile = [(sign*x,2.412-.745*x+h) for x,h in
                          ((a,lo),(b,lo),(b,hi),(a,hi))]
                self.prism(profile[::sign],back,front,tile)
            self.part(('Left' if sign<0 else 'Right')+' eave')
            run(0,.376,-.027,.012,.192,-.218,HORIZ)
            run(.004,.37,-.045,.005,-.211,-.226,HORIZ)
            for i in range(5):
                self.part(('Left' if sign<0 else 'Right')+' slate '+str(i+1))
                cuts = [-.229]+[j*.107-.229+.053*(i%2) for j in range(1,4)]+[.202]
                for j,(front,back) in enumerate(zip(cuts,cuts[1:])):
                    run(i*.075+.001,(i+1)*.075+.005,.009,.038-.002*i,
                        back-.001,front+.001,3+(3*i+2*j+(sign>0))%4)
        self.part('Ridge flashing')
        self.prism([(-.041,2.411),(0,2.432),(.041,2.411),(.041,2.435),
                    (0,2.462),(-.041,2.435)],.209,-.23,METAL)


def seed(dest):
    check_atlas()
    if dest.exists():
        raise FileExistsError(f'Preserving editable source at {dest}')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'GP10 | Church display behind rail'
    scene.unit_settings.system = 'METRIC'
    p = Case()
    p.make()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz,[],p.faces)
    materials(mesh,dest)
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name='Display')
    for face,tile in zip(mesh.polygons,p.slots,strict=True):
        face.material_index = {METAL:1,PANE:2}.get(tile,0)
        axis = max(range(3),key=lambda i:abs(face.normal[i]))
        for index in face.loop_indices:
            x,y,z = mesh.vertices[mesh.loops[index].vertex_index].co
            a,b = [(y,z),(x,z),(x,y)][axis]
            if tile==PAPER and axis==1:
                u,v = .25+x*1.43,.5+(z-1.74)*1.63
            elif tile in range(3,7):
                u,v = .875+a*.272, .875-(tile-3)*.25+(b-(2.28 if axis!=2 else 0))*.391
            elif tile==HORIZ:
                u,v = .625+.094*(b-(1.78 if axis!=2 else 0)),.5+a*1.1
            else:
                u,v = .625+.28*a,.1+.337*b
            uv.uv[index].vector = (u,v)
    obj = bpy.data.objects.new(NAME,mesh)
    scene.collection.objects.link(obj)
    ends = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        obj.vertex_groups.new(name=name).add(list(range(ends[i],ends[i+1])),1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['fred_id'] = 'N10'
    obj['observation'] = 'GP10'
    obj['artwork'] = 'tools/phase4a/church_display.py'
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = 'N10 • GP10 • Display in timber case. Pivot on grade behind railing. Illustration inferred.'
    for tag in ('N10','Streetscape','Signs'):
        obj.asset_data.tags.new(tag)
    scene.view_layers[0].objects.active = obj
    obj.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((-.49,1,-.12)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 3.87
            view.region_3d.view_location = (0,0,1.31)
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)


if __name__=='__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Seed once in background mode with -- --seed')
    seed(FILE)
