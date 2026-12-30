"""Check all supports with --inventory, then test full areas by code, e.g. BL AX."""

import json
import sys
from collections import Counter
from functools import cache
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from expansion import furnish, public, street, yards
else:
    from . import furnish, public, street, yards

GRID, kit, np, sh = public.GRID, public.kit, public.np, public.sh


def group(code):
    def load(suffix):
        stem = "" if code == "H" else code.lower()
        return import_module(f"{furnish.__package__}.{stem}{suffix}")

    return load("public"), load("plants"), load("buildings" if code == "H" else "fronts")


@cache
def fixtures():
    """Include installed downtown fixtures and every neighboring first pass."""
    root = public.HERE.parent
    xy = [r["xy"] for r in kit.layout()["fixtures"]]
    files = [root / k / "street.json" for k in ("charles", "hanover")]
    for path in files + list(public.HERE.glob("*street.json")):
        xy.extend(row[2:] for row in json.loads(path.read_bytes())["fixtures"])
    return sh.STRtree(sh.points(xy))


@cache
def trunks():
    raw = np.fromfile(public.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    return sh.STRtree(sh.points(raw[:, :2] / [100, -100] @ GRID.T))


def driveways(data):
    """Extend the apron opening through the sidewalk using the Yards frame."""
    for key, (depth, lo, hi) in data["aprons"].items():
        normal = data.get("apron_normals", {}).get(key)
        dx, dy = normal or data["faces"][key.split("_")[0]][0]
        if normal is None and dx - dy < 0:
            lo, hi = -hi, -lo
        along = np.array([-dy, dx])
        out = np.array([dx, dy])
        center = out * depth + along * ((hi + lo) / 2)
        yield kit.rect(center, along, out, (hi - lo) / 2 + 0.25, -7.0, 0.5)


def reserve(spec):
    """Include room to use a bench or park a bike before the walking strip."""
    _, kind, x, y, bearing = spec
    angle = np.deg2rad(bearing)
    front = np.array([np.cos(angle), np.sin(angle)])
    side = np.array([-front[1], front[0]])
    width, back, reach = {
        "bench": (0.96, 0.36, 0.77),
        "rack": (1.04, 0.41, 0.43),
        "bin": (0.33, 0.33, 0.33),
        "hydrant": (0.29, 0.29, 0.29),
    }[kind]
    center = np.array([x, y])
    body = kit.rect(center, side, front, width, -back, reach)
    lane = kit.rect(center, side, front, width + 0.23, -back - 0.055, reach + 1.30)
    return body, lane


class Clearance:
    def __init__(self, code, site, plants, buildings):
        roads = street.SITE if code == "H" else site.STREET
        courts = yards.SITE if code == "H" else site.COURT
        data = roads.data
        self.roads = roads
        floor = [*roads.walks().values()]
        for name, area in courts.yards().items():
            if name.endswith(("_Bays", "_Garages")):
                continue
            if data["yards"][name]["finish"] not in ("asphalt", "gravel") or name == "FK_Play":
                floor.append(area)
        self.floor = sh.union_all(floor)
        self.clear = sh.union_all([street.layout(v) for v in data["clear"].values()])
        self.protected = list(driveways(data))
        for _, door in buildings.entrances():
            origin = door.origin[:2] @ GRID.T
            n = door.n @ GRID.T
            self.protected.append(kit.rect(origin, np.array([-n[1], n[0]]), n,
                                           door.w / 2 + 0.35, 0, door.depth + 8))
        if "rail_clearance" in data:
            self.protected.append(sh.LineString(data["rail_clearance"]).buffer(10.5))
        for _, a, b in data.get("fences", ()):
            self.protected.append(sh.LineString([a, b]).buffer(0.32))
        if "monument" in data:
            self.protected.append(sh.Point(data["monument"][1:]).buffer(2.0))
        if "flag" in data:
            self.protected.append(sh.Point(data["flag"]).buffer(1.5))
        if "park" in data:
            self.protected.append(sh.Point(data["park"]["center"]).buffer(2.8))
        self.protected = sh.STRtree(self.protected)
        self.plants = sh.STRtree([sh.Point(x, y) for _, x, y, *_ in plants.DATA["trees"]])
        self.grass = sh.union_all([area for _, area, *_ in plants.lawns()])
        self.shrubs = sh.STRtree([
            sh.Point(np.array(r["xyz_cm"][:2]) / [100, -100] @ GRID.T)
            for r in plants.placements() if r["role"] == "low planting"
        ])
        self.curb = sh.STRtree([
            p for k in ("Curb", "Gutter", "Road", "Asphalt")
            for p in roads.ground.footprints(k)
        ])
        meshes = buildings.geometry()
        shells = [
            (np.asarray([v for part in meshes[row["mesh"]].values() for v, _, _ in part])
             + row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
            for row in buildings.placements() if row["role"] == "exterior"
        ]
        self.xyz = np.concatenate(shells) if shells else np.empty((0, 3, 3))
        self.walls = sh.STRtree(sh.convex_hull(sh.polygons(self.xyz[:, :, :2] @ GRID.T)))
        sh.prepare(self.floor)
        sh.prepare(self.clear)

    def check(self, spec):
        body, lane = reserve(spec)
        lawn_bin = spec[0] == "VisitorSteps" and "DP" in self.roads.data["streets"]
        if lawn_bin or not self.floor.covers(lane):
            # Keep the entire fixture on turf and the approach on the path.
            p = np.array(spec[2:4])
            angle = np.deg2rad(spec[4])
            front = np.array([np.cos(angle), np.sin(angle)])
            side = np.array([-front[1], front[0]])
            if lawn_bin:
                assert spec[1] == "bin" and body.distance(self.floor) >= 0.10, spec
                foot = kit.rect(p, side, front, 0.39, -0.39, 0.39)
                lane = kit.rect(p, side, front, 0.56, -0.39, 1.82)
                approach = kit.rect(p, side, front, 0.56, 0.52, 1.82)
            else:
                assert spec[1] == "bench", ("paving", spec)
                foot = kit.rect(p, side, front, 1.05, -0.46, 0.43)
                approach = kit.rect(p, side, front, 1.19, 0.77, 2.07)
            assert self.grass.covers(foot), ("lawn", spec)
            assert self.floor.covers(approach), spec
            assert sh.union_all([self.grass, self.floor], grid_size=0.0001).covers(lane), spec
        assert self.clear.disjoint(body), ("through lane", spec)
        for tag, index, zone, gap in (
            ("fixed", self.protected, body, 0.10),
            ("traffic", self.curb, body, 0.09),
            ("fixtures", fixtures(), body, 1.4),
            ("trunk", trunks(), lane, 0.60),
            ("tree", self.plants, lane, 0.65),
            ("shrubs", self.shrubs, body, 0.50),
        ):
            assert not len(index.query(zone, "dwithin", distance=gap)), (tag, spec)
        ids = self.walls.query(lane, "dwithin", distance=0.13)
        if len(ids):
            z = self.roads.ground.surface(spec[2:4] @ GRID)[0]
            assert self.xyz[ids, :, 2].min() > z + 2.25, "exterior"
        return body, lane


def check_parts(code, site, plants, rows):
    add, shapes, drop = furnish.apply(code, site, plants, rows)
    assert not shapes and drop <= {r["id"] for r in rows}
    assert all("Street_" + k not in drop for k in furnish.RETAIN)
    ids = {r["id"] for r in rows if r["id"] not in drop}
    assert len(ids | {r["id"] for r in add}) == len(ids) + len(add)
    actors = {r["id"]: r for r in rows + add if r["id"] not in drop}
    json.dumps(add, allow_nan=False)
    roads = street.SITE if code == "H" else site.STREET
    for row in add:
        assert row["id"].startswith("Furniture_" + code + "_") and "Proposed" in row["evidence"]
        assert (public.ROOT / "Content" / (row["mesh"][6:] + ".uasset")).stat().st_size > 1024
        if row["id"] == "Furniture_DP_VisitorSteps":
            # Probe the whole 45 cm support square against turf grade, including
            # changes inside the footprint. The liner extends 64 mm below datum.
            xyz = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
            uv = xyz[:2] @ GRID.T
            pad = sh.box(*(uv - 0.225), *(uv + 0.225))
            covered = 0.0
            for triangles, _, levels in public._pieces(roads.ground, pad, ["ground"]):
                covered += sh.area(sh.polygons(triangles)).sum()
                embed = levels + kit.LIFT - xyz[2] + 0.064
                assert (embed > 0).all() and (embed < 0.095).all(), row["id"]
            assert abs(covered - pad.area) < 1e-6, row["id"]
        if row["role"] == "rack":
            # Read the final pivot back from Unreal space. Check the rims of
            # both collars, not just grade at the midpoint of a sloping rack.
            xyz = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
            angle = np.deg2rad(row["rotation"][1])
            direction = np.array([np.sin(angle), np.cos(angle)])
            for d, h in ((0.011, 0.0294), (0.879, 0.0046)):
                center = xyz[:2] + d * direction
                for phi in np.arange(16) * np.pi / 8:
                    xy = center + 0.053 * np.array([np.cos(phi), np.sin(phi)])
                    grade, label = roads.ground.surface(xy)
                    assert label in public.WALK
                    # Allow 1 mm of local paving above the upper rim. The
                    # 26 mm skirt underneath must reach grade everywhere.
                    assert -0.016 < xyz[2] + h - grade - kit.LIFT < 0.026, row["id"]
        if row["role"] == "fitting":
            host = actors[row["host"]]
            assert host["rotation"] == row["rotation"]
            pos = (np.array(row["xyz_cm"]) - host["xyz_cm"]) / [100, -100, 100]
            angle = np.deg2rad(host["rotation"][1])
            timber = host["mesh"].endswith("TimberPole")
            height = 9.2 if host["role"] == "pole" else 7.6 if timber else 7.05
            shaft = 0.165 - 0.006 * height / host["scale"][2] if timber else 0.052
            r = shaft * host["scale"][0]
            assert np.allclose(pos, [-r * np.sin(angle), -r * np.cos(angle), height])
    return add, drop


def inventory():
    """Use first-pass fixtures only so the whole region fits in memory."""
    parts = Counter()
    faces, streets, poles, lamps, changed = set(), set(), set(), set(), set()
    for path in sorted(public.HERE.glob("*street.json")):
        data = json.loads(path.read_bytes())
        code, = data["streets"]
        streets.add(code)
        faces.update(k for k in data["faces"] if len(k) >= 3)
        poles.update(k for k, role, *_ in data["fixtures"] if role == "pole")
        lamps.update(k for k, role, *_ in data["fixtures"] if role == "lamp")
        roads = street.Streets(data, public.Ground(data["streets"]), None)
        site = SimpleNamespace(STREET=roads)
        rows = list(roads.fixtures())
        add, drop = check_parts(code, site, None, rows)
        assert not any(r["role"] not in ("lamp", "shoe") and r["id"] in drop for r in rows)
        parts.update(r["mesh"].split("_")[-1] for r in rows + add if r["id"] not in drop)
        if add or drop:
            changed.add(code)
    assert len(furnish.LIGHTS) == sum(map(len, furnish.PLAN["lights"].values()))
    assert set(furnish.LIGHTS) <= faces | streets
    assert furnish.POLES <= poles and furnish.CROWDING <= lamps
    assert furnish.RETAIN <= lamps and furnish.RETAIN.isdisjoint(furnish.CROWDING)
    assert furnish.PLAN["stops"].keys() <= streets
    print(len(changed), "areas changed of", len(streets), "with", len(lamps), "original lamps")
    print(parts)


def check(code):
    site, plants, buildings = group(code)
    rows = site.placements() + plants.placements()
    add, drop = check_parts(code, site, plants, rows)
    specs = furnish.PLAN["stops"].get(code, [])
    if specs:
        area = Clearance(code, site, plants, buildings)
        for spec in specs:
            body, lane = area.check(spec)
            for other in specs:
                if other != spec:
                    assert lane.disjoint(reserve(other)[0]), (spec, other)
    print(code, len(add), "added parts,", len(drop), "retired parts")


if __name__ == "__main__":
    if sys.argv[1:] == ["--inventory"]:
        inventory()
    else:
        for block in sys.argv[1:] or ["BL"]:
            check(block)
