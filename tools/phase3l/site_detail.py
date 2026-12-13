"""3L.1 churchyard and William stair landing, independent of surrounding assets.

Run after tools/phase3f/square.py. Pass --turf for the optional procedural
turf maps (requires numpy and Pillow). No photo-derived texture data.
The churchyard silhouettes follow the parish's October 2023 maintenance and
August 2026 works images. Placement follows 3K; no personal data is encoded.
The landing correction follows owner feedback 13 December 2026. The pavement
extent is inferred. All other elevations come from prior 2B / 3G transfers.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import cos, sin, pi, sqrt, hypot
from pathlib import Path
import random
import runpy

from kit import Mesh, point, diff, cross

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Saved/phase3l1/site'
ART = ROOT/'Art/MarketSquare/3L/Surfaces'
SITE = ROOT/'Saved/phase3f/site/square.json'
PILOT = ROOT/'Art/MarketSquare-2B.json'
LEVEL = 16.86
SIDE = 20.416666666667
TOP = 18.62
FINISH = dict(
    SiteGround='SiteGround', SiteSidewalk='SiteSidewalk', SiteBrick='SiteBrick',
    BrickField='BrickField',
    Marble={'finish':'Stone','tint':[.53,.507,.44,.85,0]},
    Patina={'finish':'Stone','tint':[.25,.254,.212,.94,0]},
    Limestone={'finish':'Stone','tint':[.386,.368,.311,.89,0]},
    Sod={'finish':'Turf','tint':[.132,.201,.064,.95,0]},
    Privet={'finish':'Turf','tint':[.057,.122,.031,.86,0]})
HIDE = ['SM_Ground','SM_Sidewalk'] + ['SM_3K_C_'+k for k in
                                       ('marker','umber','walk','clay','shrub')]


def local(p):
    e,n,z = p
    return (-2*e-n)/sqrt(5), (e-2*n)/sqrt(5), z


def turf():
    """Seeded short-cut grass. Wrapped blade stamps cross texture edges."""
    import numpy as np
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(33118)
    size = 1024
    def index(n):
        return np.arange(n)
    def noise(n):
        a = rng.standard_normal((n,n))
        x = index(size)*(n/size)
        lo = x.astype(int)
        hi = (lo+1)%n
        t = (x-lo)**2*(3-2*(x-lo))
        a = a[:,lo]*(1-t)+a[:,hi]*t
        return a[lo]*(1-t[:,None])+a[hi]*t[:,None]
    stems = Image.new('L',(size+64,size+64),125)
    draw = ImageDraw.Draw(stems)
    wind = noise(8)
    for i in range(3):
        for x,y,a,d,c in zip(rng.integers(0,size,63000),rng.integers(0,size,63000),
                             rng.uniform(-1.7,1.7,63000),rng.uniform(4.,19.,63000),
                             rng.integers(35+i*6,218,63000)):
            a += 1.5*wind[y,x]
            u,v = d*cos(a),d*sin(a)
            sx,sy = 1.12*v/d, -1.12*u/d
            for ox in ([0,size] if x<24 else [0,-size] if x>size-24 else [0]):
                for oy in ([0,size] if y<24 else [0,-size] if y>size-24 else [0]):
                    X,Y=int(x)+32+ox,int(y)+32+oy
                    draw.polygon([(X-sx,Y-sy),(X+sx,Y+sy),(X+u,Y+v)],int(c))
    blade = (np.asarray(stems)[32:-32,32:-32].astype(float)-130)/64
    coarse = .035*noise(4)+.061*noise(9)+.07*noise(24)
    tufts = .12*noise(55)+.13*noise(124)
    val = np.clip(.51+coarse*.72+tufts*.64+blade*.18,.12,.93)
    # Warm dry tips in a predominantly subdued green lawn.
    hue = np.clip(noise(16)*.065+noise(85)*.061+blade*.04,-.17,.17)
    rgb = np.clip(np.stack((val+hue,val-.28*hue,val+.4*hue),axis=-1),.05,1.)
    rgb = np.where(rgb<.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
    alpha = np.clip(.5-.028*blade-.016*tufts,.39,.59)
    color = np.dstack((rgb,alpha))
    h = coarse*4+tufts*1.6+blade*.12
    dx = (np.roll(h,1,1)-np.roll(h,-1,1))*.77
    dy = (np.roll(h,1,0)-np.roll(h,-1,0))*.77
    norm = np.dstack((dx,dy,np.ones_like(h)))
    norm = .5+.5*norm/np.linalg.norm(norm,axis=2)[:,:,None]
    ART.mkdir(exist_ok=True,parents=True)
    for key,a in [('C',color),('N',norm)]:
        Image.fromarray(np.rint(255*a).astype('uint8')).save(ART/f'T_Turf_{key}.png')


def curb_grade(u,v,z):
    # All edge vertices outside this corner retain the 3G elevation.
    # A handrail stays at either edge of the original 3.89 m flight.
    if not (80.501<u<90.49 and 8.751<v<SIDE+.0002):
        return z
    def ramp(x):
        t = min(1.,max(0.,x))
        return t*t*(3-2*t)
    weight = ramp((u-80.5)/3.998)*ramp((v-8.75)/7.775)
    # The northeast planter hides the 89.5 line above the first course.
    # Keep that line level with its apron to prevent saw teeth along wall.
    if 89.49<u<89.51:
        weight = max(weight, ramp((v-8.75)/3.89))
    return round(z+(LEVEL-z)*weight,6)


def ground_record(src):
    """Preserve face order and complete footprints, change only surface slots,
    sidewalk Z and UVs. This also preserves the source's disconnected islands.
    """
    is_walk = src['name']=='SM_Sidewalk'
    key = 'Site_Sidewalk' if is_walk else 'Site_Ground'
    mats = ['SiteSidewalk','SiteBrick'] if is_walk else ['SiteGround','Sod','SiteSidewalk','SiteBrick']
    raw = src['vertices']
    place = [0.,0.,10.]
    xyh = [local(p) for p in raw]
    verts,uvs,slots,faces = [],[],[],[]
    for (e,n,z),(u,v,h) in zip(raw,xyh):
        new = curb_grade(u,v,h) if is_walk else h
        verts.append([e,n,round(new-10,7)])
        uvs.append(None)
    # At UV seams duplicate a position only when incident faces have different
    # course directions. Preserve all source coordinates and triangle order.
    painted = {}
    def corner(i,axis):
        k = (i,axis)
        if k not in painted:
            u,v,_ = xyh[i]
            if axis=='William':
                uv = ((u-9.25)/2.4,(8.75-v)/2.4)
            elif axis=='Caroline':
                # Match the adjacent upper landing's 3H bond.
                uv = ((43.7-v)/2.4,(77.225-u)/2.4)
            else:
                uv = ((u-75)/1.6,(78-v)/1.6)
            idx = i
            if uvs[i] is not None:
                idx = len(verts)
                verts.append(verts[i])
                uvs.append(None)
            painted[k]=idx
            uvs[idx]=[round(a,7) for a in uv]
        return painted[k]
    for f in src['faces']:
        x,y,_ = [sum(vals)/3 for vals in zip(*(xyh[i] for i in f))]
        # Brick retail pavement and the slight set-backs to the building
        # line. Outer curb edges and the alley stay on the existing grid.
        william = 9.25<x<75.5 and 5.75<y<9.722
        caroline = 5.25<x<10.25 and 5.75<y<111.5
        axis = 'plain'
        if is_walk:
            apron = 75.5<x<90.5 and 8.75<y<25.278
            if william and y<8.75:
                axis = 'William'
            elif caroline or apron:
                axis = 'Caroline'
            slot = int(axis!='plain')
        else:
            # Terminate texture beyond the façades or at fence footings.
            slot = int(60.93<x<90.5 and 65.76<y<89.625)
            if 14.25<x<47.25 and 110.506<y<111.5:
                slot=2  # continuous concrete to the George entrance line
            elif william or caroline:
                axis='William' if william else 'Caroline'
                slot=3
        faces.append([corner(i,axis) for i in f])
        slots.append(slot)
    return dict(name='SM_3L_'+key,vertices=verts,uv0=uvs,slots=slots,
                faces=faces,materials=mats), dict(
                    name='L_'+key,mesh='SM_3L_'+key,position=place)


def stair_cheek(record):
    """Finish the formerly buried stair side with a narrow row of brickwork.
    The existing string of little vertical triangles on the original model
    connects the stair to a *sloping* collision ramp. The new cheek is proud
    of those triangle sides by 22 mm and level with each original tread.
    """
    def face(*pts):
        n = len(record['vertices'])
        A,B,C=pts[:3]
        normal = cross(diff(B,A), diff(C,A))
        assert normal[1]<0 or normal[0]<0 or normal[2]>0
        for u,v,z in pts:
            e,N,_ = point(u,v,z)
            record['vertices'].append([round(e,6),round(N,6),round(z-10,6)])
            uv = ((43.7-v)/2.4,(77.225-u)/2.4) if normal[2]>0 else (
                ((u-86.5) if normal[1]<0 else (SIDE-v))/2.4,(LEVEL-z)/1.92)
            record['uv0'].append([round(x,8) for x in uv])
        record['faces'].extend(([n,n+1,n+2],[n,n+2,n+3]))
        record['slots'].extend([1,1])
    side = SIDE-.022
    for i in range(1,12):
        x = 86.5 + (i-.5)*4/11
        X = min(90.5,86.5+(i+.5)*4/11)
        z = LEVEL+.16*i
        # Carry the return behind the bed. Its last 17 mm bridge the slot
        # between the existing planter at v=20.40 and the original stair.
        face((x,side,LEVEL),(X,side,LEVEL),(X,side,z),(x,side,z))
        face((x,side,z),(X,side,z),(X,SIDE,z),(x,SIDE,z))
        face((x,side,z-.16),(x,side,z),(x,SIDE,z),(x,SIDE,z-.16))


def band(mesh,stone,u,v,rings):
    """Tapered oblong masonry courses. The rings provide drip edges."""
    def ring(width,length,z):
        return [point(u+a*length*.5,v+b*width*.5,z) for a,b in
                [(-1,-1),(1,-1),(1,1),(-1,1)]]
    prior = ring(*rings[0])
    mesh.poly(stone,prior[::-1])
    for r in rings[1:]:
        nxt = ring(*r)
        for i in range(4):
            mesh.poly(stone,[prior[i-1],prior[i],nxt[i],nxt[i-1]])
        prior = nxt
    mesh.poly(stone,prior)


def slab(mesh,mat,u,v,w,d,b,t):
    band(mesh,mat,u,v,[(w,d,b),(w,d,t)])


def tablet(mesh,i,u,v,w,d,z,h):
    """Crowned, shouldered and round-headed tablets with softened edges."""
    mat = ('Limestone','Marble','Limestone','Marble','Patina')[i%5]
    if i%5 in (0,3):
        slab(mesh,'Patina',u,v,w+.115,d+.14,z-.18,z+.11)
    depth = d/2
    if i%3==0:
        # shoulders rise to a narrow arch, with ears as seen in the 2023 photos
        half = [(0,0),(.11,.018),(.2,.086),(.22,.155),(.32,.217),
                (.4,.221),(.454,.179),(.50,.21)]
    elif i%3==1:
        half = [(.5*sin(pi*j/20),.49*(1-cos(pi*j/20))) for j in range(11)]
    else:
        half = [(0,0),(.15,.024),(.32,.103),(.40,.19),(.46,.21),(.50,.22)]
    profile = [(-x,t) for x,t in half[:0:-1]] + half
    if i%3!=1:
        # Round the high points of the hand-drawn shoulders while retaining
        # the slight ears on the carved tablets.
        curve=[profile[0]]
        for (x,y),(a,b),(X,Y) in zip(profile,profile[1:],profile[2:]):
            if abs((a-x)*(Y-b)-(b-y)*(X-a))>.003:
                curve.extend([(.78*a+.22*j,.78*b+.22*k) for j,k in [(x,y),(X,Y)]])
            else:
                curve.append((a,b))
        profile=curve+[profile[-1]]
    incline = ((i*13)%9-4)*.009
    bottom = z-.19
    def at(a,b,c):
        return point(u+a+(c-z)*incline,v+b,c)
    def ring(inset,face):
        yh = [(x*(w-2*inset),h-w*t-inset) for x,t in profile]
        return [at(face,x,y) for x,y in [(yh[0][0],bottom+inset),*yh,(yh[-1][0],bottom+inset)]]
    rings = [ring(.011,-depth),ring(0,-depth+.011),ring(0,depth-.011),ring(.011,depth)]
    for j,(lower,upper) in enumerate(zip(rings,rings[1:])):
        for n in range(len(lower)):
            smooth=('tablet',i,j) if 2<=n<len(lower)-1 else False
            mesh.poly(mat if j!=1 else 'Patina',
                      [lower[n-1],upper[n-1],upper[n],lower[n]],smooth=smooth)
    for side,loop in [(-1,rings[0]),(1,rings[-1])]:
        center = at(side*depth,0,bottom+.02)
        for n in range(len(loop)):
            tri = [loop[n-1],loop[n],center]
            mesh.poly(mat,tri if side<0 else tri[::-1])
    # Sparse relief carving in lieu of any inscription or invented identity.
    if i%6==1:
        w0=w*.075
        height=h-w*.22
        for side in (1,-1):
            def bar(y,Y,b,t):
                front = side*(depth+.018)
                back = side*(depth-.004)
                pts = [at(a,k,l) for a in (back,front) for k,l in
                       ((y,b),(Y,b),(Y,t),(y,t))]
                for face in [(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
                    mesh.poly('Limestone',[pts[k] for k in (face if side>0 else face[::-1])])
            bar(-w0/2,w0/2,height-w*.48,height)
            bar(-w*.174,-w0/2,height-w*.24,height-w*.24+w0)
            bar(w0/2,w*.174,height-w*.24,height-w*.24+w0)


def garden(grey,study,grade):
    mesh = Mesh('Site_Garden',point(75,78,18),FINISH)
    tufts = random.Random(129)
    def tuft(u,v,r):
        # Darker grass where mowing is awkward beside footing edges.
        top = point(u,v,grade((u,v))+r*.33)
        ring=[]
        for k in range(8):
            a = k*pi/4
            x = u+r*cos(a)*tufts.uniform(.54,1.1)
            y = v+r*sin(a)*tufts.uniform(.78,1.37)
            ring.append(point(x,y,grade((x,y))-.014))
        for k in range(8):
            mesh.poly('Privet',[ring[k-1],ring[k],top],smooth=('grass',u,v))
    for i,(u,v,w,d,h,chest) in enumerate(study['stones']):
        z = grade((u,v))
        if chest:
            slab(mesh,'Patina',u,v,w+.08,d+.08,z-.34,z+.07)
            slab(mesh,'BrickField',u,v,w,d,z-.1,h-.087)
            slab(mesh,'Patina',u,v,w+.033,d+.033,h-.1,h-.065)
            band(mesh,'Limestone' if i%2 else 'Marble',u,v,[(w+.09,d+.09,h-.076),(w+.09,d+.09,h-.014),
                                     (w+.065,d+.065,h)])
        else:
            tablet(mesh,i,u,v,w,d,z,h)
        for k in range(1+i%3):
            side = (-1 if (k+i)%2 else 1)
            tuft(u+side*(d*.5+.071), v+w*tufts.uniform(-.56,.56),
                 tufts.uniform(.105,.215))
    for i in range(16):
        tuft(61.34+tufts.uniform(-.06,.14), 71.65+i*1.03, tufts.uniform(.15,.255))
    u,v = 68.4,80.4
    z = grade((u,v))
    slab(mesh,'Patina',u,v,.98,.98,z-.30,z+.13)
    band(mesh,'Limestone',u,v,[(.93,.93,z+.128),(.93,.93,z+.21),
                                (.84,.84,z+.248),(.84,.84,z+.46)])
    band(mesh,'Marble',u,v,[(.92,.92,z+.457),(.92,.92,z+.51),(.79,.79,z+.56)])
    band(mesh,'Limestone',u,v,[(.72,.72,z+.555),(.72,.72,z+.81),(.62,.62,z+.875)])
    band(mesh,'Marble',u,v,[(.54,.54,z+.873),(.41,.41,z+2.36),(.024,.024,z+2.60)])
    for src in grey['meshes']:
        if src['name'] not in {'SM_3K_C_walk','SM_3K_C_clay'}:
            continue
        for face in src['faces']:
            tri = [src['vertices'][i] for i in face]
            if src['kind']=='walk':
                # Use the same brick pavers on the garden dogleg.
                abc=[local(p) for p in tri]
                n=cross(diff(abc[1],abc[0]),diff(abc[2],abc[0]))
                if abs(n[2])>hypot(*n[:2]):
                    s = 1 if n[2]>0 else -1
                    uv = [(s*(x-75)/2.40,(78-y)/2.40) for x,y,z in abc]
                    mesh.poly('SiteBrick',tri,uvs=uv)
                    continue
            mesh.poly('BrickField',tri)
    # Clipped mounds standing in for the two original angular hedge proxies.
    rng = random.Random(11)
    for u,v in [(78.26,67.02),(84.59,67.31)]:
        for dx in (-.64,-.05,.57):
            x,y = u+dx,v+rng.uniform(-.16,.16)
            z = grade((x,y))
            h = rng.uniform(.90,1.22)
            rings = []
            for level,radius in ((-.18,.46),(.46,.59),(.81,.52),(.955,.34),(1,.17)):
                ring = []
                for index in range(10):
                    ang = pi*index*.2
                    r = radius*rng.uniform(.89,1.12)
                    ring.append(point(x+r*cos(ang),y+r*sin(ang),z+level*h))
                if rings:
                    low = rings[-1]
                    for k in range(10):
                        mesh.poly('Privet',[low[k-1],low[k],ring[k]],smooth=(u,dx))
                        mesh.poly('Privet',[ring[k],ring[k-1],low[k-1]],smooth=(u,dx))
                rings.append(ring)
            mesh.poly('Privet',rings[-1],smooth=(u,dx))
    return mesh.finish()[:2]


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    square = json.loads(SITE.read_bytes())
    assert sha256(PILOT.read_bytes()).hexdigest()==square['source_sha256']
    source = {m['name']:m for m in square['meshes']}
    generate = runpy.run_path(str(ROOT/'tools/phase3k/block.py'))['generate']
    grey,_ = generate()
    g = generate.__globals__
    ground = ground_record(source['SM_Ground'])
    sidewalk = ground_record(source['SM_Sidewalk'])
    stair_cheek(sidewalk[0])
    yard = garden(grey,g['study'],g['grade'])
    meshes, instances = map(list, zip(ground,sidewalk,yard))
    site = dict(meshes=meshes,instances=instances,materials=FINISH,hide=HIDE,
                disable_collision=['SM_Sidewalk'],collision=['L_Site_Sidewalk'])
    assert set(x for m in meshes for x in m['materials'])==set(FINISH)
    for m in meshes:
        assert len(m['vertices'])==len(m['uv0'])
        assert len(m['faces'])==len(m['slots'])
        assert set(m['slots'])==set(range(len(m['materials'])))
        for tri in m['faces']:
            a,b,c = [m['uv0'][i] for i in tri]
            assert (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]) < -1e-10
    (OUT/'site.json').write_text(json.dumps(site,separators=(',',':')))
    print([(m['name'],len(m['faces']),len(m['materials'])) for m in meshes])


if __name__=='__main__':
    params = argparse.ArgumentParser(description=__doc__)
    params.add_argument('--turf',action='store_true')
    args = params.parse_args()
    if args.turf:
        turf()
    build()
