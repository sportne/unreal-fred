"""U13 original George meter pair. Seed once with Blender 5.2 -b ... -- --seed.

G04, owner reference george204.png received 12 Dec 2026, capture unknown.
Local visual comparison only. Obscured returns, fittings, indications and
dimensions are estimates. Continue editing Meters.blend after seeding.
"""
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

LIB = ROOT / 'Art/Library/Streetscape'
NAME = 'SM_Fred_MeterPair'
CAST, PIPE, TRIM, DIAL = range(4)
OUT = (0,-1,0)


def paint(path):
    """Four padded squares of aged enamel, pipe, worn edges and china."""
    rng = np.random.default_rng(413)
    pixels = np.ones((512,512,4),dtype='f')
    j,i = np.mgrid[:256,:256]

    def noise(step):
        field = rng.standard_normal((256//step+2,)*2)
        x,y = i//step,j//step
        u,v = i%step/step,j%step/step
        return ((1-v)*((1-u)*field[y,x]+u*field[y,x+1]) +
                v*((1-u)*field[y+1,x]+u*field[y+1,x+1]))

    for m,rgb in enumerate(((77,89,88),(97,104,102),(127,128,118),(199,191,169))):
        soft,fine,grit = noise(38),noise(5),noise(1)
        stain = soft+.66*noise(16)+.3*fine+.15*grit
        v = soft*6+fine*4+6*grit-20*(grit>2)
        tile = np.array(rgb)+v[...,None]
        scar = np.clip(stain*1.6-2.54,0,.44 if m == DIAL else .64)
        tile += scar[...,None]*(np.array([109,77,54])-tile)
        if m == DIAL:
            # Worn pale rectangular panel with tiny abstract circular
            # indications. No letters, numbers or identifiable readings.
            x,z = (i-127.5)/110,(j-127.5)/110
            tile -= 21*np.maximum(0,np.maximum(abs(x)-.84,abs(z)-.36)*9)[...,None]
            for c in (-.58,-.19,.19,.58):
                r = np.hypot(x-c,z-.058)
                theta = np.arctan2(z-.058,x-c)
                tile[(abs(r-.125)<.009) | (r<.025)] *= .36
                tile[(abs(r-.095)<.018) & (np.cos(12*theta)>.41)] *= .5
            tile[(abs(z+.19)<.027) & (abs(x)<.36)] *= .63
        a,b = 256*(m%2),256*(m//2)
        pixels[b:b+256,a:a+256,:3] = tile.clip(6,255)/255
    image = bpy.data.images.new('Meter finishes',width=512,height=512,alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.file_format = 'PNG'
    image.filepath_raw = str(path)
    image.save()
    bpy.data.images.remove(image)


class Pair(Casting):
    def lathe(self, center, axis, profile, tile, n=16):
        v = Vector(axis).normalized()
        u = v.orthogonal().normalized()
        w = v.cross(u)
        ring = [u*cos(tau*j/n)+w*sin(tau*j/n) for j in range(n)]
        self.loft([[tuple(Vector(center)+v*d+r*p) for p in ring]
                   for d,r in profile],tile)

    def plate(self, x, z, w, h, back, front, tile, b=.004):
        def loop(y,a,c):
            return [(x+i,y,z+j) for i,j in
                    ((a,c-b),(a-b,c),(-a+b,c),(-a,c-b),
                     (-a,b-c),(b-a,-c),(a-b,-c),(a,b-c))]
        self.loft([loop(back,w,h),loop(front+b,w,h),loop(front,w-b,h-b)],tile)

    def elbow(self, a, corner, b, radius=.021, bend=.057):
        """Tangent quarter bend between perpendicular straight runs."""
        a,o,b = map(Vector,(a,corner,b))
        u,w = (o-a).normalized(),(b-o).normalized()
        normal = u.cross(w)
        center = o+bend*(w-u)
        path = [(a,u)]
        for k in range(7):
            t = k*pi/12
            path.append((center+bend*(u*sin(t)-w*cos(t)),u*cos(t)+w*sin(t)))
        path.append((b,w))
        rings = []
        for p,d in path:
            tangent = d.cross(normal)
            rings.append([tuple(p+radius*(normal*cos(j*pi/6)+tangent*sin(j*pi/6)))
                          for j in range(12)])
        self.loft(rings,PIPE)

    def socket(self,x,z,r=.049):
        self.lathe((x,0,z),OUT,[(-.008,r),(.011,r),(.015,r-.005),
                               (.015,.034),(.031,.03)],PIPE)

    def head(self,x,side):
        self.part(side+' • wall foot')
        self.lathe((x,0,0),OUT,[(-.008,.095),(.012,.095),(.018,.085),
                               (.018,.06),(.063,.062)],PIPE,20)
        self.part(side+' • rounded casting')
        self.lathe((x,0,0),OUT,[(.045,.099),(.056,.134),(.068,.152),
                   (.077,.157),(.141,.157),(.146,.161),(.161,.161),
                   (.165,.154),(.216,.152),(.234,.142),(.245,.124),
                   (.252,.104)],CAST,28)
        self.lathe((x,0,0),OUT,[(.244,.116),(.25,.12),(.259,.117),
                   (.26,.109),(.254,.105)],PIPE,28)
        for d in (-1,1):
            self.plate(x+d*.155,.05,.016,.04,-.064,-.199,CAST)
            self.lathe((x+d*.155,-.197,.055),OUT,[(0,.009),(.011,.009)],TRIM,6)
        self.part(side+' • indicator frame')
        self.plate(x,0,.103,.059,-.213,-.272,CAST,.009)
        self.plate(x,0,.098,.051,-.27,-.28,TRIM,.004)
        self.plate(x,0,.091,.045,-.278,-.283,DIAL,.002)
        for d in (-1,1):
            self.lathe((x+d*.082,-.281,0),OUT,[(0,.0047),(.005,.0047)],PIPE,8)
        self.part(side+' • paired necks')
        for d in (-1,1):
            k = x+d*.074
            self.lathe((k,-.129,0),(0,0,1),[(.098,.041),(.162,.042),
                       (.167,.036),(.189,.036),(.193,.031)],CAST)
            self.lathe((k,-.129,0),(0,0,1),[(.186,.034),(.19,.039),
                       (.218,.039),(.223,.033)],TRIM,6)
            if d == -1:
                self.turn([(.021,.217),(.021,.319)],12,k,-.129,PIPE)
                self.turn([(.028,.279),(.029,.302),(.024,.316)],12,k,-.129,PIPE)
            else:
                self.elbow((k,-.129,.216),(k,-.129,.274),(k,-.021,.274),.019,.049)
                self.socket(k,.274,.042)
        self.part(side+' • tapered tail')
        self.lathe((x,-.135,0),(0,0,-1),[(.118,.063),(.177,.064),
                   (.18,.069),(.195,.069),(.203,.054),(.213,.037),
                   (.233,.033)],CAST)
        self.turn([(.021,-.349),(.021,-.227)],12,x,-.135,PIPE)
        self.turn([(.028,-.277),(.032,-.272),(.032,-.241),(.028,-.236)],8,x,-.135,TRIM)

    def rails(self):
        self.part('Upper rail and wall return')
        self.elbow((-.315,-.129,.322),(.476,-.129,.322),(.476,-.022,.322))
        self.socket(.476,.322)
        self.lathe((-.327,-.129,.322),(1,0,0),[(0,.024),(.006,.03),
                   (.032,.03),(.037,.025)],PIPE,8)
        self.part('Lower rail and uphill drop')
        self.elbow((.35,-.135,-.348),(-.538,-.135,-.348),(-.538,-.135,-.711))
        self.lathe((.35,-.135,-.348),(1,0,0),[(-.028,.027),(.007,.027),
                   (.01,.021)],PIPE,8)
        for x in (-.205,.205):
            self.lathe((x,-.135,-.348),(1,0,0),[(-.041,.026),(-.034,.029),
                       (.034,.029),(.041,.026)],PIPE)
        self.part('Low elbow and wall return')
        self.elbow((-.538,-.135,-.697),(-.538,-.135,-.833),(-.538,-.02,-.833),.026,.06)
        self.socket(-.538,-.833,.062)
        self.turn([(.032,-.733),(.044,-.722),(.044,-.688),(.032,-.68),
                   (.031,-.644),(.025,-.638)],8,-.538,-.135,CAST)
        self.turn([(.027,-.58),(.029,-.576),(.029,-.555),(.026,-.55)],12,-.538,-.135,TRIM)


def asset(scene,png):
    p = Pair()
    p.head(-.205,'Uphill')
    p.head(.205,'Downhill')
    p.rails()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz,[],p.faces)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(38))
    mesh.update()
    assert not mesh.validate()
    mat = bpy.data.materials.new('M_Fred_MeterEnamel')
    mat.use_nodes = True
    mat['fred_texture'] = png.relative_to(ROOT).as_posix()
    graph = mat.node_tree
    pins = graph.nodes['Principled BSDF'].inputs
    pins['Roughness'].default_value = .48
    pins['Metallic'].default_value = .25
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(png))
    tex.image.filepath = '//'+png.name
    tex.location = (-540,190)
    graph.links.new(tex.outputs['Color'],pins['Base Color'])
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name='Enamel')
    for face,m in zip(mesh.polygons,p.slots,strict=True):
        a,b = sorted(sorted(range(3),key=lambda i:abs(face.normal[i]))[:2])
        for index in face.loop_indices:
            point = mesh.vertices[mesh.loops[index].vertex_index].co
            if m == DIAL:
                u,v = (abs(point.x)-.205)/.1,point.z/.1
                # Unfold the narrow side returns outward from the bevel.
                if point.y > -.280:
                    u,v = u*1.035,v*1.035
                if point.x>0:
                    v = .117-v
            else:
                u,v = point[a],point[b]
            uv.uv[index].vector = (.25+.5*(m%2)+.215*u,.25+.5*(m//2)+.215*v)
    obj = bpy.data.objects.new(NAME,mesh)
    scene.collection.objects.link(obj)
    ends = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        obj.vertex_groups.new(name=name).add(list(range(ends[i],ends[i+1])),1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['fred_id'] = 'U13'
    obj['observation'] = 'G04'
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = 'G04 • George pair, pivot at wall, 1.05 m above walk. Low elbow uphill (−X).'
    for tag in ('Streetscape','Utilities','U13'):
        obj.asset_data.tags.new(tag)
    scene.view_layers[0].objects.active = obj
    obj.select_set(True)


def seed(dest):
    blend,png = dest/'Meters.blend',dest/'T_Fred_Meters.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving editable meters and enamel')
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'U13 | George wall meters'
    scene.unit_settings.system = 'METRIC'
    paint(png)
    asset(scene,png)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((-.38,1,-.21)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 2.46
            view.region_3d.view_location = (-.06,-.1,-.25)
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__ == '__main__':
    if not bpy.app.background or '--seed' not in sys.argv:
        raise SystemExit('Seed in Blender background mode with -- --seed')
    seed(LIB)
