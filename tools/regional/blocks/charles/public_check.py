"""Run with desktop Python to test the transient Charles street and yard group."""

import json
import sys
from functools import cache
from itertools import combinations
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from charles import buildings, public, street, yards
else:
    from . import buildings, public, street, yards

from blocks import street_check as original

np, sh, kit = public.np, public.sh, public.kit
GRID = public.GRID


def require(ok, key):
    if not ok:
        raise ValueError(key)


def points_cm(v):
    return np.array(v) / [100, -100, 100] + [0, 0, 10]


@cache
def buildings_near():
    shapes = buildings.geometry()
    pieces = []
    for row in buildings.placements():
        if row["role"] != "exterior":
            continue
        triangles = np.array(
            [p for group in shapes[row["mesh"]].values() for p, _, _ in group],
            dtype="<f4",
        )
        pieces.append(points_cm(triangles + row["xyz_cm"]))
    raw = np.concatenate(pieces)
    return sh.STRtree(sh.convex_hull(sh.polygons(raw[:, :, :2]))), raw


@cache
def doors():
    return [
        kit.rect(
            np.array(p.origin[:2]),
            np.array([-p.n[1], p.n[0]]),
            np.array(p.n),
            p.w / 2 + 0.25,
            0,
            p.depth + 8.0,
        )
        for _, p in buildings.entrances()
    ]


@cache
def existing():
    blockers = []
    # Blocks01's 200 m trunk filter ends mid-block. Check the full site.
    raw = public.central._checked(
        public.ROLL / "R8i/trunks.bin",
        "7c0e7af0e667edcdf95cf55779d8b0cf3d2c231d6b4c5b3ad735ce5e41c6a6ef",
    )
    stems = np.frombuffer(raw, "<f8").reshape(-1, 6)
    xy = stems[:, :2] / [100, -100]
    site = sh.box(-201, -121, -100, 122)
    for i in np.flatnonzero(sh.contains_xy(site, *(xy @ GRID.T).T)):
        blockers.append((xy[i], 0.5 * max(stems[i, 3:5])))
    require(len(blockers) == 0, "Check retained trees")
    blockers.extend(original.existing())
    for row in kit.layout()["fixtures"]:
        blockers.append((row["xy"] @ GRID, kit.PARTS[row["role"]][2]))
    for _, x, y, *_ in json.loads((public.HERE.parent / "plants.json").read_bytes())[
        "trees"
    ]:
        blockers.append(([x, y] @ GRID, 0.57))
    return blockers


def lane(row):
    key, kind, x, y = row
    xy, along, out = street.frame(key, x, y)
    r = street.PARTS[kind][2]
    return kit.rect(xy, along, out, r + 0.35, -r - 1.2, r)


def check_fixture(row, actors, paving):
    key, kind, x, y = row
    center, _, out = street.frame(key, x, y)
    radius = street.PARTS[kind][2]
    actor = actors["Street_" + key]
    placed = points_cm(actor["xyz_cm"])
    datum = public.surface(center)[0] + kit.LIFT
    require(np.linalg.norm(center - placed[:2]) < 1e-6, "Moved fixture " + key)
    shoe = actors.get("Street_" + key + "_Shoe")
    if shoe:
        z = points_cm(shoe["xyz_cm"])[2]
        angle = np.deg2rad(shoe["rotation"][1])
        c, s = np.cos(angle), np.sin(angle)
        size = np.array(shoe["scale"])
        t = np.arange(48) * np.pi / 24
        rim = np.column_stack([np.cos(t), np.sin(t)]) * 0.187
        q = center + rim * size[:2] @ np.array([[c, -s], [s, c]])
        base = z + (rim @ [-0.052037, 0.166537]) * size[2]
        levels = np.array([public.surface(pt)[0] for pt in q]) + kit.LIFT
        require((base - levels).max() < 0.005 * size[2], "Shoe above grade " + key)
        datum = z + 0.04 * size[2]
    require(-0.021 < placed[2] - datum < 1e-5, "Pedestal height " + key)
    if kind == "sign":
        mount = placed + [0, 0, 2.32]
        require(
            np.linalg.norm(points_cm(actors[actor["id"] + "_Mount"]["xyz_cm"]) - mount)
            < 1e-5,
            "Sign mount " + key,
        )
        face = mount + np.r_[out * 0.052, 0]
        require(
            np.linalg.norm(points_cm(actors[actor["id"] + "_Plate"]["xyz_cm"]) - face)
            < 1e-5,
            "Sign face " + key,
        )
    if kind == "signal":
        arm = placed + [0, 0, 5.95]
        _, along, out = street.frame(key, x, y)

        def at(suffix):
            return points_cm(actors[actor["id"] + suffix]["xyz_cm"])

        require(np.linalg.norm(at("_Arm") - arm) < 1e-5, "Signal arm")
        for i, station in enumerate((4.95, 8.45)):
            head = arm + np.r_[station * out, 0]
            lens = head + np.r_[-0.41 * along, 0.18]
            require(np.linalg.norm(at(f"_Head{i}") - head) < 1e-5, "Signal head")
            require(np.linalg.norm(at(f"_Lens{i}") - lens) < 1e-5, "Signal lens")
    reserved = lane(row)
    require(reserved.difference(paving).area < 1e-4, "Incomplete paved approach " + key)
    for point, extent in existing():
        require(reserved.distance(sh.Point(point)) > extent, "Existing blocker " + key)
    index, raw = buildings_near()
    ids = index.query(reserved, predicate="intersects")
    require(
        not len(ids) or raw[ids, :, 2].min() > datum + 2.15,
        "Sidewalk obstruction " + key,
    )
    foot = sh.Point(center)
    gap = sh.distance(foot, doors()).min() - radius
    require(gap > 0, f"Door approach {key} {gap:.3f}")
    require(
        index.geometries[index.nearest(foot)].distance(foot) > max(radius, 0.32),
        "Building " + key,
    )
    return gap


