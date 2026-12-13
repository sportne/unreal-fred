"""Fast A-F architectural greybox. Run python tools/phase3k/block.py.

Retains 2B shells, 3G inner walls / context fixtures, and 3I site collision.
Uses only Python's standard library and the published 2B source. See layout.py
for editable hypotheses. All output is regenerated under Saved/phase3l/grey.
"""
from collections import defaultdict
from hashlib import sha256
import json
from math import ceil, cos, sin, pi, sqrt, hypot, floor, isfinite
from pathlib import Path
from time import perf_counter
import runpy

# Hot reload in the editor in a private namespace, without relying on sys.path.
layout = runpy.run_path(str(Path(__file__).with_name('layout.py')))
WALLS, SHOPS, COLORS = layout['WALLS'], layout['SHOPS'], layout['COLORS']

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'Art/MarketSquare-2B.json'
OUT = ROOT/'Saved/phase3l/grey'
BLOCKING = {'steps','fence','marker'}


def local(x, y, z):
    return (-2*x-y)/sqrt(5), (x-2*y)/sqrt(5), z


def world(u, v, z):
    return [round(t,5) for t in ((-2*u+v)/sqrt(5), (-u-2*v)/sqrt(5), z)]


def prepare():
    raw = SOURCE.read_bytes()
    data = json.loads(raw)
    assert data['zero_navd88_m'] == 10
    cells = defaultdict(list)
    sides = {}
    for rec in data['meshes']:
        name = rec['name'][3:]
        if name not in ('Ground','Sidewalk') and name not in shells: continue
        verts = [local(*p) for p in rec['vertices']]
        if name in shells:
            assert rec['roof'] and rec['collision']
            shells[name] = verts[:len(verts)//2]
            n = len(shells[name])
            # Save actual eave edges from the vertical faces. A short return
            # at a corner can otherwise snap a schedule behind the wall.
            sides[name] = {frozenset(verts[i] for i in tri if i<n)
                           for j,tri in enumerate(rec['faces']) if j not in rec['roof']}
        else:
            for tri in rec['faces']:
                triangle = tuple(verts[i] for i in tri)
                x,y,z = zip(*triangle)
                for u in range(floor(min(x)),floor(max(x))+1):
                    for v in range(floor(min(y)),floor(max(y))+1):
                        cells[u,v].append(triangle)
    assert len(shells)==32 and all(shells.values())
    return sha256(raw).hexdigest(), cells, sides


def grade(p):
    """Sample the outer frontage, beyond the 3G edits inside the court."""
    u,v = p
    candidates = []
    for (x,y,z),(X,Y,Z),(a,b,c) in ground[floor(u),floor(v)]:
        d = (x-a)*(Y-b)-(X-a)*(y-b)
        if abs(d)<1e-8: continue
        s = ((u-a)*(Y-b)-(X-a)*(v-b))/d
        t = ((x-a)*(v-b)-(u-a)*(y-b))/d
        if min(s,t,1-s-t)>=-1e-6: candidates.append(c+s*(z-c)+t*(Z-c))
    if not candidates: raise ValueError(('No grade at',p))
    return max(candidates)


class Edge:
    """s is metres from the first anchor. d is depth outside the source wall."""
    def __init__(self, name, start, end, side, fixed=False):
        self.name = name
        self.fixed = fixed
        self.group = owners[name]
        def pick(p):
            x,y,z = min(shells[name],key=lambda a:hypot(a[0]-p[0],a[1]-p[1]))
            assert hypot(x-p[0],y-p[1])<1.25, (name,p,x,y)
            return x,y,z
        if fixed:
            self.x,self.y,self.z = start
            X,Y,self.Z = end
        else:
            self.x,self.y,self.z = pick(start)
            X,Y,self.Z = pick(end)
            assert frozenset((pick(start),pick(end))) in sides[name], (name,start,end)
        self.L = hypot(X-self.x,Y-self.y)
        dx,dy = (X-self.x)/self.L,(Y-self.y)/self.L
        self.t = dx,dy
        self.sign = 1 if {'+u':dy,'-u':-dy,'+v':-dx,'-v':dx}[side]>0 else -1
        self.n = dy*self.sign,-dx*self.sign
        self.panels = []
        elevations.append(self)

    def xy(self,s,d):
        return self.x+s*self.t[0]+d*self.n[0], self.y+s*self.t[1]+d*self.n[1]

    def ztop(self,s):
        return self.z + (self.Z-self.z)*s/self.L

    def solid(self,kind,polygon,depth=.054,back=-.03,drop=0,role='volume'):
        # CCW face in (s,z). A stepped awning is a sheared prism.
        assert depth>back
        group = self.group
        b = batches.setdefault((group,kind),dict(name=f'SM_3K_{group}_{kind}',
            kind=kind,vertices=[],faces=[],visible=True,collision=kind in BLOCKING))
        verts,faces = b['vertices'],b['faces']
        i,n = len(verts),len(polygon)
        self.panels.append((kind,polygon,role))
        # Preserve authorship before batching by swatch. Detail passes can
        # replace a single building without reverse engineering a street mesh.
        parts.append(dict(owner=self.name,role=role,kind=kind,batch=b['name'],
                          origin=[self.x,self.y],t=self.t,n=self.n,L=self.L,
                          polygon=polygon,depth=depth,back=back,drop=drop,
                          vertex_start=i,vertex_count=2*n,face_start=len(faces),
                          face_count=4*n-4))
        for d,offset in ((back,0),(depth,drop)):
            verts.extend(world(*self.xy(s,d),z-offset) for s,z in polygon)
        def face(*ids):
            faces.append([i+j for j in (ids if self.sign>0 else ids[::-1])])
        for j in range(2,n):
            face(0,j,j-1)
            face(n,n+j-1,n+j)
        for j in range(n):
            k = (j+1)%n
            face(j,k,k+n)
            face(j,k+n,j+n)

    def box(self,k,s,w,h,H,d=.054,**kw):
        assert H>h and w>0
        a,b = s-w/2,s+w/2
        self.solid(k,[(a,h),(b,h),(b,H),(a,H)],d,**kw)

    def arch(self,k,s,w,b,t,depth=.065):
        r = w/2
        arc = [(s+r*cos(i*pi/8),t-r+r*sin(i*pi/8)) for i in range(9)]
        self.solid(k,[(s-r,b),(s+r,b)]+arc,depth,role='arch')

    def disc(self,k,s,h,r,d=.12):
        self.solid(k,[(s+r*cos(i*pi/8),h+r*sin(i*pi/8)) for i in range(16)],d)

    def band(self,k='cream',h=.21,d=.19):
        a,b = .025,self.L-.025
        z,Z = self.ztop(a),self.ztop(b)
        self.solid(k,[(a,z-h),(b,Z-h),(b,Z+.045),(a,z+.045)],d,role='eave')

    def windows(self,n,b,t,w=1.02,kind='shade'):
        for i in range(n):
            self.box(kind,self.L*(i+.5)/n,w,b,t,role='window')

    def doorway(self,s,w,head):
        g = grade(self.xy(s,.08))
        self.box('dark',s,w,g-.13,head,.058,role='door')
        thresholds.append((self.name,*self.xy(s,.08),g,head-g))


def axis(start,end,normal='+v',owner='Church_Hall'):
    return Edge(owner,(*start,0.),(*end,0.),normal,True)


def stairs(e,s,key):
    """Extrude the entire stepped profile as one closed blocking solid."""
    landing,width,n,run,top = layout['FLIGHTS'][key]
    u,v = e.xy(s,0)
    toe = u+landing+(n-1)*run
    base = grade((toe,v))
    rise = (top-base)/n
    # The fan in Edge.solid needs an origin visible from every tread,
    # so start at the lower corner beneath the door.
    profile = [(-.035,base-.30),(toe-u,base-.30)]
    for i in range(n):
        d,z = landing+(n-i-1)*run,top-rise*(n-i-1)
        profile.extend([(d,z),(d-run if i<n-1 else -.035,z)])
    prism = axis((u,v),(toe,v),owner='Church_Nave')
    prism.solid('steps',profile,width/2,back=-width/2)
    # Short cheeks and sloping rail lines follow each actual landing.
    for sign in (-1,1):
        left,right = sorted((sign*width/2,sign*(width/2-.24)))
        prism.box('stone',landing/2+.075,landing+.10,base-.18,top+.09,
                  right-.012,back=left+.012)
        left,right = sorted((sign*(width/2-.29),sign*(width/2-.35)))
        a,b = landing-.02,toe-u-.14
        high,low = top+.79,base+rise+.79
        for d,z in ((a,high),(b,low)):
            prism.box('dark',d,.061,z-.83,z,right,back=left)
        prism.solid('dark',[(a,high-.018),(b,low-.018),(b,low+.047),(a,high+.047)],
                    right+.004,back=left-.004)
    contact = [base+rise-grade((toe,v+f*width)) for f in (-.5,0,.5)]
    assert .09<min(contact) and max(contact)<.27 and .12<rise<.22,contact
    study['flights'].append(dict(key=key,u=u,v=v,width=width,toe=toe,top=top,
                                 landing=landing,risers=n,rise=rise,first=contact))


def yard_path():
    """Terrain-following strip with mitered bends. Walk on the existing grade."""
    pts = layout['PATH']
    normals = []
    for (u,v),(x,y) in zip(pts,pts[1:]):
        d = hypot(x-u,y-v)
        normals.append(((v-y)/d,(x-u)/d))
    stations = []
    for i,(u,v) in enumerate(pts):
        a,b = normals[max(i-1,0)]
        c,d = normals[min(i,len(normals)-1)]
        m = .69/(1+a*c+b*d)
        stations.append((u,v,(a+c)*m,(b+d)*m))
    samples=[]
    for p,q in zip(stations,stations[1:]):
        n = ceil(hypot(p[0]-q[0],p[1]-q[1])/.28)
        samples.extend(tuple(a+(b-a)*i/n for a,b in zip(p,q)) for i in range(n))
    samples.append(stations[-1])
    b = dict(name='SM_3K_C_walk',kind='walk',vertices=[],faces=[],visible=True,collision=False)
    batches['C','walk']=b
    vs,fs = b['vertices'],b['faces']
    def quad(a,b,c,d):
        fs.extend([[a,b,c],[c,d,a]])
    for u,v,du,dv in samples:
        j=len(vs)
        # Follow local crossfall in three columns. A slight lift keeps
        # the thin proxy out of the original ground triangles.
        for dz in (.032,-.09):
            for k in (-1,0,1):
                p=(u+k*du,v+k*dv)
                vs.append(world(*p,grade(p)+dz))
        if j:
            i=j-6
            for a,h in [(0,1),(1,2),(2,5),(5,4),(4,3),(3,0)]:
                quad(i+a,j+a,j+h,i+h)
    for k in (0,1):
        quad(k,k+1,k+4,k+3)
        quad(j+k,j+k+3,j+k+4,j+k+1)
    study['path']=pts


def enclosure(p,q,n):
    side = '+u' if p[0]==q[0] else '+v'
    e = axis(p,q,side)
    # Wall, open dark railing and sparse vertical divisions. Gate stays open.
    for i in range(n+1):
        s = e.L*i/n
        z = grade(e.xy(s,0))
        e.box('fence',s,.17,z-.16,z+1.26,.082,back=-.082)
        if i==n: break
        t = e.L*(i+1)/n
        h = grade(e.xy(t,0))
        def strip(kind,lo,hi,w):
            e.solid(kind,[(s,z+lo),(t,h+lo),(t,h+hi),(s,z+hi)],w,back=-w)
        strip('clay',-.16,.33,.109)
        strip('fence',.298,.36,.037)
        strip('fence',1.10,1.18,.049)
        for j in range(1,7):
            line = z+(h-z)*j/7
            e.box('fence',s+(t-s)*j/7,.034,line+.31,line+1.13,.017,back=-.017)
    study['fence'].append([p,q])


def parish_yard():
    yard_path()
    enclosure((90.25,66.28),(90.25,77.11),4)
    enclosure((90.25,79.49),(90.25,90.33),4)
    enclosure((88.56,90.42),(90.25,90.42),1)
    # George retaining edge terminates either side of the lower entrance.
    enclosure((59.84,109.54),(73.18,109.54),5)
    enclosure((75.20,109.54),(88.57,109.54),5)
    enclosure((88.57,107.37),(88.57,109.54),1)
    # Low groupings preserve uninterrupted grass and an open dogleg.
    for i,(u,v) in enumerate([
            (64.2,73.8),(64.8,76.2),(64.9,80.5),(64.3,82.2),(65.3,85.5),
            (66.7,75.8),(66.6,77.4),(67.3,81.8),(68.1,86.4),(68.2,87.6),
            (70.4,73.5),(71.,77.2),(70.6,78.3),(71.8,83.1),(71.9,84.6),
            (74.2,79.8),(74.1,81.2),(74.8,86.2),(77.1,69.2),(77.6,72.9),
            (78.8,74.4),(78.3,83.2),(79.3,85.2),(79.1,86.5),(80.8,71.2),
            (81.5,73.1),(82.5,75.0),(82.3,82.8),(82.7,86.7),(84.8,74.2),
            (85.5,75.9),(85.2,81.5),(85.9,83.2),(86.1,86.5),(87.1,71.2)]):
        chest = i in (4,11,17,21,25,33)
        w,d = (.77,1.76) if chest else (.40+.052*(i%6),.13)
        z = grade((u,v))
        h = z+(.62 if chest else .52+(i*7%11)*.066)
        e = axis((u,v),(u,v+1),'+u')
        if chest:
            e.box('marker',0,w,z-.30,h,d/2,back=-d/2)
            e.box('umber',0,w+.03,z-.17,h-.095,d/2+.018,back=-d/2-.018)
        else:
            e.box('marker',0,w,z-.20,h,d/2,back=-d/2)
        study['stones'].append((u,v,w,d,h,chest))
    # One tall, plain Memorial mass, in the courtyard, and two hedge groups.
    e = axis((68.4,80.4),(68.4,81.4),'+u')
    h = grade((68.4,80.4))
    e.box('marker',0,.95,h-.20,h+.47,.47,back=-.47)
    e.solid('marker',[(-.32,h+.45),(.32,h+.45),(.21,h+2.32),(0,h+2.60),(-.21,h+2.32)],.24,back=-.24)
    for x,y in [(78.26,67.02),(84.59,67.31)]:
        e = axis((x,y),(x+1,y))
        z = grade((x,y))
        e.solid('shrub',[(-1.08,z-.22),(1.08,z-.22),(.87,z+.86),(0,z+1.23),(-.85,z+.77)],.53,back=-.53)


def church():
    # Market Square Activated. Pale ridge stack in the five-bay range.
    # A separate stack over the lower connector belongs to the 3G trim.
    chimney = axis((61.55,65.5),(62.55,65.5))
    chimney.box('pale',0,1.09,24.90,27.27,.36,back=-.36,role='chimney')
    chimney.box('cream',0,1.22,27.25,27.42,.43,back=-.43,role='cap')
    # C. McGuire Hall's courtyard side, away from the 3G window and pipe strip.
    # R34 small gable facing Princess Anne already carries a door and left window.
    e = Edge('Church_West',(90,59),(90,64),'+u')
    e.disc('stone',3.57,24.01,.42)
    e.band('cream',.14,.145)
    e = Edge('Church_West',(90,64),(90,66),'+u')
    e.band('cream',.14,.145)
    e.box('shade',1.01,.87,20.45,21.89,.067)
    e = Edge('Church_Hall',(60.97,69.68),(71,70),'+v')
    e.band()
    e.windows(3,18.07,19.48,1.02)
    e.windows(3,21.42,22.81,1.02)
    for name,x,X in [('Church_Annex',71,78),('Church_West',78,90)]:
        e = Edge(name,(x,66),(X,66),'+v')
        e.band()
        e.windows(2 if x==71 else 4,20.36,21.70)
        if x==71:
            # Estimated yard-side threshold at the end of the walk.
            e.doorway(73.75-e.x,1.17,20.60)
    e = Edge('Church_Link',(61,70),(61,89),'+u')
    e.band()
    e.windows(6,21.44,22.79,.94)
    for i in range(6):
        e.arch('stone',e.L*(i+.5)/6,2.09,17.35,21.06)
    e = Edge('Church_Link',(52,70),(52,89),'-u')
    e.windows(6,20.74,22.22,.9)
    e.band()
    e = Edge('Church_East',(53,90),(53,103),'-u')
    e.windows(3,22.50,25.68,1.12)
    e.band()

    # Chancel gable rises above McGuire Hall in the parish works photograph.
    g = axis((53.37,89.80),(60,89.80),'-v','Church_East')
    for j in (-1,0,1):
        g.arch('stone',3.52+j*1.53,1.02,25.32,29.13-abs(j)*.87,.073)
    g.box('pale',6.07,.73,27.79,32.43,back=-.75)
    g.box('copper',6.07,.81,32.40,32.61,.10,back=-.82)
    # stgeorgesside. George return with a hooded entry below blind arches.
    # Keep the oblique evidence separate from the nave opening schedule.
    g = axis((53.37,103),(59.76,103),'+v','Church_East')
    for j in (-1,0,1):
        g.arch('stone',3.48+j*1.32,1.25,24.12,26.63,.052)
        g.arch('pale',3.48+j*1.32,1.09,24.19,26.49,.069)
    g.box('cream',3.2,6.38,23.96,24.14,.18,role='band')
    g.solid('cream',[(1.32,17.12),(5.64,17.12),(5.64,21.63),(3.48,23.46),
                     (1.32,21.63)],.46,role='portal')
    g.arch('stone',3.48,1.77,17.21,21.08,.51)
    g.arch('pale',3.48,1.45,17.23,20.86,.54)
    g.disc('stone',3.48,21.92,.29,.53)
    chimney = axis((60.49,106.76),(61.49,106.76),'+v','Church_Nave')
    chimney.box('pale',0,.82,28.59,32.05,.36,back=-.36,role='chimney')
    chimney.box('cream',0,.55,32.04,33.24,.27,back=-.27,role='chimney')
    chimney.box('copper',0,.71,33.22,33.39,.35,back=-.35,role='cap')
    # E. The register and DHR views confirm six tall round-headed openings
    # per nave side. Basement light heights are limited by modeled grade.
    for y,side in [(107,'+v'),(91,'-v')]:
        e = Edge('Church_Nave',(60 if y==107 else 61,y),(89,y),side)
        e.band()
        for j in range(6):
            s = e.L*(j+.5)/6
            e.arch('cream',s,1.94,20.52,26.69,.067)
            e.arch('blue',s,1.68,20.65,26.55,.093)
            foot = grade(e.xy(s,.08))
            if foot<19.01:
                e.box('shade',s,1.16,foot+.17,min(foot+1.25,19.84),.06)
        if y==107:
            # Central opening interrupts the middle pilaster.
            e.doorway(e.L/2,1.63,19.98)
        for j in range(7):
            e.box('pale',.19+(e.L-.38)*j/6,.37,20.04 if y==107 and j==3 else 16.65,
                  min(e.z,e.Z)-.23,.134)

    # The central flight projects farthest, as in the new 2026 photograph.
    for y,Y,offset in [(91,100,3.72),(100,107,5.21)]:
        e = Edge('Church_Nave',(89,y),(89,Y),'+u')
        e.band('copper',.18,.19)
        e.disc('blue',offset,26.08,.72)
        stairs(e,offset,'left' if y==91 else 'right')
        e.arch('cream',offset,2.06,20.32,23.89,.117)
        e.arch('plum',offset,1.73,20.35,23.66,.139)

    # Existing source tower starts at 16.50, transitions at 36.90 and 41.90.
    # Four simple dials and paired vents are massing cues, with no clockwork.
    for k,(nx,ny) in enumerate([(1,0),(0,1),(-1,0),(0,-1)]):
        def plane(name,r,half):
            def p(t):
                return 86.9+r*nx-t*ny,100+r*ny+t*nx,41.90
            return Edge(name,p(-half),p(half),('+u','+v','-u','-v')[k],True)
        e = plane('Church_Tower',3.04,3.04)
        if k==0:
            stairs(e,3.04,'center')
            e.arch('cream',3.04,2.53,20.32,24.51,.11)
            e.arch('plum',3.04,2.13,20.35,24.29,.15)
            e.arch('cream',3.04,2.19,25.84,31.24,.078)
            e.arch('blue',3.04,1.88,25.99,31.08,.118)
        e.disc('stone',3.04,34.78,1.12,.084)
        e.disc('cream',3.04,34.78,.93,.121)
        for s in [2.44,3.64]:
            e.arch('stone',s,1.045,37.77,40.44,.053)
        e = plane('Church_Belfry_'+str(k+1),2.93,1.04)
        e.arch('stone',1.04,1.24,42.99,45.78,.095)
    # The tip of the 2B extrapolated cone is provisional. DHR cross silhouette.
    e = Edge('Church_Spire',(86.4,100,66.46),(87.4,100,66.46),'-v',True)
    e.box('copper',.5,.115,66.34,67.59,.06,back=-.06)
    e.box('copper',.5,.77,67.15,67.27,.055,back=-.055)
    parish_yard()


def validate(data):
    # Homogeneous winding around each closed solid + non-degenerate faces.
    min_area = float('inf')
    for batch in data['meshes']:
        verts = batch['vertices']
        assert batch['kind'] in COLORS and all(isfinite(a) for v in verts for a in v)
        edges = set()
        for i,j,k in batch['faces']:
            a,b,c = verts[i],verts[j],verts[k]
            for pair in ((i,j),(j,k),(k,i)):
                assert pair not in edges
                edges.add(pair)
            x,y,z = [u-v for u,v in zip(b,a)]
            X,Y,Z = [u-v for u,v in zip(c,a)]
            area = hypot(y*Z-z*Y,z*X-x*Z,x*Y-y*X)*.5
            assert area>1e-6, (batch['name'],area,a,b,c)
            min_area = min(min_area,area)
        assert all((b,a) in edges for a,b in edges)
    assert all(2.10<=p[-1]<=3.60 for p in thresholds), thresholds
    # Two rear faces are fully occupied by 3G service proxies.
    assert set(shells)-{e.name for e in elevations}<={'William_04_Rear','William_West_Rear'}
    return min_area


def generate(probe=False):
    global shells,owners,ground,batches,elevations,thresholds,sides,parts
    batches,elevations,thresholds,parts = {},[],[],[]
    owners = {name:g for g,ls in WALLS.items() for name in ls}
    shells = dict.fromkeys(owners)
    digest,ground,sides = prepare()
    global roofs, study
    roofs = {'SM_'+n:'copper' for n in owners if n.startswith(
                    ('Church_Spire','Church_Belfry','Church_Tower'))}
    study = dict(flights=[],stones=[],fence=[],path=[])
    runpy.run_path(str(Path(__file__).with_name('street.py')))['streets'](globals(),probe)
    church()
    data = dict(zero_navd88_m=10,source_sha256=digest,
                wall_overrides={'SM_'+n:WALLS[g][n] for n,g in owners.items()},
                roof_overrides=roofs,
                palette=COLORS,meshes=list(batches.values()))
    area = validate(data)
    return data, area


if __name__=='__main__':
    from preview import preview
    from argparse import ArgumentParser
    args = ArgumentParser(description=__doc__)
    args.add_argument('--probe',action='store_true',help='Also write a temporary +12 cm width test')
    opts = args.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    for probe in ([False,True] if opts.probe else [False]):
        start=perf_counter()
        data,area=generate(probe)
        path = OUT/('block-probe.json' if probe else 'block.json')
        path.write_text(json.dumps(data,separators=(',',':')))
        if not probe:
            path.with_suffix('.parts.json').write_text(json.dumps(parts,separators=(',',':')))
        written=perf_counter()
        preview(path.with_suffix('.svg'),elevations,COLORS,WALLS,grade,study)
        report = dict(transfer=path.name,sha256=sha256(path.read_bytes()).hexdigest(),
                      swatches=len(COLORS),groups=sorted(WALLS),shells=len(shells),
                      meshes=len(batches),triangles=sum(len(m['faces']) for m in data['meshes']),
                      min_area_m2=area,generated_s=written-start,with_preview_s=perf_counter()-start,
                      new_collision=[m['name'] for m in data['meshes'] if m['collision']],
                      source_edges_checked=sum(not e.fixed for e in elevations),church=study,
                      outer_doors_uv_z_height=thresholds,study='Provisional storefronts and portals',
                      shared_inner_faces='3G original, untouched',
                      remaining='occluded storefront bays, rear walls, chimney offsets and stair fit estimated')
        path.with_suffix('.checks.json').write_text(json.dumps(report,indent=2))
        print(path,round(report['with_preview_s'],3),'seconds including preview',
              len(batches),'meshes',report['triangles'],'triangles')
