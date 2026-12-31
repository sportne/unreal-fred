"""Market Square additions only. See square_traffic.md. Desktop Python, EN metres."""
from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import roads
from roads import ROOT, np, sh
from network_ground import GRID, Surface
import signals
import signals_existing

SITE = "Saved/regional-rollout/Blocks01/street/3m4/site.json"
SITE_HASH = "0380ed6989210c05e5cf3f11d47c3ff70c020460acbdb6c861d610a1b779fc2a"
# 3M/4A grid. U increases toward Princess Anne and V toward George.
# Each tuple gives the local origin and the four approach IDs in -U, +U, -V, +V order.
JUNCTIONS = {
    "WP": ("J353033e", (100.6, 0.), ("353506e", "353133s", "353255s", "353033e")),
    "WC": ("J353165s", (0., 0.), ("353509e", "353506s", "353165s", "353450e")),
    "CG": ("J353047s", (0., 120.9), ("353432e", "353047s", "353450s", "353192e")),
    "GP": ("J353033s", (100.6, 120.9), ("353047e", "353538s", "353033s", "353636e")),
}
# Looking down on the 3M grid, -U is east and -V is north. An integer
# beside a seat selects the arrival arm for a new 4A vehicle cantilever.
SEATS = {
    "WP": {"EN": (92.9, -7., None), "WN": (107.1, -7.1, None),
           "ES": "S01_W_001", "WS": "S01_P_001"},
    "WC": {"EN": (-6.6, -7.2, 1), "WN": (6.5, -7.1, 3),
           "ES": (-6.5, 7.1, None), "WS": "L02_W_001"},
    "CG": {"EN": (-6.5, 113.8, 1), "WN": "S01_C_001",
           "ES": (-6.6, 128.1, 3), "WS": (6.5, 128., 0)},
    "GP": {"EN": "L02_G_001", "WN": (107.1, 113.8, 0),
           "ES": (93.8, 128.3, 1), "WS": (107.1, 128., 2)},
}
# Do not repeat the inward 4A M02 bars or Charles's 353133s bar.
# Full bars on arriving one-way streets and half bars on George, measured
# parallel to the nearest ladder.
BARS = {
    "353255s": (95.75, -12.40, 105., -11.85),
    "353538s": (112.65, 121.14, 113.20, 125.20),
    "353192e": (-4.55, 132.80, 4.35, 133.35),
    "353432e": (-12.55, 116.45, -12., 120.70),
}
# Street blades and one-ways attached to new posts only. An arrow is
# read from the viewer's side, irrespective of the side of its host.
PLATES = {
    "WP": [],
    "WC": [("EN", "@oneway_left", 1, 422, 0),
           ("WN", "@oneway_right", 3, 422, 0)],
    "CG": [("ES", "brown:George St", 3, 419, -1),
           ("ES", "brown:Caroline St", 1, 444, -1),
           ("EN", "@oneway_left", 1, 422, 0),
           ("WS", "@oneway_right", 0, 422, 0)],
    "GP": [("ES", "brown:George St", 2, 419, 1),
           ("ES", "brown:Princess Anne St", 1, 444, -1),
           ("WS", "@oneway_right", 1, 422, 0),
           ("WN", "@oneway_left", 0, 422, 0)],
}
UV = np.array([[-1.,0], [1.,0], [0,-1.], [0,1.]])
EN = UV @ -GRID


@cache
def _surfaces():
    data = json.loads(roads.checked(SITE, SITE_HASH))
    mesh, = [m for m in data["meshes"] if m["name"] == "SM_3M_Junction"]
    tri = np.asarray(mesh["vertices"])[mesh["faces"]]
    return {name: tri[np.asarray(mesh["slots"]) == i] for i,name in enumerate(mesh["materials"])}


def _supports():
    groups = [(label, tri + [0,0,10]) for label, tri in _surfaces().items()]
    centers = np.array([xy for _,xy,_ in JUNCTIONS.values()]) @ -GRID
    return Surface(groups, centers)


