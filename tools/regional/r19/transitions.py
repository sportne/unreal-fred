"""Bake the R19 shoulder trial from the R18 path readback and R16 UMW plan.

World XY in metres (east, south). R = signed distance to paving, positive
outside. G = estimated wear, B = estimated shoulder width variation. No
planting queries or geometry edits. Only the offline bake needs Shapely.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Saved/R19"
SOURCE = OUT / "detail/T_R19_Shoulders.png"
SIZE = 2048
ORIGIN = (-1760, -896)
SPAN = (1280, 1536)
RANGE = 1.2


def towpath():
    import numpy as np
    import shapely as sh
    from prepare import TYPE

    # C320 bank vertices are relative to the original riverbed actor.
    # Exclude the western section that continues into C319 across US 1.
    tri = np.fromfile(OUT / "bank/path.bin", dtype=TYPE)["xyz"]
    xy = tri[:, :, :2].astype(float) / 100 - [1000, 1000]
    runs = sh.get_parts(sh.union_all(sh.polygons(xy)))
    assert len(runs) == 4
    asphalt = sh.union_all([p for p in runs if p.bounds[0] > -1500])
    assert len(asphalt.geoms) == 3 and asphalt.contains(sh.Point(-1189, -544.6))
    assert abs(asphalt.area - 3657.7) < .2
    return asphalt


def footprints():
    import shapely as sh

    # Use the same clipped R16 walks, omitting the tiny Ball Circle flare
    # and earlier HS plazas. Recover the modeled coverage, not street curbs.
    sys.path.insert(0, str(HERE.parent / "r16"))
    import campus
    walks = sh.union_all(list(campus.paving().values()))
    campus_xy = sh.transform(walks, lambda pts: pts @ campus.GRID * [1, -1])
    assert abs(campus_xy.area - 14756.43) < .1
    return towpath(), campus_xy


def bake(areas, size=SIZE, origin=ORIGIN, span=SPAN):
    import numpy as np
    import shapely as sh

    # A signed field keeps sub-texel edges between samples. Query only
    # points near the walks, against a spatial index of boundary segments.
    result = np.zeros((size, size, 3), dtype="u1")
    result[:, :, 0] = 255
    xy = (np.arange(size)[:, None] + .5) / size * span + origin
    rng = np.random.default_rng(1919)
    for area, wear in zip(areas, (255, 155)[:len(areas)], strict=True):
        assert sh.box(*(np.array(origin) + 5), *(np.add(origin, span) - 5)).contains(area)
        rings = sh.get_rings(sh.get_parts(area))
        segments = [np.stack((r.coords[:-1], r.coords[1:]), axis=1) for r in rings]
        tree = sh.STRtree(sh.linestrings(np.concatenate(segments)))
        sh.prepare(area)
        support = area.buffer(2.5)
        sh.prepare(support)
        row, col = np.where(sh.contains_xy(support, xy[:, 0], xy[:, None, 1]))
        x, y = xy[col, 0], xy[row, 1]
        _, distance = tree.query_nearest(sh.points(x, y), all_matches=False, return_distance=True)
        distance[sh.contains_xy(area, x, y)] *= -1
        assert not result[row, col, 1].any()
        result[row, col, 0] = np.clip((1 + distance / RANGE) * 127.5, 0, 255).round()
        result[row, col, 1] = wear
        result[row, col, 2] = rng.integers(0, 256, len(row), dtype="u1")
    return result


if __name__ == "__main__":
    sys.path.insert(0, str(OUT.parent / "regional-rollout/R9/sites/lib"))
    from PIL import Image
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--towpath-only", action="store_true")
    args = parser.parse_args()
    areas = (towpath(),) if args.towpath_only else footprints()
    dst = OUT / "adopt" / SOURCE.name if args.towpath_only else SOURCE
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(bake(areas)).save(dst)
    print(dst, "paved area m2", [round(p.area, 1) for p in areas])
