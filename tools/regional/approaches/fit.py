"""Offline R11E entrance walks. Run python -B tools/regional/approaches/fit.py.

EN and NAVD88 metres throughout. The R11E street route bounds the search.
Installed R2 sidewalk triangles locate the join. Fitted surfaces and R4a
ground colors are proposals and estimates, not observed yard layouts.
Only the separate staging tool transfers chosen proposals to the editor.
"""

import json
import math
import sys
from collections import Counter, defaultdict
from hashlib import file_digest
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.append(str(ROOT / "tools/regional/buildings/r11"))
from experiment import ROLLOUT, grade, np, require, sh, terrain
from inspect_fit import axes, stock

E = ROLLOUT / "R11/E"
OUT = E.parent / "paths/fit"
SIDEWALK = {"SiteSlab": "concrete", "SiteBrick": "brick"}


def checked(path, digest):
    with path.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == digest, f"Changed {path}")
    return path


def read(path):
    return json.loads(path.read_bytes())


def planes(tri):
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    require((abs(normal[:, 2]) > 1e-10).all(), "vertical surface")
    return -normal[:, :2] / normal[:, 2:3]


def heights(tri, xy):
    return tri[:, 0, 2] + (planes(tri) * (xy - tri[:, 0, :2])).sum(axis=1)


class Sidewalks:
    """Read only the sidewalk slots, separate from curb, gutter and terrain."""

    def __init__(self, xyz, finishes):
        self.xyz = xyz
        self.materials = np.asarray(finishes)
        self.tree = sh.STRtree(sh.polygons(xyz[:, :, :2]))

    @classmethod
    def installed(cls):
        catalog = read(
            checked(
                ROLLOUT / "R2-test/mesh_map.json",
                "8706cb3e05c2cfa1c141c83af6eb94da7ece0ec58a466d30ad4cab03cb14b126",
            )
        )
        coords, labels = [], []
        for tile in ("C1", "C2", "C320"):
            obj = catalog[f"SM_WP_{tile}_terrain_block"]
            rec = obj["readback"]
            buf = np.fromfile(
                checked(ROOT / rec["path"], rec["sha256"]),
                dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", (6,))],
            )
            for slot, finish in SIDEWALK.items():
                local = buf["xyz"][buf["slot"] == obj["labels"].index(slot)]
                coords.append(
                    (local + np.array(obj["actor_origin_ue_cm"])) / [100, -100, 100] + [0, 0, 10]
                )
                labels.extend([finish] * len(local))
        return cls(np.concatenate(coords), labels)

    def first(self, origin, direction, limit):
        ray = sh.LineString([origin, origin + direction * limit])
        faces = self.tree.query(ray, predicate="intersects")
        require(len(faces), "no same-side sidewalk")
        xy = sh.get_coordinates(sh.intersection(self.tree.geometries[faces], ray))
        return float(((xy - origin) @ direction).min())

    def sample(self, points):
        i, j = self.tree.query(sh.points(points), predicate="intersects")
        low, high = np.full(len(points), np.inf), np.full(len(points), -np.inf)
        z = heights(self.xyz[j], points[i])
        np.minimum.at(low, i, z)
        np.maximum.at(high, i, z)
        require(np.isfinite(low).all() and (high - low).max() < 0.002, "ambiguous sidewalk")
        require(len(set(self.materials[j])) == 1, "mixed sidewalk finishes")
        return low, str(self.materials[j[0]])


