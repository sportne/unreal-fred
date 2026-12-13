"""Market Square 3I cast iron and street furniture, in metres.

blender -b --factory-startup --python-exit-code 1 -P tools/phase3i/iron.py
Rebuilds the owned Blender assembly and the Unreal transfer from the approved
square coordinates. Rendered replacements use the 3G collision proxies.

R04 Wiley 2018, R07 museum drone, Wilson October 2022 R14/R27 (CC BY-NC 2.0),
R23 and owner's undated R35 were visual references only. All shapes and
interpretive motifs are original. Finish, profiles and dimensions are estimates.
No photographic pixels, copied panel graphics or text enter the assets.
"""
from collections import Counter
from math import cos, sin, pi, radians, atan2
from pathlib import Path
import json
import hashlib
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/phase3f'))
import square as site

FILE = ROOT / 'Art/MarketSquare/3I/Ironwork.blend'
OUT = ROOT / 'Saved/phase3i/site/iron.json'
REPORT = ROOT / 'Saved/phase3i/iron/validation.json'
HIDE = ['SM_MarketRail','SM_MarketAlleyLamps','SM_MarketLanternGlass',
        'SM_MarketBenches','SM_MarketBins','SM_MarketLecterns',
        'SM_MarketLecternPanels','SM_ChurchIron','SM_WilliamRail']
IRON, PANE, OPALE, ENAMEL, CREAM, LINER = (
    'MSI_Cast','MSI_Smoke','MSI_Opal','MSI_Enamel','MSI_Parchment','MSI_Liner')
COLORS = {IRON:[.023,.028,.035,.365,.28], PANE:[.22,.253,.263,.23,.12],
          OPALE:[.69,.616,.423,.38,.04], ENAMEL:[.028,.137,.164,.43,.06],
          CREAM:[.68,.507,.273,.53,.01], LINER:[.008,.010,.013,.74,.0]}
meshes, instances = [], []


def circle(n, start=0):
    return [(cos(start+2*pi*i/n),sin(start+2*pi*i/n)) for i in range(n)]


class Part:
    def __init__(self, key):
        self.key = key
        self.name = 'SM_MSI_'+key
        self.verts, self.faces, self.slots, self.mats = [], [], [], []

    def shell(self, rings, mat=IRON, closed=False):
        # Ring axes follow the extrusion; every solid has two capped ends.
        if mat not in self.mats:
            self.mats.append(mat)
        n = len(rings[0])
        base = len(self.verts)
        for ring in rings:
            assert len(ring)==n
            self.verts.extend([[round(float(v),6) for v in p] for p in ring])
        start=base
        if not closed:
            for i in range(1,n-1):
                self.faces.append([base,base+i+1,base+i])
        for _ in rings[1:]:
            for i in range(n):
                a,b = base+i,base+(i+1)%n
                self.faces.extend([[a,b,b+n],[a,b+n,a+n]])
            base += n
        if closed:
            for i in range(n):
                j=(i+1)%n
                self.faces.extend([[base+i,base+j,start+j],[base+i,start+j,start+i]])
        else:
            for i in range(1,n-1):
                self.faces.append([base,base+i,base+i+1])
        self.slots.extend([self.mats.index(mat)]*(len(self.faces)-len(self.slots)))

    def box(self,x,X,y,Y,z,Z,mat=IRON,slope=0):
        assert x<X and y<Y and z<Z
        self.shell([[(a,b,h+slope*a) for a,b in ((x,y),(X,y),(X,Y),(x,Y))]
                    for h in (z,Z)],mat)

    def turn(self,rz,n=10,x=0,y=0,mat=IRON):
        self.shell([[(x+a*r,y+b*r,z) for a,b in circle(n,pi/n)] for r,z in rz],mat)

    def post(self,x,y,z,Z,r,n=8,mat=IRON):
        self.turn([(r,z),(r,Z)],n,x,y,mat)

    def sweep(self,points,profile,axis=(0,1,0),mat=IRON):
        # A fixed transverse vector defines the bend plane.
        pts = [Vector(p) for p in points]
        a = Vector(axis)
        rings=[]
        for i,p in enumerate(pts):
            tangent = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            b = tangent.cross(a).normalized()
            assert b.length>.999
            rings.append([p+a*u+b*v for u,v in profile])
        self.shell(rings,mat)

    def tube(self,pts,r,n=8,axis=(0,1,0)):
        self.sweep(pts,[(u*r,v*r) for u,v in circle(n)],axis)

    def place(self,x,y,z,yaw=0):
        if not any(m['name']==self.name for m in meshes):
            # Non-textured materials, nonsingular projection on planar faces.
            uv = [[round(a+.23571*c,7),round(-b+.56121*c,7)] for a,b,c in self.verts]
            meshes.append(dict(name=self.name,vertices=self.verts,faces=self.faces,
                               slots=self.slots,materials=self.mats,uv0=uv))
        instances.append(dict(name='MSI_%s_%02d'%(self.key,len(instances)+1),
                              mesh=self.name,position=[float(x),float(y),float(z)],
                              yaw=float(yaw),scale=[1,1,1]))


