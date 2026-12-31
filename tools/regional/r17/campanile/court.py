"""Centennial court overlay. Run after ue_tower.py probe, before apply/verify.

Use the installed grade and paved edges, in tower-local metres (+X northeast,
+Y northwest). Visual estimates, not a survey. NumPy and Shapely >= 2.1.
"""
from collections import defaultdict
import json
from math import cos, sin, pi, radians
from pathlib import Path
import random
import struct
import sys

ROOT = Path(__file__).resolve().parents[4]
WORK = ROOT / "Saved/R17CampusWork"
sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh

C, S = cos(radians(29)), sin(radians(29))
ROT = np.array([[C,-S,0],[-S,-C,0],[0,0,1]])
KIT = "/Game/MarketSquare/Exteriors_3L1/MI_3L_"
MARKET = "/Game/MarketSquare/Square/MI_Market_"
MATS = dict(Brick="/Game/MarketSquare/Detail/M_MS_Brick",
            Stone=KIT+"Stone", Timber=MARKET+"timber", Metal=KIT+"Sash",
            Water="/Game/Fredericksburg/Library/Materials/MI_BlueGlass",
            Hedge=MARKET+"hedge", Leaf=MARKET+"leaf", Collision=KIT+"Stone")
FX = -6.47
LIFT = .028


def survey():
    data = json.loads((WORK / "grade.json").read_bytes())
    def triangles(name):
        return np.array([r[1] for r in data[name]["rows"]]) @ ROT / 100

    terrain = triangles("SM_Curb_C314")
    assert np.allclose(terrain, triangles("SM_WP_C314_terrain_block_11"))
    paths = []
    for name, record in sorted(data.items()):
        if name.startswith("SM_Finish_"):
            assert all(record["materials"][slot].endswith(("M_MS_Brick", "MI_3M_SiteSlab"))
                       for slot, *_ in record["rows"])
            paths.extend(triangles(name))
    paths = np.asarray(paths)
    mask = sh.union_all(sh.polygons(paths[:, :, :2]), grid_size=.0001)
    patches = []
    for tri in terrain:
        outline = sh.Polygon(tri[:,:2])
        if outline.intersects(sh.box(-13,-13,15,9)):
            normal = np.cross(tri[1]-tri[0], tri[2]-tri[0])
            assert np.linalg.norm(normal[:2])/abs(normal[2]) < .15
            patches.append((outline, tri[0], normal/normal[2]))
    return patches, mask, paths


def layout(paths):
    # Project broad transverse wings to the existing brick and slab walks.
    # Bypass the fountain both ways. The east approach turns to meet the
    # diagonal walk beyond a narrow break between clipped hedges.
    raw = sh.union_all([
        sh.box(-4.48,-4.14,5.01,5.30), sh.box(-2.02,-12,2.02,8.25),
        sh.box(-11.85,-3.16,-4,3.16),
        sh.Polygon([(4,-1.67),(6.7,-1.67),(13.8,2.95),(11.65,5.51),
                    (6.15,1.67),(4,1.67)])])
    # Radius the shoulders. Let each junction overrun the old edge by
    # 45 mm. The underlying regional pavement is 16 mm above terrain.
    raw = raw.buffer(.64,quad_segs=5).buffer(-.64,quad_segs=5)
    core = max(sh.get_parts(raw - paths.buffer(-.045)), key=sh.area).simplify(.012)
    assert core.covers(sh.box(-4.42,-3.98,4.86,5.24))
    assert core.intersection(paths).area < 1.3
    assert len(sh.get_parts(core.intersection(paths))) == 4
    # Carry brick through the thresholds, stop the stone edging at the walks.
    brick = core.intersection(core.buffer(-.175,join_style="mitre") | paths.buffer(.24))
    return core, brick


def grade(x,y):
    p = sh.Point(x,y)
    for poly, a, n in patches:
        if poly.distance(p) < 1e-5:
            return a[2] - (np.array([x,y])-a[:2]) @ n[:2] + LIFT
    raise ValueError(p)


def face(key, *pts):
    # Right-handed local XYZ. Reflect Blender Y once on transfer.
    pts = np.asarray(pts)
    n = np.cross(pts[1]-pts[0], pts[2]-pts[0])
    assert np.linalg.norm(n) > 1e-7, (key, pts)
    scale = 2.4 if key == "Brick" else 1.6
    uv = pts[:,[1 if abs(n[0]) > abs(n[1]) and abs(n[0]) > abs(n[2]) else 0,
                1 if abs(n[2]) >= max(abs(n[0]),abs(n[1])) else 2]] / scale
    for i in ([0,1,2] if len(pts)==3 else [0,1,2,0,2,3]):
        x,y,z = pts[i]
        faces[key].extend(struct.pack("<8f",100*x,-100*y,100*z,*uv[i],x,y,0))


