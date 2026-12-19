"""Offline Stage 2 estimates. All distances and input coordinates are in metres."""

import argparse
import json
import math
from pathlib import Path
import random
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Saved/research/lidar/packages"))
import numpy as np
import shapely as sh
from shapely.ops import nearest_points


class Index:
    def __init__(self, objects):
        self.keys = list(objects)
        self.tree = sh.STRtree(list(objects.values()))

    def near(self, shell, radius):
        indices = self.tree.query(shell, predicate="dwithin", distance=radius)
        return {self.keys[i]: self.tree.geometries[i] for i in indices}


def strip(point, tangent, delta):
    a, b = point - 0.65 * tangent, point + 0.65 * tangent
    return sh.Polygon([a, b, b + delta, a + delta])


def entrance(row, neighbors, roads):
    v = np.asarray(row["footprint"], dtype=float)
    shell = sh.Polygon(v)
    options, yards, suppress = [], [], []
    obstacles = [shell, *neighbors.values()]
    for i, (a, b) in enumerate(zip(v, np.roll(v, -1, axis=0))):
        length = float(np.linalg.norm(b - a))
        if length < 2:
            suppress.append(i)
            continue
        t = (b - a) / length
        n = np.array([t[1], -t[0]])
        if not shell.exterior.is_ccw:
            n *= -1
        offset = n * 3.000001
        zone = sh.Polygon([a, b, b + offset, a + offset])
        if any(zone.intersection(g).area > 1e-9 for g in obstacles):
            suppress.append(i)
            continue
        if min(p[2] for p in row["eaves"][i]) - row["ground"] < 2.85:
            continue
        bays = max(1, round(length / 2.85))
        door = a + (b - a) * ((bays // 2 + 0.5) / bays)
        wall = sh.LineString([a, b])
        yard = sh.Polygon([a, b, b + 40 * n, a + 40 * n])
        depth = min(
            (
                wall.distance(piece)
                for g in obstacles
                if (piece := yard.intersection(g)).area > 1e-9
            ),
            default=40,
        )
        yards.append((-depth, -length, i, door.tolist()))
        for (rid, name), road in roads.items():
            for point in (door, (a + b) / 2):
                dest = np.array(nearest_points(sh.Point(point), road)[1].coords[0][:2])
                delta = dest - point
                distance = float(np.linalg.norm(delta))
                if not 0 < distance <= 50 or delta @ n < 0.85 * distance:
                    break
                approach = strip(point, t, delta)
                if approach.intersection(shell).area > 1e-7 or any(
                    approach.intersects(g) for g in neighbors.values()
                ):
                    break
                if point is door:
                    path = (
                        distance,
                        i,
                        str(rid),
                        str(name),
                        door.tolist(),
                        dest.tolist(),
                    )
            else:
                options.append(path)
    if options:
        dist, front, rid, name, door, dest = min(options)
        access = dict(
            mode="road", road=name, road_id=rid, distance=dist, destination=dest
        )
    elif yards:
        negative_depth, _, front, door = min(yards)
        access = dict(
            mode="yard", depth=-negative_depth, warning="Street route unverified"
        )
    else:
        raise ValueError("no clear entrance edge with sufficient height")
    return dict(front=front, suppress=suppress, access=dict(**access, door=door))


STYLES = ("sash", "cottage", "workshop")
WALLS = {"sash": (20, 50, 30), "cottage": (75, 15, 10), "workshop": (10, 65, 25)}
ROOFS = {"sash": (20, 20, 60), "cottage": (65, 20, 15), "workshop": (20, 75, 5)}


def prior(g):
    rect = g.minimum_rotated_rectangle
    if rect.area <= 0:
        return (45, 30, 25)
    p = list(rect.exterior.coords)
    sides = [math.dist(a, b) for a, b in zip(p, p[1:])]
    aspect = max(sides) / min(sides)
    if g.area > 300:
        return (30, 5, 65)
    if g.area < 115 and aspect < 2.5:
        return (25, 65, 10)
    return (65, 10, 25) if aspect >= 2 else (45, 30, 25)


def roof_options(roof):
    a, b, c = np.asarray(roof).transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    if np.any(np.abs(normals[:, 2]) < 1e-9):
        raise ValueError("vertical or degenerate roof")
    grades = np.linalg.norm(normals[:, :2], axis=1) / np.abs(normals[:, 2])
    low, high = float(min(grades)), float(max(grades))
    if high < 0.08 - 1e-6:
        return ["Membrane"]
    if low < 0.08 - 1e-6 or high > 1 + 1e-6:
        raise ValueError("mixed or untested roof slopes")
    return ["Zinc", "Steel", "Slate"] if low >= 0.33 - 1e-6 else ["Zinc", "Steel"]


def choices(row, neighbors, seed):
    shell = sh.Polygon(row["footprint"])
    nearby = sorted(
        (g.distance(shell), k) for k, g in neighbors.items() if g.distance(shell) <= 35
    )[:6]
    samples = {k: prior(neighbors[k]) for gap, k in nearby}
    eligible = roof_options(row["roof"])
    base = (40, 15, 45) if eligible == ["Membrane"] else (45, 40, 15)
    local = base
    if samples:
        local = np.average(
            list(samples.values()), axis=0, weights=[1 / (5 + gap) for gap, k in nearby]
        )
    style_weights = 0.6 * np.array(base) + 0.4 * np.array(local)
    draws = {}

    def pick(key, keys, weights):
        weights = np.array(weights[: len(keys)], dtype=float)
        weights /= sum(weights)
        roll = random.Random(f"{seed}/{row['id']}/{key}").random()
        draws[key] = dict(weights=dict(zip(keys, weights.tolist())), roll=roll)
        return keys[np.searchsorted(weights.cumsum(), roll, side="right")]

    def material(table, style):
        estimated = np.average(list(table.values()), axis=0, weights=local)
        return 0.75 * np.array(table[style]) + 0.25 * estimated

    style = pick("style", STYLES, style_weights)
    finish = pick("finish", ["Blue", "Clay", "Plum"], material(WALLS, style))
    roof_finish = pick("roof_finish", eligible, material(ROOFS, style))
    return dict(
        style=style,
        finish=finish,
        roof_finish=roof_finish,
        draws=draws,
        baseline=dict(zip(STYLES, base)),
        neighbor_estimates=samples,
    )


def recover(region, key, shell, walls, streets, seed, reason):
    tri, single = region.seeds[key]
    meta = region.info[key]
    top = meta["seed_top"]
    common = dict(id=key, context=meta, ground=meta["ground"], seed_triangles=tri.tolist())
    try:
        if meta["zone"] == "far":
            raise ValueError("distant scenery")
        if not single or shell.interiors or shell.minimum_clearance < .6:
            raise ValueError("complex outline")
        roof = tri[(tri[:, :, 2] == top).all(axis=1)]
        if not len(roof) or abs(sh.area(sh.polygons(roof[:, :, :2])).sum() - shell.area) > 1e-5:
            raise ValueError("incomplete cap")
        v = list(shell.exterior.coords)[:-1]
        eaves = [[[*a, top], [*b, top]] for a, b in zip(v, v[1:] + v[:1])]
        row = dict(**common, footprint=v, roof=roof.tolist(), eaves=eaves,
                   model="flat", pitch=0., lidar=None)
        near = walls.near(shell, 52)
        near.pop(key, None)
        placement = entrance(row, near, streets.near(shell, 51))
        return dict(**row, **placement, **choices(row, near, seed),
                    tier="simplified", reason=reason)
    except ValueError as exc:
        rng = random.Random(f"{seed}/{key}/minimum")
        style = rng.choice(STYLES)
        finish = rng.choices(["Blue", "Clay", "Plum"], WALLS[style])[0]
        return dict(**common, tier="minimum", reason=f"{reason} / {exc}",
                    style=style, finish=finish, roof_finish="Membrane")


def generate(region, buildings, roads, ids, seed, fallback=False):
    walls, streets = Index(buildings), Index(roads)
    rows, skipped = [], {}
    for key in sorted(set(ids)):
        if key not in buildings:
            skipped[key] = "unknown or excluded footprint"
            continue
        try:
            row = region.fit(key)
            shell = buildings[key]
            near = walls.near(shell, 52)
            near.pop(key, None)
            placement = entrance(row, near, streets.near(shell, 51))
            rows.append(
                dict(
                    **row,
                    **placement,
                    **choices(row, near, seed),
                    context=region.info[key],
                )
            )
            if fallback:
                rows[-1].update(tier="full", reason="accepted survey fit")
        except ValueError as exc:
            if fallback and key in region.seeds:
                rows.append(recover(region, key, buildings[key], walls, streets, seed, str(exc)))
            else:
                skipped[key] = str(exc)
    return dict(seed=seed, buildings=rows, skipped=skipped)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--run", required=True)
    parser.add_argument("--seed", type=int, default=215054902046642)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--ids", nargs="+")
    scope.add_argument(
        "--bbox", nargs=4, type=float, metavar=("WEST", "SOUTH", "EAST", "NORTH")
    )
    scope.add_argument("--regional", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--fallback", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]*", args.run):
        parser.error("use a simple run name")
    if args.limit is not None and args.limit < 1:
        parser.error("limit must be positive")
    if not (args.regional or args.ids or args.bbox or args.limit):
        parser.error("choose --ids, --bbox, --limit or explicit --regional")
    if args.bbox:
        w, s, e, n = args.bbox
        if not all(map(math.isfinite, args.bbox)) or w >= e or s >= n:
            parser.error("expected finite, increasing bbox bounds")
    out = ROOT / "Saved/phase4b/procedural" / args.run
    if out.exists():
        parser.error("run already exists")
    import region

    buildings, roads = region.load(ROOT)
    ids = args.ids or buildings
    if args.bbox:
        area = sh.box(*args.bbox)
        ids = [k for k, g in buildings.items() if area.intersects(g)]
    ids = sorted(set(ids))[: args.limit]
    result = generate(region, buildings, roads, ids, args.seed, args.fallback)
    result["arguments"] = vars(args)
    data = json.dumps(result, indent=None if args.fallback else 2, allow_nan=False)
    out.mkdir(parents=True)
    (out / "plan.json").write_text(data, encoding="utf-8")
    (out / "skipped.json").write_text(
        json.dumps(result["skipped"], indent=2), encoding="utf-8"
    )
    print(out, len(result["buildings"]), "planned,", len(result["skipped"]), "skipped")


if __name__ == "__main__":
    main()
