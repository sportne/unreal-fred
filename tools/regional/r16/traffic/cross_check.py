"""Check R16C float32 transfer, parent planes, prior paint and arm semantics."""
import argparse
from collections import Counter
import json
from network import OUT, np, playable, roads, sh
from cross_geometry import CM, OLD_BARS, PAINT_MARGIN, SHARED, painted_area, pavement, roads_check
from network_ground import GRID, block_data


def reconcile(report):
    """Every requested bar and crossing has exactly one recorded outcome."""
    controls = json.loads((OUT.parent / "controls.json").read_bytes())
    expected = Counter(f"{role}_{aid}" for control in controls.values()
                       for key, role in (("crossings", "crossing"), ("bars", "stop"))
                       for aid in control[key])
    actual = Counter(report["skipped"].keys())
    actual.update(row["role"] + "_" + row["arm"] for row in report["markings"]
                  if row["role"] in ("crossing", "stop"))
    assert actual == expected
    assert set(report["skipped"].values()) <= {"Market Square", "retained crossing", "retained stop line"}
    trail, = [row for row in report["markings"] if row["role"] == "crossing"
              and row["arm"] in ("353011s", "353011e")]
    assert trail["arm"] == "353011e" and trail["station"] == 29.5
    assert all(abs(end["step"]) < .05 for end in trail["access"].values())
    crossings = {row["arm"]: row for row in report["markings"] if row["role"] == "crossing"}
    # Opposed vehicle movements use outward station axes. Walk in one
    # continuous line from the south sidewalk across the Blue Gray median.
    south, north = (crossings[k]["access"] for k in ("353010s", "353123s"))
    ends = np.array([r[side]["xy"] for r in (south, north) for side in ("right", "left")])
    chord = sh.LineString(ends[[0, -1]])
    assert 25 < chord.length < 28 and sh.distance(sh.points(ends), chord).max() < .15
    assert np.all(np.diff(sh.line_locate_point(chord, sh.points(ends))) > 5)
    # Amaret follows Princess Anne across all three mouths. Both ends
    # have a supported central probe even where the walk narrows.
    ends = crossings["353683e"]["access"]
    dx, dy = np.subtract(ends["right"]["xy"], ends["left"]["xy"])
    assert -7 < dx < -6 and 21 < dy < 22
    assert all(abs(end["step"]) < .05 for end in ends.values())
    bars = {row["arm"]: row["station"] for row in report["markings"] if row["role"] == "stop"}
    assert 21.9 <= bars["353082s"] <= 22.3
    dividers = [row for row in report["markings"] if row["role"] == "divider"]
    assert sorted(row["arm"] for row in dividers) == ["353485s", "353486e"]
    for row in dividers:
        assert np.isclose(row["station"] - bars[row["arm"]], .45)
        assert np.isclose(row["area_m2"], (row["end"] - row["station"]) * .22, atol=.002)