class Context:
    def __init__(self, placements):
        # Keep R3a projections and R8i trunk proxies in the same frame as trial_sites.py.
        old = read(
            checked(
                ROLLOUT / "R3a/buildings/transfer.json",
                "5c28378618df36b413745d4075621023aca54551a08953d2a171295ac729f1f9",
            )
        )
        parts = [p for group in old["scenes"] for p in group["placements"]]
        meshes = {
            k: np.array([f[1:] for f in m["tri"]]).reshape(-1, 5)[:, :3]
            for k, m in old["meshes"].items()
        }
        solids, self.ids = [], []
        for objects, kit in ((parts, meshes), (placements, stock())):
            for p in objects:
                xyz = kit[p["mesh"]].reshape(-1, 3)
                world = (xyz * p["scale"]) @ axes(p) + p["loc"]
                solids.append(sh.MultiPoint(world[:, :2]).convex_hull)
                self.ids.append(p["id"])
        self.solids = sh.STRtree(solids)
        trees = np.fromfile(
            checked(
                ROLLOUT / "R8i/trunks.bin",
                "7c0e7af0e667edcdf95cf55779d8b0cf3d2c231d6b4c5b3ad735ce5e41c6a6ef",
            ),
            dtype="<f8",
        ).reshape(-1, 6)
        self.trunks = sh.STRtree(sh.points(trees[:, :2] / [100, -100]))
        self.radii = np.max(trees[:, 3:5], axis=1) * 0.5
        base = ROLLOUT / "R4a/ground"
        self.finish = np.load(
            checked(base / "finish.npy", read(base / "totals.json")["hashes"]["finish.npy"]),
            mmap_mode="r",
        )
        self.origin = read(ROLLOUT / "R4/ground/topology.json")["world"][:2]

    def clear(self, site, step, path):
        area = sh.Polygon(site["plan"]["footprint"]).buffer(site.get("neighbor_radius_m", 12))
        require(area.covers(path), "outside neighbor coverage")
        require(not sh.geometry.shape(site["neighbors"]).intersects(path), "mapped neighbor")
        hits = self.solids.query(path, predicate="intersects")
        require(not any(self.ids[i] != step["id"] for i in hits), "projecting building part")
        trunks = self.trunks.query(path, predicate="dwithin", distance=self.radii.max())
        require(
            (sh.distance(path, self.trunks.geometries[trunks]) > self.radii[trunks]).all(),
            "trunk on approach",
        )

    def hard(self, origin, u, v, run, width):
        # Sample five lines across the proposed route. R4a is a one-metre appearance grid.
        lanes = np.linspace(-0.45, 0.45, 5)[:, None] * width * u
        offsets = np.linspace(0, run, math.ceil(run / 0.1) + 1)[:, None, None] * v
        xy = np.floor(origin + lanes + offsets - self.origin).astype(int)
        hard = self.finish[xy[..., 1], xy[..., 0]] == 4
        return round(float(hard.mean()), 3)


def lowest(rows):
    steps = [p for p in rows if p["id"].endswith("/landing") or "/steps/" in p["id"]]
    step = min(steps, key=lambda p: p["loc"][2] + p["scale"][2])
    require(step["mesh"] == "molding" and step["solid"], "unexpected step geometry")
    u, back = axes(step)[:2, :2]
    return step, step["loc"][:2] + u * step["scale"][0] / 2, u, -back


def stations(run, material):
    """Control grooves in concrete. Keep the brick field continuous."""
    panels = max(1, round(run / 1.25))
    subdivisions = math.ceil(run / panels / 0.37)
    rows = np.linspace(0, run, panels * subdivisions + 1)
    joints = rows[subdivisions:-1:subdivisions] if material == "concrete" else np.array([])
    pos = np.sort(np.r_[rows, joints - 0.007, joints + 0.007])
    return pos, np.isin(pos, joints)


def ribbon(origin, u, v, run, width, material, end, end_z):
    """Follow grade at both margins and midline. Ease out to a slightly wider mouth."""
    pos, cuts = stations(run, material)
    t = np.clip(1 - (run - pos) / min(0.9, run), 0, 1)
    half = width / 2 + 0.065 * t**2 * (3 - 2 * t)
    across = half[:, None] * np.array([-1.0, 0.0, 1.0])
    xy = origin + pos[:, None, None] * v + across[..., None] * u
    # Skew only the final panel to the measured sidewalk edge.
    xy += t[:, None, None] * (end - xy[-1])
    z = np.empty_like(across)
    z[:-1] = np.array(grade(xy[:-1])).reshape(-1, 3)
    z[-1] = end_z
    # A slight reveal along exposed sides sinks to 4 mm at the street.
    z += (0.016 - 0.012 * t - 0.003 * cuts)[:, None]
    xyz = np.dstack((xy, z))
    uv = np.dstack((across, (xy - origin) @ v))
    return np.dstack((xyz, uv)), cuts


