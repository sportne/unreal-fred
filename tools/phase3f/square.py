"""Market Square 3G. Generate a separate walkable court from the 2B boundary.

Run python tools/phase3f/square.py at repo root. Only NumPy required.
The 2022 scan controls grades, not topology. The owner's clarification of the tiers, DHR rear elevation and drone view control topology.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'Art/MarketSquare-2B.json'
OUT = ROOT / 'Saved/phase3f/site'
sys.path.insert(0, str(ROOT / 'Saved/research/lidar/packages'))
import numpy as np

AXES = np.array([[-2, -1], [1, -2]]) / np.sqrt(5)
X0, X1, Y0, Y1 = 50.25, 79.5, 26.25, 58.8
FOOT, HIGH, LOW = 70.25, 16.94, 16.16
UPPER = [75.72, 76.15, 76.58, 77.01]
BANK = [75.505,75.935,76.365,76.795,77.225]
FLOOR, RISE = 14.72, .16
WALL, RETURN_BACK = 55.2, 55.6
# Existing grid stations nearest each ramp's crossing of the upper seat.
# The shared vertex at each crossing prevents a twisted vertical face.
RAMP_CROSS = {29.3:60.9327, 57.3:59.15}
# Each outer edge meets its three-riser group. The low William-side ledge
# turns in between the two uphill rows and clips only the G4 brick rim.
OUTER = [(31.975, 56.3), (31.35, 56.8), (30.325, 57.3)]
RAMP_V = (29.3, 57.3)
RETURN_ENDS = (37.925, 49.475)
JOG = 66.52
INNER = (37.1, 49.)
END = (30.,55.3)
RAILS = [34., 35.7, 49.65, 51.35]
# Three groups of three, each with a longer pause at the brick course.
RUNS = [round(FOOT+1.05*j+.31*i,2) for j in range(3) for i in range(3)]
# Approved 3F.3 dimensions. Rows run uphill, columns from church to William.
# Pitch and panel size are estimates from the 2022 USGS scan and photographs.
PITCH, BAY, SOIL = 3.54, 2.61, 1.90
ROW_CENTERS = [round(62.98+(i-1.5)*PITCH,3) for i in range(4)]
COL_CENTERS = [round(43.70+(3-i)*PITCH,3) for i in range(7)]


def span(c, size):
    return (round(c-size/2,3), round(c+size/2,3))


COLS = [span(v,BAY) for v in COL_CENTERS]
ROWS = [span(u,BAY) for u in ROW_CENTERS]
MIDDLE_START = ROWS[-1][0]  # Leave the half-band after JOG for the low seat to turn.
SOIL_ROWS = [span(u,SOIL) for u in ROW_CENTERS]
SOIL_COLS = [span(v,SOIL) for v in (COL_CENTERS[0],COL_CENTERS[-1])]
LAMPS = [(ROW_CENTERS[-1],COL_CENTERS[i]) for i in (1,5)]
KINDS = {
    'square': 'SM_Square', 'landing': 'SM_MarketLanding',
    'stairs': 'SM_Stairs_Terrace', 'blocks': 'SM_MarketUpperSteps',
    'rail': 'SM_MarketRail', 'tiers': 'SM_MarketTiers',
    'paving': 'SM_MarketFloor', 'panels': 'SM_MarketPanels',
    'soil': 'SM_MarketSoil', 'cobble': 'SM_ChurchCobbles',
}


def world(u, v, z):
    return tuple(np.round([*([u, v] @ AXES), z], 5))


def local(points):
    return np.column_stack([points[:, :2] @ AXES.T, points[:,2]])


def lerp(x, a, b):
    return min(1., max(0., (x-a)/(b-a)))


def mix(first, last, alpha):
    return first + (last-first)*alpha


def side_grade(x,inner):
    """Ramp floor matches the level approach at the exact front of each wall."""
    if x<WALL:
        return court_grade(x,inner)
    cross = RAMP_CROSS[inner]
    return np.interp(x,[WALL,cross,FOOT],
                     [court_grade(WALL,inner),along_side(cross,inner,2),LOW])


def ramp_edges(record):
    """Split the adjoining terrain at the ramp stations, leaving other rows alone."""
    xyz = np.array(record['vertices'])
    uvz = local(xyz)
    vertices = xyz.tolist()
    faces = list(record['faces'])
    for v,inside in [(Y0,29.3),(Y1,57.3)]:
        indices = np.where(abs(uvz[:,1]-v)<.001)[0]
        indices = indices[np.argsort(uvz[indices,0])]
        for i in indices:
            x = uvz[i,0]
            if 52.1<x<73.4:
                vertices[i][2] = round(float(side_grade(x,inside)),5)
        for target in (WALL,RAMP_CROSS[inside],FOOT):
            if min(abs(uvz[indices,0]-target))<.001: continue
            right = np.searchsorted(uvz[indices,0],target)
            a,b = indices[right-1:right+1].tolist()
            index = len(vertices)
            vertices.append(list(world(target,v,side_grade(target,inside))))
            for j,tri in enumerate(faces):
                if a in tri and b in tri:
                    c, = set(tri)-{a,b}
                    if tri[(tri.index(a)+1)%3]!=b: a,b=b,a
                    faces[j]=[a,index,c]
                    faces.append([index,b,c])
                    break
            else:
                raise ValueError((record['name'],target,v))
    return dict(record,vertices=vertices,faces=faces)


def join_boundary(record):
    """Raise northern corner terrain under the first few cm of the arcade slab."""
    a = np.asarray(record['vertices'])
    u,v,_ = local(a).T
    mask = (abs(u-X1)<.001) & (v>27) & (v<56.3)
    a[mask,2] = 17.03
    for line,z in [(25.28,16.68),(26.25,16.72),(57.05,17.005)]:
        a[(abs(u-X1)<.001)&(abs(v-line)<.01),2] = z
    a[(abs(u-78.5)<.001)&(abs(v-26.25)<.01),2] = 16.62
    out = dict(record,vertices=a.tolist())
    return ramp_edges(out) if record['name'] in ('SM_Square','SM_Ground') else out


def north_pad(record, mesh):
    """Move canopy paving into the warm landing mesh, sharing the lower path outline."""
    xyz = np.array(record['vertices'])
    t = np.array(record['faces'])
    uvz = local(xyz)
    u,v,_ = uvz.T
    x,y,_ = uvz[t].mean(axis=1).T
    pad = (x>79.5)&(x<84.5)&(y>24.31)&(y<27.18)
    base = xyz.copy()
    top = xyz.copy()
    for i,a in enumerate([79.5,80.5,81.5,82.5,83.5]):
        line=(abs(u-a)<.001)&(abs(v-24.31)<.01)
        base[line,2] = [16.64,16.75,16.75,16.76,16.8][i]
        top[line,2] = [16.84,16.91,16.91,16.92,16.96][i]
    for b,z in [(25.28,16.89),(26.25,16.92)]:
        top[(abs(u-X1)<.001)&(abs(v-b)<.01),2] = z
    # Emit both perpendicular curb faces from each underlying pad boundary.
    for tri in t[pad]:
        mesh['landing'].polygon(*(tuple(top[i]) for i in tri))
        for i,j in zip(tri,np.roll(tri,-1)):
            if abs(v[i]-24.31)<.01 and abs(v[j]-24.31)<.01:
                mesh['blocks'].polygon(tuple(base[i]),tuple(base[j]),tuple(top[j]),tuple(top[i]))
            if abs(u[i]-X1)<.001 and abs(u[j]-X1)<.001:
                a,b = tuple(base[i]),tuple(top[i])
                if v[i]>27:
                    a,b = world(X1,27.05,16.78), world(X1,27.05,17.014)
                mesh['blocks'].polygon(a,tuple(base[j]),tuple(top[j]),b)
    index,ids = np.unique(t[~pad],return_inverse=True)
    return dict(record,vertices=base[index].tolist(),faces=ids.reshape(-1,3).tolist())


def trim_north(record):
    """Remove all of the old central shortcut ramp. Retain only the street flight."""
    a = np.asarray(record['vertices'])
    faces = np.asarray(record['faces'])
    keep = (local(a)[faces,0]>84).all(axis=1)
    index, ids = np.unique(faces[keep], return_inverse=True)
    assert len(index)>0 and not keep.all()
    return dict(record, vertices=a[index].tolist(), faces=ids.reshape(-1,3).tolist())


class Surface:
    def __init__(self, name):
        self.name = name
        self.ids = {}
        self.faces = []

    def polygon(self, *points):
        ids = [self.ids.setdefault(p,len(self.ids)) for p in points]
        for i in range(1,len(ids)-1):
            t = [ids[0],ids[i],ids[i+1]]
            if len(set(t))==3:
                self.faces.append(t)

    def finish(self):
        return dict(name=KINDS[self.name], kind=self.name, vertices=list(self.ids),
                    faces=self.faces, collision=True, visible=True)


def borders(record):
    xyz = np.asarray(record['vertices'])
    u,v,z = local(xyz).T
    # Snap corners and recover exact original vertices on exterior seams.
    sides = []
    def edge(axis, value, param):
        indices = np.where(abs(axis-value)<.001)[0]
        indices = indices[np.argsort(param[indices])]
        points = param[indices].copy()
        heights = z[indices]
        sides.append((points, heights, xyz[indices]))
    edge(u,X0,v)
    edge(u,X1,v)
    edge(v,Y0,u)
    edge(v,Y1,u)
    def sample(k, val):
        a, h, xyz = sides[k]
        idx = abs(a-val).argmin()
        if abs(a[idx]-val)<.001:
            return tuple(xyz[idx])
        return tuple(np.round([np.interp(val,a,t) for t in xyz.T],5))
    return sides, sample


def court_grade(x,y):
    # Piecewise fit to the 2022 ground bins. Keep the shallow valley at the alley.
    start = np.interp(y, [29,33,37,41,45,49,53,57],
                      [14.63,14.37,14.27,14.13,14.24,14.41,14.57,14.76])
    mid = np.interp(y, [29,33,37,41,45,49,53,57],
                    [14.66,14.59,14.50,14.40,14.45,14.55,14.59,14.63])
    return np.interp(x, [54,61,FOOT], [start,mid,FLOOR])


def along_side(x,y,tier):
    base = court_grade(x,y)
    # Return walls in the tree strips step down toward the alley-side corners.
    return base + tier*mix(.16,.48,lerp(x,56,FOOT))


def william_top(x):
    """Continue the upper plane through the wall cap, including its 40 cm depth."""
    cross = RAMP_CROSS[RAMP_V[0]]
    if x>=cross:
        return side_grade(x,RAMP_V[0])
    t = (x-RETURN_BACK)/(cross-RETURN_BACK)
    return mix(court_grade(RETURN_BACK,RAMP_V[0])+.47,side_grade(cross,RAMP_V[0]),t)


def church_top(x,y):
    # One level cap through the corner to the existing ramp crossing.
    cross = RAMP_CROSS[RAMP_V[1]]
    if x<=cross:
        return side_grade(cross,RAMP_V[1])
    return along_side(x,y,2)


def wall_cap(x,y):
    """Use the outer seat itself at each joint. Retain the grade toward the tips."""
    z = court_grade(x,y)+.47
    if y>INNER[1]:
        return min(z,church_top(x,y))
    return mix(william_top(x),z,lerp(y,OUTER[2][0],33.))


def william_seat(x, tier):
    """The low and upper ledges run through. The middle starts beside G4."""
    base = court_grade(x,OUTER[0][0])
    if tier==3:
        return william_top(x)
    if tier==2:
        return mix(base,william_top(x),2/3)
    # Grade gently from the original low seat at the alley wall to the
    # height of the third stair riser. One continuous surface around the jog.
    if x>=ROW_CENTERS[-2]:
        return base+.48
    z0 = mix(court_grade(RETURN_BACK,OUTER[0][0]),william_top(RETURN_BACK),.5)
    z1 = court_grade(ROW_CENTERS[-2],OUTER[0][0])+.48
    return mix(z0,z1,lerp(x,RETURN_BACK,ROW_CENTERS[-2]))


def study():
    return dict(floor=FLOOR, upper_u=UPPER, upper_v=END, bank_u=BANK, lower_landing=LOW,
                upper_landing=HIGH, step_rise=RISE, risers=RUNS, rails=RAILS,
                tier_z=[15.20,15.68], tier_u=RUNS[2::3], tier_v=INNER,
                outer_v=OUTER, court=[X0,X1,Y0,Y1], rows=ROWS, cols=COLS,
                release='3G', ramp_v=RAMP_V, wall_tips_v=RETURN_ENDS, jog_u=JOG,
                william_middle_u=MIDDLE_START,
                soil_rows=SOIL_ROWS, soil_cols=SOIL_COLS, lamp_uv=LAMPS,
                end_paths=[28.,57.], stair_paths=[34.85,50.5])


def lamp_markers(surface):
    """Two unlit, collidable octagonal proxies at the upper paving centers."""
    angle = np.arange(8)*np.pi/4
    for x,y in LAMPS:
        base = court_grade(x,y)
        rings = []
        for h,r in [(-.05,.18),(.10,.18),(.15,.13),(.52,.10),(.60,.065),
                    (2.90,.05),(3.00,.17),(3.36,.23),(3.52,.065),(3.60,.04)]:
            rings.append([world(x+r*np.cos(a),y+r*np.sin(a),base+h) for a in angle])
        surface.polygon(*rings[0][::-1])
        for bottom,top in zip(rings,rings[1:]):
            for i in range(8):
                surface.polygon(bottom[i-1],bottom[i],top[i],top[i-1])
        surface.polygon(*rings[-1])


def rails(surface):
    """One simplified square-profile grasp rail and three uprights at each line."""
    def beam(x0,x1,y,w,z0,z1,h,left=True,right=True):
        def loop(x,z):
            return [world(x,y-w/2,z),world(x,y+w/2,z),
                    world(x,y+w/2,z+h),world(x,y-w/2,z+h)]
        a,b = loop(x0,z0), loop(x1,z1)
        if left: surface.polygon(*a[::-1])
        if right: surface.polygon(*b)
        for i in range(4):
            j = (i+1)%4
            surface.polygon(a[i],a[j],b[j],b[i])
    # Church-side path. Keep a clear walking lane outside the seated tiers.
    y = 57.40
    posts = [55.35,56.6,57.9,59.15,60.6,62.1,63.6,65.1,66.6,68.1,69.3,FOOT,71.55,72.82]
    def foot(x):
        return side_grade(x,57.3)
    for a,b in zip(posts,posts[1:]):
        beam(a,b,y,.05,foot(a)+.87,foot(b)+.87,.05,a==posts[0],b==posts[-1])
    for x in posts:
        z = foot(x)
        beam(x-.022,x+.022,y,.044,z-.12,z-.12,1.01)
    for y in RAILS:
        a,b = FOOT-.22, RUNS[-1]+.22
        z0,z1 = FLOOR+.88, LOW+.88
        beam(a,b,y,.05,z0,z1,.055)
        for x in (a+.055, (a+b)/2, b-.055):
            z = FLOOR+sum(x>=r for r in RUNS)*RISE-.035
            top = mix(z0,z1,lerp(x,a,b))+.025
            beam(x-.022,x+.022,y,.044,z,z,top-z)


def build(source, routes_only=False):
    from end_routes import add_routes
    records = [join_boundary(source[k]) for k in ('SM_Ground','SM_Sidewalk')]
    records.append(trim_north(source['SM_StairRamps']))
    sides, edge = borders(join_boundary(source['SM_Square']))
    mesh = {k: Surface(k) for k in KINDS}
    records = [north_pad(r,mesh) for r in records]
    rails(mesh['rail'])
    lamp_markers(mesh['rail'])
    xs = [X0,52.,54.,WALL,RETURN_BACK,59.15,61.,JOG,FOOT,*RUNS,73.4,74.5,75.2,
          *UPPER,*BANK,77.8,78.5,X1] + [a for pair in ROWS+SOIL_ROWS for a in pair]
    ys = [Y0,27.05,27.5,28.,28.5,29.,29.5,*END,*INNER,*RAMP_V,41.,56.5,57.,Y1] + [
        a for pair in COLS+OUTER+SOIL_COLS for a in pair]
    def lines(values, other):
        out = sorted(set(round(x,4) for x in values))
        for val in other:
            if min(abs(val-v) for v in out)>.001:
                out.append(float(val))
        return sorted(out)
    xs = lines(xs,sides[2][0])
    ys = lines(ys,sides[0][0])
    def point(x,y,z,north):
        if y<30 and x>73.4:
            # Sweep the court lines around the rounded edge in the overhead view.
            setback=np.interp(y,[Y0,27.05,27.1875,27.5,28,28.5,29,29.5,30],
                              [0,1.88,1.54,1.04,.58,.30,.12,.03,0])
            t = lerp(x,BANK[0],BANK[-1])*lerp(x,X1,BANK[-1])
            x = x+setback*t
        if (north or (abs(y-27.05)<.001 and x<79.106 and z<16.9)) and x>75.2:
            # Grade by the actual curved position, eliminating the diagonal fan
            # that would result from using the undeformed rectangle's heights.
            z = mix(z,16.72+.075*(y-Y0)-.102*(X1-x),lerp(x,75.2,76.5))
            if abs(x-X1)<.001 and y>Y0+.001:
                return world(x,y,z)
        if y>57 and x>73.4:
            z=mix(z,edge(3,x)[2],lerp(y,57.,Y1)*lerp(x,73.4,74.5))
        if abs(x-X0)<.001: return edge(0,y)
        if abs(x-X1)<.001 and abs(y-27.05)<.001: return world(x,y,17.014)
        if abs(x-X1)<.001: return edge(1,y)
        if abs(y-Y0)<.001: return edge(2,x)
        if abs(y-Y1)<.001: return edge(3,x)
        return world(x,y,z)
    # Each cell owns exactly one walkable surface. Exposed differences become
    # blocking vertical faces, including the broad seating and each stair riser.
    def corner(x,y,u,v):
        # Independent end approaches meet the upper treads at mid-going.
        if u>=73.4:
            if u>BANK[-1] and v>=27.05:
                start=HIGH+.065*lerp(y,29.,27.05)
                return ('landing' if v<56.5 else 'cobble'), mix(start,17.03,lerp(x,BANK[-1],X1))
            if END[0]<v<END[1]:
                if u<UPPER[0]: return 'square',LOW
                return 'blocks',LOW+sum(u>s for s in UPPER)*(HIGH-LOW)/len(UPPER)
            start = LOW+.16*lerp(y,30.,26.25)*lerp(x,73.4,75.2)
            z = mix(start,HIGH-.16*lerp(y,30.,28.),lerp(x,BANK[0],BANK[-1]))
            if u>=75.2 and v>56.5:
                return 'cobble', z
            return ('paving' if u>=75.2 else 'square'),z
        if v<RAMP_V[0] or v>RAMP_V[1]:
            inside = RAMP_V[0] if v<RAMP_V[0] else RAMP_V[1]
            return 'square',side_grade(x,inside)
        tier = sum(v<lo or v>hi for lo,hi in OUTER)
        if u>=FOOT:
            rises = sum(u>=s for s in RUNS)
            if INNER[0]<v<INNER[1]:
                return 'tiers',FLOOR+RISE*(rises//3)*3
            if tier*3>=rises:
                return 'tiers', FLOOR+RISE*tier*3
            return ('tiers' if rises%3==0 else 'stairs'),FLOOR+RISE*rises
        if u<WALL:
            return 'square',court_grade(x,y)
        if u<RETURN_BACK and (v<RETURN_ENDS[0] or v>RETURN_ENDS[1]):
            return 'tiers',wall_cap(x,y)
        if tier and v>INNER[1]:
            return 'tiers',church_top(x,y) if tier==2 else along_side(x,y,tier)
        if tier>=2 or (tier==1 and u>JOG):
            if tier==2 and u<MIDDLE_START:
                tier=1
            return 'tiers',william_seat(x,tier)
        if any(a<u<b for a,b in SOIL_ROWS) and any(a<v<b for a,b in SOIL_COLS):
            return 'soil',court_grade(x,y)
        panel = any(a<u<b for a,b in ROWS) and any(a<v<b for a,b in COLS)
        return ('panels' if panel else 'paving'),court_grade(x,y)
    adj = {}
    for i,(x,X) in enumerate(zip(xs,xs[1:])):
        for j,(y,Y) in enumerate(zip(ys,ys[1:])):
            u,v=(x+X)/2,(y+Y)/2
            q = [(x,y),(X,y),(X,Y),(x,Y)]
            tags = [corner(a,b,u,v) for a,b in q]
            mat = tags[0][0]
            pts = [point(a,b,s[1],v<27.05) for (a,b),s in zip(q,tags)]
            mesh[mat].polygon(*pts)
            for k in range(4):
                n=(k+1)%4
                key=(q[k],q[n])
                if key[::-1] not in adj:
                    adj[key] = (pts[k],pts[n],mat)
                    continue
                p,q0,old = adj.pop(key[::-1])
                a,b = pts[k],pts[n]
                if a==q0 and b==p: continue
                assert (a[2]-q0[2])*(b[2]-p[2])>=-1e-9, (key,a,b,p,q0)
                if u>74:
                    side = 'blocks'
                elif 'stairs' in (old,mat) and key[0][0]==key[1][0]:
                    side = 'stairs'
                else:
                    side = 'tiers'
                mesh[side].polygon(b,a,q0,p)
    records += [m.finish() for m in mesh.values()]
    add_routes(records)
    if not routes_only:
        from dressing import dress
        records += dress(source)
    return records


def main():
    payload = SOURCE.read_bytes()
    src = json.loads(payload)
    routes_only = '--routes-only' in sys.argv
    records = build({m['name']:m for m in src['meshes']}, routes_only)
    ground_names = set(KINDS.values()) | {'SM_Ground','SM_Sidewalk','SM_StairRamps',
                                         'SM_ChurchPassage','SM_ChurchThreshold'}
    for m in records:
        f = np.asarray(m['faces'])
        edges = np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
        _, count = np.unique(edges,axis=0,return_counts=True)
        assert count.max()<=2, (m['name'],count.max())
        a = np.asarray(m['vertices'])[m['faces']]
        n = np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
        assert np.linalg.norm(n,axis=1).min()>1e-6, m['name']
        up=n[:,2]>.00001
        if m['name'] in ground_names and m['kind'] != 'rail':
            assert n[:,2].min()>-.00001
        grade = np.linalg.norm(n[up,:2],axis=1)/n[up,2]
        print(m['name'],len(a),float(grade.max()) if up.any() else '-', m['collision'])
        if (m['name'] in ground_names and m['kind'] not in ['rail','ground','sidewalk']
                and up.any() and grade.max()>.56):
            print(local(a[up][grade.argmax()]))
    transfer = dict(source_sha256=hashlib.sha256(payload).hexdigest(),zero_navd88_m=10,
                    study=study(),meshes=records)
    out = ROOT/'Saved/phase3g/routes' if routes_only else OUT
    out.mkdir(parents=True, exist_ok=True)
    (out/'square.json').write_text(json.dumps(transfer,separators=(',',':'), allow_nan=False))


if __name__=='__main__':
    main()
