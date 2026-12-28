"""Proposed R16 low planting. Desktop only, using the R12C live transfers."""
from dataclasses import dataclass
from itertools import product
from math import atan, atan2, cos, degrees, radians, sin
from random import Random

if __package__:
    from .foliage_check import (FRONTS, HERE, LIVE, ROLLOUT, fronts, load, np, plan,
                                require, sh, surfaces, world)
    from .lowplants import SIZES_CM
else:
    from foliage_check import (FRONTS, HERE, LIVE, ROLLOUT, fronts, load, np, plan,
                               require, sh, surfaces, world)
    from lowplants import SIZES_CM
from automatic.survey import _heights
from wolfe.geometry import sidewalk_edge


@dataclass(frozen=True)
class Pocket:
    name: str
    house: str
    inset: float       # from the outer end of the wider side of the approach
    setback: float     # to the near edge from the inner R2 slab edge
    length: float
    depth: float
    kind: str
    spacing: float
    height: float
    cluster_gap: float = 0.  # space between the nearest grass roots of two groups


# Explicit visual proposals only. An unoccupied patch of finish 4 never triggers planting.
POCKETS = (
    Pocket("porch", "711", .35, 1.57, 2.10, 1.12, "Shrub", .78, .57),
    Pocket("border", "713", .45, .39, 2.34, 1.06, "Hedge", 1.10, .66, cluster_gap=.90),
    Pocket("thicket", "715", .33, 2.52, 2.78, 1.25, "Shrub", .86, .94),
    Pocket("drift", "715", 2.28, .40, 1.68, 1.12, "Shrub", .72, .59),
    Pocket("low", "717", .25, .39, 2.30, 1.12, "Hedge", 1.10, .52),
    Pocket("landing", "717", 2.60, 1.73, 1.84, 1.15, "Shrub", .84, .76),
)
SOIL = "/Game/Streetscape/SM_Fred_TreeWellStrip"
SIZE = {mesh: np.array(size)/100 for mesh, size in SIZES_CM.items()}


def axes(yaw):
    """Unreal yaw in east/north, first row along the bed, second toward the house."""
    a = radians(yaw)
    return np.array([[cos(a), -sin(a)], [-sin(a), -cos(a)]])


def tilt(yaw, slope):
    dx, dy = axes(yaw) @ slope
    pitch = atan(dx)
    return dict(yaw_deg=yaw, pitch_deg=degrees(pitch), roll_deg=degrees(atan(-dy*cos(pitch))))


def basis(row):
    """Unreal local axes as ENZ row vectors. Includes the pitch/roll cross term."""
    x, y = axes(row["yaw_deg"])
    p, r = radians(row["pitch_deg"]), radians(row["roll_deg"])
    forward = np.r_[cos(p)*x, sin(p)]
    up = np.r_[-sin(p)*x, cos(p)]
    right = np.r_[y, 0.]
    return np.array([forward, cos(r)*right-sin(r)*up, sin(r)*right+cos(r)*up])


def project(row, dimensions, bottom=0):
    x, y, z = np.array(dimensions)*row["scale"]
    corners = np.array(list(product((-x/2, x/2), (-y/2, y/2), (bottom, z))))
    xyz = corners @ basis(row) + row["xyz_m"]
    return sh.MultiPoint(xyz[:, :2]).convex_hull


def to_world(site, triangles):
    a, b = site["frame"]["right"]
    return triangles @ [[a,b,0],[-b,a,0],[0,0,1]] + site["frame"]["origin"]


def fit(xy, yaw, box, ground):
    # Plane differences on each clipped terrain triangle are affine. Test every
    # vertex, including interior breaks, then lift just enough to seat the loam.
    cuts = sh.intersection(plan(ground), box)
    require(box.difference(sh.union_all(cuts)).area < 1e-6, "Missing grade")
    points = sh.get_coordinates(cuts)
    heights = _heights(ground, points)
    require(np.isfinite(heights).all(), "No terrain under soil")
    delta = points - xy
    slope = np.linalg.lstsq(np.column_stack((delta, np.ones(len(delta)))), heights,
                            rcond=None)[0][:2]
    residual = heights - delta @ slope
    require(np.linalg.norm(slope) < .12 and np.ptp(residual) <= .0105,
            "Soil rim would float or be buried")
    return dict(xyz_m=[*xy.tolist(), float(residual.max()+.0005)], **tilt(yaw, slope))


