"""Desktop Python. Prepare downtown walking tests for ue_access.py, in UE cm."""

from itertools import pairwise
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import downtown

sys.path.insert(0, str(HERE.parent))
from blocks import buildings, plants, street, street_ground as ground

np = street.np
OUT = ground.ROLL / "Baseline/downtown"
SOLID_STARTS = {"AW01": 154, "AW_Lower": 220, "Fence-35.6": 290}
# Block coordinates in metres, oriented along William and Caroline. Walk
# every side, including the bend past the house projecting onto Sophia.
LANES = {
    "AW": [(-93, 9.1), (-7.6, 9.1)],
    "AC": [(-7.6, 9.1), (-7.6, 114.4)],
    "AA": [(-7.6, 114.4), (-92.8, 114.5)],
    "AP": [(-92.8, 114.5), (-93, 9.1)],
    "BW": [(8.3, 8.1), (93.2, 8.1)],
    "BC": [(8.3, 8.1), (8.3, 111), (10, 112.9)],
    "BA": [(10, 112.9), (93.2, 112.9)],
    "BS": [(93.2, 112.9), (92.5, 100), (92.5, 49), (94.1, 47), (94.1, 33), (93.2, 30), (93.2, 8.1)],
    "CW": [(8.4, -8.2), (92.2, -8.2)],
    "CC": [(8.4, -8.2), (8.4, -112.8)],
    "CG": [(8.4, -112.8), (92.2, -112.8)],
    "CS": [(92.2, -112.8), (92.2, -8.2)],
    "AmeliaGate": [(-34.65, 116.9), (-34.65, 105.6)],
    "SophiaLane": [(96, -47), (83, -47)],
    "SophiaSouth": [(96, 55.6), (69, 55.6)],
    "SophiaNorth": [(96, 91.2), (69, 91.2)],
    "CarolineCrossing": [(-7.6, 111), (8.3, 111)],
    "AnneCrossing": [(-93, 113.6), (-108.5, 113.6)],
    "AmeliaCrossing": [(-10.4, 114.4), (-10.4, 128)],
    "AmeliaCaroline": [(10.4, 113), (10.4, 128)],
    "AmeliaAnne": [(-91.1, 114.5), (-91.1, 128)],
}


def path(points):
    """Space stations at most 10 cm apart, keeping all corners."""
    samples = [np.linspace(a, b, math.ceil(math.dist(a, b) * 10), endpoint=False)
               for a, b in pairwise(points)]
    return np.vstack([*samples, points[-1]])


def approaches():
    for key, p in buildings.entrances():
        yield f"{key}_{p.indices[0]}", key, p.origin, p.n, p.depth, 2.5
    key = "VGIN:2317350"
    for index in (1091, 1481, 3505):
        p = buildings.plane(buildings.sources()[key][1], index)
        for mid, _, left, right, _, _, kind in buildings.REAR[index][1]:
            xy = p.pt(mid, 0, -0.16)[:2]
            # Cross the Sophia gutter at each garage, approach the other
            # two closed leaves from the hardscape directly outside.
            start = 4.8 if kind == "shutter" else 2.5
            yield f"{key}_{index}_{kind}", key, (*xy, (left + right) / 2), p.n, .16, start


def cm(xy):
    return np.asarray(xy) * [100, -100]


def blockers():
    """Probe across lamp shafts, trunks, both rails and both gateposts."""
    owners = dict(zip("ABC", reversed(buildings.HIDE)))
    for row in street.layout()["fixtures"]:
        xy, _, out = street.frame(row)
        yield row["id"], owners[row["id"][0]], xy, out, 55
    trees = plants.load(plants.HERE / "plants.json")["trees"]
    for name, x, y, *_ in trees:
        direction = np.array(street.OUT[name[:2]]) @ street.GRID
        if name.startswith(("AA", "BS")):
            direction = -direction
        yield name, owners[name[0]], [x, y] @ street.GRID, direction, 75
    for x in (-41, -35.6, -33.7, -29):
        yield f"Fence{x}", owners["A"], [x, 111.15] @ street.GRID, -street.GRID[1], 84


def plan():
    if not ground.SITE.exists():
        raise FileNotFoundError("Run the Blocks01 street_check.py first")
    paths = {k: path(row @ street.GRID) for k, row in LANES.items()}
    walls = {}
    for name, key, origin, normal, depth, start in approaches():
        xy, normal = np.array(origin[:2]), np.asarray(normal)
        if name == "VGIN:2317360_43":
            # The angled corner entry has a long return just 23 cm off its
            # perpendicular. Enter obliquely from the open side of the walk.
            normal = normal + .17 * np.array([normal[1], -normal[0]])
        paths[name] = path([xy + normal * (depth + d) for d in (start, .55)])
        walls[name] = dict(owner=buildings.sources()[key][0],
                           leaf=[*cm(xy), 100 * (origin[2] - 10)])
    # Sample the independently reconstructed terrain, streets, and paving.
    # The raised landings are checked separately against the sill heights.
    probes = {}
    for name, owner, xy, direction, h in blockers():
        probes[name] = dict(name=name, owner=owner, center=[*cm(xy), 100 * (ground.surface(xy)[0] - 10)],
                            direction=cm(direction) / 100, height=h)
        if name in SOLID_STARTS:
            start = xy - direction * SOLID_STARTS[name] / 100
            probes[name]["start"] = [*cm(start), 100 * (ground.surface(start)[0] - 10)]
    xy = np.concatenate(list(paths.values()))
    layers = np.concatenate(list(ground.layers().values()))
    ground_z = ground._heights(layers, xy)
    # Two exact-edge misses at u=11, where regional pavement meets the walk.
    # Require matching support 2 cm to both sides and still sweep the join in UE.
    gaps = ~np.isfinite(ground_z)
    if gaps.any():
        z = np.array([ground._heights(layers, xy[gaps] + dx * street.GRID[0])
                      for dx in (-.02, .02)])
        if not np.isfinite(z).all() or np.ptp(z, axis=0).max() > .03:
            raise ValueError("Missing grade in the downtown reference")
        ground_z[gaps] = z.mean(axis=0)
    stations = np.column_stack([cm(xy), 100 * (ground_z - 10)])
    ends = np.cumsum([len(segment) for segment in paths.values()])
    routes = {k: v.round(4).tolist() for k, v in zip(paths, np.split(stations, ends[:-1]))}
    if (len(walls), len(probes), len(routes)) != (96, 85, 117):
        raise ValueError("Recheck coverage against the updated block plans")
    roofs = {}
    for key, (owner, faces) in buildings.sources().items():
        if key in buildings.TARGETS:
            continue
        tri = np.array([f[1] for f in faces])
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        x, y, z = tri[np.argmax(normals[:, 2])].mean(axis=0)
        roofs[key] = dict(owner=owner, point=[100*x, -100*y, 100*(z-10)])
    assert len(roofs) == 7
    return dict(routes=routes, walls=walls, blockers=probes, roofs=roofs,
                inputs=downtown.sha(OUT / "inputs.json"))


if __name__ == "__main__":
    data = plan()
    output = OUT / "access-plan.json"
    if output.resolve() != output or (output.exists() and output.stat().st_nlink != 1):
        raise ValueError(output)
    OUT.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, default=lambda a: a.tolist(), allow_nan=False))
    print(output, {k: len(v) for k, v in data.items() if isinstance(v, dict)})
