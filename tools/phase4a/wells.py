"""Seed T03 once. Edit Wells.blend thereafter.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/wells.py -- --seed
Omit --seed to check Wells.blend. --draft uses Saved/phase4a1/wells only.

W04/W05, C03/C15 and G02 owner views received 12 Dec 2026 (capture dates
unknown) are private comparisons only. Reuse the middle of the project's
procedural 3I soil map. Well sizes, summer leaf litter and chips are estimates.

Visual skins over the retained sidewalk. Orient local X along the curb.
Place the origin at grade plus the maximum positive pavement residual over
the footprint after applying the slope. Keep the single pavement collider.
"""
from math import sin, cos, tau, exp
from pathlib import Path
from random import Random
import json
import sys

import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Art/Library/Streetscape/Wells.blend"
QA = ROOT / "Saved/phase4a1/wells"
MAP = ROOT / "Art/MarketSquare/3I/Surfaces/T_MS_Soil_C.png"
WELLS = {"SM_Fred_TreeWell": (1.12,1.12), "SM_Fred_TreeWellStrip": (1.56,1.24)}
SOIL = "/Game/MarketSquare/StreetLife/M_MS_Soil"


def materials():
    mats = []
    for key, rgb in [
        ("Loam", (.052,.031,.016)), ("Shadow", (.018,.010,.006)),
        ("Bark", (.103,.052,.024)), ("Wood", (.194,.114,.052)),
        ("Oak", (.290,.163,.051)), ("Straw", (.413,.274,.093)),
        ("Olive", (.144,.160,.044)), ("Chestnut", (.155,.068,.021))
    ]:
        m = bpy.data.materials.new("M_Fred_Well"+key)
        m.diffuse_color = (*rgb,1)
        node = m.node_tree
        shader = node.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = (*rgb,1)
        shader.inputs['Roughness'].default_value = .94 if len(mats)<4 else .79
        if not mats:
            m["fred_ue"] = SOIL
            tex = node.nodes.new('ShaderNodeTexImage')
            tex.location = (-480,210)
            tex.image = bpy.data.images.load(str(MAP))
            tex.image.alpha_mode = 'CHANNEL_PACKED'
            node.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
        mats.append(m)
    return mats


