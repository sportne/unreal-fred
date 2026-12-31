"""Reload R16 output. Require every face to stay on one signed parent plane."""
from collections import Counter
import json

from roads import (APPROACH, CAMBRIDGE, CHATHAM, HOLD, LOCAL_PAIRS, ROOT, OUT,
                   UMW, WHITE, np, sh, sources, support, washington_curve)


def check_college(row, axis, white):
    # Increasing stations run north from William. Test the fitted bar
    # in the original source frame, including the inbound side.
    assert (row["start"], row["end"]) == (13.5, 10)
    band = row["bands"][2]
    start = band["offset"]
    xy = white[start:start + band["count"], :, :2] / [100, -100]
    mid = np.array(axis.interpolate(13.5).coords[0])
    ahead = np.array(axis.interpolate(14.5).coords[0]) - mid
    assert ahead[1] > .8
    local = (xy.reshape(-1, 2) - mid) @ np.array([ahead, [-ahead[1], ahead[0]]]).T
    assert np.allclose(local.min(0), [-.275, .20], atol=.001)
    assert np.allclose(local.max(0), [.275, 4.70], atol=.001)
    assert abs(band["area"] - .55 * 4.50) < .001


def check_washington(axis, curve):
    assert curve.hausdorff_distance(axis) < .10
    pts = np.array(curve.coords)
    north = sh.line_locate_point(axis, sh.points(pts)) > 240
    dx, dy = np.diff(pts[north], axis=0).T
    turns = np.diff(np.unwrap(np.arctan2(dy, dx)))
    assert np.max(abs(np.degrees(turns))) < 1


def check_local(rows, arrays, links, fields):
    # Compare actual yellow faces with the reviewed corridors, including
    # the five TF records and the three-lane record on Washington.
    assert LOCAL_PAIRS.keys() <= rows.keys()
    assert Counter(rows[i]["name"] for i in LOCAL_PAIRS) == {
        "College Ave": 10, "Hanover St": 5, "Stafford Ave": 8, "Washington Ave": 6,
        "Caroline St": 4, "Charles St": 3, "Prince Edward St": 2,
    }
    assert {i for i in LOCAL_PAIRS if fields[i]["ONE_WAY"] != "B"} == {
        353012, 353223, 353655, 353431, 783032,
    }
    # College south of William, Hanover west of College, Littlepage,
    # Sunken and Charles north of Amelia have no confirmed through stripe.
    assert not rows.keys() & {353103, 353617, 353647, 353089, 353440}
    gaps = {783032: [(72, 244)], 783034: [(118, 199), (448, 532)]}
    for i in LOCAL_PAIRS:
        row = rows[i]
        colors = ["yellow", "yellow"] + (["white"] if i == 353072 else [])
        assert [b["color"] for b in row["bands"]] == colors
        axis = sh.LineString(links[i]["xy"])
        if i == 353072:
            check_college(row, axis, arrays["white"])
        curve = washington_curve(axis) if i == 783032 else axis
        if i == 783032:
            check_washington(axis, curve)
        planned = row["length"] - sum(b - a for a, b in gaps.get(i, []))
        for side, band in zip((-1, 1), row["bands"][:2], strict=True):
            # A pair must fit for its entire run. The two curves differ
            # slightly in length where the road bends.
            assert abs(band["area"] / .11 - planned) < .15, i
            start = band["offset"]
            xy = arrays["yellow"][start:start + band["count"], :, :2] / [100, -100]
            corners = sh.points(xy.reshape(-1, 2))
            distance = sh.distance(curve, corners)
            assert distance.min() > .05 and distance.max() < .18, i
            if i in (783032, 353072):
                offset = side * (-.112 if i == 783032 else .112)
                assert sh.distance(curve.offset_curve(offset), corners).max() < .0551
            stations = sh.line_locate_point(axis, corners).reshape(-1, 3)
            assert stations.min() >= row["start"] - .01, i
            assert stations.max() <= axis.length - row["end"] + .01, i
            for a, b in gaps.get(i, []):
                assert ((stations.max(1) <= a + .01) | (stations.min(1) >= b - .01)).all(), i


def protected():
    # Conservative bounds in Blocks01 axes include all Phase 4A M01–04,
    # 3M4 bars, Blocks02 William dashes and parking, Charles stop bar,
    # and Blocks03 Caroline hatching, dashes and bays.
    zones = [sh.box(-107, -128, 7, 7), sh.box(-191, -6, -113, 6),
             sh.box(-206, -113, -200, -112), sh.box(-6, -226, 6, -137)]
    blocks = ROOT / "tools/regional/blocks"
    first = json.loads((blocks / "street.json").read_text())["crossings"]
    rows = [(key[1], x, y, 12) for key, (_, x, y) in first.items()]
    for key in ("charles", "hanover"):
        data = json.loads((blocks / key / "street.json").read_text())
        rows.extend(row for group in data["crossings"].values() for row in group)
    assert len(rows) == 30
    for axis, x, y, count in rows:
        a, b = 1.10, (count - 1) * .425 + .2
        if axis not in "GWAH":
            a, b = b, a
        zones.append(sh.box(x - a, y - b, x + a, y + b))
    return sh.union_all(zones)


