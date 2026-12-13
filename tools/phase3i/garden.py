"""Generate Market Square's editable broadleaf planting in Blender 5.2.

Run blender -b --factory-startup --python-exit-code 1 -P tools/phase3i/garden.py.
Original procedural assets. No photographic inputs to texture generation.
Photos inform scale only: Wilson (October 2022, CC BY-NC 2.0), Brown
(June 2026, Fredericksburg Free Press), the museum aerial (undated),
and Wiley (2018), for local comparison. Summer growth, plant varieties,
well occupancy and bed heights are estimates. The approved square controls
placement. Underlying grades derive from USGS 3DEP (2022, public domain).
"""
from pathlib import Path
import sys, hashlib, json
from math import sin, cos, pi, sqrt, radians
from random import Random
import numpy as np
import bpy
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tools/phase3b'), str(ROOT/'tools/phase3f')]
from brick_maps import png, smooth
import square
OUT = ROOT/'Art/MarketSquare/3I'
SITE = ROOT/'Saved/phase3i/site'
QA = ROOT/'Saved/phase3i/garden'
SOURCE = SITE/'garden.json'
BLEND = OUT/'Planting.blend'
BARK, LEAF, DUFF = 'MSG_Bark', 'MSG_Leaf', 'MSG_Loam'
MATS = {BARK:[.113,.077,.049,.90,0], LEAF:[.115,.295,.052,.78,0], DUFF:[.052,.031,.016,.94,0]}
MASK = {LEAF:'T_MSG_Sprays.png'}
TEXTURE = {BARK:'T_MSG_Bark.png'}
HIDE = ['SM_MarketTrunks','SM_MarketCrowns','SM_MarketSunLeaves','SM_WilliamHedge']
Z = V((0,0,1))
X = V((1,0,0))
TAU = 2*pi
for directory in (OUT,SITE,QA):
    directory.mkdir(parents=True,exist_ok=True)


def bark():
    # Multiscale, anisotropic grain. Interpolate toroidally on both axes.
    rng = np.random.default_rng(403)
    t = (np.arange(1024)+.5)/1024
    stripe = t[None,:]
    high = t[:,None]
    def f(x,y,shift=0):
        grid = rng.uniform(-1,1,(y,x))
        u,v = (stripe + shift)*x, high*y
        i,j = np.floor(u).astype(int), np.floor(v).astype(int)
        a,b = smooth(u-i),smooth(v-j)
        def blend(k):
            return (1-a)*grid[k%y,i%x]+a*grid[k%y,(i+1)%x]
        return blend(j)*(1-b)+blend(j+1)*b
    bend = .009*f(6,4)+.003*f(20,13)+.001*f(97,120)
    tone = 1+.12*f(12,5,bend)+.12*f(36,8,bend)+.12*f(103,31,bend)
    tone += .11*f(280,155,bend)+.14*f(732,913)
    tone -= .49*smooth((f(118,12,bend)-.39)*2.75)
    tone += .22*smooth((f(94,26,bend)-.28)*2.4)
    lichen = smooth((f(10,7)+.40*f(36,25)+.16*f(283,477)-.71)*4)
    rgb = tone[...,None]*np.array([98.,81.,67.]) + lichen[...,None]*np.array([10,16,12])
    png(OUT/TEXTURE[BARK],rgb/255)
    return [float(abs(rgb[0]-rgb[-1]).mean()),float(abs(rgb[:,0]-rgb[:,-1]).mean())]


