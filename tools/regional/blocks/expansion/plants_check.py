"""Check downtown planting against the current exterior, public and planting transfers."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import plants as shared
from expansion import public as common
from expansion.plants import GRID, kit, np, require, sh

# isort: split
from blocks.plant_check import check_buffers


def obstacles(buildings, public):
    meshes = buildings.geometry()
    xyz = np.array(
        [
            tri
            for row in buildings.placements()
            for group in meshes[row["mesh"]].values()
            for tri, _, _ in group
        ],
        dtype="<f4",
    ).reshape(-1, 3, 3) / [100, -100, 100]
    require(
        all(r["xyz_cm"] == [0, 0, -1000] for r in buildings.placements()),
        "Changed pivots",
    )
    doors = [
        common.kit.rect(
            np.array(p.origin[:2]),
            np.array([-p.n[1], p.n[0]]),
            np.array(p.n),
            p.w / 2 + 0.25,
            0,
            p.depth + 8,
        )
        for _, p in buildings.entrances()
    ]
    road = np.concatenate(
        [
            tris
            for name, tris in public.layers().items()
            if name in ("Road", "Curb", "Gutter", "Asphalt")
        ]
    )
    # Include untouched C1 and C2 neighbors. In particular a north-facing
    # entrance or porch may belong to the adjoining block's older batch.
    # The two tiny triangular street islands have no new buildings.
    bodies = [xyz]
    if hasattr(public, "retaining_wall"):
        rows, meshes = public.retaining_wall()
        for row in rows:
            for group in meshes[row["mesh"]].values():
                local = np.array([tri for tri, _, _ in group], dtype="<f4")
                bodies.append((local + row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10])
    for tile in ("c1", "c2"):
        path = kit.SAVED / f"phase4c/{tile}/blender/publish/current.json"
        for mesh in kit.load(path)["meshes"]:
            if mesh["kind"].startswith("building"):
                faces = np.array(mesh["faces"])
                # The irregular proxies for each open pavilion are replaced by
                # the published columns and roof, already included in xyz.
                replaced = set()
                for label, ids in (("AE", {2312781, 2312784}), ("AH", {2311975})):
                    if ids <= set(getattr(buildings, "BLOCKS", {}).get(label, ())):
                        replaced.update(f"VGIN:{i}" for i in ids)
                if replaced:
                    keep = np.ones(len(faces), dtype=bool)
                    for part in mesh["objects"]:
                        if part["id"] in replaced:
                            keep[part["start"] : part["start"] + part["count"]] = False
                    faces = faces[keep]
                bodies.append(np.asarray(mesh["vertices"])[faces])
    footprints = kit.plan(np.concatenate(bodies))
    if "L" in getattr(public, "DATA", {}).get("streets", {}):
        from expansion.houses import footprint

        footprints = np.concatenate(
            [footprints, [footprint("VGIN:2317332"), footprint("VGIN:2317334")]]
        )
    return (
        sh.STRtree(footprints),
        sh.STRtree(doors),
        sh.STRtree(kit.plan(road)),
    )


def hull(tris, z):
    low = tris[tris[:, :, 2].min(1) < z]
    return sh.convex_hull(sh.multipoints(low[:, :, :2].reshape(-1, 2)))


def check_stone_clearances(plants):
    """Reject duplicate markers and conflicts at the gates and both tree types."""
    spec = next(bed for bed in plants.lawns() if bed[0] == "MCemetery")
    stone = plants.data["stones"][0]
    for bad, reason in [
        ([stone, stone], "Stone overlap"),
        ([[-243.7, -107.1, 0]], "Stone blocks gate"),
        ([[-213.9, -63.7, 2]], "Stone blocks gate"),
        ([[-230.99, -85.19, 3]], "Stone at retained trunk"),
        ([[*plants.data["trees"][0][1:3], 4]], "Stone at new trunk"),
    ]:
        sample = type(plants)(
            plants.public, plants.data | {"stones": bad}, plants.exclusions
        )
        try:
            sample.lawn(*spec)
        except ValueError as exc:
            if str(exc).startswith(reason):
                continue
            raise
        raise ValueError("Missing clearance check: " + reason)
    print(len(plants.data["stones"]), "markers, five placement conflicts rejected")


def check(buildings, public, plants, street=None, yards=None):
    street = street or public
    yards = yards or public
    rows, shapes = plants.build()
    if "stones" in plants.data:
        check_stone_clearances(plants)
    json.dumps(rows, allow_nan=False)
    print(Counter(r["role"] for r in rows))
    print(
        Counter(r["mesh"].split("_")[-1] for r in rows if r["role"] == "low planting")
    )
    for body in shapes.values():
        check_buffers(body)
    print(
        sum(len(v) for body in shapes.values() for v in body.values()), "new triangles"
    )
    walls, doors, road = obstacles(buildings, public)
    center = getattr(public, "DATA", {}).get("rail_clearance")
    track = sh.LineString(np.array(center) @ GRID) if center else None
    fixtures = sh.MultiPoint([[x, y] @ GRID for _, _, x, y in street.DATA["fixtures"]])
    original = np.fromfile(common.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    old = original[:, :2] / [100, -100]
    retained = old[sh.contains_xy(public.district(), *old.T)]
    centers = sh.MultiPoint(old[sh.contains_xy(public.district().buffer(20), *old.T)])
    print("Retained", len(retained), (retained[:64] @ GRID.T).round(2).tolist())
    clearances = {}

    def gap(name, kind, distance, minimum):
        require(distance > minimum, f"{name} {kind} {distance:.3f}")
        clearances[kind] = min(clearances.get(kind, (np.inf, "")), (distance, name))

    beds = {name: area for name, area, *_ in plants.lawns()}
    lawn = sh.union_all(list(beds.values()))
    walks = sh.union_all(list(street.walks().values()))
    hard = sh.union_all([walks, *yards.yards().values(), *yards.markings().values()])
    trunks = retained @ GRID.T
    if plants.data.get("garden_depth") or plants.data.get("managed"):
        # Woodland trunks remain on the original ground. Test all stems
        # against paving, and still require turf inside managed gardens.
        require(not sh.intersects_xy(hard, *trunks.T).any(), "Paving on retained trunk")
        trunks = trunks[sh.intersects_xy(plants.clearing, *trunks.T)]
    require(sh.contains_xy(lawn, *trunks.T).all(), "Retained trunk off lawn")
    print(round(lawn.area, 2), "square metres of lawn")
    require(
        abs(sum(spec[1].area for spec in plants.lawns()) - lawn.area) < 1e-6,
        "Overlapping lawns",
    )
    stems = sh.MultiPoint([[x, y] @ GRID for _, x, y, *_ in plants.data["trees"]])
    require(lawn.intersection(hard).area < 1e-6, "Grass on paving")
    for spec in plants.lawns():
        bed = plants.lawn(*spec)
        gap(bed.name, "lawn to wall", kit.distance(walls, bed.shape), 0.04)
        surfaces = {
            k: np.asarray([v for v, _, _ in faces], dtype="<f4") / [100, -100, 100]
            + bed.xyz
            for k, faces in bed.parts.items()
        }
        for row in bed.rows:
            pitch, yaw, roll = row["rotation"]
            pos = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
            frame = kit.basis({"pitch_deg": pitch, "yaw_deg": yaw, "roll_deg": roll})
            feet = (kit.feet(row["mesh"]) * row["scale"]) @ frame + pos
            surface = kit.SOD if row["mesh"] == shared.low.HEDGE else kit.SOIL
            depth = kit._heights(surfaces[surface], feet[:, :2]) - feet[:, 2]
            require(((depth > 0) & (depth < 0.05)).all(), row["id"] + " root fit")
            plant = kit.project(
                {
                    "xyz_m": pos,
                    "scale": row["scale"],
                    "pitch_deg": pitch,
                    "yaw_deg": yaw,
                    "roll_deg": roll,
                },
                kit.SIZE[row["mesh"]],
            )
            if track is not None:
                gap(row["id"], "foliage to railway", plant.distance(track), 10.5)
            if len(doors.geometries):
                gap(
                    row["id"],
                    "plant to door approach",
                    kit.distance(doors, plant),
                    0.05,
                )
            if not stems.is_empty:
                gap(row["id"], "plant to new trunk", plant.distance(stems), 0.73)
            if not centers.is_empty:
                gap(row["id"], "plant to retained trunk", plant.distance(centers), 0.6)

    crowns = []
    for entry in plants.data["trees"]:
        name, u, v, _angle, sx, sy, sz, habit = entry
        bed = plants.tree(entry, {})
        _, raw, faces = shared.model(habit)
        row = bed.rows[0]
        frame = kit.basis(
            {"yaw_deg": row["rotation"][1], "pitch_deg": 0, "roll_deg": 0}
        )
        base = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
        xyz = (raw * [sx, -sy, sz]) @ frame + base
        soil = (
            np.asarray([v for v, _, _ in bed.parts[kit.SOIL]], dtype="<f4")
            / [100, -100, 100]
            + bed.xyz
        )
        roots = xyz[raw[:, 2] < -0.055]
        depth = kit._heights(soil, roots[:, :2]) - roots[:, 2]
        bank = (
            plants.data["lawns"].get(name.rstrip("0123456789"), {}).get("bank", False)
        )
        require(
            ((depth > 0) & (depth < (0.42 if bank else 0.17))).all(),
            name + " tree root fit",
        )
        tris = xyz[faces]
        if len(bed.rows) == 2:
            petals = np.array(
                [tri for tri, _, _ in shared.flowers(habit)[kit.low.PALETTE]]
            )
            tris = np.vstack([tris, (petals / 100 * row["scale"]) @ frame + base])
        crown = hull(tris, np.inf)
        if track is not None:
            gap(name, "crown to railway", crown.distance(track), 10.5)
        gap(name, "crown to building", kit.distance(walls, crown), 0.15)
        if not fixtures.is_empty:
            gap(name, "crown to fixture center", fixtures.distance(crown), 0.35)
        if not centers.is_empty:
            gap(name, "crown to retained trunk", centers.distance(crown), 2.4)
        if len(doors.geometries):
            gap(name, "well to door approach", kit.distance(doors, bed.shape), 0.05)
        gap(
            name,
            "low branches to road",
            kit.distance(road, hull(tris, bed.xyz[2] + 4.90)),
            0.09,
        )
        for other in crowns:
            gap(name, "crown to crown", crown.distance(other), 0.2)
        crowns.append(crown)
        group = name.rstrip("0123456789")
        if group not in beds:
            opening = sh.Point(u, v).buffer(0.49)
            require(
                opening.within(walks),
                name + " outside paved walk",
            )
            # Sidewalk tree IDs append a number directly to the street face.
            xy, along, out = street.frame(group, u, v)
            strip = common.kit.rect(xy, along, out, 0.82, -1.74, -0.54)
            require(
                sh.transform(strip, lambda xy: xy @ GRID.T).within(walks),
                name + " obstructed walk",
            )
            gap(name, "walking strip to building", kit.distance(walls, strip), 0.01)
            walk = np.concatenate(
                [v for label, v in public.patch(xy, 2.2) if label in public.WALK]
            )
            cuts = sh.intersection(kit.plan(walk), strip)
            require(
                strip.difference(sh.union_all(cuts)).area < 1e-5, name + " off walk"
            )
            heights = kit._heights(walk, sh.get_coordinates(cuts))
            top = np.nanmax(heights) + common.kit.LIFT + 2.40
            gap(
                name,
                "walking strip to low branches",
                hull(tris, top).distance(strip),
                0.025,
            )
        else:
            require(
                beds[group].contains(sh.Point(u, v).buffer(0.73)),
                name + " outside lawn",
            )

    for label, (distance, name) in clearances.items():
        print(label, name, round(distance, 3), "m")


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["H"]):
        from expansion import buildings, street, yards

        check(buildings, common, shared.group, street, yards)
    elif (
        len(sys.argv) == 2
        and len(sys.argv[1]) in (1, 2)
        and sys.argv[1].isascii()
        and sys.argv[1].isalpha()
        and sys.argv[1].isupper()
        and Path(__file__).with_name(sys.argv[1].lower() + "plants.py").is_file()
    ):
        from importlib import import_module

        prefix = "expansion." + sys.argv[1].lower()
        check(
            import_module(prefix + "fronts"),
            import_module(prefix + "public"),
            import_module(prefix + "plants").group,
        )
    else:
        raise SystemExit("Choose one expansion block code, such as H or AA")