def check_plane(xyz, src, lift):
    polys = sh.polygons(src[:, :, :2])
    q, hit = sh.STRtree(polys).query(sh.points(xyz[:, :, :2].mean(1)), predicate="intersects")
    tri = src[hit]
    p = xyz[q] - [0, 0, lift]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    delta = abs(((p - tri[:, :1]) * n[:, None]).sum(2) / n[:, 2:])
    # A centroid over the parent is insufficient if a corner crosses its edge.
    v = np.roll(tri, -1, axis=1) - tri
    d = p[:, :, None] - tri[:, None]
    signed = (d[:, :, :, 1] * v[:, None, :, 0] - d[:, :, :, 0] * v[:, None, :, 1])
    signed *= np.sign(n[:, 2, None, None])
    signed /= np.linalg.norm(v[:, :, :2], axis=2)[:, None]
    ok = (delta.max(1) < .00001) & (signed.min((1, 2)) > -.00001)
    assert len(np.unique(q[ok])) == len(xyz), "Unsupported vertex"


def check_joins(rows, arrays):
    def faces(i, color):
        return [sh.union_all(sh.polygons(arrays[color][b["offset"]:b["offset"] + b["count"], :, :2]
                                         / [100, -100]))
                for b in rows[i]["bands"] if b["color"] == color]

    # Cambridge. Measure the pair to the common C326 parapet tip and
    # the individual dash gaps between the original runs on both decks.
    y0, y1, ext0, ext1 = faces(CAMBRIDGE, "yellow")
    nose = sh.Point(-870.7933207, 2052.0303362)  # C399 face 6194 after repair
    for old, extension in ((y0, ext0), (y1, ext1)):
        assert old.distance(extension) < .001 and .54 < extension.distance(nose) < .56
    nb, sb, fresh = faces(CAMBRIDGE, "white")
    parts = sh.get_parts(fresh.buffer(.0001))
    assert len(parts) == 3
    for i, old, other, expected in ((757386, sb, nb, 2), (757387, nb, sb, 1)):
        near = faces(i, "white")[0]
        dashes = sorted((p for p in parts if p.distance(old) < p.distance(other)), key=old.distance)
        assert len(dashes) == expected
        run = [old, *dashes, near]
        gaps = [a.distance(b) for a, b in zip(run, run[1:])]
        print("Cambridge", i, "white gaps m", gaps)
        assert all(7.6 < gap < 10.8 for gap in gaps)

    for i, j in ((353492, 353664), (736072, 736944)):
        for color in ("yellow", "white"):
            a, b = faces(i, color), faces(j, color)
            if color == "white" and i == 736072:
                gaps = sorted(left.distance(right) for left, right in zip(a, b, strict=True))
            else:
                gaps = sorted(min(left.distance(right) for right in b) for left in a)
            expected = [0] * len(a) if color == "yellow" else [9.05, 9.05] if i == 353492 else [0, 9.05]
            print("Join", i, j, color, gaps)
            assert len(a) == len(b)
            for gap, target in zip(gaps, expected, strict=True):
                assert abs(gap - target) < (.12 if target else .005)


