"""Metric building kit. No photo-derived textures or third-party geometry.

Use façade coordinates (s, elevation, depth) throughout. One Edge can run
in either direction. Depth is always positive towards the street. A pop-in
module can call e.shop to cut an actual entrance recess in a 2B wall.
"""
import json
from pathlib import Path
from math import ceil, cos, sin, pi, sqrt, hypot, isfinite

SIGNS = json.loads(Path(__file__).with_name('signs.json').read_bytes())
BRICK = (.211*12, .068*36)   # tools/phase3b/brick_maps.py
SLATE = (2.88, 2.88)         # tools/phase3d/stone.py
PALETTE = {k:k for k in ('BrickField','SlateField','Glass','DarkGlass','LightGlass','BlueGlass')}
PALETTE.update(RetailGlass='DisplayGlass',RetailDark='DisplayDark',RetailLight='DisplayLight')
DISPLAY = {'Glass':'RetailGlass','DarkGlass':'RetailDark','BlueGlass':'RetailGlass',
           'LightGlass':'RetailLight'}
# Reuse one nominal 1.6 m repeat per finish. The geometry retains its
# original material identities, including base pigment and roughness.
FINISH_GROUPS = {
    'Wood': 'Ivory Mahogany DeepPine DeliBoard DeliOchre cornflower mauve MauveSeam plum Cardinal PortWine',
    'Stone': 'Stone Mortar cream pale Ash',
    'Canvas': 'PlumCanvas CrownGreen',
    'Panel': 'Sash navy NavySeam steel tan mist sage clay redroof Oxide copper dark Flashing',
}
FINISH={k:finish for finish,keys in FINISH_GROUPS.items() for k in keys.split()}


def surface(name,value):
    if name in FINISH and isinstance(value,(list,tuple)):
        return {'finish':FINISH[name],'tint':value}
    return value


PALETTE.update(Ivory=[.745,.715,.641,.58,.01],Sash=[.032,.045,.046,.38,.23],
               Gold=[.62,.399,.143,.39,.53],Zinc=[.178,.20,.215,.55,.43],
               Bronze=[.126,.083,.046,.45,.48],Mahogany=[.157,.051,.027,.63,.02],
               Mortar=[.402,.359,.296,.76,0],Tar=[.115,.127,.133,.87,0],
               Whitewash={'paint':[.67,.642,.57]},Ash=[.33,.325,.306,.86,.0],
               Stone=[.47,.427,.36,.86,0],Flashing=[.073,.077,.084,.47,.36])


def cross(x,y):
    a,b,c = x
    i,j,k = y
    return (b*k-c*j, c*i-a*k, a*j-b*i)


def unit(v):
    length = hypot(*v)
    assert length>1e-10, v
    return tuple(x/length for x in v)


def point(u,v,z):
    return ((-2*u+v)/sqrt(5),(-u-2*v)/sqrt(5),z)


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))


def slate_courses(points,first,last,uphill):
    """Project one shed plane in metric units from its actual sloping gutter.

    Longitudinal fall in the gutter can exceed the pitch across a narrow
    roof. A horizontal contour then gives the wrong course direction.
    """
    u=unit(diff(last,first))
    n=unit(cross(u,diff(uphill,first)))
    assert n[2]>0
    v=cross(u,n)
    return [tuple(round(sum(x*y for x,y in zip(axis,diff(p,first)))/scale,7)
                  for axis,scale in zip((u,v),SLATE)) for p in points]


