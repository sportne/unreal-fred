"""Extend local ground into poorly sampled wall recesses before building stairs."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase2a"))
import terrain
import buildings
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree


def samples():
    points, outlines = buildings.inputs()
    solid = sh.union_all(list(outlines.values()))
    ground = points[points[:, 3] == 2, :3]
    return ground, solid


def reviewed(uv):
    """Only apply the correction around the two independently checked sites."""
    u, v = uv.T
    return (((u >= 28) & (u <= 37) & (v >= 90) & (v <= 98)) |
            ((u >= 44) & (u <= 55) & (v >= 25) & (v <= 34)))


def repair(uv, z, ground, solid, *, test_all=False):
    # Grid vertices just *inside* a wall still influence exterior triangles.
    # Project them onto the nearest wall for sample selection. Keep buried
    # terrain farther inside and well-sampled exterior terrain unchanged.
    outside = ~sh.contains_xy(solid, *uv.T)
    distance = cKDTree(ground[:, :2]).query(uv)[0]
    collar = ~sh.contains_xy(solid.buffer(-1.4), *uv.T)
    at_break = (abs(uv[:, 0]-49.75) < .6) & (uv[:, 1] >= 26.3) & (uv[:, 1] <= 31.4)
    target = collar & ((distance > 1.5) | at_break) & sh.contains_xy(solid.buffer(4), *uv.T)
    if not test_all:
        target &= reviewed(uv)
    ids = np.flatnonzero(target)
    q = uv[ids].copy()
    buried = ~outside[ids]
    projected = sh.shortest_line(sh.points(q[buried]), solid.boundary)
    q[buried] = sh.get_coordinates(sh.get_point(projected, -1))

    # The recess north of the alley has two distinct surveyed elevations.
    # Use the midpoint of the unsampled interval between u=48.3 and 51.2
    # as a provisional grade break. Its actual construction remains unknown.
    strip = (q[:, 1] >= 26.3) & (q[:, 1] <= 31.4) & (abs(q[:, 0]-49.75) < 3.5)
    exterior = ground[~sh.contains_xy(solid, *ground[:, :2].T)]
    d, index = cKDTree(exterior[:, :2]).query(q, k=48)
    pts = exterior[index]
    # Ignore millimeter rounding of the footprint at endpoints.
    core = solid.buffer(-.005)
    sh.prepare(core)
    rays = sh.linestrings(np.stack((np.broadcast_to(q[:, None], pts[:, :, :2].shape),
                                    pts[:, :, :2]), axis=2))
    visible = ~sh.intersects(core, rays) & (d < 6)
    visible &= ~strip[:, None] | ((q[:, 0, None] < 49.75) == (pts[:, :, 0] < 49.75))
    for i, vertex in enumerate(ids):
        take = np.flatnonzero(visible[i])[:10]
        if len(take) < 3:
            continue
        h = pts[i, take, 2]
        # Do not average separate surfaces or chase isolated low returns.
        mid = np.median(h)
        keep = abs(h-mid) < .45
        if keep.sum() < max(3, .7*len(h)):
            continue
        weights = 1 / (.45**2 + d[i, take][keep]**2)
        z[vertex] = np.average(h[keep], weights=weights)
    return target & ~at_break


def constrained_faces(uv, faces, solid):
    # This strip sits off the through route. Retain one continuous inclined
    # face band, with matching collision, between the two observed levels.
    u, v = uv[faces].mean(axis=1).T
    transition = (u > 49.25) & (u < 50.25) & (v > 25) & (v < 33)
    # Exclude fully buried faces from the walkability constraint. They
    # otherwise pull the visible edge down to meet the under-building fill.
    buried = (reviewed(uv) & sh.contains_xy(solid, *uv.T))[faces].all(axis=1)
    buried[buried] = sh.covers(solid, sh.polygons(uv[faces[buried]]))
    return ~(transition | buried)