def soil(p, site, description, layers, finish):
    require(1 <= p.length <= 3 and .8 <= p.depth <= 1.5 and p.setback >= .2
            and .25 < p.height <= 1 and .5 <= p.spacing <= 1.3
            and p.kind in ("Hedge", "Shrub"), "Review planting parameters")
    (left, _, right, _), = description["surround"]["paving"]
    (entry, _), = description["decisions"]["entrance_centers"]
    width = site["width"]
    require(0 < left < entry < right < width, "Check Lee approach")
    x = p.inset + p.length/2
    if left < width-right:
        x = width-x
    lo, hi = x-p.length/2, x+p.length/2
    require(0 < lo and hi < width and (hi < left-.25 or lo > right+.25),
            "Outside frontage or across entrance")
    edge = sidewalk_edge(layers["SiteSlab"], lo, sum(site["walk"])/2, hi, 0.)
    y = edge[:, 1].max() + p.setback + p.depth/2
    xy = np.array(world(site, (x, y, 0))[:2])
    a, b = site["frame"]["right"]
    yaw = degrees(atan2(b, -a))
    # Reserve 2 cm beyond the footprint for tilt and buried edges.
    box = sh.Polygon(np.array([(u*(p.length/2+.02), v*(p.depth/2+.02))
                               for u, v in ((-1,-1), (1,-1), (1,1), (-1,1))]) @ axes(yaw) + xy)
    west, south, east, north = np.floor(box.bounds).astype(int)
    cells = finish[south+4500:north+4501, west+6500:east+6501]
    require(cells.size and (cells == 4).all(), "Review changed R4 finish")
    grade = fit(xy, yaw, box, to_world(site, layers["ground"]))
    row = dict(id=f"Lee_{p.house}_{p.name}_soil", mesh=SOIL,
               scale=[p.length/1.56, p.depth/1.24, 1], **grade)
    require(box.covers(project(row, (1.56, 1.24, .02), -.014)), "Soil outside grade check")
    return row


def plant(bed, kind, i, x, y, angle, size):
    # Roots sit in the host plane. Even the inner edge of the loam rises 3.2 mm.
    length, depth = np.array([1.56, 1.24])*bed["scale"][:2]
    require(abs(x) < length/2-.08 and abs(y) < depth/2-.08, "Root outside soil")
    frame = basis(bed)
    xyz = bed["xyz_m"] + np.array([x, y, 0]) @ frame
    slope = -frame[2, :2]/frame[2, 2]
    mesh = "/Game/LeePlants/SM_Lee_"+kind
    return dict(id=f'{bed["id"]}_{kind}_{i}', host=bed["id"],
                mesh=mesh, xyz_m=xyz.tolist(), scale=(np.array(size)/SIZE[mesh]).tolist(),
                **tilt(bed["yaw_deg"]+angle, slope))


def group(p, bed):
    rand = Random(bed["id"]).uniform
    count = max(1, round(p.length/p.spacing))
    step = (p.length-.12)/count
    for i in range(count):
        x = step*(i-(count-1)/2)
        if p.kind == "Hedge":
            size = (step+.10, .62, p.height*rand(.95, 1.04))
            yield plant(bed, p.kind, i, x, .14, 180*(i%2), size)
        else:
            diameter = step*rand(.97, 1.16)
            size = (diameter, diameter, p.height*rand(.78, 1.12))
            yield plant(bed, p.kind, i, x+rand(-.05, .05), rand(.04, .21), rand(-180, 180), size)
    # Broken foreground ribbon, alternating open soil and small groups.
    n = round(p.length/.34)
    gap = int(rand(1, n-1))
    for i in range(n):
        if i == gap:
            continue
        d = rand(.31, .52)
        jitter, inset = rand(-.045, .045), rand(.13, .26)
        if p.cluster_gap:
            # Compress the same tufts into two staggered groups. Keep IDs and
            # random draws stable so changing the gap only moves the roots.
            span = p.length-.40
            require(n >= 5 and .45 <= p.cluster_gap <= span-.20*(n-3), "Check cluster gap")
            j = i - (i > gap)
            step = (span-p.cluster_gap)/(n-3)
            split = round((n-1)/3)
            x = -span/2 + j*step + (p.cluster_gap-step if j >= split else 0)
            inset = .16 + (j % 2)*.20 + (inset-.19)*.45
        else:
            x = (i-(n-1)/2)*(p.length-.40)/(n-1)
        yield plant(bed, "Clump", i, x+jitter, -.5*p.depth+inset, rand(-180, 180),
                    (d, d, rand(.23, .43)))