class Well:
    def __init__(self, name, width, depth, strip):
        self.name = name
        self.xyz, self.faces, self.slots = [], [], []
        self.parts = {}
        self.rand = Random(704 if strip else 320)
        self.a,self.b = width/2,depth/2
        self.strip = strip

    def face(self, slot, *indices):
        self.faces.append(indices)
        self.slots.append(slot)

    def bed(self):
        # Shallow irregular surface, with a turned-down edge. Each
        # outside vertex sits below grade even across local slope changes.
        rand = self.rand.uniform
        jitter = Random(319).uniform
        nx,ny = round(self.a*64),round(self.b*64)

        def coord(i,n,half):
            if i==0 or i==n:
                return -half if i==0 else half
            return (half-.018)*(2*(i-1)/(n-2)-1)

        for j in range(ny+1):
            for i in range(nx+1):
                x,y = coord(i,nx,self.a),coord(j,ny,self.b)
                edge = min(i,j,nx-i,ny-j)
                if edge==1:
                    x += jitter(-.005,.005)
                    y += jitter(-.005,.005)
                elif edge>1:
                    x += rand(-.005,.005)
                    y += rand(-.005,.005)
                if edge==0:
                    z = -.014
                elif edge==1:
                    z = .0032+rand(0,.0005)
                else:
                    mound = .006*exp(-16*(x*x+y*y))
                    z = .0055+mound+.00085*sin(16*x+1.1)*cos(27*y)+rand(-.0013,.0021)
                k = len(self.xyz)
                self.xyz.append((x,y,z))
                if i and j:
                    self.face(0,k-nx-2,k-nx-1,k,k-1)
        self.parts["Loam and buried edge"] = range(len(self.xyz))
        self.surface = BVHTree.FromPolygons(self.xyz,self.faces)

    def height(self,x,y):
        return self.surface.ray_cast(V((x,y,.1)),V((0,0,-1)))[0].z

    def litter(self):
        # Elliptical gusts catch the leaves on one side. More loose mulch
        # and leaves in the long George openings. Keep the trunk zone free.
        rand = self.rand.uniform
        def spot():
            while True:
                x = rand(.056-self.a,self.a-.056)
                y = rand(.056-self.b,self.b-.056)
                if x*x+y*y > .021:
                    return x,y
        for leaf,count in [(False,405 if self.strip else 226),(True,161 if self.strip else 67)]:
            first = len(self.xyz)
            centers = [spot() for _ in range(9)]
            for n in range(count):
                x,y = spot()
                if leaf and n%3:
                    cx,cy = self.rand.choice(centers)
                    x,y = cx*.82+x*.18,cy*.82+y*.18
                angle = rand(0,tau)
                c,s = cos(angle),sin(angle)
                length = rand(.038,.086) if leaf else rand(.012,.053)
                width = length*(rand(.17,.29) if leaf else rand(.049,.17))
                color = self.rand.choice([4,5,6,7,7,4] if leaf else [1,2,2,3,3,7])
                crown = rand(.002,.005) if leaf else rand(.0015,.004)
                shape = [(-.51,0),(-.38,.12),(-.25,.82),(.03,1),(.25,.69),(.42,.23),(.53,0)] if leaf else [
                    (-.5,0),(-.31,1),(.37,.89),(.5,0)]
                prev = None
                for along,span in shape:
                    a = length*along
                    row = []
                    for side in ((-1,0,1) if span else (0,)):
                        b = width*span*side*rand(.81,1.15)
                        u,v = x+c*a-s*b,y+s*a+c*b
                        # Tips and one edge touch or tuck under the soil.
                        rise = (crown if side==0 else rand(-.0005,.0014))*span
                        if along < 0 and not span:
                            rise = -.00055
                        elif along > 0 and not span:
                            rise = rand(.00025,.0038) if leaf else -.00031
                        row.append(len(self.xyz))
                        self.xyz.append((u,v,self.height(u,v)+rise))
                    if prev:
                        for j in range(2):
                            if len(prev)==1:
                                self.face(color,prev[0],row[j],row[j+1])
                            elif len(row)==1:
                                self.face(color,prev[j],row[0],prev[j+1])
                            else:
                                self.face(color,prev[j],row[j],row[j+1],prev[j+1])
                    prev = row
            self.parts["Leaves" if leaf else "Mulch chips"] = range(first,len(self.xyz))

    def link(self,scene,mats):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.xyz,[],self.faces)
        mesh.update()
        assert not mesh.validate()
        for m in mats:
            mesh.materials.append(m)
        for poly,slot in zip(mesh.polygons,self.slots,strict=True):
            poly.material_index = slot
            poly.use_smooth = slot==0 and all(self.xyz[i][2]>0 for i in poly.vertices)
        # The surrounding brick band in T_MS_Soil_C starts 0.36 from
        # centre. A margin also protects the crop at lower mip levels.
        uv = mesh.uv_layers.new(name="UVMap")
        for loop in mesh.loops:
            x,y,_ = self.xyz[loop.vertex_index]
            u,v = .33*x/self.a,.33*y/self.b
            if self.strip:
                u,v = -v,u
            uv.uv[loop.index].vector = (.5+u,.5+v)
        obj = bpy.data.objects.new(self.name,mesh)
        scene.collection.objects.link(obj)
        obj.location.x = .72 if self.strip else -.78
        obj["fred_collision"] = "none"
        obj["source"] = "T03 | 3I procedural soil. W04 W05 C03 C15 G02. Dimensions and litter estimated."
        obj.asset_mark()
        obj.asset_data.description = "Open loam. Grade plus positive residual at centre. Align X along curb."
        for key,idx in self.parts.items():
            obj.vertex_groups.new(name=key).add(list(idx),1.,'REPLACE')


def seed(path):
    if path.exists() and path.parent!=QA:
        raise FileExistsError(f"Preserving authored {path}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "T03 | Open soil"
    scene.unit_settings.system = 'METRIC'
    mats = materials()
    for name,(w,d) in WELLS.items():
        well = Well(name,w,d,name.endswith('Strip'))
        well.bed()
        well.litter()
        well.link(scene,mats)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = V((0,1,-1.38)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 3.8
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=True,compress=True)


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    pic = bpy.data.images[MAP.name]
    assert pic.filepath.startswith('//') and Path(bpy.path.abspath(pic.filepath)).resolve()==MAP
    report = dict(blender=bpy.app.version_string)
    for name,size in WELLS.items():
        obj = bpy.data.objects[name]
        m = obj.data
        assert m.name==name and obj.asset_data and obj['fred_collision']=='none'
        assert m.materials[0]['fred_ue']==SOIL
        assert not m.validate() and all(abs(a-b)<1.e-5 for a,b in zip(obj.dimensions,size))
        uv = m.uv_layers.active.uv
        for tri in m.loop_triangles:
            a,b,c = [uv[i].vector for i in tri.loops]
            assert tri.area>1.e-9 and (b-a).cross(c-a)>1.e-9
        report[name] = dict(triangles=len(m.loop_triangles), vertices=len(m.vertices),
                            dimensions=list(obj.dimensions), top=max(v.co.z for v in m.vertices),
                            min_soil=min(m.vertices[i].co.z for p in m.polygons if p.use_smooth for i in p.vertices))
    print(report)
    (QA/(path.stem+'.json')).write_text(json.dumps(report,indent=2))


if __name__ == '__main__':
    QA.mkdir(exist_ok=True,parents=True)
    destination = QA / "Draft.blend" if "--draft" in sys.argv else OUT
    if "--seed" in sys.argv or "--draft" in sys.argv:
        seed(destination)
    check(destination)
