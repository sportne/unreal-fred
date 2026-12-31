"""Scope of the R16 blade and closed-link transfer, from pack 8f0614dea256.

Stage network/junctions.json and controls.json under Saved/R16Connections/links.
Run priority.py --connections, then priority.py as separate UE commandlets with
FRED_CONNECTIONS=apply and verify. Leave the historical skeleton, installed paint
and all controller data intact. This check also runs in UE's standard Python.
"""
from collections import Counter
from ue_patch import digest, read

SITES = {"J353692s": ["353692s", "353854e"], "J353697s": [], "J353699e": ["353699e"],
         "J354436s": [], "J354524s": []}
REMOVED = {"Control_"+a for a in ("626146e", "353710e", "353784e", "626146s", "354624e", "354624s")}
ADDED = {"Control_353699e": ["@stop", "Race St", "Amaret St"], "Exit_626146s": ["@closed"]}


def check(prior, candidate, before, after, old, new):
    assert digest((prior/"network/junctions.json").read_bytes()) == (
        "ce419daa8c822c3a2e4452749faa066f4343d0bfe7653daa497af35e6d7f3816")
    assert digest((prior/"pack/inputs.json").read_bytes()) == (
        "8f0614dea25691e8cca6988ae19abb1a6ec0feaba0b980b2b53ab34b2074ef3d")
    assert digest((candidate/"network/junctions.json").read_bytes()) == (
        "c5019699cad48448cd9197f9a993a4723cf429964b6705445f2447e02382e7a9")
    assert digest((candidate/"pack/inputs.json").read_bytes()) == (
        "736fd80f5482956ce78c6f4bfde41053784f6b59673747dc6a521c47d0094f03")
    for site, stops in SITES.items():
        original = before[site]
        assert not original["controller"] and not original["crossings"] and not original["bars"]
        assert after[site] == dict(original, stops=stops, label=bool(stops), basis=after[site]["basis"])

    # Every surviving host keeps its seat. Only the cap and attached blades
    # move vertically, and only where another plate shares the same post.
    poles, revised = old["poles"], new["poles"]
    assert poles.keys() - revised.keys() == REMOVED
    assert revised.keys() - poles.keys() == ADDED.keys()
    raised = {}
    for host in poles.keys() & revised.keys():
        a, b = poles[host], revised[host]
        if a != b:
            assert a["kind"] == "post" and b == dict(a, height_cm=b["height_cm"]), host
            raised[host] = b["height_cm"] - a["height_cm"]
    assert Counter(raised.values()) == {17: 221, 26: 63}
    retained = []
    blades = Counter()
    for p in old["plates"]:
        host = p["host"]
        if host in REMOVED:
            continue
        if host in raised and not p["key"].startswith("@"):
            index = blades[host]
            p = dict(p, center_cm=p["center_cm"] + raised[host] + 3*index)
            if index:
                p["extension_cm"] = 3
            blades[host] += 1
        retained.append(p)
    assert blades.keys() == raised.keys() and sum(blades.values()) == 577
    assert retained == [p for p in new["plates"] if p["host"] not in ADDED]

    # Only the replacement pair at Race may add a post, pin or legend.
    node, = [j for j in read(candidate/"network", "junctions")["junctions"] if j["id"] == "J353699e"]
    for host, keys in ADDED.items():
        pole = revised[host]
        assert pole["kind"] == "post" and pole["junction"] == node["id"]
        arm, = [a for a in node["arms"] if a["id"] == pole["arm"] == host.split("_")[1]]
        seat, = [s for s in arm["right"] + arm["left"] if s["xyz"] == pole["xyz"]]
        plates = [p for p in new["plates"] if p["host"] == host]
        assert [p["key"] for p in plates] == keys
        assert plates[0]["facing"] == (seat["out"] if keys[0] == "@stop" else [-v for v in seat["out"]])
        if keys[0] == "@stop":
            assert pole["height_cm"] == 302 and plates[2]["extension_cm"] == 3
            assert [p["center_cm"] for p in plates] == [251, 315, 341]
            names = [p for p in old["plates"] if p["junction"] == node["id"] and not p["key"].startswith("@")]
            assert [p["facing"] for p in plates[1:]] == [p["facing"] for p in names]