def beneath(bed):
    rand = Random(bed["id"]).uniform
    # Asymmetric tufts on the long ends leave an opening around the root flare.
    for i, (x, y) in enumerate([(-.59, .25), (-.59, -.16), (.59, -.29), (.59, .14)]):
        d = rand(.28, .34)
        yield plant(bed, "Clump", i, x, y+rand(-.04, .04), rand(-180, 180),
                    (d, d, rand(.22, .33)))


def placements():
    """Additional preview rows only. Append after foliage.json and street.json."""
    sites, descriptions = load(LIVE/"sites.json"), load(LIVE/"descriptions.json")
    active = [sites["VGIN:"+ref[4:]] for ref in FRONTS]
    fronts_by_number = {s["address"].split()[0]: s for s in active}
    require(all(s["road"] == 353652 and s["walk_material"] == "SiteSlab" for s in active),
            "Check Lee alignment")
    layers = {k: surfaces(s) for k, s in fronts_by_number.items()}
    finish = np.load(ROLLOUT/"R4a/ground/finish.npy", mmap_mode="r")
    houses = sh.STRtree(plan(np.concatenate(list(fronts()))))
    street = {r["id"]: r for r in load(HERE/"street.json")["placements"]}
    trees = {r["id"]: r for r in load(HERE/"foliage.json")["placements"]}
    posts = [sh.Point(street[f"Lee_{end}_post"]["xyz_m"][:2]).buffer(.20)
             for end in ("north", "south")]
    # R16 StreetTree triangles reaching the bottom 2 m fit within a 36 cm radius.
    trunks = [sh.Point(r["xyz_m"][:2]).buffer(.36) for r in trees.values()]
    wells = [street[f"Lee_{n}_soil"] for n in ("713", "715")]
    rows, occupied = [], {}
    for bed in wells:
        tree = trees[bed["host"]]
        require(bed["mesh"] == SOIL and bed["scale"] == [1, 1, 1]
                and tree["xyz_m"][:2] == bed["xyz_m"][:2], "Unexpected tree bed")
        occupied[bed["id"]] = project(bed, (1.56, 1.24, .02), -.014)
        rows.extend(beneath(bed))
    for p in POCKETS:
        site = fronts_by_number[p.house]
        bed = soil(p, site, descriptions[site["id"]], layers[p.house], finish)
        rows.append(bed)
        occupied[bed["id"]] = project(bed, (1.56, 1.24, .02), -.014)
        rows.extend(group(p, bed))
    paths = sh.STRtree(plan(np.concatenate([
        to_world(fronts_by_number[h], t)
        for h, layer in layers.items() for k, t in layer.items() if k != "ground"
    ])))
    require(len(rows) == len({r["id"] for r in rows}), "Repeated planting ID")
    for row in rows:
        key = row["id"]
        host = row.get("host", key)
        area = occupied[key] if key == host else project(row, SIZE[row["mesh"]])
        require(not len(houses.query(area, predicate="dwithin", distance=.15))
                and not len(paths.query(area, predicate="dwithin", distance=.15)),
                "Blocked walk or house "+key)
        require(all(area.distance(shape) > .01 for shape in posts+trunks)
                and all(area.distance(shape) > .04 for k, shape in occupied.items() if k != host),
                "Blocked fixture "+key)
    return rows