def _base(supports, u, v, mast):
    r = .31 if mast else .23
    pad = np.mgrid[-r:r:17j,-r:r:17j].reshape(2,-1).T
    heights, labels = supports.probe((pad + [u,v]) @ -GRID)
    assert len(set(labels)) == 1 and labels[0] in {"SiteSidewalk","SiteBrick","SiteSlab"}
    # 4A footing ranges from -45 to +25 mm. Seat at the sidewalk center
    # grade to clear both exposed walk and the 8 mm Blocks01–03 overlays.
    z = float(heights[len(heights)//2])
    assert heights.min() > z-.045 and heights.max()+.008 < z+.025, (u, v)
    return [*([u,v] @ -GRID).tolist(), z]


def _arm(xyz, center, index, george):
    # Put two faces over the arriving lane(s). Keep the elbow outside the
    # forward sightline. Bases and arm axes use the standard 4A sockets.
    normal = EN[index]
    cross = np.array(signals.arm_vector(normal))
    distance = float((np.asarray(center) @ -GRID - xyz[:2]) @ cross)
    offsets = (-3.3, -1.0) if george else (-2.1, 2.1)
    side = 1 if distance > 0 else -1
    stations = sorted(round((distance + delta)*side, 3) for delta in offsets)
    assert stations[0] > 1 and stations[1] < 11.7
    return dict(facing=normal.tolist(), reach=round(stations[-1]+.62, 3),
                stations=stations, side=side)


def pedestrian(p):
    """4A assembly. Adjust just the taper and height on the George lamp."""
    xyz = list(p["xyz"])
    plain = p["host"] == "L02_G_001"
    if plain:
        xyz[2] += 1.10
    bracket, head = signals.pedestrian(p["id"], xyz, p["facing"], p["mast"], p["upper"])
    if plain:
        # RoadwayPostPlain taper per tools/phase4a/roadway.py. Preserve
        # the box itself at full size, with its socket meeting the stub.
        height = 3.94 + (.72 if p["upper"] else 0)
        r = .16 - (height-.198)*(.16-.082)/(8.91-.198)
        scale = r/(.149-.006*2.84)
        bracket["scale"] = [scale, scale, 1.]
        fx, fy = p["facing"]
        head["xyz_cm"][:2] = [bracket["xyz_cm"][0]-40*scale*fy,
                               bracket["xyz_cm"][1]-40*scale*fx]
    return [bracket, head]


def plan():
    """Per-junction additions. A pedestrian arm denotes the street it crosses."""
    installed = [r for r in signals_existing.existing() if r["square"]]
    old = {r["host"]: r["base"] for r in installed}
    source = json.loads((ROOT/"tools/phase4a/character.json").read_bytes())["placements"]
    lamp, = [r for r in source if r["id"] == "L02_G_001"]
    assert lamp["mesh"] == "SM_Fred_RoadwayPostPlain"
    u,v,z = lamp["position"]
    old[lamp["id"]] = [*([u,v] @ -GRID).tolist(), z]
    supports = _supports()
    result = {}
    for name,(junction,center,ids) in JUNCTIONS.items():
        item = dict(mode="signal", posts=[], arms=[], peds=[], plates=[], shafts=[],
                    gaps=[a for a in ids if a in BARS])
        result[junction] = item
        hosts = {}
        for corner, seat in SEATS[name].items():
            key = "Square_" + name + "_" + corner
            if isinstance(seat,str):
                host, xyz = seat, old[seat]
                mast = seat != "S01_C_001"
            else:
                u,v,index = seat
                host, mast = key, index is not None
                xyz = _base(supports, u, v, mast)
                facing = EN[0].tolist()
                if mast:
                    arm = _arm(xyz, center, index, name in ("CG","GP") and index < 2)
                    facing = list(signals.arm_vector(arm["facing"], arm["side"]))
                    item["arms"].append(dict(id=key+"_Traffic", host=host, xyz=xyz,
                                             arm=ids[index], **arm))
                item["posts"].append(dict(id=host, xyz=xyz, mast=mast, facing=facing))
            hosts[corner] = (host, xyz)
            # Preserve any existing indications, including Crown's twin bracket.
            iu, iv = int(corner[0] == "W"), 2 + int(corner[1] == "S")
            occupied = [r for r in installed if r["host"] == host and r["kind"] == "pedestrian"]
            for direction, crossing in ((1-iu,iv), (5-iv,iu)):
                facing = EN[direction]
                if any(np.dot(r["facing"], facing) > .999 for r in occupied):
                    continue
                item["peds"].append(dict(id=key+"_Walk"+str(crossing), host=host,
                                         xyz=xyz, facing=facing.tolist(), mast=mast,
                                         upper=bool(occupied) or direction > 1, arm=ids[crossing]))
        for corner, sign, index, height, side in PLATES[name]:
            host, xyz = hosts[corner]
            item["plates"].append(dict(id=host+"_Plate"+str(height), host=host, xyz=xyz,
                                       key=sign, facing=EN[index].tolist(), center_cm=height,
                                       radius_cm=14.9-.006*height, side=side))
    return result


def _crosswalk(along_u):
    """Match the Blocks01 ladder, stopping at the 3M4 gutter."""
    rungs = []
    for i in np.arange(12) - 5.5:
        x, y = (-9.55, -.42 + .85*i) if along_u else (-.12 + .85*i, -9.55)
        a, b = (1.1, .2) if along_u else (.2, 1.1)
        rungs.append(sh.box(x-a, y-b, x+a, y+b))
    return sh.MultiPolygon(rungs)


def paint():
    """Only for L_RegionalStream. White 3M stripe, UE centimetres + UV0."""
    from network_ground import block_data
    # All four stop bars fall on the 2B extension. The approach VGIN
    # record alone returns no cover at three of the four stations.
    ext = np.asarray([row[1:] for row in json.loads(roads.checked(
        "Saved/roads2/world/SM_RoadExtension.json", roads.EXTENSION))]) - [0,0,10]
    surfaces = _surfaces()
    protected = list(sh.polygons(surfaces["Stripe"][:,:,:2]))
    for center, tangent, half in block_data()[2]:
        normal = np.array([-tangent[1],tangent[0]])
        protected.append(sh.Polygon([center+a*tangent+b*normal
                                     for a,b in ((-1.1,half), (1.1,half), (1.1,-half), (-1.1,-half))]))
    # 4A inward bars plus the additional Charles bar. The other existing
    # 4A edge and divider marks remain on the opposite side of each corner.
    for bounds in ((12.52,-5.18,13.07,4.02), (-4.58,13.15,4.33,13.7),
                   (95.56,107.16,105.02,107.71), (12.58,120.99,13.12,126.24),
                   (86.97,115.83,87.51,120.81), (113.67,-4.90,114.21,5.05)):
        protected.append(sh.transform(sh.box(*bounds), lambda xy: xy @ -GRID))
    output = []
    for name, shape, tri, lift in [
            ("353509e", _crosswalk(True), surfaces["Asphalt"], .006),
            ("353165s", _crosswalk(False), surfaces["Asphalt"], .006),
            *((aid, sh.box(*bounds), ext, .014) for aid,bounds in BARS.items())]:
        area = sh.transform(shape, lambda xy: xy @ -GRID)
        assert not sh.dwithin(area, protected, .07).any(), name
        footprint = sh.polygons(tri[:,:,:2])
        match = sh.intersects(footprint, area)
        part = roads.fit(tri[match], footprint[match], area, lift)
        actual = sh.polygons(part[:,:,:2]/[100,-100])
        assert abs(sh.area(actual).sum()-area.area) < .00001, name
        assert sh.symmetric_difference(sh.union_all(actual),area).area < .00001, name
        output.append(part)
        protected.append(area)
    return np.concatenate(output)


def check():
    """Coverage and separation tests for this fitted kit, independent of Unreal."""
    from network_ground import block_data
    items = plan()
    existing = [r for r in signals_existing.existing() if r["square"]]
    ledger = json.loads((ROOT/"tools/phase4a/character.json").read_bytes())["placements"]
    obstacles = [np.array(r["position"][:2]) @ -GRID for r in ledger if "proxy" in r]
    obstacles.extend(block_data()[0])
    data = json.loads((HERE/"observations.json").read_bytes())
    result = []
    supports = _supports()
    for jid,entry in items.items():
        _, center, ids = next(j for j in JUNCTIONS.values() if j[0] == jid)
        old = [r for r in existing if r["junction"] == jid]
        expected = data["observed"][jid]
        assert set(expected["crosswalk"]) == set(ids)
        arrived = {a["arm"] for a in entry["arms"]}
        for r in old:
            if r["kind"] == "vehicle":
                arrived.add(ids[np.argmax(EN @ r["facing"])])
        assert set(expected["line"]) == arrived
        walks = {aid: [] for aid in ids}
        for r in old:
            if r["kind"] == "pedestrian":
                i = np.argmax(EN @ r["facing"])
                u,v = r["base"][:2] @ -GRID.T - center
                walks[ids[2+int(v>0) if i<2 else int(u>0)]].append(r["facing"])
        for p in entry["peds"]:
            parts = pedestrian(p)
            result.extend(parts)
            walks[p["arm"]].append(p["facing"])
            assert abs(EN[ids.index(p["arm"])] @ p["facing"]) < .001
        for key, facings in walks.items():
            assert len(facings) == 2 and np.dot(*facings) < -.999, key
        for p in entry["posts"]:
            xy = p["xyz"][:2]
            assert np.linalg.norm(np.subtract(obstacles,xy),axis=1).min() > 1.5
            obstacles.append(xy)
            result.extend(signals.post(p["id"], p["xyz"], p["mast"], p["facing"]))
        arms = []
        for a in entry["arms"]:
            parts = signals.arm(a["id"], a["xyz"], a["facing"], a["reach"], a["stations"], a["side"])
            result.extend(parts)
            xyz = np.array([p["xyz_cm"] for p in parts[1:]])/[100,-100,100] + [0,0,10]
            grade, surface = supports.probe(xyz[:,:2])
            # Lowest point of the 4A rear spine is 814 mm below the arm.
            assert (surface == "Asphalt").all() and (xyz[:,2]-.814-grade > 4.90).all()
            start = np.array(a["xyz"][:2])
            end = start + np.array(signals.arm_vector(a["facing"],a["side"]))*a["reach"]
            span = sh.LineString([start, end])
            assert all(span.distance(prev) > 1 for prev in arms)
            arms.append(span)
    assert len(set(r["id"] for r in result)) == len(result)
    faces = paint()
    xyz = faces[:,:,:3].astype(np.float32)
    assert (np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0])[:,2] < 0).all()
    print({k: sum(len(j[k]) for j in items.values()) for k in ("posts", "arms", "peds", "plates", "gaps")})
    print(len(result), "hardware pieces and", len(faces), "paint triangles")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    check()
