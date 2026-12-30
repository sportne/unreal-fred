"""Run with desktop Python to test the transient Hanover street and yard group."""

import json
import sys
from functools import cache
from itertools import combinations
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from hanover import buildings, public, street, yards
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
    site = sh.box(-108, -249, 105, -120)
    for i in np.flatnonzero(sh.contains_xy(site, *(xy @ GRID.T).T)):
        blockers.append((xy[i], 0.5 * max(stems[i, 3:5])))
    require(len(blockers) == 2, "Check retained trees")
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
    covering, paint, walks, aprons = [], [], [], []
    for a in actors.values():
        mesh = a["mesh"]
        if mesh not in public.geometry():
            asset = public.ROOT / "Content" / (mesh[6:] + ".uasset")
            require(asset.stat().st_size > 1024, "Asset " + mesh)
            continue
        key = a["id"]
        for mat, faces in public.geometry()[mesh].items():
            packed = np.concatenate(list(map(np.array, zip(*faces))), axis=2).astype(
                "<f4"
            )
            require(
                packed.shape == (len(faces), 3, 8) and np.isfinite(packed).all(),
                "Buffer " + key,
            )
            p = packed[:, :, :3]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            require(np.linalg.norm(n, axis=1).min() > 1e-5, "Collapsed " + key)
            t = points_cm(p + a["xyz_cm"])
            role = a["role"]
            if role == "asphalt return":
                require(
                    np.allclose(t[::2, 2] - t[::2, 1], [0.0, 0.0, 0.018], atol=0.00001)
                    and np.allclose(
                        t[1::2, 2] - t[1::2, 0], [0.0, 0.0, 0.018], atol=0.00001
                    )
                    and len(t) == 20
                    and abs(n[:, 2]).max() < 0.01,
                    "Hanover seam return",
                )
                continue
            if role == "threshold return":
                ends = t.reshape(-1, 3)
                uv = ends[:, :2] @ GRID.T
                for side, label in ((-1, "ground"), (1, "SiteGround")):
                    pts = ends[(uv[:, 1] + 132) * side > 0]
                    z = public.central._heights(public.layers()[label], pts[:, :2])
                    require(
                        np.allclose(pts[:, 2], z + kit.LIFT, atol=0.00003),
                        "Threshold edge",
                    )
                group = sh.polygons(t[:, :, :2])
                require(
                    (n[:, 2] < 0).all()
                    and abs(sh.area(group).sum() - street.RETURN.area) < 0.0001,
                    "Threshold span",
                )
                covering.extend(group)
                walks.extend(group)
                continue
            if role == "yard detail":
                shape = sh.union_all(sh.convex_hull(sh.polygons(t[:, :, :2])))
                require(
                    sh.distance(shape, doors()).min() > 1,
                    "Yard near an entrance " + key,
                )
                tree, _ = buildings_near()
                hits = tree.query(shape, predicate="intersects")
                # The white wall bonds into two blind party walls at its piers.
                if key == "YD_E_Wall":
                    bands = sh.intersection(shape, tree.geometries[hits])
                    endpoints = sh.get_coordinates(bands) @ GRID.T
                    require(
                        len(endpoints) > 0
                        and endpoints[:, 1].min() < -160.9
                        and endpoints[:, 1].max() > -154.04
                        and np.all(
                            (endpoints[:, 1] < -160.9) | (endpoints[:, 1] > -154.04)
                        ),
                        "Check wall ends",
                    )
                else:
                    require(not len(hits), "Yard detail touches building " + key)
                continue
            if role == "curb apron":
                group = height_error(t, ("Curb", "Gutter"), 0.001, 0.095, key)
                lo, hi = yards.APRONS[key[7:-6]]
                require(
                    abs(sh.area(group).sum() - 0.47 * (hi - lo)) < 0.0001,
                    "Apron width " + key,
                )
                aprons.extend(group)
                continue
            if role == "crossing":
                group = height_error(t, ("Road", "Asphalt"), 0.014, 0.014, key)
                site = key.split("_")[1]
                expected = sum(
                    street.ladder(*item).area for item in street.DATA["crossings"][site]
                )
                require(
                    abs(sh.area(group).sum() - expected) < 0.0001,
                    "Incomplete zebra " + site,
                )
                paint.extend(group)
                continue
            if role == "parking paint":
                parallel = key == "YD_Hanover"
                lift = 0.006 if parallel else 0.014
                group = height_error(
                    t, ("Asphalt",) if parallel else ("ground",), lift, lift, key
                )
                expected = yards.parallel() if parallel else yards.markings()
                require(
                    abs(sh.area(group).sum() - expected.area) < 0.0001,
                    "Clipped stall " + key,
                )
                paint.extend(group)
                continue
            if role == "road surface":
                labels = ("Road",)
            elif role == "yard":
                labels = ("ground",)
            else:
                labels = public.WALK
            group = height_error(
                t, labels, kit.LIFT, 0.029 if mat == kit.CURB else kit.LIFT, key
            )
            if role.endswith("walk"):
                walks.extend(group)
            covering.extend(group)
    for name, sections in (("paint", paint), ("paving", covering), ("aprons", aprons)):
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
        not sh.intersects(sh.union_all(aprons), sh.union_all(covering)), "Apron overlap"
    )
    return sh.union_all(walks)


def check_entries(actors):
    """Test the emitted surfaces at both George drives and Hanover corners."""

    def plan(key):
        row = actors[key]
        parts = public.geometry()[row["mesh"]]
        vertices = np.asarray(
            [f[0] for slot in parts.values() for f in slot], dtype="<f4"
        )
        xyz = points_cm(vertices + row["xyz_cm"])
        return sh.union_all(sh.polygons(xyz[:, :, :2] @ GRID.T))

    for names, bounds in (
        (
            ("Street_DG_Upper_Walk", "Street_DG_Threshold", "YD_D_Lane"),
            (-55.43, -135, -50.72, -129),
        ),
        (("Street_EG_Walk", "YD_E_Lot"), (59.5, -135, 68.9, -129)),
        (("Street_DG_Upper_Walk", "Street_DG_Threshold"), (-90, -132.17, -67, -131.7)),
        (("YD_D_Forecourt",), (-90.2, -183.5, -85.7, -173.0)),
        (("YD_Hanover_Returns",), (5.2, -249.4, 9.73, -247.34)),
        (("YD_Hanover_Returns",), (-9.55, -249.31, -5.25, -247.2)),
        (("YD_E_Service",), (44.7, -235.65, 61.7, -223)),
    ):
        missing = sh.box(*bounds).difference(sh.union_all([plan(k) for k in names]))
        require(missing.buffer(-0.00005).is_empty, "Bare paving at " + names[0])


def main():
    actors = {r["id"]: r for r in public.placements()}
    require(len(actors) == len(public.placements()), "Duplicate placement")
    json.dumps(actors, allow_nan=False)
    paving = check_pavement(actors)
    check_entries(actors)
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
    require(
        yards.markings().difference(yards.ASPHALT).area < 1e-5,
        "Lot marks outside asphalt",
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
    # Negative control in memory. Keep the cached placements unmodified.
    key = "Street_DC_George"
    moved = actors[key] | {"xyz_cm": np.array(actors[key]["xyz_cm"]) + [0, 0, 20]}
    try:
        check_fixture(
            next(r for r in rows if r[0] == "DC_George"), actors | {key: moved}, paving
        )
    except ValueError as error:
        require(
            str(error) == "Pedestal height DC_George", "Unexpected negative control"
        )
    else:
        raise AssertionError("Suspended lamp passed")


if __name__ == "__main__":
    main()