def main():
    links, fields, mesh, ext = sources()
    rows = {int(k): v for k, v in json.loads((OUT / "links.json").read_text()).items()}
    assert rows.keys() >= APPROACH | CHATHAM | {UMW, 353155, 353216, 353218}
    assert not rows.keys() & (HOLD | {353920, 353506, 353033, 353047, 353450})
    assert not rows.keys() & {353117, 353324, 737091}
    # Check each fitted US 1 stripe against the travel axis.
    offsets = {650641: (0, -3.70, 3.70), 650476: (0, -3.70, 3.70),
               650643: (0, -3.05, 3.05), 650644: (0, -3.05, 3.05),
               757387: (-1.45, -5.15), 757386: (-1.55,)}
    for i in offsets:
        bands = rows[i]["bands"]
        colors = ["white", "white", "yellow"][:len(offsets[i])]
        assert [b["color"] for b in bands] == colors
    for i, limits in ((353328, (20, 10)), (353087, (10, 16))):
        row = rows[i]
        assert (row["start"], row["end"]) == limits
        assert [b["color"] for b in row["bands"]] == ["yellow", "yellow"]
        assert all(abs(b["area"] / row["length"] - .11) < .001 for b in row["bands"])
    assert json.loads((OUT / "materials.json").read_text()) == dict(white=WHITE, yellow="@yellow")
    with np.load(OUT / "surfaces.npz") as pack:
        arrays = dict(pack)
    assert set(arrays) == {"white", "yellow"}
    counts = Counter()
    coverage = Counter()
    for i, rec in rows.items():
        src = support(i, links[i], mesh, ext, links)
        # The recorded carriageway width need not equal the painted width.
        lanes = 2 if i in offsets else fields[i]["VDOT_LC"]
        assert links[i]["width"] >= 2.90 * lanes, (i, links[i]["width"], lanes)
        if i == UMW:
            assert (rec["start"], rec["end"]) == (15, 16)
            assert [b["color"] for b in rec["bands"]] == ["white", "white", "yellow", "yellow"]
            xy = links[i]["xy"]
            assert xy[-1][0] < xy[0][0], "Campus lane split assumes westbound stations"
        assert rec["lift"] == (.014 if i in APPROACH else .006)
        bands = rec["bands"]
        if fields[i]["DUAL_CW"] == "Y":
            assert len(bands) >= (2 if i in {353674, 736953} else 3)
        for band in bands:
            k, start, size = band["color"], band["offset"], band["count"]
            assert start == counts[k]
            counts[k] += size
            t = arrays[k][start:start+size]
            assert t.shape == (size, 3, 5) and t.dtype == np.float64 and np.isfinite(t).all()
            xyz = t[:, :, :3] / [100, -100, 100]
            if i in offsets:
                axis = sh.LineString(links[i]["xy"])
                if fields[i]["ONE_WAY"] == "TF":
                    axis = axis.reverse()
                offset = offsets[i][bands.index(band)]
                points = sh.points(xyz[:, :, :2].reshape(-1, 2))
                assert sh.distance(axis.offset_curve(offset), points).max() < .065
                if band == bands[0]:
                    assert .02 < band["area"] / rec["length"] < .04
            if i == UMW:
                # Sample the turn pocket and first uphill dash. Yellow and
                # white must exchange sides without crossing each other.
                axis = sh.LineString(xy)
                paint = sh.union_all(sh.polygons(xyz[:, :, :2]))
                if band == bands[0]:
                    # Downhill traffic turns onto the northern arm of Sunken.
                    # Check the head in the clipped paint, before any UE camera flip.
                    arm = sh.LineString(links[353089]["xy"])
                    assert arm.coords[0] == axis.coords[0]
                    north = np.subtract(arm.interpolate(1).coords[0], arm.coords[0])
                    center = np.array(axis.interpolate(32).coords[0])
                    assert paint.covers(sh.Point(center + .90 * north)), "Missing downhill left arrow"
                    assert not paint.covers(sh.Point(center - .90 * north))
                for station, side in ((23, -1), (83, 1)):
                    mid = axis.interpolate(station)
                    direction = np.subtract(axis.interpolate(station + 1).coords[0], mid.coords[0])
                    left = np.array([-direction[1], direction[0]])
                    delta = side * left * links[i]["width"] / 6
                    if k == "yellow":
                        assert paint.distance(sh.Point(np.array(mid.coords[0]) + delta)) < .07
                    elif band == bands[int(station == 83)]:
                        assert paint.covers(sh.Point(np.array(mid.coords[0]) - delta))
            area = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])[:, 2] / 2
            assert area.min() > 1e-6 and abs(area.sum() - band["area"]) < .000001
            assert .998 < area.sum() / band["requested"] < 1.0001
            coverage[k] += area.sum()
            check_plane(xyz, src, rec["lift"])
    assert counts == {k: len(a) for k, a in arrays.items()}
    check_local(rows, arrays, links, fields)
    check_joins(rows, arrays)
    all_faces = np.concatenate(list(arrays.values()))[:, :, :3]
    xy = all_faces[:, :, :2] / [100, -100]
    for offset in (0, 12500):
        points = all_faces[:, :, :2]
        centres = np.floor((points.mean(1) + offset) / 25000) * 25000 + 12500 - offset
        packed = (points - centres[:, None]).astype("float32").astype("float64")
        edges = packed[:, 1:] - packed[:, :1]
        assert (np.linalg.det(edges) < 0).all(), "Float32 face collapse"
    grid = np.array([[2, 1], [-1, 2]]) / np.sqrt(5)
    fixed = protected()
    near = (np.abs(xy.mean(1)) < 355).all(1)
    clearance = sh.distance(fixed, sh.polygons(xy[near] @ grid.T)).min()
    assert clearance > .05, clearance
    # Intersect in plan. At overpasses every pair must have independent heights.
    polys = sh.polygons(xy)
    l, r = sh.STRtree(polys).query(polys, predicate="intersects")
    q = l < r
    l, r = l[q], r[q]
    overlap = sh.area(sh.intersection(polys[l], polys[r])) > 1e-8
    l, r = l[overlap], r[overlap]
    z = all_faces[:, :, 2] / 100
    separation = np.maximum(z[l].min(1) - z[r].max(1), z[r].min(1) - z[l].max(1))
    assert (separation > 3).all(), separation.min()
    print("Links, planned station metres, deck links", len(rows),
          sum(p["length"] for p in rows.values()),
          sum(any(o["elevated"] for o in links[i]["owners"]) for i in rows))
    print("Bounds cm", all_faces.min((0, 1)), all_faces.max((0, 1)))
    print("Faces", dict(counts), "paint m2", dict(coverage))
    print("Existing paint clearance m", clearance, "projected pairs", len(l),
          "min separation m", separation.min())


if __name__ == "__main__":
    main()
