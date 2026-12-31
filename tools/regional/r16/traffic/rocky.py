"""Fit the Rocky Lane footpath to the installed Regional street readbacks.

Stations run downhill from Caroline towards Sophia. Offsets are positive
on the north side. All dimensions are estimated metres. The historic
marker describes differing stones near Caroline and retaining walls
(https://www.hmdb.org/m.asp?m=148511). No photographic textures.
"""
from collections import defaultdict
from hashlib import sha256
import json

from ramp import CM, ROOT, Surface, dtype, load, np, roads, sh, source_faces
from ramp_cut import save

WORK = ROOT / "Saved/R16Connections"
INPUT = WORK / "install/input"
OUTPUT = WORK / "rocky/output"
PINS = {
    "C315": "17e3d2aeeefb28c50ffbd0b55928b7c41856862cd331f7900275b50c40cb7bdc",
    "X101Y103": "91198b11deb3f797e3d2519aaee862d7367265e9d9a751e1d2e3e0d43a26f438",
    "X102Y103": "5fff982a8371c7942a2d8f765633522a07b53e6af72f67b69c74ea4f5d6c6dcd",
}
ROAD = "47d462d8cb72f88d3245b5ac444f640165fe819cc9738517b6009745029a8ddd"
START = np.array([425.55359121659654, -852.5619726416417])
END = np.array([515.1547915721277, -809.3880489628062])
ALONG = (END-START) / np.linalg.norm(END-START)
FRAME = np.array([ALONG, [-ALONG[1], ALONG[0]]])
BRICK = "/Game/MarketSquare/Detail/M_MS_Brick"
GRASS = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Sod"
SLAB = "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab"
COBBLE = "/Game/MarketSquare/StreetLife/M_MS_Cobble"
STONE = "/Game/MarketSquare/StreetLife/M_MS_Stone"
IRON = "/Game/Streetscape/M_Fred_SignIron"
CURB = "/Game/MarketSquare/Streets/MI_3M_Curb"
GUTTER = "/Game/MarketSquare/Streets/MI_3M_Gutter"
# Start and finish at the shoulders. The breaks retain both paths to the
# buildings on the south side. Pairs are station and visible height.
WALLS = (
    (1, [(9.4,.35), (12,.75), (18,1.34), (30,1.26), (40,1.58), (52,1.34),
         (62,1.75), (69,1.32), (76,.98), (82,.61), (85,.23)]),
    (-1, [(9.8,.32), (14,.73), (18,1.05), (20.2,.61)]),
    (-1, [(23.1,.52), (28,1.06), (34,1.44), (46,1.25), (55,1.49), (61,1.25), (64.3,.68)]),
    (-1, [(68.2,.54), (72,1.23), (78,.81), (82,.36), (83.6,.23)]),
)


def local(xyz):
    p = xyz.copy()
    p[..., :2] = (p[..., :2] - START) @ FRAME.T
    return p


def east_north(st):
    return st @ FRAME + START


def lane():
    meshes = json.loads(roads.checked("Saved/regional-rollout/R2-test/mesh_map.json", roads.INDEX))
    m = meshes["SM_WP_C315_road_block"]
    assert m["installed_sha256"] == sha256((ROOT/m["package"]).read_bytes()).hexdigest() == ROAD
    rows = source_faces(m)[32294:32394]
    assert (rows["slot"] == m["labels"].index("Asphalt")).all()
    return local((rows["xyz"] + m["actor_origin_ue_cm"]) / CM)


def region(a, b, lo=-7, hi=7):
    # Cross streets have slightly different bearings. Follow the existing
    # joint at the back of the brick and the toe of each existing curb.
    def at(x, y):
        return x - (.0096 if x < 10 else .0032 if x > 90 else 0)*y, y
    return sh.Polygon([at(a, lo), at(b, lo), at(b, hi), at(a, hi)])


def finishes():
    yield CURB, region(5.406, 5.589)
    yield BRICK, region(5.589, 8.41)
    yield CURB, region(94.405, 94.566)
    # A slimmer course at the crown changes stone size near Caroline.
    yield "crown", sh.box(8, -.31, 34.6, .31)
    rng = np.random.default_rng(354624)
    stations = np.linspace(8, 71, 83)
    widths = np.interp(stations, [8, 34, 43, 53, 59, 64, 70, 71],
                       [1.24, 1.15, 1.24, .98, 1.03, .63, .35, .13])
    edges = []
    for side in [-1, 1]:
        noise = rng.uniform(-.17, .12, len(stations))
        edges.append([(x,y) for x,y in zip(stations, side*(widths+noise)) if x < 68.6])
    yield COBBLE, sh.Polygon(edges[0] + edges[1][::-1])
    # Fill to the actual edge of the cobbles at both south entrances.
    yield SLAB, sh.box(20.76, -7, 22.55, 0)
    yield SLAB, sh.box(64.91, -7, 67.61, 0)


