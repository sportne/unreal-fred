"""Offline Lee pilot checks against the R12C transfers. Run with python -B."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "buildings"))
from manhattan.sites import ROLLOUT, digest, load, np, require, sh
from rehearsal.contacts import surfaces
from automatic.survey import _heights
from residential.house_sites import world

LIVE = ROLLOUT / "R12C/live"
FRONTS = ("Arc_2311729", "Arc_2311747", "Arc_2311760", "Arc_2311766")


def fronts():
    """Actual exported roofs, porches, steps and paths, in world metres."""
    folder = LIVE / "geometry"
    manifest = load(folder / "manifest.json")
    for ref in FRONTS:
        record = manifest[ref]
        src = folder / (ref + ".bin")
        require(digest(src) == record["sha"], "Changed geometry " + ref)
        xyz = np.fromfile(src, "<f4", record["triangles"] * 9).reshape(-1, 3, 3)
        yield (xyz + record["pivot"]) / [100, -100, 100] + [0, 0, 10]


def plan(triangles):
    # Retain lines and points from vertical walls and edge-on triangles.
    return sh.convex_hull(sh.polygons(triangles[:, :, :2]))


def hull(points):
    return sh.MultiPoint(points.reshape(-1, 3)[:, :2]).convex_hull


def check(row, site, mesh, buildings, trunks, layers):
    require(row["mesh"].rsplit("/", 1)[1] == mesh["name"] and
            not row.get("pitch_deg") and not row.get("roll_deg"), "Expected upright StreetTree")
    u, v = site["frame"]["right"]
    axes = np.array([[u, v, 0], [-v, u, 0], [0, 0, 1]])
    origin = site["frame"]["origin"]
    stem = (np.array(row["xyz_m"]) - origin) @ axes.T
    walks = layers[site["walk_material"]]
    require(sh.distance(plan(walks), sh.Point(stem[:2])).min() > .90, "Stem too close to walk")
    yaw = np.deg2rad(row["yaw_deg"])
    c, s = np.cos(yaw), np.sin(yaw)
    # Row vectors. Positive Unreal yaw turns east toward south in EN.
    raw = np.array(mesh["vertices"])
    tree = (raw * row["scale"]) @ [[c, -s, 0], [s, c, 0], [0, 0, 1]] @ axes.T + stem
    seat = tree[raw[:, 2] < -.058]
    root_depth = _heights(layers["ground"], seat[:, :2]) - seat[:, 2]
    require(root_depth.min() > .01 and root_depth.max() < .10, "Root seat off grade")
    crown = hull(tree)
    road = np.concatenate([layers[k] for k in ("Curb", "Gutter", "Asphalt")])
    require(sh.distance(plan(road), crown).min() > .15, "Crown over road")

    # No high building face can enter the outline. Allow overhang above low
    # paving only if every low branch stays clear, including crossing faces.
    houses = (buildings - origin) @ axes.T
    obstacles = np.concatenate([houses, walks])
    gaps = sh.distance(plan(obstacles), crown)
    high = obstacles[:, :, 2].max(axis=1) > stem[2] + .45
    require(gaps[high].min() > .15, "Crown intersects frontage")
    faces = tree[mesh["faces"]]
    low = hull(faces[faces[:, :, 2].min(axis=1) <= stem[2] + .45 + 2.4])
    low_gap = sh.distance(plan(obstacles), low).min()
    require(low_gap > .15, "Low branch or trunk reaches a walk or house")
    nearest = np.linalg.norm(trunks - row["xyz_m"][:2], axis=1).min()
    require(nearest > 15, "Existing regional tree nearby")
    return dict(seat_cm=100 * root_depth.min(), high_gap_m=gaps[high].min(),
                low_gap_m=low_gap, nearest_stem_m=nearest)


def main():
    rows = load(HERE / "foliage.json")["placements"]
    require(rows and len({row["id"] for row in rows}) == len(rows), "Missing or repeated trees")
    sites = load(LIVE / "sites.json")
    mesh = load(ROLLOUT.parent / "phase4a1/transfer/StreetTree.json")["meshes"][0]
    buildings = np.concatenate(list(fronts()))
    trunks = np.fromfile(ROLLOUT / "R8i/trunks.bin", "<f8").reshape(-1, 6)[:, :2] / [100, -100]
    require(len(trunks) == 337813, "Missing regional trunks")
    footprints = []
    for row in rows:
        site = sites[row["site"]]
        args = site, mesh, buildings, trunks, surfaces(site)
        result = check(row, *args)
        print(row["id"], {k: round(float(v), 3) for k, v in result.items()})
        radius = np.linalg.norm((np.array(mesh["vertices"]) * row["scale"])[:, :2], axis=1).max()
        point = sh.Point(row["xyz_m"][:2])
        require(all(point.distance(p) > radius + r for p, r in footprints), "Overlapping trees")
        footprints.append((point, radius))
        # A direct transplant to the sidewalk can match the crown evidence
        # but would obstruct pedestrians. It must fail before seating the root.
        bad = world(site, (3.4, sum(site["walk"]) / 2, 0))
        try:
            check(dict(row, xyz_m=bad), *args)
        except ValueError as error:
            require(str(error) == "Stem too close to walk", str(error))
        else:
            raise ValueError("Sidewalk control passed")


if __name__ == "__main__":
    main()