class Mesh:
    """One reusable Unreal mesh, all parts batched by surface type."""
    def __init__(self,key,origin,materials):
        self.key,self.origin,self.palette = key,origin,materials
        self.faces,self.slots,self.vertices,self.uvs = [],[],[],[]
        self.index,self.slots_by_mat = {},{}
        self.normals,self.smoothing = [],{}
        self.names = {k.lower():k for k in materials}
        self.cuts = {}

    def define(self,name,val):
        if name.lower() in self.names:
            saved = self.names[name.lower()]
            assert self.palette[saved]==val, (name,self.palette[saved],val)
            return saved
        self.palette[name]=val
        self.names[name.lower()]=name
        return name

    def poly(self,mat,ps,smooth=False,uvs=None):
        """Hard normals between planes, shared vertices within each plane.
        Preserve metric course heights through vertical and sloped sections.
        """
        k = self.names[mat.lower()]
        slot = self.slots_by_mat.setdefault(k,len(self.slots_by_mat))
        p,q,r = ps[:3]
        n = unit(cross(diff(q,p),diff(r,p)))
        if abs(n[2])<.99998:
            x = unit((n[1],-n[0],0))
        else:
            x = unit((2.,1.,-(2*n[0]+n[1])/n[2]))
        y = cross(x,n)
        material=surface(k,self.palette[k])
        if isinstance(material,dict) and 'finish' in material:
            sx,sy=1.6,1.6
        else:
            sx,sy = SLATE if material=='SlateField' else BRICK
        normal = tuple(round(v,5) for v in n)
        ids = []
        for j,pos in enumerate(ps):
            local = diff(pos,self.origin)
            v = tuple(round(a,6) for a in local)
            uv = (tuple(uvs[j]) if uvs is not None else
                  tuple(round(sum(a*b for a,b in zip(ax,local))/scale,7)
                        for ax,scale in ((x,sx),(y,sy))))
            key = (v,normal,uv,smooth)
            i = self.index.get(key)
            if i is None:
                i = self.index[key] = len(self.vertices)
                self.vertices.append(v)
                self.uvs.append(uv)
                self.normals.append(normal)
            if smooth:
                # Share normals, including at UV seams, but never across the
                # closed underside of an awning or unrelated nearby surfaces.
                self.smoothing.setdefault((k,v,smooth),{})[i]=n
            ids.append(i)
        for a,b in zip(ids[1:],ids[2:]):
            self.faces.append([ids[0],a,b])
            self.slots.append(slot)

    def finish(self):
        min_area = float('inf')
        seen=set()
        for i,j,k in self.faces:
            key = tuple(sorted((i,j,k)))
            assert key not in seen, (self.key,key)
            seen.add(key)
            a,b,c = (self.vertices[p] for p in (i,j,k))
            area = hypot(*cross(diff(b,a),diff(c,a)))
            u,v,w = (self.uvs[p] for p in (i,j,k))
            determinant = (v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
            assert isfinite(area) and area>1e-8 and determinant<-1e-10, (self.key,a,b,c,area,determinant)
            min_area = min(min_area,area/2)
        mats = list(self.slots_by_mat)
        assert set(self.slots)==set(range(len(mats))) and mats
        rec = dict(name='SM_3L_'+self.key,materials=mats,vertices=self.vertices,faces=self.faces,
                   uv0=self.uvs,slots=self.slots)
        if self.smoothing:
            for ring in self.smoothing.values():
                normal=unit([sum(x) for x in zip(*ring.values())])
                for i in ring:
                    self.normals[i]=tuple(round(c,7) for c in normal)
            rec['normals']=self.normals
        return rec,dict(name='L_'+self.key,mesh=rec['name'],position=self.origin),min_area


class Edge:
    def __init__(self,mesh,source,grade):
        for attr in ('name','fixed','side','x','y','z','Z','t','n','L','group'):
            setattr(self,attr,getattr(source,attr))
        self.orientation = source.sign
        self.mesh,self.grade,self.mat = mesh,grade,mesh.define

    def xy(self,s,d=0):
        return self.x+self.t[0]*s+self.n[0]*d, self.y+self.t[1]*s+self.n[1]*d

    def ztop(self,s):
        return self.z+(self.Z-self.z)*s/self.L

    def ground(self,s):
        return self.grade(self.xy(s,.08))

    def solid(self,mat,polygon,d=.14,back=-.015,drop=0):
        assert d>back and len(polygon)>=3,(self.name,mat,d,back,polygon)
        p = list(polygon)
        if self.orientation*sum(a*y-b*x for (a,b),(x,y) in zip(p,p[1:]+p[:1]))<0:
            p.reverse()
        front = [point(*self.xy(s,d),z-drop) for s,z in p]
        rear = [point(*self.xy(s,back),z) for s,z in p]
        self.mesh.poly(mat,front)
        self.mesh.poly(mat,rear[::-1])
        for i in range(len(p)):
            self.mesh.poly(mat,[rear[i-1],rear[i],front[i],front[i-1]])

    def box(self,mat,s,w,b,t,d=.14,back=-.015,drop=0):
        assert w>0 and t>b,(self.name,mat,s,w,b,t)
        self.solid(mat,[(s-w/2,b),(s+w/2,b),(s+w/2,t),(s-w/2,t)],d,back,drop)

    def arch(self,mat,s,w,b,t,d=.14,back=-.015):
        r = w/2
        c = t-r
        assert b<=c+1e-6
        poly = [] if b>c-1e-6 else [(s-r,b),(s+r,b)]
        self.solid(mat,poly+[(s+r*cos(i*pi/16),c+r*sin(i*pi/16)) for i in range(17)],d,back)

    def beam(self,mat,s1,z1,s2,z2,w,d=.14,back=.08):
        dx,dz = unit((s2-s1,z2-z1))
        x,z = dz*w/2,-dx*w/2
        self.solid(mat,[(s1+x,z1+z),(s2+x,z2+z),(s2-x,z2-z),(s1-x,z1-z)],d,back)

    def cornice(self,a,b,z,mat='Ivory',d=.29):
        s,w = (a+b)/2,b-a
        for lo,hi,f in ((-.33,-.285,.62),(-.285,-.11,.43),(-.11,-.052,.72),(-.052,.05,1.)):
            self.box(mat,s,w,z+lo,z+hi,d*f)
        self.box('Flashing',s,w,z+.05,z+.077,d+.011,back=-.062)

    def window(self,s,w,b,t,trim='Ivory',glass='Glass',cols=2,rows=4,d=None,arched=False,recess=None,*,through_sill=False):
        """Set glass into the host by default. Supply d for a custom opening."""
        if d is None and recess is None:
            recess=.145
        assert not through_sill or recess
        if recess:
            # Cut the substrate instead of adding another dark shadow card.
            # The sill overlaps the return, while both glazing and trim sit
            # inside the opening. Parameter is the setback of the glass.
            assert d is None and not arched and .088<=recess<=.24
            self.reveal(s-w/2,s+w/2,b,t,recess+.073,self.mesh.walls[self.name],bottom=not through_sill)
            d=.085-recess
        head = t-(w/2 if arched else .075)
        outer = self.arch if arched else self.box
        # The outer casing is a profiled rim around a set-back light.
        outer('Flashing',s,w,b,t,d-.099,back=min(-.015,d-.14))
        outer(glass,s,w-.105,b+.046,t-.059,d-.085,d-.103)
        for sign in (-1,1):
            self.box(trim,s+sign*(w/2-.038),.076,b,head,d,d-.118)
        self.box(trim,s,w,b,b+.075,d-.009,d-.111)
        if not arched:
            self.box(trim,s,w,head,t,d,d-.114)
        else:
            R = w/2
            for i in range(16):
                self.solid(trim,[(s+r*cos(j*pi/16),head+r*sin(j*pi/16)) for r,j in
                                    ((R,i),(R,i+1),(R-.076,i+1),(R-.076,i))],d,d-.11)
            self.box(trim,s,w-.144,head-.028,head+.028,d-.022,d-.092)
            for i in (1,2,3):
                a = i*pi/4
                self.beam(trim,s,head,s+(R-.07)*cos(a),head+(R-.07)*sin(a),.028,d-.051,d-.092)
        for j in range(1,cols):
            self.box(trim,s+(w-.14)*(j/cols-.5),.024,b+.069,head,d-.056,d-.091)
        for j in range(1,rows):
            h = b+.071+(head-b-.071)*j/rows
            r = .032 if j*2==rows else .012
            self.box(trim,s,w-.139,h-r,h+r,d-(.023 if r>.02 else .049),d-.09)
        # A through sill closes the entire return. Do not layer a second
        # wall face on its top where the colors would fight for depth.
        sill_back = -(recess+.073) if through_sill else min(-.014,d-.126)
        self.box(trim,s,w+.123,b-.071,b,.057 if recess else d+.09,sill_back)
        self.box(trim,s,w+.026,b-.122,b-.071,d+.009,min(-.014,d-.125))

    def reveal(self,a,b,z,Z,depth=.205,mat='Stone',*,bottom=True):
        """Square-edged opening with full returns through to a recessed frame."""
        self.inset(a,b,z,Z)
        for x in (a-.012,b+.012):
            self.box(mat,x,.025,z,Z,-.0008,-depth)
        self.box(mat,(a+b)/2,b-a,Z,Z+.031,-.0008,-depth)
        if bottom:
            self.box(mat,(a+b)/2,b-a,z-.031,z,-.0008,-depth)

    def glazed_door(self,s,w,b,t,trim='Sash',glass='RetailGlass',d=None,double=False,recess=None):
        """Metal-framed shop door with kickplate, stops, pulls and locks."""
        assert t-b>1.4 and w>.51
        if d is None:
            recess=.145 if recess is None else recess
            assert .135<=recess<=.24
            self.reveal(s-w/2,s+w/2,b,t,recess+.091,self.mesh.walls[self.name])
            d=.049-recess
        else:
            assert recess is None
        glass=DISPLAY.get(glass,glass)
        n=2 if double else 1
        for side in (-1,1):
            self.box(trim,s+side*(w/2-.027),.054,b,t-.063,d,d-.123)
        self.box(trim,s,w,t-.063,t,d,d-.121)
        self.box('Zinc',s,w-.1,b-.021,b+.028,d+.029,d-.119)
        W=(w-.112)/n
        for j in range(n):
            c=s+W*(j-(n-1)/2)
            a,bottom,head=c-W/2,b+.029,t-.066
            self.box(glass,c,W-.052,bottom+.126,head-.054,d-.049,d-.101)
            for edge in (a+.035,a+W-.035):
                self.box(trim,edge,.066,bottom,head,d-.015,d-.109)
            self.box(trim,c,W-.132,bottom,bottom+.192,d-.013,d-.114)
            self.box(trim,c,W-.132,head-.097,head,d-.013,d-.114)
            self.box(trim,c,W-.126,b+.927,b+1.004,d-.024,d-.096)
            x=c+(W/2-.087)*(1 if j==0 else -1)
            self.box('Bronze',x,.054,b+.857,b+1.326,d-.004,d-.075)
            self.box('Gold',x,.031,b+.892,b+1.279,d+.078,d+.048)
            for z in (.916,1.255):
                self.box('Gold',x,.026,b+z-.015,b+z+.015,d+.061,d-.009)
            self.box('Zinc',x,.024,b+.815,b+.839,d+.003,d-.043)

    def door(self,s,w,b,t,trim='Ivory',d=None,double=False,recess=None):
        """Recess measures wall-to-leaf depth. d explicitly places a framed
        assembly where the caller has already provided its wall treatment.
        """
        if d is None:
            recess=.145 if recess is None else recess
            assert .094<=recess<=.24 and w>.52 and t-b>1.5
            self.reveal(s-w/2,s+w/2,b,t,recess+.09,self.mesh.walls[self.name])
            d=.068-recess
        else:
            assert recess is None
        self.box('Flashing',s,w,b,t,d-.09,min(-.016,d-.12))
        for sign in (-1,1):
            self.box(trim,s+sign*(w/2-.043),.086,b,t-.093,d,d-.14)
        self.box(trim,s,w,t-.093,t,d,d-.143)
        if recess:
            self.box('Stone',s,w,b-.18,b+.017,.052,d-.13)
        else:
            self.box('Stone',s,w,b-.075,b+.017,d+.05,d-.13)
        n = 2 if double else 1
        W,H = (w-.178)/n,t-b-.117
        for i in range(n):
            c = s+W*(i-(n-1)/2)
            self.box('Mahogany',c,W-.009,b+.021,b+.021+H,d-.068,d-.104)
            for j in (-1,1):
                for a,h in ((.08,.29),(.39,.8),(.845,.945)):
                    self.box('Bronze',c+j*.218*W,.354*W,b+a*H,b+h*H,d-.05,d-.075)
                    self.box('Mahogany',c+j*.218*W,.354*W-.044,b+a*H+.022,b+h*H-.022,d-.037,d-.052)
            self.box('Gold',c+W*(.425 if i==0 else -.425),.047,b+.925,b+1.112,d+.02,d-.078)

    def wall(self,mat):
        self.mesh.walls[self.name]=mat

    def inset(self,a,b,z,Z):
        """Cut a rectangular aperture in this shell edge."""
        assert 0<a<b<self.L and z<Z and not self.fixed, (self.name,a,b,z,Z)
        self.mesh.cuts.setdefault(self,[]).append((a,b,z,Z))

    def segment(self,a,d,b,D):
        """Return a new, locally oriented face through two points, for bays."""
        from copy import copy
        f = copy(self)
        f.fixed = True
        f.x,f.y = self.xy(a,d)
        X,Y = self.xy(b,D)
        f.L = hypot(X-f.x,Y-f.y)
        f.t = (X-f.x)/f.L,(Y-f.y)/f.L
        f.n = f.t[1]*self.orientation,-f.t[0]*self.orientation
        return f

    def threshold(self,c,w,b,front,back,splay=0):
        """Pitch the vestibule slab just enough to clear interior terrain.

        Keep the toe at the original sill, preserve existing step heights
        and vary rise along the actual length of the splayed entrance.
        """
        def floor(u):
            span = w/2 - splay*u
            depth = front+(back-front)*u
            return max(self.grade(self.xy(c+i*span/4,depth)) for i in range(-4,5))
        toe = max(b+.016,floor(0)+.011)
        # Interior crossfall can exceed ten centimetres on Caroline.
        # Limit the slope and lift the entire slab if a hump requires it.
        pitch = .067*(front-back)
        samples = [(j/12,floor(j/12)+.012) for j in range(1,13)]
        peak = max(toe,max(z for _,z in samples))
        toe = max(toe,peak-pitch,max((z-peak*u)/(1-u) for u,z in samples if u<1))
        rise = max(0,peak-toe)
        self.box('Stone',c,w,b-.18+rise,toe+rise,front,back,drop=rise)

    def shop(self,s,w,b,t,trim='Sash',base='BrickField',glass='Glass',door=None,
             width=1.2,double=False,depth=.72,splay=.32,riser=.5,transom=.56,d=.17):
        """Glazed bays with a splayed recessed entry and separate paired leaves.

        Display glazing is opaque. Cut the shell only behind the vestibule.
        Existing 2B collision stays on the original building line.
        """
        glass = DISPLAY.get(glass,glass)
        a,A = s-w/2,s+w/2
        c = s if door is None else door
        h = t-transom if transom>.12 else t
        head = min(b+2.42,h)
        assert t>b+.8 and h>b+riser+.19 and depth>0
        def glazing(e,u,v,B,T,D,cols):
            L = v-u
            m = (u+v)/2
            assert L>.12 and T-B>.09,(self.name,u,v,B,T)
            e.box(glass,m,L,B,T,D-.035,D-.097)
            for j in range(cols+1):
                X = u+.027+(L-.054)*j/cols
                e.box(trim,X,.054,B,T,D,D-.111)
            for z in (B,T-.057):
                e.box(trim,m,L-.075,z,z+.057,D-.005,D-.1)
        def panel(e,left,right,D):
            n = max(1,round((right-left)/1.53))
            if e is self and D>.066:
                # Close oblique views at the outer jambs of the storefront.
                e.box(trim,(left+right)/2,right-left-.002,b+riser,t-.005,D-.065,-.013)
            if riser>.06:
                e.box(base,(left+right)/2,right-left,b-.29,b+riser-.048,D-.023,min(-.044,D-.18))
                e.box(trim,(left+right)/2,right-left,b+riser-.048,b+riser,D+.019,min(-.023,D-.17))
            glazing(e,left,right,b+riser,h,D,n)
            if h<t:
                glazing(e,left,right,h,t,D,max(n,round((right-left)/.78)))
        if not width:
            panel(self,a,A,d)
            return
        l,r = c-width/2,c+width/2
        X,Y = l-splay,r+splay
        assert X-a>.12 and A-Y>.12,(self.name,a,X,Y,A)
        panel(self,a,X,d)
        panel(self,Y,A,d)
        self.inset(X,Y,b,t)
        D = -depth
        for args in ((X,d,l,D),(r,D,Y,d)):
            f = self.segment(*args)
            panel(f,0,f.L,.013)
        self.threshold(c,Y-X,b,d+.044,D-.12,splay)
        self.box('Ivory',c,Y-X,t-.022,t+.018,d-.034,D-.14)
        # A reveal behind each frame prevents peeking into the building
        # through the joints between the splayed cabinets and the doorway.
        self.box('Sash',c,width+.075,b-.037,t+.011,D-.072,D-.174)
        n = 2 if double else 1
        self.glazed_door(c,width,b+.023,head,trim,glass,D,double)
        if t-head>.108:
            glazing(self,l,r,head,t,D,n)
        elif t>head:
            self.box(trim,c,width,head,t,D,D-.14)

    def sign(self,text,s,z,w,h,mat='Gold',d=.19):
        """Paint a fixed proportional inscription in the right-handed camera plane.

        Curves are triangulated offline by signs.py. Fit the original board,
        bounding optical expansion and keeping cap height across each line.
        """
        mark = SIGNS[text]
        width = max(x for x,y in mark['points'])
        height = max(y for x,y in mark['points'])
        wide = 1.91 if text in ('ANTIQUES','COLLECTIBLES','BLUE SHARK') else 1.37
        sy = min(h/height,w/width*1.14)
        sx = min(w/width,sy*wide)
        # Reversing the local horizontal axis also fixes triangle winding on
        # the opposite street. Every sign is opaque, single-sided face paint.
        pts = [point(*self.xy(s+self.orientation*(x-width*.5)*sx,d),z+(y-height*.5)*sy)
               for x,y in mark['points']]
        for f in mark['faces']:
            self.mesh.poly(mat,[pts[i] for i in f])

    def default(self,p):
        k,s,w,b,t,d = p.kind,p.s,p.w,p.b,p.t,p.depth
        if p.role=='window' and k!='cream' or (p.role=='volume' and k=='shade' and w>.38):
            self.window(s,w,b,t,glass='LightGlass' if int(s*10)%3==1 else 'Glass',d=max(.145,d+.103))
        elif p.role=='display':
            self.window(s,w,b,t,'Sash','BlueGlass',max(1,round(w/1.28)),1,d+.105)
        elif p.role=='door':
            self.door(s,w,b,t,d=max(.167,d+.104),double=w>=1.52)
        elif p.role=='eave' and abs(self.z-self.Z)<.07 and w>1.4 and abs(t-self.z)<.22:
            self.cornice(s-w/2,s+w/2,self.z,k,max(d,.24))
        else:
            mat = {'clay':'BrickField','umber':'BrickField','blue':'BlueGlass','shade':'Glass'}.get(k,k)
            self.solid(mat,p.polygon,d,p.back,p.drop)
            if p.role=='canopy':
                self.box(k,s,w,b-p.drop-.105,b-p.drop+.019,d+.009,d-.042)