def uv_for(material, points):
    st = points[..., :2]
    if material == BRICK:
        # Match both original Caroline ends, including the UV phase.
        return east_north(st) @ (np.array([[-1., 2.], [2., 1.]]) / (np.sqrt(5)*2.4))
    if material == "crown":
        # Four full 155 mm courses. Shorter center setts grow back to
        # the normal size over the last six metres, meeting the same UVs.
        uv = st/2.79
        distance = 34.6-st[...,0]
        run = np.maximum(0,distance-6) + np.clip(distance,0,6)**2/12
        uv[...,0] -= run*(1/2.08 - 1/2.79)
        return uv
    if material == COBBLE:
        return st / [2.79, 2.79]
    if material == SLAB:
        return east_north(st) @ np.array([[-2.,-1.],[-1.,2.]]) / np.sqrt(5) / [4.5,3.5]
    if material == CURB:
        return st[..., ::-1] / 1.5
    return st @ np.array([[.53, .23], [.23, -.53]])


def pieces(face, footprint, materials):
    source = sh.Polygon(face[:, :2])
    remainder = source.intersection(footprint)
    if remainder.area < 1.e-8:
        return
    for material, shape in materials:
        if remainder.intersects(shape):
            yield material, remainder.intersection(shape)
            remainder = remainder.difference(shape)
    yield GRASS, remainder


def drape(face, part):
    """Interpolate on each supporting triangle separately, including grade breaks."""
    tris = sh.get_parts(sh.constrained_delaunay_triangles(part))
    tris = tris[sh.area(tris) > 1.e-8]
    if not len(tris):
        return np.empty((0,3,3))
    xy = sh.get_coordinates(sh.orient_polygons(tris)).reshape(-1,4,2)[:,:3]
    basis = face[1:] - face[0]
    slope = np.linalg.solve(basis[:,:2], basis[:,2])
    z = face[0,2] + (xy - face[0,:2]) @ slope
    return np.dstack((xy,z))


def mouth(face, cover, rules):
    # Node the brick, curb and crown together. Extra cuts bring the table
    # back to grade across the lane and along both sloping shoulders.
    area = sh.Polygon(face[:,:2]).intersection(cover)
    if area.area <= 1.e-8:
        return
    edges = [area.boundary] + [f.boundary for _,f in rules if f.intersects(area)]
    edges += [sh.LineString([(a,y),(b,y)]) for y in (-2.55,2.55)
              for a,b in ((0,11.7),(91.56,100))]
    edges += [sh.LineString([(x,-6),(x,6)]) for x in (11.7,91.56)]
    graph = sh.node(sh.union_all(edges))
    for part in sh.get_parts(sh.polygonize(sh.get_parts(graph))):
        point = part.representative_point()
        if part.area < 1.e-8 or part.intersection(area).area < .99*part.area:
            continue
        yield next((m for m,f in rules if f.covers(point)), GRASS), part


