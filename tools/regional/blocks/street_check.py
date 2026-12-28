"""Offline fit checks for the three-block fixture trial. Run with python -B."""

import json
from functools import cache
from itertools import combinations
from math import dist

if __package__:
    from . import buildings, street
    from .street_ground import ROLL, ROOT, _checked, patch, surface
else:
    import buildings
    import street
    from street_ground import ROLL, ROOT, _checked, patch, surface

np, sh = street.np, street.sh


def require(ok, message):
    if not ok:
        raise ValueError(message)


@cache
def existing():
    fixtures = json.loads((ROOT / "tools/phase4a/character.json").read_bytes())
    out = []
    for row in fixtures["placements"]:
        for prefix in ("proxy", "proxy2"):
            if prefix in row:
                uv = row.get(prefix + "_position", row["position"])[:2]
                out.append((-np.asarray(uv) @ street.GRID, row[prefix][0]))
    require(len(out) == 71, "Check 4A blockers")
    # Crown correction moves only overhead blades and fittings.
    raw = _checked(
        ROLL / "R8i/trunks.bin",
        "7c0e7af0e667edcdf95cf55779d8b0cf3d2c231d6b4c5b3ad735ce5e41c6a6ef",
    )
    trunks = np.frombuffer(raw, "<f8").reshape(-1, 6)
    for t in trunks[np.linalg.norm(trunks[:, :2], axis=1) < 20000]:
        out.append((t[:2] / [100, -100], 0.5 * max(t[3:5])))
    return out


@cache
def envelopes():
    bodies = buildings.geometry()
    raw = np.concatenate(
        [
            (
                np.array(
                    [tri for slot in bodies[r["mesh"]].values() for tri, _, _ in slot]
                )
                + r["xyz_cm"]
            )
            / [100, -100, 100]
            + [0, 0, 10]
            for r in buildings.placements()
        ]
    )
    # Keep edge-on walls as lines. Preserve overhangs for tall fixture checks.
    return sh.STRtree(sh.convex_hull(sh.polygons(raw[:, :, :2]))), raw


@cache
def doorways():
    # Reserve a direct path to the curb in front of each identified entrance.
    return [
        street.rect(
            np.array(p.origin[:2]),
            np.array([-p.n[1], p.n[0]]),
            np.asarray(p.n),
            p.w / 2 + 0.25,
            0,
            p.depth + 6.0,
        )
        for _, p in buildings.entrances()
    ]


def walk(row, xy, along, out, radius):
    """Continuous terrain or paving under and behind the fixture."""
    # Each individual check also includes 0.35 m before and after the post.
    approach = street.rect(xy, along, out, radius + 0.35, -radius - 1.2, radius)
    triangles = [tri for label, tri in patch(xy, 2.0) if label in street.WALK]
    support = sh.union_all(sh.polygons(np.concatenate(triangles)[:, :, :2]))
    require(approach.difference(support).area < 1e-5, "Walk or road edge " + row["id"])
    return approach