def lanterns():
    lamp=Part('FredericksburgLantern')
    # 2018 side view shows the plinth, bands, ladder rests and four-sided hood.
    lamp.box(-.142,.142,-.142,.142,-.048,.039)
    lamp.turn([(.143,.036),(.143,.118),(.126,.143),(.119,.404),
               (.106,.443),(.118,.45),(.118,.466),(.092,.484),(.071,.523),
               (.063,.568),(.055,.856),(.066,.861),(.066,.884),(.054,.90),
               (.044,2.739),(.060,2.75),(.06,2.774),(.085,2.83),
               (.099,2.847),(.099,2.881)],12)
    for x,y in circle(4,pi/4):
        lamp.post(x*.157,y*.157,.036,.057,.011,6)
    lamp.tube([(0,-.159,2.605),(0,.159,2.605)],.012,8,(1,0,0))
    for y in (-.16,.16):
        lamp.post(0,y,2.593,2.627,.016,6)
    lamp.turn([(.153,2.867),(.153,2.893)],4)
    lamp.turn([(.135,2.892),(.287,3.251)],4,mat=PANE)
    for x,y in circle(4,pi/4):
        lamp.tube([(.14*x,.14*y,2.882),(.297*x,.297*y,3.258)],.014,6)
    # One central porcelain globe, neck seated inside a raised cast socket.
    # The four outward facing panes get a 20% transparent tint at import.
    lamp.turn([(.071,2.883),(.071,2.917),(.05,2.93),(.031,2.936),
               (.031,2.981),(.038,2.986),(.038,3.001),(.03,3.008)],10)
    lamp.turn([(.024,2.998),(.024,3.025),(.032,3.049),(.052,3.084),
               (.059,3.108),(.058,3.128),(.05,3.145),(.036,3.159),
               (.019,3.167),(.006,3.169)],12,mat=OPALE)
    lamp.turn([(.302,3.242),(.312,3.255),(.312,3.273),(.293,3.282),
               (.114,3.461),(.115,3.478),(.093,3.485)],4)
    lamp.turn([(.068,3.48),(.068,3.51),(.092,3.516),(.043,3.55),
               (.037,3.571),(.046,3.588),(.012,3.659)],8)
    for x,y in circle(4,pi/4):
        lamp.shell([[(x*r+.019*a,y*r+.019*b,z) for a,b in circle(4)] for r,z in
                    [(.017,3.575),(.045,3.618)]]+
                   [[(x*.065+.002*a,y*.065+.002*b,3.658) for a,b in circle(4)]])
    for x,y in [*site.LAMPS,(site.ROW_CENTERS[0]-.65,site.COL_CENTERS[1]-.65),
                (site.ROW_CENTERS[0]-.65,site.COL_CENTERS[5]+.65)]:
        lamp.place(x,y,site.court_grade(x,y))
    lamp.place(90.83,59.02,19.79)


def strip(w,h):
    return [(-w,-h),(w,-h),(w,h),(-w,h)]


