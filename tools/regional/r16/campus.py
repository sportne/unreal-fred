"""Build UMW walking finishes on the installed terrain. See campus.md."""

from collections import defaultdict
from functools import cache
import json
from pathlib import Path
import sys

import campus_plan as plan

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "blocks"))
from expansion import hspublic as hs, public, street

np, sh, GRID = hs.np, hs.sh, hs.GRID
OUT = public.ROOT / "Saved/R16/campus"
EXTENT = sh.box(-1430, -5, -1040, 1155)
LIFT = .016  # m over ground. The existing lawn and HS paving are at +8 mm.


@cache
def retained():
    # Same priority as the HS green cut. Do not regenerate the historic
    # facade and furniture preview to recover a paving exclusion mask.
    walks = [street.layout(spec) for _, spec in hs.DATA["walks"].values()]
    return sh.union_all([*walks, hs.STREET.reserved(),
                         *(hs.COURT.plan(k) for k in hs.DATA["yards"])]) & EXTENT


@cache
def walls(for_passage=False):
    inventory = public.ROOT / "Saved/phase4c/references/inventory/buildings.json"
    shapes = []
    for r in json.loads(inventory.read_bytes())["units"]:
        if r.get("kind") not in ("building", "part") or not r.get("footprint_local"):
            continue
        if for_passage and r.get("source_feature") in ("VGIN:2310702", "VGIN:2310846"):
            # Retained open arcades. Still exclude their roofs from new paving.
            continue
        poly = sh.Polygon(np.asarray(r["footprint_local"]) @ GRID.T)
        if poly.intersects(EXTENT):
            shapes.append(poly)
    return sh.union_all(shapes)


@cache
def stems():
    # Engine BasicShapes/Cylinder is 100 cm across. Retain each saved scale.
    cylinders = np.fromfile(public.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    assert len(cylinders) == 337813
    xy = cylinders[:, :2] / [100, -100] @ GRID.T
    inside = sh.contains_xy(EXTENT, *xy.T)
    radii = cylinders[inside, 3:5].max(axis=1) * .5
    trees = json.loads((public.HERE / "hsplants.json").read_bytes())["trees"]
    more = np.array([p[1:3] for p in trees])
    return sh.points(np.vstack((xy[inside], more))), np.r_[radii, np.full(len(more), .45)]


def paving():
    roads = plan.routes()
    assert len(set(r[0] for r in roads)) == len(roads)
    pieces = defaultdict(list)
    for _, key, width, line in roads:
        pieces[key].append(sh.LineString(line).buffer(width / 2, quad_segs=5))
    # Palmieri Plaza. A low ring and the four radial approaches take their
    # shape from the impervious band with an open island at the center.
    center = sh.Point(-1238, 611)
    outside = center.buffer(11.2, quad_segs=14)
    island = center.buffer(6.9, quad_segs=14)
    pieces["brick"].extend([outside, sh.LineString([(-1237, 595), (-1238, 602)]).buffer(3.5)])
    ring = island.buffer(.42, join_style="mitre") - island
    points, radii = stems()
    raw = {k: sh.union_all(v) for k, v in pieces.items()}
    near = sh.dwithin(points, sh.union_all(list(raw.values())), radii + .5)
    wells = sh.union_all(sh.buffer(points[near], radii[near] + .37, quad_segs=6))
    blocked = retained() | walls() | wells | island
    result = {}
    for key, patch in (("formed", ring), ("brick", raw["brick"]), ("slab", raw["slab"])):
        parts = sh.get_parts(patch - blocked)
        result[key] = sh.union_all(parts[sh.area(parts) > .04])
        blocked |= patch
    return result


def faces(patch, material):
    # Same grade clipping, world-aligned UV origins and repeats as the
    # retained HS paving. Preserve doubles until rebasing by the packer.
    parts = []
    for local, en, z in public._pieces(hs.GROUND, patch, ["ground"]):
        uv = local * [-1., 1.] / public.REPEAT[material]
        uv -= np.rint(uv.mean(axis=1, keepdims=True))
        parts.append(np.dstack((en * [100, -100], (z + LIFT - 10) * 100, uv)))
    tri = np.concatenate(parts)
    # Drop sub-mm slivers lost in the float32 rebasing. Count the lost
    # area as part of the same coverage check as unsupported terrain.
    pivot = (np.floor(tri[:, :, :2].mean(axis=1) / 30000) + .5) * 30000
    q = (tri[:, :, :2] - pivot[:, None, :]).astype("<f4")
    a, b = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    return tri[a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] < -.005]