def atlas():
    # Four hand-shaped branching recipes, using a cutout atlas in sRGB.
    # The coordinate along each leaflet drives its stem, veins and taper.
    rng = Random(851)
    rand = rng.uniform
    image = np.zeros((1024,1024,4))
    cover = []
    for n in range(4):
        bounds = 512
        y,x = divmod(n,2)
        patch = image[y*512:y*512+512,x*512:x*512+512]
        main = np.array([(81,128,56),(107,152,58),(118,156,61),(79,121,50)][n],float)
        patch[:,:,:3] = main*.81
        def paint(p,q,w,rgb,blade=False):
            # Coordinates in the unit square, y up. Exclude the atlas gutter.
            radius = 1.3*w+.006
            a,b = np.maximum(6,np.floor(512*(np.minimum(p,q)-radius))).astype(int)
            c,d = np.minimum(506,np.ceil(512*(np.maximum(p,q)+radius))).astype(int)
            if a>=c or b>=d:return
            u=(np.arange(a,c)[None,:]+.5)/512-p[0]
            v=(np.arange(b,d)[:,None]+.5)/512-p[1]
            dx,dy = q-p
            length = np.hypot(dx,dy)
            t=(dx*u+dy*v)/(length*length)
            l=(dx*v-dy*u)/(w*length)
            if blade:
                curve = rand(-.28,.28)
                mid = np.sin(np.clip(t,0,1)*pi)
                l+=mid*curve
                width = mid**.76*(1.15-.31*t) + .032*np.sin(59*t)
                ridge = .85+.11*(l>0) + .10*t + .18*np.exp(-(l/.068)**2)
                ridge+=.055*np.maximum(0.,np.cos(31*t-6*abs(l)))**6
                color = rgb*ridge[...,None]
            else:
                width = 1-.52*t
                color = rgb
            mask = (t>=0)&(t<=1)&(abs(l)<width)
            target = patch[512-d:512-b,a:c][::-1]
            target[mask,:3] = color[mask] if color.ndim==3 else color
            target[mask,3] = 255
        stem = np.array([73.,76.,37.])
        def center(t):
            return np.array([.5+.027*sin(n+3*t)*t,.025+t*.87])
        sprigs=[]
        for i in range(9):
            t = (i+1)/9
            paint(center(t-1/9),center(t),.009-.004*t,stem)
        for side in (-1,1):
            for j in range(6):
                t = .086+j*.126+rand(-.046,.046)
                l = (.23+.18*sin((t+.07)*pi))*(1-.43*t**3)
                a = center(t)
                b = a+[side*l*rand(.82,.98),rand(.12,.22)]
                sprigs.append((a,b))
        sprigs.append((center(.40),center(1)))
        rng.shuffle(sprigs)
        for a,b in sprigs:
            paint(a,b,.0053,stem)
            d=b-a
            d/=np.linalg.norm(d)
            count = 6 if n==3 else 5
            for i in range(count):
                for sign in (-1,1):
                    t = .07+i*(.80/count)+rand(-.045,.045)
                    p = a*(1-t)+b*t
                    angle = sign*rand(.53,1.51)
                    e = np.array([cos(angle)*d[0]-sin(angle)*d[1], sin(angle)*d[0]+cos(angle)*d[1]])
                    length = rand(.097,.173)*(1-.25*t)
                    if n==3:length*=.84
                    q = p+length*e
                    q = np.clip(q,.038,.962)
                    if np.linalg.norm(q-p)<.035:continue
                    tone = rand(.70,1.23)*(.85+.22*p[1])
                    color = main*tone+np.array([rand(-12,12),rand(-4,5),rand(-6,7)])
                    paint(p,q,length*rand(.153,.234),color,True)
            paint(b,b+.075*d,.017,main*rand(.86,1.1),True)
        cover.append(float((patch[...,3]>0).mean()))
    png(OUT/MASK[LEAF], image/255)
    return cover