def height_error(t, labels, lift, upper, name):
    xy = t[:, :, :2]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    require((n[:, 2] > 0).all(), "Winding " + name)
    centers = t.mean(1)
    levels = np.max(
        [
            public.central._heights(public.layers()[lab], centers[:, :2])
            for lab in labels
        ],
        axis=0,
    )
    offsets = centers[:, 2] - levels
    require(
        offsets.min() >= lift - 1.0e-4 and offsets.max() <= upper + 1.0e-4,
        f"Check {name} {offsets.min():.5f}…{offsets.max():.5f}",
    )
    return sh.polygons(xy)


def check_pavement(actors):
    surf = {"paint": [], "paving": [], "aprons": []}
    walks = []
    for a in actors.values():
        mesh = a["mesh"]
        if mesh not in public.geometry():
            asset = public.ROOT / "Content" / (mesh[6:] + ".uasset")
            require(asset.stat().st_size > 1024, "Asset " + mesh)
            continue
        name = a["id"]
        role = a["role"]
        for mat, faces in public.geometry()[mesh].items():
            raw = np.concatenate(list(map(np.array, zip(*faces))), axis=2).astype("<f4")
            require(
                raw.shape == (len(faces), 3, 8) and np.isfinite(raw).all(),
                "Buffer " + name,
            )
            p = raw[:, :, :3]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            require(np.linalg.norm(n, axis=1).min() > 1e-5, "Collapsed " + name)
            t = points_cm(p + a["xyz_cm"])
            if role == "asphalt return":
                span = (t[::2, :2, :2] @ GRID.T)[:, :, 1]
                length = np.abs(span[:, 0] - span[:, 1]).sum()
                require(
                    10.19 < length < 10.21
                    and np.allclose(t[::2, 2] - t[::2, 1], [0, 0, 0.018], atol=0.00001)
                    and abs(n[:, 2]).max() < 0.01,
                    "Charles asphalt edge",
                )
                continue
            if role == "curb apron":
                group = height_error(t, ("Curb", "Gutter"), 0.001, 0.095, name)
                lo, hi = yards.APRONS[name[7:-6]]
                require(
                    abs(sh.area(group).sum() - 0.47 * (hi - lo)) < 0.0001,
                    "Apron " + name,
                )
                surf["aprons"].extend(group)
                continue
            if role in ("crossing", "parking paint", "lane paint"):
                if role == "crossing":
                    labels = ("Road", "Asphalt")
                    items = street.DATA["crossings"][name.split("_")[2]]
                    expected = sum(street.ladder(*item).area for item in items)
                elif role == "lane paint":
                    labels = ("Road", "Asphalt")
                    expected = street.lane_marks().area
                else:
                    labels = ("ground",)
                    key = name[3:-7]
                    marks = yards.markings()[key]
                    expected = marks.area
                    require(
                        (marks - yards.yards()[key]).area < 1e-6,
                        "Stalls outside lot " + key,
                    )
                group = height_error(t, labels, 0.014, 0.014, name)
                require(
                    abs(sh.area(group).sum() - expected) < 0.0002,
                    "Clipped paint " + name,
                )
                surf["paint"].extend(group)
                continue
            labels = (
                ("Road",)
                if role == "road surface"
                else ("ground",)
                if role == "yard"
                else public.WALK
            )
            group = height_error(
                t, labels, kit.LIFT, 0.029 if mat == kit.CURB else kit.LIFT, name
            )
            if role.endswith("walk"):
                walks.extend(group)
            if name == "YD_Paths":
                plan = sh.transform(sh.union_all(group), lambda xy: xy @ GRID.T)
                front = sh.box(-190.38, 58.13, -157.35, 59.53)
                require(
                    (front - plan).buffer(-0.0001).is_empty, "Missing court sidewalk"
                )
                entries = [
                    p
                    for key, p in buildings.entrances()
                    if key == "VGIN:2317339" and (p.n @ GRID.T)[1] < -0.9
                ]
                require(len(entries) == 4, "Check Charles stoops")
                for door in entries:
                    x, y = door.origin[:2] @ GRID.T
                    run = sh.box(x - 0.58, 58.13, x + 0.58, y)
                    require((run - plan).buffer(-0.0001).is_empty, "Court stoop walk")
                require(
                    plan.distance(yards.markings()["F_Charles"]) > 0.15,
                    "Parking blocks Charles walk",
                )
            surf["paving"].extend(group)
    for name, sections in surf.items():
        aggregate = sh.union_all(sections)
        excess = sh.area(sections).sum() - aggregate.area
        require(excess < 0.025, f"Overlapping {name} {excess:.4f} m²")
        a, b = sh.STRtree(sections).query(sections, predicate="overlaps")
        intersections = sh.intersection(
            np.asarray(sections)[a], np.asarray(sections)[b]
        )
        require(
            sh.is_empty(sh.buffer(intersections, -0.0005)).all(),
            "Beyond seam tolerance " + name,
        )
        print(name, len(sections), "triangles,", round(aggregate.area, 2), "m²")
    require(
        not sh.intersects(sh.union_all(surf["aprons"]), sh.union_all(surf["paving"])),
        "Apron overlap",
    )
    # Installed stripes survive in the two Market Square junctions.
    old = sh.union_all(public.footprints("Stripe"))
    added = sh.transform(sh.union_all(surf["paint"]), lambda a: a @ GRID.T)
    require(not old.intersects(added), "Duplicate crossing")
    return sh.union_all(walks)