def check_quad_join(grid, height, center, along, out):
    # Both sides are piecewise linear. Check the ends of every interval
    # even if the opposite surface has no vertex at that grade break.
    def profile(xy, z):
        offset = xy - center
        on_edge = np.abs(offset @ out) < 1e-6
        segments = []
        for s, h, mask in zip(offset @ along, z, on_edge):
            if mask.sum() == 2:
                left, right = sorted(zip(s[mask], h[mask]))
                if left[0] < 3 and right[0] > -3:
                    segments.append((left, right))
        assert segments
        segments = np.array(sorted(segments))
        assert segments[0, 0, 0] <= -3 + 1e-6 and segments[-1, 1, 0] >= 3 - 1e-6
        assert np.allclose(segments[:-1, 1], segments[1:, 0], atol=1e-6, rtol=0)
        return segments.reshape(-1, 2).T

    old, _, grade = next(public._pieces(hs.GROUND, hs.COURT.plan("HS_Quad"), ["ground"]))
    a, b = profile(old, grade + public.kit.LIFT), profile(grid, height)
    breaks = np.clip(np.r_[a[0], b[0]], -3, 3)
    assert np.max(np.abs(np.interp(breaks, *a) - np.interp(breaks, *b))) < .0001


def quad_flare(areas):
    # Estimated extra brick beside Ball Circle's eastern tree well. Anchor
    # both ends to the retained green-side edge and leave the well intact.
    quad = hs.DATA["yards"]["HS_Quad"]
    tree = np.array(quad["wells"][2][:2])
    end, start = np.array(quad["polygons"][3][2:])
    along = (end - start) / np.linalg.norm(end - start)
    out = np.array([-along[1], along[0]])
    center = start + ((tree - start) @ along) * along
    assert abs((center - tree) @ out - 2.071) < .001
    station = np.linspace(-3, 3, 17)
    width = .27 * (1 + np.cos(station * np.pi / 3))
    assert 1.43 < (center - tree) @ out + width.max() - quad["wells"][2][2] < 1.45
    patch = sh.Polygon(center + np.outer(station, along) + np.outer(width, out))
    assert (patch & retained()).area < 1e-6
    assert (patch & sh.union_all(list(areas.values()))).is_empty
    assert patch.distance(walls()) > 15
    stems_xy, radii = stems()
    assert np.min(sh.distance(patch, stems_xy) - radii) > 1.8

    # The HS path and grass are both +8 mm. Rise another 8 mm across
    # the flare to clear the grass without a raised seam between bricks.
    tri = faces(patch, street.MATERIALS["brick"])
    xy = tri[:, :, :2] / [100, -100]
    uv = xy @ GRID.T * [-1., 1.] / public.REPEAT[street.MATERIALS["brick"]]
    delta = tri[:, :, 3:5] - uv
    assert np.max(np.abs(delta - np.rint(delta[:, :1]))) < .00001
    depth = (xy @ GRID.T - center) @ out
    tri[:, :, 2] -= 100 * (LIFT - public.kit.LIFT) * (1 - depth / .54)
    check_quad_join(xy @ GRID.T, tri[:, :, 2] / 100 + 10, center, along, out)
    for x, y, z, *_ in tri.reshape(-1, 5):
        en = np.array([x, -y]) / 100
        grade, label = hs.surface(en)
        lift = public.kit.LIFT + .008 * ((en @ GRID.T - center) @ out) / .54
        assert label == "ground" and abs(z / 100 + 10 - grade - lift) < .0001
    assert abs(sh.union_all(sh.polygons(xy @ GRID.T)).area - 1.62) < 1e-5
    lane = tree + np.outer([-4., 4.], along) + 1.64 * out
    paved = (hs.COURT.plan("HS_Quad") | patch).buffer(.00001).buffer(-.00001)
    assert paved.covers(sh.LineString(lane).buffer(.42))
    start_en, end_en = lane @ GRID
    return tri, [start_en.tolist(), end_en.tolist(), hs.surface(start_en)[0]]


def build():
    from campus_check import check

    areas = paving()
    paths = {k: street.MATERIALS[k] for k in areas}
    meshes = {k: faces(area, paths[k]) for k, area in areas.items()}
    report, routes = check(areas, meshes)
    extra, routes["BallWell"] = quad_flare(areas)
    meshes["brick"] = np.concatenate((meshes["brick"], extra))
    report["quad_flare"] = dict(triangles=len(extra), area_m2=1.62)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "surfaces.npz", **meshes)
    for file, data in (("materials", paths), ("checks", report), ("routes", routes)):
        (OUT / (file + ".json")).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.modules["campus"] = sys.modules[__name__]
    build()
