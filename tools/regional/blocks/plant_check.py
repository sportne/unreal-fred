"""Cross-check the fitted vegetation against the adjoining Blocks01 transfers."""

import json
from collections import Counter
from functools import cache

if __package__:
    from . import plants as p
    from . import street_check as sc
else:
    import plants as p
    import street_check as sc

np, sh, require = p.np, p.sh, p.require


def survey():
    """Dated canopy context. Tall unclassified returns can include roof edges."""
    sources = []
    for file, flight in [("d8_7", None), ("d9_0_play", 2), ("d0_9_play", 3)]:
        a = np.load(p.SAVED / f"phase4c/work/ept_{file}.npy", mmap_mode="r")
        keep = a[(a[:, 0] ** 2 + a[:, 1] ** 2 < 180**2) & (a[:, 3] == 1)]
        if flight:
            keep = keep[keep[:, 4] == flight]
        sources.append(keep[:, :3])
    xyz = np.unique(np.concatenate(sources), axis=0)
    heights = p._heights(np.concatenate(list(p.street.layers().values())), xyz[:, :2])
    # R4 lacks terrain over walks. Compare to the complete R2/R3/3M4 section.
    delta = xyz[:, 2] - heights
    mask = np.isfinite(delta) & (delta > 3.5)
    tops = xyz[mask, :2] @ p.FRAME.T
    counts = Counter()
    for name, u, v, *_ in p.load(p.HERE / "plants.json")["trees"]:
        counts[name[:2]] += int(np.linalg.norm(tops - [u, v], axis=1).min() < 3.5)
    print("Stems near a tall return", dict(counts))
    for v in (60, 90, 96):
        ix = (abs(tops[:, 0] - 93) <= 4) & (abs(tops[:, 1] - v) < 1.5)
        require(ix.any(), "Recheck Sophia slot evidence")
        print(
            "Sophia",
            v,
            "m",
            int(ix.sum()),
            "high returns, peak",
            round(delta[mask][ix].max(), 2),
        )
    # Keep the 2021 labels even where the current ground differs.
    codes = np.load(p.street.ROLL / "R3/codes.npy", mmap_mode="r")
    print(
        "2021 cover at low plant centers",
        Counter(
            int(codes[int(np.floor(-y / 100)) + 4500, int(np.floor(x / 100)) + 6500])
            for r in p.placements()
            if r["role"] == "low planting"
            for x, y, _ in [r["xyz_cm"]]
        ),
    )


def check_buffers(groups):
    for mat, faces in groups.items():
        positions, tex, colors = zip(*faces)
        f = np.array(positions, dtype="<f4")
        n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
        require(
            np.isfinite(np.concatenate((f, tex, colors), axis=2)).all()
            and np.linalg.norm(n, axis=1).min() > 1e-5,
            "Invalid triangle " + mat,
        )
        if mat == p.SOIL:
            require(
                0.16 < np.min(tex) and np.max(tex) < 0.84, "Soil samples brick border"
            )
        if mat in (p.SOIL, p.SOD, p.BRICK):
            require((n[:, 2] < 0).all(), "Reversed ground")


@cache
def buildings():
    meshes = sc.buildings.geometry()
    faces = []
    for row in sc.buildings.placements():
        for group in meshes[row["mesh"]].values():
            pts = np.array([f[0] for f in group]) + row["xyz_cm"]
            faces.extend(pts / [100, -100, 100] + [0, 0, 10])
    return sh.STRtree(p.plan(np.asarray(faces)))


def lane_check(name, center, t, radius):
    out = sc.street.OUT[name[:2]] @ p.FRAME
    # Planting by Amelia and Sophia sits inland of the modeled slab.
    if name[:2] in ("BS", "AA"):
        out = -out
    along = np.array([-out[1], out[0]])
    lane = sc.street.rect(
        center, along, out, radius + 0.33, -radius - 1.25, -radius - 0.05
    )
    walks = np.concatenate(
        [g for label, g in p.street.patch(center, 3) if label in sc.street.WALK]
    )
    cuts = sh.intersection(p.plan(walks), lane)
    require(
        lane.difference(sh.union_all(cuts)).area < 0.00001, name + " unsupported lane"
    )
    require(p.distance(p.buildings(), lane) > 0.01, name + " blocked lane")
    high = p._heights(walks, sh.get_coordinates(cuts))
    limit = max(high[np.isfinite(high)]) + 0.008 + 2.4
    low = t[t[:, :, 2].min(axis=1) <= limit].reshape(-1, 3)
    return sh.MultiPoint(low[:, :2]).convex_hull.distance(lane)


def door_clearance(shape, doors):
    gap = min(d.distance(shape) for d in doors)
    require(gap > 0.05, "Blocked door approach")
    return gap


