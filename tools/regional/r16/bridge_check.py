"""Check C3 Cambridge geometry and write R15 walking and collision probes.

Run after bridge.py. Dimensions use the 34 cm radius MarketWalker. This
checks the prepared repair only. Repeat the checks in the installed game.
"""
from bridge import ROOT, TILES, build, json, np, sh, source

OUT = ROOT / "Saved/R16/bridge"
# At the joined VGIN endpoints. Local coordinates increase south along
# the unsplit record and to the right of a southbound pedestrian.
ORIGIN = np.array([-878.86126716, 2036.84314306])
SOUTH = np.array([-.45812088, -.88888990])
FRAME = np.array([SOUTH, SOUTH[::-1] * [1, -1]])
LANES = {"SBThrough": ((-22, 4.55), (12, 4.55)), "NBThrough": ((12, -5.5), (-22, -5.5)),
         "SBInside": ((-22, 1.65), (12, 1.65)), "NBInside": ((12, -1.8), (-22, -1.8))}
STOPS = {"SBReturn": ((4, 6.75), (-2, 6.75), 3.660), "NBReturn": ((4, -7.65), (-2, -7.65), 3.660),
         "FarOuter": ((-56, -7), (-56, -11.7), 3.026), "FarExit": ((-54, -4), (-63, -4), 4.344),
         "Median": ((-13, -.214), (-20, -.214), 3.856)}


def world(point):
    return ORIGIN + np.asarray(point) @ FRAME


def roads():
    result = []
    for tile in ("C320", "C326"):
        meshes = json.loads((TILES / f"T_{tile}.json").read_bytes())["meshes"]
        mesh, = (m for m in meshes if m["kind"] == "road")
        tri = np.array(mesh["vertices"])[mesh["faces"]]
        for obj in mesh["objects"]:
            if obj["id"] in ("VGIN_RCL:823755", "VGIN_RCL:757386", "VGIN_RCL:757387"):
                j = obj["face_start"]
                result.append(tri[j:j + obj["face_count"]])
    assert len(result) == 3
    return np.concatenate(result)


def walls(plan):
    mesh, t = source("C399")
    permitted = {i for o in mesh["objects"] if o["kind"] == "deck_parapet"
                 for i in range(o["face_start"], o["face_start"] + o["face_count"])}
    assert set(plan["C399"]["remove"]) <= permitted
    t[plan["C399"]["remove"]] = np.nan
    for r in plan["C399"]["add"]:
        t[r["source"]] = r["xyz"]
    # Only vertical sides spanning pedestrian height. Include the original
    # perimeter and intentional far wall as well as the parapets.
    valid = (t[:, :, 2].min(1) < 16.45) & (t[:, :, 2].max(1) > 16.45)
    lines = sh.linestrings((t[valid, :, :2] - ORIGIN) @ FRAME.T)
    box = sh.box(-62, -15, 17, 15)
    return sh.union_all(lines[sh.intersects(box, lines)]).intersection(box)


def main():
    plan = json.loads((OUT / "repair.json").read_bytes())
    assert plan == build()
    guard = walls(plan)
    tri = roads()
    surface = sh.polygons(tri[:, :, :2])
    # One millimetre resolution in the C3 input. Join shared road seams.
    deck = sh.union_all(sh.polygons((tri[:, :, :2] - ORIGIN) @ FRAME.T)).buffer(.001).buffer(-.001)
    reach = sh.box(-61, -14, 16, 14).difference(guard.buffer(.32))
    region, = (part for part in sh.get_parts(reach) if part.covers(sh.Point(5, 2)))
    assert not region.intersects(deck.boundary), "Walkable escape to exposed edge"
    assert region.bounds[0] > -58.6 and region.bounds[0] < -58
    print("Reachable deck edge clearance m", region.distance(deck.boundary))

    def height(point):
        t = tri[sh.intersects(surface, sh.Point(point))]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        return float(max(t[:, 0, 2] - ((point - t[:, 0, :2]) * n[:, :2]).sum(1) / n[:, 2]))

    for filename, group in (("open", LANES), ("stops", STOPS)):
        legs = {}
        for key, (start, end, *stop) in group.items():
            a, b = world([start, end])
            ray = sh.LineString([start, end])
            legs[key] = [a.tolist(), b.tolist(), height(a)]
            if stop:
                contact = ray.intersection(guard.buffer(.34, quad_segs=64)).distance(sh.Point(start))
                assert abs(contact - stop[0]) < .002, key
                print(key, "first contact m", contact)
            else:
                assert region.covers(ray) and deck.covers(ray.buffer(.34)), key
                assert ray.distance(guard) > 1.0
                grades = np.array([height(p) for p in np.linspace(a, b, 171)])
                step = abs(np.diff(grades)).max()
                assert step < .01, key
                print(key, "nearest wall m", ray.distance(guard), "peak grade step m", step)
        (OUT / f"{filename}.json").write_text(json.dumps(legs, indent=2) + "\n")

    probes = []
    def probe(name, start, end, z, expect):
        assert guard.intersects(sh.LineString([start, end])) == (expect == "hit"), name
        probes.append(dict(id=name, start=[*world(start), z], end=[*world(end), z], expect=expect))

    for key, start, end in (("SB", (-22, 4.55), (12, 4.55)), ("NB", (12, -5.5), (-22, -5.5)),
                            ("insideSB", (-22, 1.65), (12, 1.65)), ("insideNB", (12, -1.8), (-22, -1.8)),
                            ("seamSB", (2, 6.7), (-1, 6.7)), ("seamNB", (2, -7.65), (-1, -7.65)),
                            ("railSB", (-1, 4), (-1, 7.25)), ("railNB", (-1, -4), (-1, -8.2)),
                            ("nose", (-16, -.214), (-18, -.214)), ("exit", (-55, -4), (-62, -4))):
        for z in (16.4, 16.9):
            probe(f"{key}_{z}", start, end, z, "clear" if key in ("SB", "NB", "insideSB", "insideNB") else "hit")
    for key, start, end in (("FarOuter", (-56, -7), (-56, -11.7)),
                            ("FarDividerNB", (-56, -4), (-56, -.40)), ("FarDividerSB", (-56, 3), (-56, -.40))):
        probe(key, start, end, 16.45, "hit")
    (OUT / "probes.json").write_text(json.dumps(probes, indent=2) + "\n")


if __name__ == "__main__":
    main()