class Mesh:
    def __init__(self, key, solid=BARK):
        self.name = 'SM_MSG_'+key
        self.vertices, self.uv, self.tri, self.slots = [], [], [], []
        self.mat = [solid,LEAF]
    def put(self, p, s, t):
        self.vertices.append(tuple(round(a,6) for a in p))
        self.uv.append((round(s,6),round(t,6)))
        return len(self.vertices)-1
    def face(self,a,b,c,slot=0):
        self.tri.append((a,b,c))
        self.slots.append(slot)
    def branch(self,points,radii,sides,phase):
        # Parallel-transport the cross section. Duplicate the UV seam only.
        last = None
        u = V((cos(phase),sin(phase),0))
        height = 0.
        for i,(p,r) in enumerate(zip(points,radii)):
            if i:height+=(p-points[i-1]).length
            tangent = (points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
            u = (u-tangent*u.dot(tangent)).normalized()
            v = tangent.cross(u)
            ring=[]
            for j in range(sides+1):
                t = TAU*j/sides
                radius = r*(1+.064*cos(5*t+phase)+.043*sin(3*t-phase))
                a = p + radius*(u*cos(t)+v*sin(t))
                ring.append(self.put(a, j/sides,phase-height/1.4))
            if last:
                for j in range(sides):
                    self.face(last[j],last[j+1],ring[j+1])
                    self.face(last[j],ring[j+1],ring[j])
            last = ring
        # Split the end grain from the cylindrical unwrap. A shared rim would
        # sample a single bark scanline, collapsing the cap's tangent basis.
        cap=[self.put(self.vertices[ring[j]], .5+.35*cos(TAU*j/sides),
                      .5-.35*sin(TAU*j/sides)) for j in range(sides)]
        for k in range(1,sides-1):
            self.face(cap[0],cap[k],cap[k+1])
    def spray(self,p,az,tilt,length,width,twist,choice):
        # Two folded wings meet at a raised leaf stem. Normals point upward.
        d=V((cos(az)*cos(tilt),sin(az)*cos(tilt),sin(tilt)))
        side=V((sin(az),-cos(az),0))
        lift=side.cross(d)
        right = side*cos(twist)+lift*sin(twist)
        crease=right.cross(d)
        x,y=choice%2,choice//2
        base=p-d*.042*length
        first=len(self.vertices)
        for h in (0,1):
            for j in (-1,0,1):
                pos=base+d*(h*length)+j*width*.5*right-abs(j)*width*(.075+.08*h)*crease
                self.put(pos,(x+.5+.5*j)/2,(y+1-h)/2)
        for i in range(first,first+2):
            self.face(i,i+1,i+4,1)
            self.face(i,i+4,i+3,1)
    def output(self):
        return dict(name=self.name,vertices=self.vertices,faces=self.tri,
                    uv0=self.uv,slots=self.slots,materials=self.mat)


def tree(i):
    rng = Random(350+i)
    rand=rng.uniform
    mesh=Mesh(('ElmForm','OpenForm','VaseForm')[i])
    first=1.79+.10*i
    lean=V((rand(-.10,.10),rand(-.10,.10),0))
    centers=[V((0,0,-.055)),lean*.03+Z*.17,lean*.38+Z*.91,
             lean+Z*first,lean*.56+Z*2.86,lean*1.71+Z*3.76,lean*3.01+Z*4.63]
    mesh.branch(centers,[.156,.113,.097,.086,.067,.045,.014],12,rand(0,TAU))
    for j in range(5):
        az=j*TAU/5+rand(-.38,.38)
        r=V((cos(az),sin(az),0))
        mesh.branch([r*.37-Z*.025,r*.18+Z*.009,r*.065+Z*.27],
                    [.022,.048,.049],6,az)
    # Whorls of rising limbs. The tree retains an open bowl above head height.
    for j in range(10):
        az=2.39996*j+rand(-.17,.17)
        r=V((cos(az),sin(az),0))
        across=V((-r.y,r.x,0))
        level=j/9
        root=3+min(2,int(level*2.75))
        start=centers[root].lerp(centers[root+1],rand(.05,.76))
        reach=rand(1.15,1.57)*(1-.50*level**2)
        tip=r*reach+Z*(3.29+1.91*level+rand(-.22,.21))
        a=start.lerp(tip,.33)+across*rand(-.11,.11)+Z*.06
        b=start.lerp(tip,.69)+across*rand(-.16,.16)+Z*rand(-.06,.16)
        mesh.branch([start,a,b,tip],[.053-.028*level,.038-.017*level,.023,.009],7,az)
        for k in range(4):
            if k==0:base=a.lerp(b,.66)
            elif k==1:base=b
            elif k==2:base=b.lerp(tip,.52)
            else:base=tip
            direction=az+(-1 if k%2 else 1)*rand(.69,1.59)
            spoke=V((cos(direction),sin(direction),0))
            end=base+spoke*rand(.24,.51)+Z*rand(.08,.45)
            bend=base.lerp(end,.45)+Z*.085
            mesh.branch([base,bend,end],[.019,.011,.004],4,direction)
            for m in range(6):
                origin=[base,bend,bend,end,end,end][m]
                yaw=direction+2.40*m+rand(-.55,.55)
                pitch=rand(-.51,1.29)+level*.16
                length=rand(.82,1.28)
                if origin.z<3.19:pitch=max(pitch,.04)
                width=length*rand(.88,1.18)
                if (origin+V((cos(yaw),sin(yaw),0))*length*cos(pitch)).xy.length>2.26:
                    pitch=max(pitch,rand(.89,1.27))
                if origin.z+length*sin(pitch)-width*.4<2.37:
                    pitch=.48
                choice=rng.choices([0,1,2],weights=[.64-.5*level,.34,.12+.35*level])[0]
                mesh.spray(origin,yaw,pitch,length,width,rand(-1.21,1.21),choice)
    return mesh.output()


def hedge(pocket):
    # A single reusable grouping per bed width. Keep a shallow dark soil lip.
    rng=Random(290+pocket)
    rand=rng.uniform
    mesh=Mesh('PocketBed' if pocket else 'StreetBed',DUFF)
    x,y=(.77,.99) if pocket else (.56,.88)
    corners=[(-x,-y),(x,-y),(x,y),(-x,y)]
    for u,v in corners:
        mesh.put((u,v,.045),u,v)
    # Unwrap the vertical skirts by wall distance and height.
    for j,(u,v) in enumerate(corners):
        a,b=corners[(j+1)%4]
        length=abs(a-u)+abs(b-v)
        i=mesh.put((u,v,-.035),0,.08)
        mesh.put((a,b,-.035),length,.08)
        mesh.put((a,b,.045),length,0)
        mesh.put((u,v,.045),0,0)
        mesh.face(i,i+1,i+2)
        mesh.face(i,i+2,i+3)
    mesh.face(0,1,2)
    mesh.face(0,2,3)
    # Denser and smaller leaf clusters, offset to clear the fence and rails.
    for j in range(12):
        cx=(j%3-1)*x*.63+rand(-.045,.045)
        cy=((j//3)-1.5)*y*.45+rand(-.03,.03)
        tall=rand(.39,.68) if pocket else rand(.28,.42)
        if pocket and cy>.17:tall*=.59
        for m in range(11):
            az=2.4*m+rand(-.43,.43)
            v=V((cos(az),sin(az),0))
            h=(m+.15)/11
            base=V((cx,cy,.015+.18*h*tall))
            length=tall*rand(.78,1.05)
            mesh.spray(base,az,.33+1.23*h,length,length*1.12,rand(-.93,.93),3)
    return mesh.output()


def transfer():
    meshes=[tree(i) for i in range(3)]+[hedge(True),hedge(False)]
    instances=[]
    def add(index,label,p,yaw,r,z):
        instances.append(dict(name='MSG_'+label,mesh=meshes[index]['name'],
                              position=[round(float(a),6) for a in p],yaw=yaw,scale=[r,r,z]))
    for c,spec in [(0,[(0,34,.97,1.05),(1,119,.94,.96),(2,241,1.,1.07),(0,156,.91,.97)]),
                   (-1,[(2,76,.97,1.01),(0,259,.99,1.08),(1,184,1.,1.02),(2,293,.93,.97)])]:
        v=square.COL_CENTERS[c]
        for k,(u,(idx,yaw,r,h)) in enumerate(zip(square.ROW_CENTERS,spec)):
            add(idx,'Tree_'+('A' if c==0 else 'G')+str(k+1),(u,v,square.court_grade(u,v)),yaw,r,h)
    for j,h in enumerate((17.39,17.84,18.46,19.10)):
        add(3,'Pocket_'+str(j+1),(83.99+1.68*j,25.47,h),0,1.,[.92,1.01,1.04,.89][j])
    for j in range(5):
        add(4,'William_'+str(j+1),(89.78,11.4+2*j,17.59+.32*j),180*(j%2),1.,.92+.065*(j%3))
    return dict(materials=MATS,masked=MASK,textured=TEXTURE,
                meshes=meshes,instances=instances,hide=HIDE)


def save(data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name='Market Square · Summer planting'
    scene.unit_settings.system='METRIC'
    scene['source']='Original procedural trees. Placement from Market Square 3G. Seasonal growth estimates.'
    scene['coordinate_frame']='World metres east, north, NAVD88 height'
    mats={}
    for name,values in MATS.items():
        mat=bpy.data.materials.new(name)
        mat.asset_mark()
        mat.diffuse_color=(*values[:3],1)
        nt=mat.node_tree
        bs=nt.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value=(*values[:3],1)
        bs.inputs['Roughness'].default_value=values[3]
        if name in MASK or name in TEXTURE:
            pic=nt.nodes.new('ShaderNodeTexImage')
            pic.location=(-610,190)
            pic.image=bpy.data.images.load(str(OUT/(MASK|TEXTURE)[name]))
            pic.image.colorspace_settings.name='sRGB'
            pic.image.alpha_mode='CHANNEL_PACKED'
            nt.links.new(pic.outputs['Color'],bs.inputs['Base Color'])
            if name in MASK:
                cutoff=nt.nodes.new('ShaderNodeMath')
                cutoff.operation='GREATER_THAN'
                cutoff.inputs[1].default_value=.36
                cutoff.location=(-260,-210)
                nt.links.new(pic.outputs['Alpha'],cutoff.inputs[0])
                nt.links.new(cutoff.outputs[0],bs.inputs['Alpha'])
                mat.use_backface_culling=False
            nt.nodes.active=pic
        mats[name]=mat
    meshes={}
    for row in data['meshes']:
        mesh=bpy.data.meshes.new(row['name'])
        mesh.from_pydata(row['vertices'],[],row['faces'])
        mesh.update()
        assert not mesh.validate()
        coords=mesh.uv_layers.new(name='UVMap')
        for l in mesh.loops:
            u,v=row['uv0'][l.vertex_index]
            coords.uv[l.index].vector=(u,1-v)
        for key in row['materials']:mesh.materials.append(mats[key])
        for poly,slot in zip(mesh.polygons,row['slots']):
            poly.material_index=slot
            poly.use_smooth=not slot
        mesh.asset_mark()
        mesh.asset_data.description='Reusable planting mesh · local metre pivot at grade'
        meshes[row['name']]=mesh
    for row in data['instances']:
        obj=bpy.data.objects.new(row['name'],meshes[row['mesh']])
        a,b,h=row['position']
        obj.location=((-2*a+b)/sqrt(5),(-a-2*b)/sqrt(5),h)
        obj.rotation_euler.z=radians(-153.43494882+row['yaw'])
        obj.scale=row['scale']
        scene.collection.objects.link(obj)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_rotation=V((-2,-1,-1.4)).to_track_quat('-Z','Y')
            view.region_3d.view_location=(-37,-66,17)
            view.region_3d.view_distance=33
            view.shading.type='MATERIAL'
            view.overlay.show_overlays=False
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND),relative_remap=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    assert len(bpy.context.scene.objects)==len(data['instances'])
    for n in (*MASK.values(),*TEXTURE.values()):
        pic=bpy.data.images[n]
        assert pic.filepath.startswith('//') and Path(bpy.path.abspath(pic.filepath)).is_file()
    for row in data['meshes']:
        mesh=bpy.data.meshes[row['name']]
        assert mesh.asset_data and [p.material_index for p in mesh.polygons]==row['slots']
        assert [list(p.vertices) for p in mesh.polygons]==[list(t) for t in row['faces']]
        assert max((V(q)-p.co).length for p,q in zip(mesh.vertices,row['vertices']))<1e-5


if __name__=='__main__':
    report=dict(atlas_coverage=atlas(), bark_edge_delta_8bit=bark())
    data=transfer()
    summary={}
    for row in data['meshes']:
        pts=np.array(row['vertices'])
        tris=pts[row['faces']]
        areas=np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)
        assert np.isfinite(pts).all() and areas.min()>1e-8
        uv=np.array(row['uv0'])[row['faces']]
        assert np.isfinite(uv).all()
        edges=uv[:,1:]-uv[:,:1]
        uv_area=abs(np.linalg.det(edges))*.5
        cond=np.linalg.cond(edges)
        assert uv_area.min()>1e-8 and np.isfinite(cond).all() and cond.max()<100
        blade=tris[np.array(row['slots'])==1]
        summary[row['name']]=dict(triangles=len(tris),min_leaf_z=float(blade[:,:,2].min()),
          min_uv_area=float(uv_area.min()),max_uv_condition=float(cond.max()),
          max_z=float(pts[:,2].max()),max_radius=float(np.linalg.norm(pts[:,:2],axis=1).max()))
    report['meshes']=summary
    report['placed_triangles']=sum(summary[i['mesh']]['triangles'] for i in data['instances'])
    report['sections']=2*len(data['instances'])
    report['instances']=len(data['instances'])
    report['texture_sha256']={k:hashlib.sha256((OUT/k).read_bytes()).hexdigest() for k in (*TEXTURE.values(),*MASK.values())}
    report['blender']=bpy.app.version_string
    save(data)
    SOURCE.write_text(json.dumps(data,separators=(',',':')))
    report['transfer_sha256']=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    (QA/'validation.json').write_text(json.dumps(report,indent=2))
    print(report)