def furniture():
    bench=Part('RibbonBench')
    # A continuous ribbon of cast slats rolls over the front edge.
    profile=[(.247,.358),(.247,.396),(.225,.430),(.182,.439),
             (-.109,.422),(-.160,.437),(-.186,.472),(-.213,.534),
             (-.255,.789),(-.273,.827),(-.306,.842),(-.326,.839)]
    for y in np.linspace(-.88,.88,29):
        bench.sweep([(x,y,z) for x,z in profile],strip(.017,.009))
    for x,z in [(.21,.407),(-.136,.408),(-.262,.805)]:
        bench.box(x-.017,x+.017,-.909,.909,z-.018,z+.018)
    for y in (-.85,.85):
        for x,dx,h in [(-.206,.037,.532),(.181,-.045,.62)]:
            bench.box(x-.051,x+.051,y-.041,y+.041,-.07,.037)
            bench.sweep([(x,y,.026),(x+dx,y,.209),(x,y,h)],strip(.023,.022))
        bench.tube([(-.206,y,.522),(-.232,y,.7)],.018)
        bench.box(-.211,.201,y-.026,y+.026,.372,.407)
    for y in (-.85,0,.85):
        bench.tube([(-.232,y,.604),(-.171,y,.645),(.127,y,.654),(.169,y,.637),
                    (.185,y,.601),(.185,y,.434)],.021)
    bin=Part('FlutedWastebasket')
    bin.shell([[(a*r,b*r,z) for a,b in circle(16)] for r,z in
               [(.205,-.064),(.206,.106),(.235,.512),(.244,.613),
                (.216,.613),(.194,.393),(.18,-.064)]],LINER,closed=True)
    bin.post(0,0,.062,.073,.193,16,LINER)
    for a,b in circle(20):
        bin.sweep([(a*r,b*r,z) for r,z in
                   [(.205,.015),(.243,.552),(.26,.656),(.293,.727)]],
                  strip(.016,.012),(-b,a,0))
    for r,z in [(.224,.043),(.25,.523),(.304,.72)]:
        bin.shell([[(a*R,b*R,h) for a,b in circle(20)] for R,h in
                   [(r,z-.012),(r,z+.013),(r-.032,z+.013),(r-.032,z-.012)]],closed=True)
    for y,d in [(34.59,1.36),(52.81,-1.36)]:
        bench.place(56.,y,site.court_grade(56.,y))
        bin.place(56.,y+d,site.court_grade(56.,y+d))
    for i,y in enumerate([39.12,48.28]):
        sign=Part('InterpretiveStand'+('West','East')[i])
        for b in (-.434,.434):
            sign.box(-.05,.03,b-.032,b+.032,-.081,.908)
            sign.box(-.079,.059,b-.059,b+.059,-.036,.026)
            sign.tube([(-.01,b,.634),(.177,b,.933)],.013)
        # Sloping fascia and a narrow dark reveal. The light/dark linework
        # is an original abstract museum silhouette or a schematic court plan.
        def plaque(u,U,v,V,z,Z,m=IRON):
            sign.box(u,U,v,V,z,Z,m,.235/.58)
        plaque(-.29,.29,-.552,.552,.904,.95)
        for s in (-.531,.531):
            plaque(-.295,.295,s-.026,s+.026,.883,.979)
        plaque(-.275,.275,-.507,.507,.947,.96,ENAMEL)
        plaque(-.258,.257,-.487,.221,.957,.965,CREAM)
        plaque(-.131,.233,-.465,.199,.962,.97,ENAMEL)
        motif=CREAM
        if i==0:
            for a,b,h in [(-.41,-.278,.10),(-.27,.003,.171),(.012,.145,.10)]:
                plaque(-.091,h,a,b,.967,.976,motif)
            for j in range(8):
                b=-.397+j*.069
                plaque(-.093,-.032,b,b+.041,.974,.978,ENAMEL)
            for j in range(4):
                b=-.243+j*.062
                plaque(.074,.138,b,b+.030,.974,.978,ENAMEL)
        else:
            for j in range(7):
                for k in range(4):
                    a,b=-.093+.077*k,-.41+.081*j
                    plaque(a,a+.055,b,b+.06,.968,.975,motif)
        for j in range(3):
            plaque(.112+j*.04,.125+j*.04,.26,.462-.038*j,.958,.969,motif)
        sign.place(55.75,y,site.court_grade(55.75,y))


