"""Check a reloaded approach inventory against the signed regional inputs."""
from collections import Counter
import json

from network import OUT, survey_windows, TWO_WAY, SHORT_SIGNS, YIELD_ARMS, near_landing, np, playable, roads, sh
from network_ground import Surface, block_data, obstacles, surfaces


def main():
    loaded = json.loads((OUT / "junctions.json").read_bytes())
    junctions = loaded["junctions"]
    area = playable()
    links, fields, mesh, ext = roads.sources()
    assert loaded["fitted"] and len(junctions) == len({j["id"] for j in junctions}) == 382
    assert Counter(j["hold"] for j in junctions) == {
        None: 358, "same street": 17, "Market Square": 4, "no vehicle junction": 3}
    arms = {a["id"]: a for j in junctions for a in j["arms"]}
    assert len(arms) == sum(len(j["arms"]) for j in junctions) == 1323
    streets, signals, crossings = block_data()
    assert Counter(s for j in junctions for s in j["existing_signals"]) == Counter(signals.keys())
    assert sum(len(a["existing_crossings"]) for a in arms.values()) == len(crossings) - 5 == 170
    assert len(loaded["unassigned_crossings"]) == 5
    assert all(j["hold"] or any(a["station"] for a in j["arms"]) for j in junctions)
    assert all(arms[k]["right"] for k in SHORT_SIGNS | YIELD_ARMS)
    assert arms["353072s"]["incoming"] and arms["353072s"]["outgoing"]
    assert arms["353506s"]["incoming"] and not arms["353506s"]["outgoing"]
    assert arms["353506e"]["outgoing"] and not arms["353506e"]["incoming"]
    assert {a["direction"] for a in arms.values() if a["rcl"] == 353123} == {"FT"}
    assert {k for k, a in arms.items() if a["direction"] is None} == {
        "353710s", "353710e", "354624s", "354624e"}
    assert {k for k, a in arms.items() if a["one_way"] == "B" and a["direction"] == "TF"} == {
        "626146s", "626146e"}
    assert {a["rcl"] for a in arms.values() if a["one_way"] != "B" and
            a["incoming"] and a["outgoing"]} == TWO_WAY
    records = []
    for j in junctions:
        assert area.covers(sh.Point(j["xy"])) and len(j["arms"]) >= 3
        assert j["id"] == "J" + min(a["id"] for a in j["arms"])
        assert j["names"] == sorted({a["name"] for a in j["arms"] if a["name"]})
        for a in j["arms"]:
            i, start = a["rcl"], a["end"] == "s"
            assert a["id"] == str(i) + a["end"] and links[i]["playable_m"]
            assert a["one_way"] == fields[i]["ONE_WAY"]
            if a["direction"] is None:
                assert a["hold"] == "no vehicle connection"
                assert not a["incoming"] and not a["outgoing"] and not a["existing_crossings"]
            axis = sh.LineString(links[i]["xy"][::1 if start else -1])
            assert list(axis.coords[0]) == j["xy"]
            assert np.isclose(np.linalg.norm(a["out"]), 1)
            if a["hold"]:
                assert not a["right"] and not a["left"] and a["station"] is None
                continue
            assert a["station"] == (a["right"] or a["left"])[0]["station"]
            for key, sign in (("right", 1), ("left", -1)):
                for site in a[key]:
                    s, t = site["station"], site["offset"]
                    remaining = .9 if a["id"] in SHORT_SIGNS else 5
                    assert s <= a["length"] - remaining and sign * t >= site["edge"] + .84
                    assert not near_landing(a, s, t)
                    center = np.array(axis.interpolate(s).coords[0])
                    vector = site["xyz"][:2] - center
                    dx, dy = site["out"]
                    assert np.allclose(vector, t * np.array([-dy, dx]))
                    assert abs(site["road_z"] - site["xyz"][2]) < .60 and site["foot_delta"] < .046
                    records.append((a["id"], site))
    ids, records = zip(*records)
    xyz = np.asarray([s["xyz"] for s in records])
    xy = xyz[:, :2]
    points = sh.points(xy)
    outside = ~sh.covers(area, points)
    assert set(np.asarray(ids)[outside]) == {"737164s", "353565s", "736954s"}
    assert (sh.distance(area, points[outside]) < 10).all()
    centers = survey_windows(junctions)
    ground = Surface(surfaces(), centers)
    heights, labels = ground.probe(xy)
    assert np.allclose(heights, xyz[:, 2], atol=1.e-6) and (labels == [s["finish"] for s in records]).all()
    assert set(labels) <= {"SiteBrick", "SiteSlab", "ground"}
    road = Surface([(key, tri) for key, (tri, _) in mesh.items()] + [("ext", ext)], centers, 32)
    for tree, margin in obstacles(streets, area) + [(road.tree, .55)]:
        assert not len(tree.query(points, predicate="dwithin", distance=margin)[0])
    print(len(junctions), "junctions,", len(arms), "arms,", len(xy), "candidate positions")
    print(Counter(a["hold"] for a in arms.values()))
    print("Right of incoming traffic", sum(a["incoming"] and bool(a["right"]) for a in arms.values()))


if __name__ == "__main__":
    main()