def triangles(grid, cuts, material):
    """CCW in ENZ, with metre UVs on the top, the two exposed sides and the lip."""
    faces = []

    def quad(a, b, c, d, tag):
        for tri in ((a, b, c), (a, c, d)):
            faces.append([tag, *np.array(tri).ravel().tolist()])

    def skirt(a, b, horizontal):
        p, q = a.copy(), b.copy()
        for point in (p, q):
            point[3:] = point[horizontal], point[2]
        down = np.array([0, 0, 0.10, 0, 0.10])
        quad(p, p - down, q - down, q, material)

    for i, (a, b) in enumerate(pairwise(grid)):
        tag = "joint" if cuts[i] or cuts[i + 1] else material
        for j in range(2):
            quad(a[j], b[j], b[j + 1], a[j + 1], tag)
        skirt(a[0], b[0], 4)
        skirt(b[-1], a[-1], 4)
    for a, b in pairwise(grid[-1]):
        skirt(a, b, 3)
    return faces


def verify_surface(faces, u, v, ground):
    """Each height difference is planar. Its extrema occur at clipped polygon vertices."""
    xyz = np.array([f[1:] for f in faces]).reshape(-1, 3, 5)[:, :, :3]
    up = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])[:, 2]
    require(up.min() > -1e-9, "reversed path")
    top = xyz[up > 1e-9]
    skin = sh.polygons(top[:, :, :2])
    base, tree = ground
    i, j = tree.query(skin, predicate="intersects")
    overlap = sh.intersection(skin[i], tree.geometries[j])
    require(abs(sh.area(overlap).sum() - sh.area(skin).sum()) < 0.0001, "unsupported path")
    points, k = sh.get_coordinates(overlap, return_index=True)
    cover = heights(top[i[k]], points) - heights(base[j[k]], points)
    require(cover.min() > 0.001 and cover.max() < 0.085, "ground bleed or exposed underside")
    panel = np.array([f[0] != "joint" for f in faces])[up > 1e-9]
    slopes = planes(top[panel])
    return {
        "cover_mm": [round(float(fn(cover) * 1000), 2) for fn in (min, max)],
        "max_running_pct": round(float(abs(slopes @ v).max() * 100), 2),
        "max_cross_pct": round(float(abs(slopes @ u).max() * 100), 2),
    }