def verify(folder):
    report = json.loads((folder / "markings.json").read_bytes())
    if folder == OUT:
        reconcile(report)
    data = json.loads((OUT / "junctions.json").read_bytes())
    arms = {a["id"]: a for j in data["junctions"] for a in j["arms"]}
    with np.load(folder / "paint.npz") as src:
        arrays = dict(src)
    assert set(arrays) == {"white", "yellow"}
    all_faces = np.concatenate(list(arrays.values()))
    assert all_faces.shape[1:] == (3, 5) and np.isfinite(all_faces).all()
    # Both project grids. A clipped sliver can face the other way after rounding.
    for cell in (30000, 25000):
        xy = all_faces[:, :, :2]
        pivots = np.floor(xy.mean(1) / cell) * cell + cell / 2
        local = (xy - pivots[:, None]).astype(np.float32)
        edges = local[:, 1:] - local[:, :1]
        assert (np.linalg.det(edges) < 0).all(), "Quantized triangle collapse"
    links, _, road, ext = roads.sources()
    count = Counter()
    access = Counter()
    last = {}
    for row in report["markings"]:
        key, begin, size = row["color"], row["first"], row["count"]
        assert begin == count[key] and size > 0
        count[key] += size
        faces = arrays[key][begin:begin + size]
        assert len(faces) == size and abs(painted_area(faces) - row["area_m2"]) < 1.e-6
        aid = row["arm"]
        a = arms[aid]
        assert a["hold"] != "Market Square"
        i = a["rcl"]
        support = pavement(aid, links, road, ext)
        xyz = faces[:, :, :3] / CM
        lift = .014 if a["reason"] == "Market Square approach" else .006
        roads_check.check_plane(xyz, support, lift)
        if aid in SHARED:
            corners = xyz.reshape(-1, 3)
            _, labels = np.unique(corners[:, :2].round(4), axis=0, return_inverse=True)
            for group in np.unique(labels):
                assert np.ptp(corners[labels == group, 2]) < .001, "Height split across owners"
        if row["role"] == "crossing":
            assert key == "white" and not a["existing_crossings"]
            assert set(row["access"]) == {"left", "right"}
            access.update(s["status"] for s in row["access"].values())
            assert (aid == "353117s") == bool(row["skew"])
            last[aid] = row["station"] + abs(row["skew"]) * a["width"] / 2
        elif row["role"] == "stop":
            assert key == "white" and a["incoming"] and aid not in OLD_BARS
            assert all(row["station"] > s + 1.79 for s in a["existing_crossings"])
            assert row["station"] > last.get(aid, 0) + 1.79
            if a["outgoing"]:
                axis = sh.LineString(links[i]["xy"][::1 if a["end"] == "s" else -1])
                s = row["station"]
                center = np.array(axis.interpolate(s).coords[0])
                dx, dy = np.subtract(axis.interpolate(s + .25).coords[0], axis.interpolate(s - .25).coords[0])
                assert (((xyz[:, :, :2] - center) @ [-dy, dx]) > .1).all(), "Wrong half"
                if aid == "353082s":
                    assert a["name"] == "Prince Edward St" and 21.9 <= s <= 22.3
                    right = np.array([-dy, dx]) / np.hypot(dx, dy)
                    offsets = (xyz[:, :, :2] - center) @ right
                    assert np.allclose([offsets.min(), offsets.max()], [.26, 4.67], atol=.001)
                    assert any(abs(site["station"] - s) <= 1.5 and
                               (site["xyz"][:2] - center) @ right > offsets.max()
                               for site in a["right"]), "Missing right shoulder by Kenmore bar"
        elif row["role"] == "divider":
            assert aid in ("353485s", "353486e") and key == "yellow"
            assert a["incoming"] and a["outgoing"] and a["name"] == "Maury St"
        else:
            assert aid == "353324s" and row["role"] in ("dashes", "island")
            assert (row["role"] == "island") == (key == "yellow")
    assert dict(count) == {k:len(v) for k, v in arrays.items()}
    polygons = sh.polygons(all_faces[:, :, :2] / CM[:2])
    unpaved = roads_check.protected()
    core = sh.transform(polygons, lambda xy: xy @ GRID.T)
    assert sh.distance(unpaved, core).min() > .069
    index = sh.STRtree(polygons)
    for p, along, half in block_data()[2]:
        across = np.array([-along[1], along[0]])
        section = sh.LineString([p - half * across, p + half * across])
        assert not len(index.query(section.buffer(1.25, cap_style="flat"), predicate="intersects"))
    boundary = playable().buffer(PAINT_MARGIN)
    sh.prepare(boundary)
    assert sh.covers(boundary, polygons).all()
    left, right = index.query(polygons, predicate="intersects")
    keep = left < right
    overlap = sh.area(sh.intersection(polygons[left[keep]], polygons[right[keep]]))
    assert np.max(overlap) < 1.e-8, "Traffic paint overlap"
    with np.load(OUT / "retained/surfaces.npz") as baseline:
        prior = sh.polygons(np.concatenate(list(baseline.values()))[:, :, :2] / CM[:2])
    assert len(prior) == 97028
    assert not len(sh.STRtree(prior).query(polygons, predicate="dwithin", distance=.069)[0])
    print(len(all_faces), "faces, area", round(painted_area(all_faces), 3), "square metres")
    print(Counter(row["role"] for row in report["markings"]), access)
    print(Counter(report["skipped"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", action="store_true")
    verify(OUT / "trial" if parser.parse_args().trial else OUT)
