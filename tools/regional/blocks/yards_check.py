"""Desktop checks for parking, markings and service paving in the Blocks01 trial."""

if __package__:
    from . import plants, yards
    from . import street_check as sc
else:
    import plants
    import street_check as sc
    import yards

street, require, sh, np = sc.street, sc.require, sc.sh, sc.np


def world(shape):
    return sh.transform(shape, lambda points: points @ street.GRID)


def unpack(row, faces):
    require(row["scale"] == [1, 1, 1] and row["rotation"] == [0, 0, 0], row["id"])
    local = np.asarray([tri for tri, _, _ in faces], dtype="<f4")
    return (local + row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]


def seats(tri, support):
    probes = np.concatenate((tri.reshape(-1, 3), tri.mean(1)))
    gap = probes[:, 2] - street._heights(support, probes[:, :2])
    require(np.all(abs(gap - 0.006) < 0.0001), "Floating or occluded finish")


def layer(key, material, expected, support):
    (row,) = [r for r in yards.placements() if r["id"] == "YD_" + key]
    tri = unpack(row, yards.geometry()[row["mesh"]][material])
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    require(np.all(n[:, 2] > 0), "Reversed " + key)
    seats(tri, support)
    parts = sh.polygons(tri[:, :, :2])
    shape = sh.union_all(parts)
    require(sum(sh.area(parts)) - shape.area < 0.001, "Overlapping " + key)
    require(
        shape.symmetric_difference(world(expected)).area < 0.002, "Incomplete " + key
    )
    print(key, len(parts), "triangles,", round(shape.area, 2), "m²")
    return shape, tri


def clearance(lot):
    tree, raw = sc.envelopes()
    # An overhead coping can project over asphalt. Test the revised walls
    # and all trim within 10 cm of grade, including pipe feet.
    nearby = tree.query(lot, predicate="dwithin", distance=0.6)
    xyz = raw[nearby]
    z = street._heights(street.layers()["ground"], xyz[:, :, :2].reshape(-1, 2))
    low = nearby[(xyz[:, :, 2] - z.reshape(-1, 3)).min(1) < 0.1]
    gap = min(
        plants.distance(plants.buildings(), lot),
        sh.distance(tree.geometries[low], lot).min(initial=np.inf),
    )
    require(gap > 0.003, "Building encroachment")
    walks = min(
        sh.distance(lot, plants.plan(t)).min()
        for name, t in street.layers().items()
        if name != "ground"
    )
    require(walks > 0.003, "Crosses existing pavement")
    for row in street.placements():
        for group in street.geometry().get(row["mesh"], {}).values():
            require(
                sh.disjoint(lot, plants.plan(unpack(row, group))).all(),
                "Street overlap",
            )
    for row in street.layout()["fixtures"]:
        require(
            lot.distance(world(sh.Point(row["xy"]))) > street.PARTS[row["role"]][2],
            "Post or fixture",
        )
    for xy, r in sc.existing():
        require(lot.distance(sh.Point(xy)) > r, "Retained tree or fixture")
    beds = [*plants.yards(), *plants.tree_beds({})]
    bed_gap = min(b.shape.distance(lot) for b in beds)
    require(bed_gap > 0.04, "Planting overlap")
    for bed in beds:
        for row in bed.rows:
            if row["role"] == "low planting":
                pitch, yaw, roll = row["rotation"]
                xyz = np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]
                pose = {
                    "xyz_m": xyz,
                    "pitch_deg": pitch,
                    "yaw_deg": yaw,
                    "roll_deg": roll,
                    "scale": row["scale"],
                }
                require(
                    lot.disjoint(plants.project(pose, plants.SIZE[row["mesh"]])),
                    row["id"],
                )
    print(
        f"Minimum gaps in metres, walls {gap:.3f}, paving {walks:.3f}, beds {bed_gap:.3f}"
    )


def garage_fronts(service, asphalt):
    faces = sc.buildings.sources()["VGIN:2317350"][1]
    for index in (1091, 1481):
        p = sc.buildings.plane(faces, index)
        for center, width, left, right, *_ in sc.buildings.REAR[index][1]:
            xy = np.array(
                [p.pt(center + sign * width / 2, 0, 0.02)[:2] for sign in (-1, 1)]
            )
            uv = xy @ street.GRID.T
            strip = world(
                sh.Polygon([uv[0], uv[1], (92.57, uv[1, 1]), (92.57, uv[0, 1])])
            )
            require(
                strip.difference(service).area < 0.00001, f"Missing apron at {index}"
            )
            rise = [left, right] - street._heights(asphalt, xy)
            require(((rise > 0) & (rise < 0.05)).all(), f"Garage threshold {index}")
            print(index, "threshold above asphalt (mm)", np.round(1000 * rise, 1))


def main():
    ground = street.layers()["ground"]
    lot, road = layer("B_Paving", yards.ASPHALT, yards.LOT, ground)
    paint, lines = layer("B_Paint", yards.PAINT, yards.markings(), road)
    service, apron = layer("C_Service", yards.ASPHALT, yards.SERVICE, ground)
    station, _ = layer("C_Station", yards.ASPHALT, yards.STATION, ground)
    require(lot.contains(paint) and paint.distance(lot.boundary) > 0.3, "Paint spill")
    require(service.disjoint(station), "Overlapping service lanes")
    require(
        min(plants.distance(t, lot) for t in (plants.buildings(), sc.envelopes()[0]))
        > 0.36,
        "Parking lot encroachment",
    )
    garage_fronts(service, apron)
    clearance(sh.union_all([lot, service, station]))
    require(
        all(
            d.disjoint(paint) and d.disjoint(service) and d.disjoint(station)
            for d in sc.doorways()
        ),
        "Occupied door approach",
    )
    # Check two entries up to the Sophia walk and the central linking aisles.
    for bounds in (
        (45, 53.6, 91.8, 57.8),
        (59, 88.4, 91.8, 94.4),
        (60.6, 54, 66, 94),
        (84.3, 54, 90.1, 106.3),
        (53, 71.5, 90.1, 75.2),
        (51, 100.2, 90.1, 106.3),
    ):
        lane = world(sh.box(*bounds))
        require(lot.contains(lane) and paint.disjoint(lane), f"Blocked aisle {bounds}")
    try:
        seats(lines - [0, 0, 0.007], road)
    except ValueError as exc:
        require("occluded" in str(exc), str(exc))
    else:
        raise AssertionError("Buried paint accepted")
    try:
        clearance(world(sh.box(92.5, 90, 93, 92)))
    except ValueError as exc:
        require("existing pavement" in str(exc), str(exc))
    else:
        raise AssertionError("Sophia sidewalk overlap accepted")


if __name__ == "__main__":
    main()
