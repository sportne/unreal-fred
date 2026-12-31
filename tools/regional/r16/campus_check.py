"""Terrain coverage and connections for campus.py. No editor required."""

import campus as c
from campus import GRID, hs, np, plan, sh


WALKS = {
    "UMWWilliam": ((-1260.04, 6.5), (-1260.26, 21)),
    "UMWJefferson": ((-1324.8, 137), (-1324.3, 153)),
    "UMWDouble": ((-1299, 223.3), (-1284, 223)),
    "UMWBall": ((-1236.1, 452), (-1236.9, 468)),
    "UMWMonroe": ((-1229, 589), (-1215, 578)),
    "UMWSimpson": ((-1246, 792), (-1243.5, 807)),
    "UMWGreen": ((-1262.8, 967), (-1262.2, 981)),
}


def walk_routes(inside, added):
    result = {}
    for name, (a, b) in WALKS.items():
        line = sh.LineString((a, b))
        assert inside.covers(line), name
        assert (line & added).length >= .6 * line.length, name
        start, end = np.asarray([a, b]) @ GRID
        grade = hs.surface(start)[0]
        result[name] = [start.tolist(), end.tolist(), grade]
    return result


def check(areas, meshes):
    paving = sh.union_all(list(areas.values()))
    assert abs(paving.area - sum(v.area for v in areas.values())) < 1e-5
    assert (paving & c.walls()).area < 1e-5
    assert (paving & c.retained()).area < 1e-5
    centers, radii = c.stems()
    stem_gap = np.min(sh.distance(paving, centers) - radii)
    assert stem_gap > .32
    # A small opening around the stems is insufficient if a stem forks a
    # narrow path. Check the designed lines separately from the cut surface.
    gap = min((float(np.min(sh.distance(sh.LineString(pts), centers) - radii)), name)
              for name, _, _, pts in plan.routes())
    assert gap[0] > .9, gap

    report = dict(alignments=len(plan.routes()), stem_gap_m=float(stem_gap),
                  line_gap_m=gap, surfaces={})
    actual = []
    for key, tri in meshes.items():
        assert tri.dtype == np.float64 and tri.shape[1:] == (3, 5)
        assert len(tri) and np.isfinite(tri).all()
        p = tri[:, :, :3]
        normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        assert np.all(normal[:, 2] < 0)
        slope = np.linalg.norm(normal[:, :2], axis=1) / -normal[:, 2]
        assert slope.max() < .56, (key, slope.max())
        grid = p[:, :, :2] / [100, -100] @ GRID.T
        model = sh.union_all(sh.polygons(grid))
        assert model.is_valid and (model - areas[key]).area < .0001
        area = -normal[:, 2].sum() / 20000
        assert abs(model.area - area) < .0001, "Repeated face"
        missing = areas[key].area - area
        assert -.0001 < missing < 8, (key, missing)
        actual.append(model)
        report["surfaces"][key] = dict(
            triangles=len(tri), area_m2=round(float(area), 3),
            clipped_m2=round(float(missing), 3), max_slope=float(slope.max()),
            steep_m2=round(float(-normal[slope > .35, 2].sum() / 20000), 3),
            steepest_grid=grid[slope.argmax()].mean(axis=0).round(2).tolist())

        # Spot-check every eleventh centroid against the unmodified ground triangles.
        for center in p.mean(axis=1)[::11]:
            ground, label = hs.surface(center[:2] / [100, -100])
            assert label == "ground" and abs(center[2] / 100 + 10 - ground - c.LIFT) < .0001

    # Merge at sub-mm tolerance, then erode the whole union to test
    # approaches, junctions and old/new joins at a walking width.
    added = sh.union_all(actual)
    walk = (added | c.retained()) - c.walls(for_passage=True)
    near = sh.dwithin(centers, walk, 1.)
    walk -= sh.union_all(sh.buffer(centers[near], radii[near]))
    pieces = sh.get_parts(walk.buffer(.0005).buffer(-.40))
    main = max(pieces, key=lambda p: p.area)
    # A broken interior route must not pass by detouring via College Avenue.
    perimeter = sh.union_all([c.street.layout(spec) for _, spec in hs.DATA["walks"].values()])
    interior = max(sh.get_parts((walk - perimeter).buffer(.0005).buffer(-.40)),
                   key=lambda p: p.area)
    for point in ((-1260, 14), (-1246, 155), (-1231, 320), (-1237, 595),
                  (-1248, 677), (-1245, 798), (-1262, 970), (-1320, 1020),
                  (-1331, 1125), (-1196, 1007)):
        assert interior.contains(sh.Point(point)) and main.contains(sh.Point(point)), point
    disconnected = sum((piece & added).area for piece in pieces if piece != main)
    assert disconnected < .01, disconnected
    report["disconnected_core_m2"] = round(disconnected, 3)
    return report, walk_routes(main, added)