def rails():
    def foot(m,x,y,z,H):
        m.post(x,y,z-.115,H,.020)
        m.turn([(.048,z-.025),(.048,z+.018),(.037,z+.026),(.025,z+.033)],8,x,y)
        m.post(x,y,H-.045,H-.017,.024)
    def grip(m,pts,axis=(0,1,0)):
        m.sweep(pts,[(-.024,-.016),(.024,-.016),(.029,.001),(.019,.015),
                     (-.019,.015),(-.029,.001)],axis)
    # Keep the 3G grip runs. Center intermediate feet clear of vertical risers.
    rail=Part('TerraceHandrail')
    a,b=site.FOOT-.22,site.RUNS[-1]+.22
    L=b-a
    grip(rail,[(0,0,.914),(L,0,2.354)])
    for x,z in [(.055,-.003),((site.RUNS[4]+site.RUNS[5])/2-a,5*site.RISE),
                (L-.055,9*site.RISE)]:
        foot(rail,x,0,z,.914+1.44*x/L)
    for y in site.RAILS:
        rail.place(a,y,site.FLOOR)
    # Paired lower ramp rails reuse one profile and one road grade.
    ramp=Part('RampRail')
    stations=[55.35,56.6,57.9,59.15,60.6,62.1,63.6,65.1,66.6,68.1,69.3,70.25,71.55,72.82]
    first=stations[0]
    z0=site.side_grade(first,57.3)
    points=[]
    for x in stations:
        z=site.side_grade(x,57.3)-z0
        foot(ramp,x-first,0,z,z+.903)
        points.append((x-first,0,z+.903))
    grip(ramp,points)
    for y in (57.40,58.68):
        ramp.place(first,y,z0)

    divider=Part('ChurchDivider')
    grip(divider,[(0,0,.94),(5.83,0,3.66)])
    # Landing bases sampled on the sloping SM_ChurchPassage and Threshold.
    church_steps=[(83.35+.34*(i-.5)-83.1,.17*i) for i in (3,7,10,13)]
    for x,base in [(0,-.0106),*church_steps,(5.83,2.7492)]:
        z=x*2.72/5.83
        foot(divider,x,0,base,z+.94)
    divider.place(83.10,57.56,16.96)
    gate=Part('PassageBarrier')
    foot(gate,0,0,0,.99)
    gate.turn([(.029,.964),(.029,.99),(.018,1.003)],8)
    for h in (.196,.88):
        gate.box(-.018,.018,0,1.05,h-.019,h+.019)
    for y in np.linspace(.11,.94,7):
        gate.post(0,y,.2,.881,.011,6)
    for x,z in [(83.1,16.9671),(88.93,19.7276)]:
        gate.place(x,56.51,z)
    rack=Part('LoopRack')
    path=[(0,0,-.08)]
    for y,z,start in [(.154,.667,pi),(.445,.346,pi),(.736,.667,pi)]:
        sign=-1 if y==.445 else 1
        for angle in np.linspace(start,0,11):
            path.append((0,y+.143*cos(angle),z+sign*.143*sin(angle)))
    path.append((0,.89,-.08))
    # Join straight uprights and semicircular bends at tangent endpoints.
    path[0]=(0,.011,-.08)
    path[-1]=(0,.879,-.08)
    rack.tube(path,.022,8,(1,0,0))
    for y,z in [(.011,.0294),(.879,.0046)]:
        rack.post(0,y,z-.026,z+.015,.053)
    rack.place(89.53,56.59,19.76)
    flight=Part('WilliamStairRail')
    grip(flight,[(0,0,.934),(4.26,0,2.694)])
    william_steps=[(86.5+4*i/11-86.37,.16*i) for i in (3,5,8)]
    for x,base in [(.05,0),*william_steps,(4.21,1.76)]:
        foot(flight,x,0,base,.934+1.76*x/4.26)
    for y in (20.53,24.19):
        flight.place(86.37,y,16.86)
    street=Part('WilliamReturn')
    grip(street,[(0,0,.934),(0,2.7,1.334)],axis=(1,0,0))
    # The walk rises faster than the straight top rail, then levels out.
    for y,z in [(.04,18.6497),(1.36,18.9718),(2.6,19.05)]:
        foot(street,0,y,z-18.62,.4*y/2.7+.934)
    street.place(90.52,24.36,18.62)