def check_walks(paving):
    """Continuous finish through the corners. Fixtures are checked separately."""
    walks = sh.transform(paving, lambda xy: xy @ GRID.T)
    for key, span in {
        "FW": (-193, 8, -108, 9.6),
        "GW": (-193, -7.6, -108, -6.1),
        "FC": (-193.48, 8.5, -192.1, 115),
        "GC": (-193.76, -113, -192.42, -7),
        "GP": (-109.95, -113, -108.1, -7),
        "FP": (-108.05, 9, -106.82, 114),
        "GG": (-193, -113, -109, -111.5),
        "FA": (-193, 112.4, -108, 114),
    }.items():
        missing = sh.box(*span) - walks
        require(missing.buffer(-0.0008).is_empty, "Break in pavement " + key)


def main():
    actors = {r["id"]: r for r in public.placements()}
    require(len(actors) == len(public.placements()), "Duplicate placement")
    json.dumps(actors, allow_nan=False)
    paving = check_pavement(actors)
    check_walks(paving)
    rows = street.DATA["fixtures"]
    gaps = [check_fixture(r, actors, paving) for r in rows]
    for a, b in combinations(rows, 2):
        for r, v in ((a, b), (b, a)):
            pos = sh.Point(v[2:] @ GRID)
            require(
                lane(r).distance(pos) > street.PARTS[v[1]][2],
                "Neighbors " + r[0] + " " + v[0],
            )
    stems = json.loads((public.HERE / "plants.json").read_bytes())["trees"]
    for key, x, y, *_ in stems:
        require(
            min(lane(row).distance(sh.Point([x, y] @ GRID)) for row in rows) > 0.57,
            "Tree and fixture lane " + key,
        )
    print(
        len(rows),
        "fixtures,",
        len(actors),
        "placements,",
        len(doors()),
        "door approaches",
    )
    print("Narrowest additional door clearance", round(min(gaps), 3), "m")
    key = "Street_FW_Bin"
    moved = actors[key] | {"xyz_cm": np.array(actors[key]["xyz_cm"]) + [0, 0, 20]}
    try:
        check_fixture(
            next(r for r in rows if r[0] == "FW_Bin"), actors | {key: moved}, paving
        )
    except ValueError as error:
        require(str(error) == "Pedestal height FW_Bin", "Unexpected negative control")
    else:
        raise AssertionError("Suspended bin passed")


if __name__ == "__main__":
    main()