def fit(site, rows, route, walks, context):
    row = {"status": "hold", "road": route.get("road")}
    try:
        step, origin, u, v = lowest(rows)
        width = min(step["scale"][0], 1.22)
        tread = step["loc"][2] + step["scale"][2]
        row.update(
            normal=v.tolist(),
            width_m=width,
            toe=[*origin, grade([origin])[0]],
            tread_z_m=tread,
            step=step["id"],
        )
        require(np.linalg.norm(origin - route["toe"]) < 0.002, "step and route disagree")
        require(route.get("mode") == "road" and route.get("destination"), "no road destination")
        delta = route["destination"] - origin
        limit = delta @ v
        require(limit > 0 and limit >= abs(delta @ u), "street behind or beside entrance")
        run = walks.first(origin, v, limit)
        center = origin + run * v
        start = center + 0.60 * v
        (lip, start_z), material = walks.sample(np.array([center + 0.0001 * v, start]))
        row.update(
            end=[*center, lip],
            sidewalk=[*start, start_z],
            run_m=run,
            sidewalk_material=material,
            hard_fraction=context.hard(origin, u, v, run, width),
        )
        require(run >= 0.50, "already close to sidewalk")
        require(row["hard_fraction"] < 0.7, "mostly hard ground in R4a")
        require(not route["obstacles"] and not route["blocking_surfaces"], "blocked R11E route")
        # A miss at the traffic lane beyond the sidewalk says nothing about yard support.
        require(
            all(i * route["pitch_m"] > run + 0.8 for i in route["missing"]),
            "missing R11E ground before sidewalk",
        )
        # Test the whole width of the apron, including the first 0.8 m of sidewalk.
        edge = origin + np.array([-1.0, 0.0, 1.0])[:, None] * (width / 2 + 0.065) * u
        end = edge + np.array([walks.first(x, v, limit) for x in edge])[:, None] * v
        require(np.ptp((end - center) @ v) < 0.5, "abrupt sidewalk turn")
        end_z, _ = walks.sample(end + v * 0.0001)
        apron = sh.Polygon([*end, *(end[::-1] + 0.80 * v)])
        nearby = walks.tree.query(apron, predicate="intersects")
        pavement = sh.union_all(walks.tree.geometries[nearby])
        require(apron.difference(pavement).area < 0.0001, "incomplete sidewalk mouth")
        grid, cuts = ribbon(origin, u, v, run, width, material, end, end_z)
        plan = sh.Polygon([*grid[:, 0, :2], grid[-1, 1, :2], *grid[::-1, -1, :2]])
        require(plan.is_valid, "twisted path")
        nearby = walks.tree.query(plan, predicate="intersects")
        require(
            sh.area(sh.intersection(walks.tree.geometries[nearby], plan)).sum() < 0.0001,
            "path crosses paving",
        )
        context.clear(site, step, plan.union(apron))
        rise = tread - grid[0, :, 2]
        require(rise.min() > 0.04 and rise.max() <= 0.22, "unsupported first rise")
        faces = triangles(grid, cuts, material)
        stats = verify_surface(faces, u, v, terrain())
        spine = grid[:, 1, :3].tolist()
        row.update(
            status="fit",
            reason="",
            material=material,
            centerline=spine,
            tri=faces,
            toe=spine[0],
            end=spine[-1],
            joints=int(cuts.sum()),
            first_rise_m=[float(rise.min()), float(rise.max())],
            slope_pct=round((spine[-1][2] - spine[0][2]) * 100 / run, 2),
            **stats,
        )
        return row, plan
    except ValueError as exc:
        row["reason"] = str(exc)
        return row, None


def pilot_inputs():
    """Read the same frozen entrances and route evidence for both experiments."""
    selected = E / "selected"
    pins = read(
        checked(
            selected / "verified.json",
            "7eb2333aa37e10d12903f82ce16f2abbe0f5f94896d57ccc77d81f3a16817a8b",
        )
    )
    checked(
        ROLLOUT / "R9/kit/transfer.json",
        "9d51e43898055d6ad4041496197c4e7ed567be5d389b82d845c8e597a3c39ea6",
    )
    checked(
        ROLLOUT / "R3/grade/index.json",
        "0843b1b0c7becb2c9cc4f9a1c52bda79b6dd07d155c4cd7aa9551af064c6f393",
    )
    sites, placements = [
        read(checked(selected / name, pins[name])) for name in ("inputs.json", "placements.json")
    ]
    routes = read(
        checked(
            E / "full/routes.json",
            "0bbbd754ea04ec4729874864b5340095e5adcd520edf7ab0aeb4a7ad6011722e",
        )
    )
    grouped = defaultdict(list)
    for p in placements:
        grouped[p["site"]].append(p)
    require(
        sites.keys() == routes.keys() == grouped.keys() and len(sites) == 114, "changed R11E owners"
    )
    return sites, placements, grouped, routes


def screen():
    sites, placements, grouped, routes = pilot_inputs()
    walks, context = Sidewalks.installed(), Context(placements)
    results, plans = {}, {}
    for key, site in sites.items():
        row, plan = fit(site, grouped[key], routes[key], walks, context)
        results[key] = row
        if plan is not None:
            plans[key] = plan
    for key, plan in plans.items():
        if any(plan.intersects(other) for k, other in plans.items() if key != k):
            results[key].update(status="hold", reason="conflicting proposed walks")
            del results[key]["tri"]
    return results


if __name__ == "__main__":
    results = screen()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "paths.json").write_text(json.dumps(results, allow_nan=False, separators=(",", ":")))
    print(Counter(r["reason"] or "fit" for r in results.values()))