class Patch:
    def __init__(self, key):
        self.key = key
        self.spec, self.old = load(key, INPUT)
        assert self.spec["sha256"] == PINS[key]
        self.origin = self.spec["origin_cm"]
        self.xyz = local((self.old["xyz"] + self.origin) / CM)
        self.drop = []
        self.faces = defaultdict(list)

    def add(self, mat, xyz, uv=None):
        if not len(xyz):
            return
        if uv is None:
            uv = uv_for(mat, xyz)
        uv = uv - np.rint(uv.mean(axis=1, keepdims=True))
        self.faces[COBBLE if mat == "crown" else mat].append((xyz, uv))

    def quad(self, mat, corners, uv):
        pair = [[0,1,2], [0,2,3]]
        self.add(mat, np.asarray(corners)[pair], np.asarray(uv)[pair])

    def rail_member(self, lo, hi, axis):
        """Closed iron member, with a 5 mm chamfer along each long edge."""
        u, v = (axis+1)%3, (axis+2)%3
        x, y = lo[u], lo[v]
        a, b = hi[u], hi[v]
        d = .005
        ring = np.array([(x+d,y),(a-d,y),(a,y+d),(a,b-d),(a-d,b),(x+d,b),(x,b-d),(x,y+d)])
        ends = [np.column_stack((ring,np.full(8,z)))[:,np.argsort([u,v,axis])]
                for z in (lo[axis],hi[axis])]
        for cap in (ends[0][::-1], ends[1]):
            triangles = np.array([[cap[0],cap[i],cap[i+1]] for i in range(1,7)])
            self.add(IRON, triangles, triangles[:,:,[u,v]])
        for i in range(8):
            self.quad(IRON, [ends[0][i-1], ends[0][i], ends[1][i], ends[1][i-1]],
                      [(0,0),(1,0),(1,1),(0,1)])

    def barrier(self):
        # Uphill view, Evan Dwyer, 16 Nov 2024 (HMdb 983525), reference only.
        # Estimated width 2.31 m, 0.82 m posts, three 72 mm slats. Leave
        # room to turn around both ends before the walls start.
        deck = np.concatenate([p[0] for p in self.faces[COBBLE]])
        surface = Surface([("cobbles",deck)],np.array([[8.56,0.]]),2)
        floor, _ = surface.probe(np.array([[8.55,-1.],[8.55,1.]]))
        assert np.isfinite(floor).all()
        datum = floor.mean()
        for y,z in zip((-1.,1.),floor):
            self.rail_member((8.525,y-.025,z-.10), (8.575,y+.025,datum+.82), 2)
        for bottom in (.107,.419,.731):
            self.rail_member((8.486,-1.155,datum+bottom), (8.528,1.155,datum+bottom+.072), 1)

    def walls(self, road):
        """Battered rubble flanks with a broken course of slightly overhanging caps."""
        grade = Surface([("road",road)], np.array([[50.,0.]]), 50)
        rng = np.random.default_rng(148511)
        for side, profile in WALLS:
            stations, heights = np.asarray(profile).T
            # Independent cap joints. The base wall follows the grade between
            # those joints, including the steep bank by the lower garden.
            x = np.linspace(stations[0], stations[-1], round(np.ptp(stations)/.62)+1)
            x[1:-1] += rng.uniform(-.12,.12,len(x)-2)
            y = side*(2.28 + .085*np.sin(x*.20) + rng.uniform(-.024,.024,len(x)))
            floor, _ = grade.probe(np.stack([x,y],axis=1))
            assert np.isfinite(floor).all()
            crown = floor + np.interp(x,stations,heights) + rng.uniform(-.006,.006,len(x))
            # Ease the shoulder changes over the adjoining stones.
            for _ in range(2):
                crown[1:-1] = .45*crown[1:-1] + .55*np.interp(x[1:-1],
                    (x[1:]+x[:-1])/2, (crown[1:]+crown[:-1])/2)
            body = np.stack([np.column_stack((x,y+w,z)) for w,z in
                             [(-.28,floor-.20), (.28,floor-.20), (.215,crown), (-.215,crown)]], axis=1)
            for i,(a,b) in enumerate(zip(body,body[1:])):
                for j in range(4):
                    k = (j+1)%4
                    wall = np.array([a[j],a[k],b[k],b[j]])
                    # Rough, broader blocks than the paving cobbles.
                    uv = wall[:,[0,2]]/[5.8,-3.4] if j%2 else wall[:,:2]/3
                    self.quad(COBBLE, wall, uv)
                if i == 0:
                    self.quad(COBBLE, a[::-1], a[::-1,1:]/[4,-3.4])
                if i == len(body)-2:
                    self.quad(COBBLE, b, b[:,1:]/[4,-3.4])
                # Separate stones with a small offset at each course joint.
                w = rng.uniform(.236,.243)
                h = rng.uniform(.105,.112)
                ends = []
                for src,trim in [(a,.002),(b,-.002)]:
                    u,v,z = src[2]
                    v -= .215
                    ends.append(np.array([[u+trim,v+dy,z+dz] for dy,dz in
                                          [(-w,-.025),(w,-.025),(w,h),(-w,h)]]))
                left,right = ends
                for j in range(4):
                    k = (j+1)%4
                    panel = np.array([left[j],left[k],right[k],right[j]])
                    # One stone per cap. Keep the sheet's mortar off the face.
                    tile = np.array([i%4, (i*3+j)%8])
                    tex = np.array([[.06,.08],[.06,.92],[.94,.92],[.94,.08]])
                    self.quad(STONE,panel,(tex+tile)/[4,8])
                for end in (left[::-1],right):
                    self.quad(STONE,end,np.array([[.12,.1],[.88,.1],[.88,.9],[.12,.9]])/[4,8])

    def loose_stones(self):
        """Worn granite crowns set into the turf as the continuous path ends."""
        turf = np.concatenate([p[0] for p in self.faces[GRASS]])
        surface = Surface([("turf",turf)],np.array([[72.,0.]]),14)
        paving = sh.union_all([p for mat,p in finishes() if mat in (SLAB,COBBLE)])
        # Sample the interiors of individual setts on the 1024 px original
        # plaza sheet. Keep the texture joints off these modelled stones.
        samples = [82,180,270,352,444,528,588,661,746,842,943]
        rng = np.random.default_rng(1130)
        corners = np.array([[-.94,-.57],[-.52,-1],[.62,-.96],[1,-.54],
                            [.98,.69],[.42,.97],[-.62,.96],[-1,.53]])
        for j in range(-7,7):
            for i in range(105):
                y = (j+.5)*.155
                x = 60.1 + (i+.5*(j%2))*.21
                spread = np.interp(x, [60,66,70,78,82], [1.22,1.1,.81,.59,.37])
                if abs(y) > spread:
                    continue
                # Preserve clusters separated by wider patches of grass.
                density = np.interp(x,[60,66,68.6,70,72,73,75,77,80,82],
                                    [.26,.56,.92,.71,.24,.54,.09,.29,.04,.07])
                if rng.random() > density * (1-.69*(y/spread)**2):
                    continue
                center = np.array([x,y]) + rng.uniform(-.005,.005,2)
                offsets = (corners+rng.uniform(-.06,.06,corners.shape))*rng.uniform([.073,.051],[.094,.068])
                ring = center + offsets
                if sh.Polygon(ring).intersects(paving):
                    continue
                z, _ = surface.probe(np.vstack([center,ring]))
                if not np.isfinite(z).all():
                    continue
                # Each shoulder emerges gently from the grass. The edges
                # disappear 4 mm below the grade even on the downhill side.
                top = np.r_[center,z[0]+rng.uniform(.009,.015)]
                shoulder = np.column_stack((center+.81*offsets,z[1:]*.81+z[0]*.19+.004))
                foot = np.column_stack((ring,z[1:]-.004))
                faces = []
                for k in range(8):
                    faces.extend([[top,shoulder[k-1],shoulder[k]],
                                  [shoulder[k-1],foot[k-1],foot[k]],
                                  [shoulder[k-1],foot[k],shoulder[k]]])
                xyz = np.asarray(faces)
                tex = np.array([rng.choice(samples),27])/1024
                self.add(COBBLE,xyz,tex+(xyz[:,:,:2]-center)*.15)

    def export(self, folder):
        labels = self.spec["labels"] + sorted(self.faces.keys() - set(self.spec["labels"]))
        output = []
        for material, parts in self.faces.items():
            assert (ROOT/"Content"/(material[6:]+".uasset")).is_file()
            xyz, uv = (np.concatenate(a) for a in zip(*parts))
            world = xyz.copy()
            world[:,:,:2] = east_north(xyz[:,:,:2])
            rows = np.empty(len(world), dtype=dtype(self.spec["uv_count"]))
            rows["slot"] = labels.index(material)
            rows["xyz"] = world*CM - self.origin
            rows["uv"][:,0] = uv
            if self.spec["uv_count"] == 3:
                rows["uv"][:,1] = (1., 1.)
                rows["uv"][:,2] = (1., .84)
            # Check winding after quantization, especially in the C315 frame.
            q = rows["xyz"].astype(float)
            normals = np.cross(q[:,2]-q[:,0], q[:,1]-q[:,0])
            size = np.linalg.norm(normals, axis=1)
            assert size.min() > .002, (self.key, material, size.min(), xyz[size.argmin()])
            rows["normal"] = (normals / size[:,None])[:,None]
            output.append(rows)
        faces = np.concatenate(output)
        print(self.key, len(self.drop), "replaced,", len(faces), "added")
        save(folder, self.key, dict(self.spec,labels=labels), np.array(self.drop), faces)

    def walks(self):
        # Refinish only the two poured strips parallel to the historic lane.
        # Keep the underlying terrain and the two adjoining entrance paths.
        rules = [(mat, poly) for mat, poly in finishes() if mat != CURB]
        rules.insert(0, (SLAB, region(91.55, 95, 4.7, 7)))
        st = self.xyz[:,:,:2]
        slab = self.old["slot"] == self.spec["labels"].index(SLAB)
        inside = (st[:,:,0].min(1)>5.45) & (st[:,:,0].max(1)<95) & (abs(st[:,:,1]).max(1)<6.612)
        for index in np.flatnonzero(slab & inside):
            face = self.xyz[index]
            self.drop.append(index)
            for material, part in pieces(face, sh.box(5,-7,95,7), rules):
                self.add(material, drape(face, part))
        if self.key == "X101Y103":
            # 110 mm strip of turf between the lane trim and the old path.
            # Keep the bank grade and the adjacent lawn polygons.
            strip = sh.box(64.91,-6.721,67.61,-6.609)
            sod = self.old["slot"] == self.spec["labels"].index(GRASS)
            for index in np.flatnonzero(sod & (st[:,:,0].min(1)<68) & (st[:,:,0].max(1)>64)):
                face = self.xyz[index]
                poly = sh.Polygon(face[:,:2])
                cut = strip.intersection(poly)
                if cut.area < 1.e-8:
                    continue
                self.drop.append(index)
                self.add(SLAB, drape(face, cut))
                self.add(GRASS, drape(face, poly.difference(strip)))

    def path(self, road):
        rules = list(finishes())
        cover = region(5.406, 94.566)
        # Retain old C3 road triangles and the standing street grade. Across
        # each former mouth raise the curb and taper back to the path.
        for face in road:
            partition = mouth if face[:,0].min()<12 or face[:,0].max()>91 else pieces
            for material, part in partition(face, cover, rules):
                xyz = drape(face, part)
                if not len(xyz):
                    continue
                x, y = xyz[:,:,:2].transpose(2,0,1)
                # Level the brick over the old 23 cm dip. Keep the original
                # slope on Sophia and feather the two reveals into the sides.
                across = np.clip((3.3-abs(y))/.75, 0, 1)
                top = 4.18 + y*.004 - (x-5.4)*.005 - .15*np.maximum(0,x+.0096*y-8.41)
                lift = np.where(x<11.7, np.maximum(0,top-xyz[:,:,2]), .078*np.clip((x-91.56)/2.84,0,1))
                xyz[:,:,2] += .014 + lift*across + self.return_lift(x,y)*(1-across)
                self.add(material, xyz)
                if material == CURB:
                    self.toe(xyz)
        # Turn the exposed lateral gutter strips into verge and brick too.
        slots = [self.spec["labels"].index(m) for m in (GUTTER, CURB)]
        st = self.xyz[:,:,:2]
        mask = (st[:,:,0].min(1)>5) & (st[:,:,0].max(1)<95) & (abs(st[:,:,1]).max(1)<3.79)
        ids = np.flatnonzero(mask & np.isin(self.old["slot"], slots))
        bank = Surface([("edge",self.xyz[ids])],np.array([[50.,0.]]),51)
        for index in ids:
            face = self.xyz[index]
            for material, part in pieces(face, cover, rules):
                xyz = drape(face, part)
                if not len(xyz):
                    continue
                x,y = xyz[:,:,:2].transpose(2,0,1)
                # Carry the upper level across the old vertical lip,
                # feathering it through the former gutter into the lane.
                sample = np.stack([x,np.sign(y)*3.641],axis=2)
                edge = bank.probe(sample.reshape(-1,2))[0].reshape(x.shape)
                z = xyz[:,:,2]
                weight = np.clip((abs(y)-3.30)/.30,0,1)*np.clip((3.65-abs(y))/.015,0,1)
                z += weight*np.maximum(0,edge-z)
                z += .014 + self.return_lift(x,y)
                self.add(material, xyz)
                if material == CURB:
                    self.toe(xyz)

    @staticmethod
    def return_lift(x,y):
        rise = .042*np.clip((3.78-abs(y))/.48,0,1)
        return rise*np.clip(np.maximum(6.85-x,x-93.14)/1.25,0,1)

    def toe(self, xyz):
        """Close each exposed curb face below the asphalt across the former mouth."""
        for tri in xyz:
            for a,b in zip(tri,tri[[1,2,0]]):
                pair = np.array([a,b])
                edge = 5.406-pair[:,1]*.0096 if a[0]<10 else 94.566-pair[:,1]*.0032
                if np.max(abs(pair[:,0]-edge)) < 1.e-6:
                    quad = np.array([b,a,a-[0,0,.18],b-[0,0,.18]])
                    self.quad(CURB,quad,quad[:,1:]/1.5)


def build(folder=OUTPUT):
    road = lane()
    for key in PINS:
        patch = Patch(key)
        if key == "C315":
            patch.path(road)
            patch.loose_stones()
            patch.walls(road)
            patch.barrier()
        else:
            patch.walks()
        patch.export(folder)


if __name__ == "__main__":
    assert __debug__
    if OUTPUT.exists() and any(OUTPUT.iterdir()):
        raise FileExistsError(OUTPUT)
    build()