def check(row, placed):
    key = row["id"]
    xy, along, out = street.frame(row)
    role = row["role"]
    radius = street.PARTS[role][2]
    pos = np.array(placed["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
    pivot = xy - 0.445 * along if role == "rack" else xy
    require(dist(pivot, pos[:2]) < 0.0001, "Moved " + key)
    z, mat = surface(xy)
    datum = z + street.lift(street.layout(), row, mat)
    if row.get("shoe"):
        datum += 0.040 * 1.20 * 0.1525 / np.hypot(-0.052037, 0.166537)
    require(-0.022 <= pos[2] - datum <= 0.0001 and mat in street.WALK, "Grade " + key)
    lane = walk(row, xy, along, out, radius)
    for point, other in existing():
        require(
            lane.distance(sh.Point(point)) > other, "Existing fixture or tree " + key
        )
    gap = min(d.distance(sh.Point(xy)) for d in doorways()) - radius
    require(gap > 0, f"Door approach {key} {gap:.2f}")
    tree, raw = envelopes()
    occupied = sh.Point(xy).buffer(max(radius, 0.31))
    require(not len(tree.query(occupied, predicate="intersects")), "Building " + key)
    hits = tree.query(lane, predicate="intersects")
    require(
        not len(hits) or raw[hits, :, 2].min() > z + 2.15, "Walk obstruction " + key
    )
    return lane, gap


def apron(mesh, t, polygons):
    key = mesh.split("SM_Apron_")[1]
    _, lo, hi = street.layout()["aprons"][key]
    probes = np.vstack(
        [t.mean(1), t.reshape(-1, 3), ((t + np.roll(t, 1, axis=1)) / 2).reshape(-1, 3)]
    )
    heights = np.max(
        [
            street._heights(street.layers()[label], probes[:, :2])
            for label in ("Curb", "Gutter")
        ],
        axis=0,
    )
    relief = probes[:, 2] - heights
    require(0.001 < relief.min() and 0.075 < relief.max() < 0.093, "Apron bevel " + key)
    strip = sh.union_all(polygons)
    require(abs(strip.area - 0.47 * (hi - lo)) < 0.0001, "Apron coverage " + key)
    for label in ("Asphalt", "SiteSlab"):
        nearby = dict(patch([94.0, (lo + hi) / 2] @ street.GRID, 5.0))
        adjacent = sh.polygons(nearby[label][:, :, :2])
        require(not sh.intersects(adjacent, strip).any(), "Apron over " + label)
    if key in ("CS_Brick", "CS_White"):
        index = 1091 if key == "CS_Brick" else 1481
        panel = buildings.plane(buildings.sources()["VGIN:2317350"][1], index)
        mid, width, *_ = buildings.REAR[index][1][0]
        for sign in (-1.0, 1.0):
            y = (panel.pt(mid + sign * width / 2.0, 0, 0)[:2] @ street.GRID.T)[1]
            require(lo + 0.5 <= y <= hi - 0.5, "Check garage approach " + key)


def paving(rows, indexed):
    walks, roads, aprons = [], [], []
    for mesh, slots in street.geometry().items():
        origin = next(a["xyz_cm"] for a in indexed.values() if a["mesh"] == mesh)
        for mat, triangles in slots.items():
            require(
                mat
                in (
                    street.BRICK,
                    street.CONCRETE,
                    street.STRIPE,
                    street.ASPHALT,
                    street.CURB,
                ),
                "Surface material",
            )
            t = (np.array([v[0] for v in triangles], dtype="<f4") + origin) / [
                100,
                -100,
                100,
            ] + [0, 0, 10]
            normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            require((normals[:, 2] > 0).all(), "Reversed pavement")
            polygons = sh.polygons(t[:, :, :2])
            if "SM_Apron_" in mesh:
                apron(mesh, t, polygons)
                aprons.extend(polygons)
                continue
            walk = mat in (street.BRICK, street.CONCRETE)
            (walks if walk else roads).extend(polygons)
            # Compare emitted face centers to the original top surfaces.
            probes = t.mean(1)
            labels = street.WALK_TOPS if walk else {"Road"}
            if mat == street.STRIPE:
                labels = {"Road", "Asphalt"}
                require(
                    abs(sum(sh.area(polygons)) - 12 * 0.4 * 2.2) < 0.0001,
                    "Incomplete crossing",
                )
            heights = np.max(
                [
                    street._heights(street.layers()[label], probes[:, :2])
                    for label in labels
                ],
                axis=0,
            )
            offset = probes[:, 2] - heights - street.LIFT
            max_lift = 0.021 if mat == street.CURB else 0.0
            require(
                offset.min() > -0.0001 and offset.max() < max_lift + 0.0001,
                f"Check overlay grade {mesh} {mat} {offset.min()} {offset.max()}",
            )
    plan, asphalt = sh.union_all(walks), sh.union_all(roads)
    require(
        not sh.intersects(sh.union_all(aprons), plan.union(asphalt)), "Apron overlap"
    )
    paint = sh.polygons(street.layers()["Stripe"][:, :, :2])
    require(not sh.intersects(paint, asphalt).any(), "Paint covered")
    for name, faces, area in (("walks", walks, plan), ("roads", roads, asphalt)):
        excess = sum(sh.area(faces)) - area.area
        require(excess < 0.005, f"Overlapping {name} {excess}")
        pairs = sh.STRtree(faces).query(faces, predicate="overlaps")
        a, b = np.asarray(faces)[pairs]
        require(
            sh.is_empty(sh.buffer(sh.intersection(a, b), -0.0005)).all(),
            f"Overlap beyond seam rounding in {name}",
        )
    join = plan.intersection(asphalt)
    require(
        join.area < 0.025 and join.buffer(-0.0005).is_empty,
        f"Check pavement join {join.area}",
    )
    for xy in (
        (-30, 10),
        (10, -50),
        (-5.95, 113.25),
        (8, 113.7),
        (-94.5, 112),
        (-89.55, 49.35),
    ):
        require(plan.contains(sh.Point(xy @ street.GRID)), f"Walk gap {xy}")
    for xy in (
        (0, 30),
        (0, 90),
        (-100, 40),
        (-100, 90),
        (30, 0),
        (80, 0),
        (30, -120),
        (80, -120),
    ):
        require(asphalt.contains(sh.Point(xy @ street.GRID)), f"Road gap {xy}")
    for y in (56.0, 91.0):
        drive = street.rect([93, y] @ street.GRID, *street.GRID, 4.0, -2.5, 2.5)
        require(not plan.intersects(drive), "Check Sophia parking access")
    for r in rows:
        xy, _, _ = street.frame(r)
        lift = street.lift(street.layout(), r, surface(xy)[1])
        require(plan.contains(sh.Point(xy)) == bool(lift), "Pavement foot " + r["id"])
    print(
        len(walks) + len(roads) + len(aprons),
        "paving triangles,",
        round(plan.area, 1),
        "walk m²,",
        round(asphalt.area, 1),
        "road m²,",
        round(sum(sh.area(aprons)), 1),
        "apron m²",
    )


def signal(row, indexed):
    key = "Street_" + row["id"]
    mast = np.array(indexed[key]["xyz_cm"])
    arm = np.array(indexed[key + "_Arm"]["xyz_cm"])
    require(dist(arm, mast + [0, 0, 595]) < 0.001, "Arm joint " + key)
    _, along, out = street.frame(row)

    def facing(actor):
        angle = np.deg2rad(actor["rotation"][1])
        return [-np.sin(angle), -np.cos(angle)]

    require(dist(facing(indexed[key + "_Arm"]), out) < 0.0001, "Arm faces away " + key)
    for i in range(2):
        body = indexed[f"{key}_Head{i}"]
        head = np.array(body["xyz_cm"])
        delta = (head - arm) / [100, -100, 100]
        require(
            0 < delta[:2] @ out < 10.4
            and abs(delta[:2] @ along) < 0.001
            and abs(delta[2]) < 0.001,
            "Head or arm direction " + key,
        )
        z, mat = surface(head[:2] / [100, -100])
        require(
            mat in ("Road", "Asphalt") and head[2] / 100 + 10 - z > 5.5,
            "Signal over road " + key,
        )
        lens = indexed[f"{key}_Lens{i}"]
        require(
            dist(facing(body), -along) < 0.0001
            and body["rotation"] == lens["rotation"],
            "Lens orientation " + key,
        )
        dz = 18 if lens["mesh"].endswith("Red") else -58
        target = head + np.r_[-41 * along[0], 41 * along[1], dz]
        require(dist(lens["xyz_cm"], target) < 0.001, "Lens contact " + key)


def special_seats(row, indexed):
    key = "Street_" + row["id"]
    xy, along, out = street.frame(row)
    actor = indexed[key]
    z = actor["xyz_cm"][2] / 100 + 10
    if row.get("shoe"):
        shoe = indexed[key + "_Shoe"]
        angle = np.deg2rad(shoe["rotation"][1])
        c, s = np.cos(angle), np.sin(angle)
        scale = np.asarray(shoe["scale"])
        z0 = shoe["xyz_cm"][2] / 100 + 10
        require(abs(z0 + 0.041 * scale[2] - z) < 0.002, "Floating shoe")
        for t in np.arange(48) * np.pi / 24:
            p = np.array([np.cos(t), np.sin(t)]) * 0.187
            q = xy + p * scale[:2] @ np.array([[c, -s], [s, c]])
            z1 = z0 + (p @ [-0.052037, 0.166537]) * scale[2]
            require(abs(surface(q)[0] + street.LIFT - z1) < 0.001, "Shoe crossfall")
    if row["role"] == "rack":
        for offset, base in ((-0.434, 0.0294), (0.434, 0.0046)):
            h = surface(xy + offset * along)[0] + street.LIFT
            require(z + base - 0.026 < h < z + base + 0.015, "Rack foot")
    if row["role"] == "sign":
        center = np.array(actor["xyz_cm"]) + [0, 0, 232]
        require(dist(center, indexed[key + "_Mount"]["xyz_cm"]) < 0.001, "Sign bracket")
        face = center + np.r_[out * [5.2, -5.2], 0]
        require(dist(face, indexed[key + "_Plate"]["xyz_cm"]) < 0.001, "Sign face")


def main():
    rows = street.layout()["fixtures"]
    actors = street.placements()
    indexed = {a["id"]: a for a in actors}
    require(len(actors) == len(indexed) and rows, "Repeated or missing instances")
    require(set(street.OUT) == {row["id"][:2] for row in rows}, "Incomplete block face")
    for a in actors:
        if a["mesh"] in street.geometry():
            continue
        path = (
            ROLL / "R8i/region/Content" / (a["mesh"].removeprefix("/Game/") + ".uasset")
        )
        require(path.stat().st_size > 1024, "Unstaged asset " + str(path))
    results = [(r, *check(r, indexed["Street_" + r["id"]])) for r in rows]
    plants = json.loads(street.LAYOUT.with_name("plants.json").read_bytes())["trees"]
    for row, lane, _ in results:
        for stem, x, y, *_ in plants:
            require(
                lane.distance(sh.Point([x, y] @ street.GRID)) > 0.28,
                "New tree conflict " + stem + " " + row["id"],
            )
        if row["role"] == "signal":
            signal(row, indexed)
        special_seats(row, indexed)
    paving(rows, indexed)
    for (a, lane_a, _), (b, lane_b, _) in combinations(results, 2):
        for line, other in ((lane_a, b), (lane_b, a)):
            point = sh.Point(other["xy"] @ street.GRID)
            require(
                line.distance(point) > street.PARTS[other["role"]][2],
                "Neighbors " + a["id"] + " " + b["id"],
            )
    print(f"{len(rows)} fixtures, {len(actors)} actors, {len(doorways())} door paths")
    print(f"Nearest door path margin {min(r[2] for r in results):.2f} m")


if __name__ == "__main__":
    main()
