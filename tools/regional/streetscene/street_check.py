"""Offline R16 Lee Avenue contact checks. Run with desktop Python -B."""

from math import atan2, cos, degrees, radians, tan

from foliage_check import HERE, ROLLOUT, fronts, load, np, plan, require, sh
from automatic.survey import _heights, _tile


def patch(label, xy, radius):
    tri, lo, hi = _tile("C314")[label]
    return tri[((lo <= xy + radius) & (hi >= xy - radius)).all(axis=1)]


def verify_lamp(post, arm, origin, along, across):
    xyz = np.array(post["xyz_m"])
    xy = xyz[:2]
    yaw = degrees(atan2(along[1], -along[0]))
    require(post["mesh"].endswith("/SM_Fred_TimberPole") and post["scale"] == [1, 1, .78]
            and arm["mesh"].endswith("/SM_Fred_RoadwayArm") and arm["scale"] == [1, 1, 1]
            and all(abs(row["yaw_deg"] - yaw) < .01 and not row.get("pitch_deg")
                    and not row.get("roll_deg") for row in (post, arm)), "Unexpected lamp")
    require(abs((xy - origin) @ along - post["station_m"]) < .01, "Wrong station")
    # Blender -Y is Unreal +Y. Seat the plate on the tapered shaft facing asphalt.
    radius = .165 - .006 * 7.6 / post["scale"][2]
    target = xyz + np.r_[-radius * across, 7.6]
    require(np.linalg.norm(target - arm["xyz_m"]) < .002, "Detached lamp")
    walk = patch("SiteSlab", xy, 2)
    require(abs(_heights(walk, [xy])[0] - xyz[2]) < .001, "Post misses grade")
    # A conservative 34 cm square includes the whole post and grain variation.
    # Require a continuous 1.38 m slab lane behind the post over this interval.
    lane = sh.Polygon([xy + x * along + y * across
                       for x, y in [(-.17, -.17), (.17, -.17), (.17, 1.55), (-.17, 1.55)]])
    require(lane.difference(sh.union_all(plan(walk))).area < 1e-6, "Missing clear slab")
    print(post["id"], "seated, >=1.38 m clear")


def verify_well(row, tree, along, across, houses, finish):
    x, y, z = row["xyz_m"]
    require([x, y] == tree["xyz_m"][:2], "Off-center soil")
    require(row["mesh"].endswith("/SM_Fred_TreeWellStrip") and row["scale"] == [1, 1, 1]
            and abs(row["yaw_deg"] - degrees(atan2(-along[1], along[0]))) < .01,
            "Unexpected well")
    xy = np.array([x, y])
    # Enclose the tilted 1.56 x 1.24 m skin with 1 cm extra on each edge.
    box = sh.Polygon([xy + s * along + r * across
                      for s, r in [(-.79, -.63), (.79, -.63), (.79, .63), (-.79, .63)]])
    gap = min(sh.distance(houses, box).min(), sh.distance(plan(patch("SiteSlab", xy, 2)), box).min())
    require(gap > .05, "Soil reaches a path, house or slab")
    ground = patch("ground", xy, 2)
    # Height differences are linear per clipped ground face. Test all its corners.
    cuts = sh.intersection(plan(ground), box)
    require(box.difference(sh.union_all(cuts)).area < 1e-6, "Missing grade")
    points = sh.get_coordinates(cuts)
    left, bottom, right, top = np.floor(box.bounds).astype(int)
    east, north = np.meshgrid(np.arange(left, right + 1), np.arange(bottom, top + 1))
    require((finish[north + 4500, east + 6500] == 4).all(), "Check finish before placing soil")
    pitch, roll = radians(row["pitch_deg"]), radians(row["roll_deg"])
    slope = along * tan(pitch) - across * tan(roll) / cos(pitch)
    dz = z + (points - xy) @ slope - _heights(ground, points)
    # Inner loam is at least 3.2 mm high. Outer rim drops 14 mm below the plane.
    require(dz.min() >= -.001 and dz.max() <= .011, "Exposed rim or buried soil")
    print(row["id"], f"grade offset {dz.min()*1000:.2f} to {dz.max()*1000:.2f} mm, gap {gap:.2f} m")


def main():
    street = load(HERE / "street.json")
    road = load(ROLLOUT.parent / "roads6/plan/region.json")["links"]["353652"]
    require(road["name"] == "Lee Ave" and street["road"] == "VGIN_RCL:353652", "Wrong street")
    a, b = np.array(road["xy"][:2])
    along = (b - a) / np.linalg.norm(b - a)
    across = np.array([along[1], -along[0]])
    houses = plan(np.concatenate(list(fronts())))
    finish = np.load(ROLLOUT / "R4a/ground/finish.npy", mmap_mode="r")
    rows = {row["id"]: row for row in load(HERE / "foliage.json")["placements"] + street["placements"]}
    for end in ("north", "south"):
        arm = rows[f"Lee_{end}_arm"]
        require(arm["host"] == f"Lee_{end}_post", "Wrong post")
        verify_lamp(rows[arm["host"]], arm, a, along, across)
    for house in ("713", "715"):
        bed = rows[f"Lee_{house}_soil"]
        require(bed["host"] == f"Lee_{house}_tree", "Wrong tree")
        verify_well(bed, rows[bed["host"]], along, across, houses, finish)


if __name__ == "__main__":
    main()