def paving(core, brick):
    paved = []
    for patch, a, n in patches:
        def lift(q, dz=0):
            return (*q, a[2] - (q-a[:2])@n[:2]+LIFT+dz)
        for key, region in (("Stone",core-brick),("Brick",brick),("Collision",core)):
            for t in sh.get_parts(sh.constrained_delaunay_triangles(patch & region)):
                coords = sh.get_coordinates(sh.orient_polygons(t))[:3]
                face(key, *(lift(q) for q in coords))
                if key != "Collision":
                    paved.append(t)
        for edge in sh.get_parts(sh.orient_polygons(core).boundary & patch):
            xy = sh.get_coordinates(edge)
            for p,q in zip(xy,xy[1:]):
                face("Stone", lift(p),lift(p,-.056),lift(q,-.056),lift(q))
    assert abs(sum(sh.area(paved))-core.area) < 1e-6
    assert sh.union_all(paved,grid_size=.00001).symmetric_difference(core).area < .001
    print("area",round(core.area,2), "edge",round(core.length,2))


def box(key, center, size):
    x,y,z = center
    a,b,c = np.array(size)*.5
    lo = [(x+i*a,y+j*b,z-c) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    hi = [(u,v,z+c) for u,v,_ in lo]
    face(key, *hi)
    face(key, *lo[::-1])
    for i in range(4):
        face(key,lo[i-1],lo[i],hi[i],hi[i-1])


def fountain():
    """Low circular basin, stone coping, still pool and bronze-dark nozzle."""
    base = grade(FX,0)
    sectors = 32
    def at(i,r,h):
        angle = 2*pi*i/sectors
        return FX+cos(angle)*r,sin(angle)*r,base+h

    for i in range(sectors):
        # Keep the walkable cap in collision. The pool is only 65 mm below.
        for key, profile in [
                ("Stone",[(1.06,-.13),(1.06,.31),(1.115,.31),(1.115,.388),
                          (1.10,.403),(.875,.403),(.86,.388),(.86,.28)]),
                ("Metal",[(.104,.32),(.104,.352),(.068,.367),(.068,.41),(.04,.43)]),
                ("Collision",[(1.115,-.13),(1.115,.403)])]:
            for (r,h),(R,H) in zip(profile,profile[1:]):
                face(key,at(i,r,h),at(i+1,r,h),at(i+1,R,H),at(i,R,H))
        for key,r,h in [("Water",.86,.338),("Metal",.04,.43),("Collision",1.115,.403)]:
            face(key,at(i,0,h),at(i,r,h),at(i+1,r,h))


def bench(y):
    # Garden-facing slatted benches flank the west arch. Horizontal rails,
    # legs bedded individually down to the sloping paving.
    x = -3.91
    z = grade(x,y)
    def part(u,v,h,w,d,t, key="Timber"):
        box(key,(x+u,y+v,z+h),(w,d,t))
    for side in [-.696,.696]:
        for u in [-.183,.183]:
            foot = grade(x+u,y+side)-z-.018
            height = (.645 if u<0 else .902)-foot
            part(u,side,foot+height/2,.07,.075,height)
        part(0,side,.385,.495,.062,.084)
        part(0,side,.665,.495,.077,.055)
    for i in range(6):
        part(-.211+i*.075,0,.449,.066,1.31,.046)
    for h in [.551,.899]:
        part(.184,0,h,.054,1.34,.07)
    for i in range(15):
        part(.184,(i-7)*.087,.725,.032,.054,.288)
    part(0,0,.452,.488,1.47,.95,"Collision")


def hedge(sign):
    # Turn around each apron corner. The longer north wing stops short of
    # the diagonal walk. Distances along the spine are measured from the gap.
    rng = random.Random(72+sign)
    radius = 1.4
    shoulder = (5.30 if sign > 0 else 4.14) - .5
    straight = shoulder - 2.12
    bend = straight + pi*radius/2
    length = bend + 1.26

    def frame(t):
        a = max(0,min(pi/2,(t-straight)/radius))
        x = 4.51 + radius*cos(a) - max(0,t-bend)
        y = sign*(2.12 + min(t,straight) + radius*sin(a))
        return np.array([x,y,grade(x,y)]), np.array([cos(a),sign*sin(a),0])

    for t in np.arange(.55,length-.2,.95):
        base,_ = frame(t)
        box("Timber",base+[0,0,.112],(.083,.083,.44))

    def spray(a,b,c):
        # Anchor each folded spray to its actual triangle, including the ends.
        # Vary the tilt so the two facets catch light independently.
        n = np.cross(b-a,c-a)
        n /= np.linalg.norm(n)
        if n[2] < -.58:
            return
        # Random barycentric position kept away from the facet edges.
        u = rng.uniform(.12,.88)
        w = rng.uniform(.15,.6)
        p = w*a + (1-w)*(u*b+(1-u)*c)
        v = b-a
        v /= np.linalg.norm(v)
        angle = rng.uniform(0,2*pi)
        v = v*cos(angle)+np.cross(n,v)*sin(angle)
        side = np.cross(n,v)*rng.uniform(.036,.067)
        tip = v*rng.uniform(.064,.098)
        face("Leaf" if rng.random()<.22 else "Hedge",p-tip-n*.021,
             p-side+n*.02,p+tip+n*rng.uniform(.03,.078),p+side+n*.038)

    def sweep(key, stations, profile):
        rings = []
        for t in stations[::sign]:
            base,out = frame(t)
            end = min(t,length-t)
            ring = []
            for dx,h in profile:
                if key == "Hedge":
                    scale = min(1,.36+2.25*end)
                    dx = dx*scale + rng.uniform(-.04,.04)
                    h = .61+(h-.61)*scale + rng.uniform(-.038,.038)
                ring.append(base + out*dx + [0,0,h])
            rings.append(ring)
        for ring in (rings[0],rings[-1][::-1]):
            if key == "Collision":
                face(key,*ring)
            else:
                center = np.mean(ring,axis=0)
                for i,b in enumerate(ring):
                    face(key,center,ring[i-1],b)
                    spray(center,ring[i-1],b)
        for ring,nxt in zip(rings,rings[1:]):
            for i,b in enumerate(ring):
                a,c,d = ring[i-1],nxt[i-1],nxt[i]
                face(key,a,c,d,b)
                if key == "Hedge":
                    spray(a,c,d)
                    spray(a,d,b)

    sweep("Collision",[.09,straight,*np.linspace(straight,bend,6)[1:],length-.09],
          [(-.51,-.09),(.51,-.09),(.51,1.08),(-.51,1.08)])
    sweep("Hedge",[0,.115,*np.linspace(.28,length-.28,round(length/.16)),length-.115,length],
          [(-.46,.15),(0,.08),(.44,.14),(.54,.27),(.57,.48),(.57,.71),
           (.54,.92),(.47,1.06),(.29,1.105),(.09,1.12),(-.14,1.12),
           (-.35,1.10),(-.49,1.035),(-.55,.88),(-.57,.66),(-.56,.44),(-.54,.26)])


def check(core):
    # Match actual transferred collision and visible decks in local metres.
    def tris(key):
        return np.frombuffer(faces[key],dtype="<f4").reshape(-1,3,8)[:,:,:3] / [100,-100,100]
    for key in MATS:
        t = tris(key)
        assert np.isfinite(t).all()
        normals = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        assert np.linalg.norm(normals,axis=1).min() > 1e-6
    xy = np.vstack([np.column_stack((np.linspace(-4.64,6.56,121),np.full(121,d)))
                    for d in (-.84,0,.84)] +
                   [np.column_stack((np.full(121,d),np.linspace(-8.1,6.5,121)))
                    for d in (-.84,0,.84)])
    assert sh.contains_xy(core,*xy.T).all()
    for deck in [tris("Collision"), np.vstack([tris(k) for k in MATS if k != "Collision"])]:
        ids, hits = sh.STRtree(sh.polygons(deck[:,:,:2])).query(sh.points(xy),predicate="intersects")
        assert len(set(ids)) == len(xy)
        a,b,c = deck[hits].transpose(1,0,2)
        n = np.cross(b-a,c-a)
        h = np.array([grade(*p) for p in xy])
        assert (abs(n[:,2]) > 1e-8).all()
        actual = a[:,2]-((xy[ids]-a[:,:2])*n[:,:2]).sum(1)/n[:,2]
        assert abs(actual-h[ids]).max() < .00001
    print("checked",len(xy),"arch and approach contacts per deck")
    # Check all junctions against the *visible* paths. The paths and lawn
    # borrow collision from grade. Only the court has a raised blocker.
    offsets = []
    for tri in walks:
        n = np.cross(tri[1]-tri[0],tri[2]-tri[0])
        for p in sh.get_coordinates(core.intersection(sh.Polygon(tri[:,:2]))):
            offsets.append(grade(*p)-tri[0,2]+(p-tri[0,:2])@n[:2]/n[2])
    assert offsets and np.allclose(offsets,.012,atol=.0001)
    print("checked",len(offsets),"junction samples at 12 mm above paving")


if __name__ == "__main__":
    patches, paths, walks = survey()
    core, brick = layout(paths)
    faces = defaultdict(bytearray)
    paving(core,brick)
    fountain()
    for sign in [-1,1]:
        bench(2.29*sign)
        hedge(sign)
    check(core)
    assert faces.keys() == MATS.keys()
    manifest = {}
    for key,mat in MATS.items():
        (WORK/(key+".bin")).write_bytes(faces[key])
        manifest[key] = [mat,len(faces[key])//96]
    (WORK/"court.json").write_text(json.dumps(manifest,indent=2))
    print({k:v[1] for k,v in manifest.items()})