def garden_approach(bed):
    """Check the full brick route from the Amelia sidewalk to the diamond."""
    route = sh.Polygon(
        p.point(
            [[-35.48, 105.25], [-33.82, 105.25], [-33.82, 114.65], [-35.48, 114.65]]
        )
    )

    def footprints(material):
        faces = np.asarray([tri for tri, _, _ in bed.parts[material]], dtype="<f4")
        return p.plan(faces / [100, -100, 100] + bed.xyz)

    paving = sh.union_all(footprints(p.BRICK))
    require(route.difference(paving).area < 0.0001, "Broken approach through gate")
    rails = sh.distance(route, footprints(p.low.PALETTE)).min()
    retained = min(
        route.distance(sh.Point(xy)) - radius for xy, radius in sc.existing()
    )
    vegetation = []
    for row in bed.rows:
        pitch, yaw, roll = row["rotation"]
        xyz = np.asarray(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
        pose = {
            "xyz_m": xyz,
            "pitch_deg": pitch,
            "yaw_deg": yaw,
            "roll_deg": roll,
            "scale": row["scale"],
        }
        vegetation.append(route.distance(p.project(pose, p.SIZE[row["mesh"]])))
    require(
        rails > 0.04 and retained > 1 and min(vegetation) > 0.20,
        "Obstructed garden gate",
    )
    print(
        f"Garden approach 1.66 m, edge to trunk {retained:.3f}, "
        f"low planting {min(vegetation):.3f}, fence {rails:.3f} m"
    )


def main():
    rows = p.placements()
    json.dumps(rows, allow_nan=False)
    for g in p.geometry().values():
        check_buffers(g)
    indexed = {r["id"]: r for r in rows}
    for r in rows:
        if r["role"] == "flowering crown":
            tree = indexed[r["id"].replace("_flower", "_tree")]
            require(
                all(tree[k] == r[k] for k in ("xyz_cm", "rotation", "scale")),
                "Detached blooms",
            )
    doors = sc.doorways()
    gaps, clearance, lanes, nearest = {}, {}, {}, {}
    beds = [*p.yards(), *p.tree_beds({})]
    for i, bed in enumerate(beds):
        name = bed.name
        if name == "A_Amelia":
            garden_approach(bed)
        gaps[name] = door_clearance(bed.shape, doors)
        require(
            all(bed.shape.disjoint(b.shape) for b in beds[:i]),
            name + " overlaps another bed",
        )
        key = "Plant_" + name + "_tree"
        if key not in indexed:
            continue
        r = indexed[key]
        origin = np.array(r["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
        bloom = "Plant_" + name + "_flower" in indexed
        _, verts, faces = p.model(r["mesh"].endswith("BroadTree"))
        frame = p.basis({"pitch_deg": 0, "yaw_deg": r["rotation"][1], "roll_deg": 0})
        xyz = (verts * [1, -1, 1] * r["scale"]) @ frame + origin
        if bloom:
            flowers = np.asarray(
                [q for tri, _, _ in p.blossoms()[p.low.PALETTE] for q in tri]
            )
            petals = (flowers / 100 * r["scale"]) @ frame + origin
            hull = sh.MultiPoint(np.vstack([xyz, petals])[:, :2]).convex_hull
        else:
            hull = sh.MultiPoint(xyz[:, :2]).convex_hull
        clearance[name] = p.distance(buildings(), hull)
        require(clearance[name] > 0.08, "Crown reaches new facade " + name)
        nearest[name] = min(
            bed.shape.distance(sh.Point(q)) - radius for q, radius in sc.existing()
        )
        require(nearest[name] > 1.0, "Existing fixture or trunk " + name)
        lanes[name] = lane_check(name, origin[:2], xyz[faces], 0.57 if bloom else 0.49)
        require(lanes[name] > 0.01, name + " branches over walking lane")
    for key, measures in [
        ("door", gaps),
        ("exterior", clearance),
        ("walking", lanes),
        ("prior trunks and fixtures", nearest),
    ]:
        print(
            key, min(measures, key=measures.get), round(min(measures.values()), 3), "m"
        )
    # Move a grate to a doorway and a planting strip onto the Sophia slab.
    try:
        door_clearance(doors[0].centroid.buffer(0.49), doors)
    except ValueError as error:
        require("Blocked door" in str(error), "Unexpected access control failure")
    else:
        raise AssertionError("Grate accepted across a door approach")
    try:
        p.Bed("control", sh.box(92.5, 59, 93.0, 60), "test")
    except ValueError as error:
        require("SiteSlab" in str(error), "Unexpected control failure")
    else:
        raise AssertionError("Sophia planting accepted on walkway")
    survey()


if __name__ == "__main__":
    main()