def build():
    lanterns()
    furniture()
    rails()
    proxy=json.loads((ROOT/'Saved/phase3f/site/square.json').read_bytes())
    assert set(HIDE) <= {m['name'] for m in proxy['meshes']}
    counts=Counter(i['mesh'] for i in instances)
    assert len(counts)==len(meshes) and len(set(i['name'] for i in instances))==len(instances)
    stats={}
    for m in meshes:
        k=m['name']
        xyz=np.array(m['vertices'])
        tri=np.array(m['faces'])
        lengths=np.linalg.norm(np.cross(xyz[tri[:,1]]-xyz[tri[:,0]],xyz[tri[:,2]]-xyz[tri[:,0]]),axis=1)
        assert lengths.min()>1e-7,(k,lengths.min())
        uv=np.array(m['uv0'])[tri]
        a,b=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]
        assert np.min(abs(a[:,0]*b[:,1]-a[:,1]*b[:,0]))>1e-10,k
        edges=Counter((face[i-1],face[i]) for face in m['faces'] for i in range(3))
        assert all(edges[(b,a)]==c==1 for (a,b),c in edges.items())
        stats[k]=dict(triangles=len(tri),slots=len(m['materials']),placements=counts[k])
    data=dict(materials=COLORS,meshes=meshes,instances=instances,hide=HIDE)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    raw=json.dumps(data,separators=(',',':'),allow_nan=False).encode()
    OUT.write_bytes(raw)
    digest=hashlib.sha256(raw).hexdigest()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='Market Square | Cast iron'
    scene.unit_settings.system='METRIC'
    scene['source']='Original geometry. 3G estimated placement, 2022 3DEP and 2026 VGIN control.'
    scene['transfer_sha256']=digest
    for key,(r,g,b,rough,metal) in COLORS.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(r,g,b,.2 if key==PANE else 1.)
        mat.roughness=rough
        mat.metallic=metal
        bs=mat.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=mat.diffuse_color
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
        bs.inputs['Alpha'].default_value=mat.diffuse_color[3]
        if key==PANE:
            mat.use_backface_culling=True
    for m in meshes:
        k=m['name']
        mesh=bpy.data.meshes.new(k)
        mesh.from_pydata(m['vertices'],[],m['faces'])
        mesh.update()
        assert not mesh.validate(),k
        for key in m['materials']:
            mesh.materials.append(bpy.data.materials[key])
        for face,slot in zip(mesh.polygons,m['slots']):
            face.material_index=slot
        UV=mesh.uv_layers.new(name='UVMap')
        for loop in mesh.loops:
            u,v=m['uv0'][loop.vertex_index]
            UV.uv[loop.index].vector=(u,1-v)
        mesh.asset_mark()
        mesh.asset_data.tags.new('Market Square')
        mesh.asset_data.description='Original metric street furniture. Local origin for placement at grade.'
        collection=bpy.data.collections.new(k[7:])
        scene.collection.children.link(collection)
        for rec in instances:
            if rec['mesh']!=k:
                continue
            obj=bpy.data.objects.new(rec['name'],mesh)
            u,v,z=rec['position']
            obj.location=site.world(u,v,z)
            obj.rotation_euler.z=atan2(-1,-2)+radians(rec['yaw'])
            collection.objects.link(obj)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            view=space.region_3d
            view.view_location=site.world(56,50.65,15.93)
            view.view_rotation=Vector((1.8,1.9,-.8)).to_track_quat('-Z','Y')
            view.view_distance=6.2
            space.shading.color_type='MATERIAL'
            space.overlay.show_overlays=False
    FILE.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE))
    bpy.ops.wm.open_mainfile(filepath=str(FILE))
    for m in meshes:
        mesh=bpy.data.meshes[m['name']]
        assert mesh.asset_data and mesh.users>=counts[mesh.name]
        assert [list(f.vertices) for f in mesh.polygons]==m['faces']
        assert [f.material_index for f in mesh.polygons]==m['slots']
        assert np.max(abs(np.array([v.co[:] for v in mesh.vertices])-m['vertices']))<.000002
    for i in instances:
        obj=bpy.data.objects[i['name']]
        assert (obj.location-Vector(site.world(*i['position']))).length<.00001
    result=dict(meshes=len(meshes),placements=len(instances),
                placed_triangles=sum(v['triangles']*v['placements'] for v in stats.values()),
                placed_sections=sum(v['slots']*v['placements'] for v in stats.values()),
                transfer_sha256=digest,assets=stats)
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.write_text(json.dumps(result,indent=2))
    print(result)


if __name__=='__main__':
    build()
