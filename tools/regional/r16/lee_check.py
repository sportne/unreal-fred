"""Geometry, duplicate and walking checks for lee.py. Run lee.py first."""
from collections import Counter

from lee import (
    BACK, CURB, EDGE, END, INNER, ROLL, SOIL, START, STOCK, STEMS, foliage, load,
    low_roots, np, plan, sh, understory, _heights,
)

# The frozen Arc house exports underlying the BN surface recipes.
HOUSES = {
    "Arc_2311729": "7076c0249522b3b77476369d0b15271e5fe0598fcfa8ae7187b3534bb33af840",
    "Arc_2311747": "891536a356112f944ad1765eaa216c353639e9568a8962e2921976199472a992",
    "Arc_2311760": "677c8da34d658caf3e862076d111daee01106ad45cd4fb5991629130ae322c86",
    "Arc_2311766": "867a6ea9b231ef095ece4ccc133bf37ba2ca78731c315a74e9b37f7dbf98bf4c",
}
# The same straight leg as r15/walk.py. BP_MarketWalker radius 34 cm.
ROUTE = np.array([[-411.585, -646.094], [-433.003, -605.384]])


def inventory(scene, actors):
    """The integrated lamps are offset from the two early study positions."""
    found = {}
    for label, actor in actors.items():
        if label.startswith("StreetFinish_"):
            continue  # Exclude our own layer from a repeat probe.
        for component in actor["components"].values():
            mesh = component["asset"].split(".")[-1]
            for p in component.get("instances", []):
                st = scene.station(np.array(p[:2])/[100, -100])
                if 78 < st[0] < 140 and -8 < st[1] < 16:
                    found.setdefault(mesh, []).append([*st, p[2]/100 + 10])
    assert {k: len(v) for k, v in found.items()} == {
        "SM_Fred_TimberPole": 4, "SM_Fred_RoadwayArm": 4,
    }, "Changed street furniture or additional planting"
    posts = np.array(sorted(found["SM_Fred_TimberPole"]))
    arms = np.array(sorted(found["SM_Fred_RoadwayArm"]))
    assert np.allclose(arms[:, 2]-posts[:, 2], 7.6, atol=.002)
    assert np.all(np.sign(posts[:, 1])*(posts[:, 1]-arms[:, 1]) > .08)
    east = posts[posts[:, 1] > 0]
    assert np.allclose(east[:, :2], [[86.020, 5.332], [123.028, 5.327]], atol=.003)
    grade = scene.grade(scene.world(east[:, :2]), "SiteSlab")
    assert np.max(abs(east[:, 2]-grade)) < .016, (east, grade)
    for s, v, _ in east:
        assert scene.strip.contains(sh.box(s-.17, v-.17, s+.17, v+.17))
    print("Retained two lamps on each side. East post stations", east[:, 0].round(3))
    return sh.MultiPoint(east[:, :2]).buffer(.17)


def branches(scene, houses, posts):
    """Use all faces which cross the low-branch limit, including long sprays."""
    mesh = load(ROLL.parent/"phase4a1/transfer/StreetTree.json")["meshes"][0]
    vertices = np.array(mesh["vertices"])
    trunks = np.memmap(ROLL/"R8i/trunks.bin", mode="r", dtype="<f8").reshape(-1, 6)
    assert len(trunks) == 337813
    crowns = []
    for house in STEMS:
        key = "Lee_"+house+"_tree"
        r = scene.rows[key]
        xyz = np.array(r["xyz_m"])
        yaw = np.radians(r["yaw_deg"])
        c, s = np.cos(yaw), np.sin(yaw)
        tree = (vertices*r["scale"]) @ [[c, -s, 0], [s, c, 0], [0, 0, 1]] + xyz
        base = tree[vertices[:, 2] < -.058]
        assert scene.soil["Lee_"+house+"_soil"].contains(sh.MultiPoint(scene.station(base[:, :2])))
        depth = scene.grade(base[:, :2]) + SOIL - base[:, 2]
        assert .01 < depth.min() and depth.max() < .10
        high = houses[houses[:, :, 2].max(1) > xyz[2]+.45]
        crown = foliage.hull(tree)
        gap = sh.distance(plan(high), crown).min()
        assert gap > .15 and all(crown.distance(p) > .15 for p in crowns)
        extent = sh.transform(crown, scene.station)
        assert extent.bounds[1] > CURB+.15 and extent.distance(posts) > .15
        crowns.append(crown)
        faces = tree[mesh["faces"]]
        low = foliage.hull(faces[faces[:, :, 2].min(1) <= xyz[2]+.45+2.4])
        clear = sh.transform(low, scene.station).distance(scene.paving)
        assert clear > .15, f"Low branch over paving at {house}"
        assert sh.distance(plan(houses), low).min() > .15
        nearest = np.linalg.norm(trunks[:, :2]/[100, -100]-xyz[:2], axis=1).min()
        assert nearest > 15
        print(f"{house} canopy to porch {gap:.3f} m, low limbs to pavement {clear:.3f} m,"
              f" existing trunk {nearest:.2f} m, root embed {100*depth.min():.1f}-{100*depth.max():.1f} cm")


def garden(scene, houses):
    assert len(scene.soil) == 8
    tree = sh.STRtree(plan(houses))
    shapes = list(scene.soil.values())
    assert all(a.distance(b) > .04 for i, a in enumerate(shapes) for b in shapes[:i])
    embed, clear, frontage = [], [], []
    for key, row in scene.rows.items():
        mesh = row["mesh"]
        if mesh not in STOCK:
            continue
        roots = low_roots(mesh)*row["scale"] @ understory.basis(row) + row["xyz_m"]
        soil = scene.soil[row["host"]]
        assert soil.contains(sh.MultiPoint(scene.station(roots[:, :2])))
        embed.extend(scene.grade(roots[:, :2]) + SOIL - roots[:, 2])
        box = understory.project(row, understory.SIZE[mesh])
        st = sh.transform(box, scene.station)
        assert all(st.distance(sh.Point(p)) > .36 for p in STEMS.values()), key
        assert all(st.distance(g) > .04 for k, g in scene.soil.items() if k != row["host"]), key
        clearance = st.distance(scene.paving)
        gap = tree.geometries[tree.nearest(box)].distance(box)
        assert min(clearance, gap) > .15, (key, clearance, gap)
        clear.append(clearance)
        frontage.append(gap)
    assert min(embed) > .002 and max(embed) < .025, "Root off grade"
    print(f"Low plants clear paving {min(clear):.3f} m, houses and entries {min(frontage):.3f} m."
          f" Root embed {1000*min(embed):.1f}-{1000*max(embed):.1f} mm")


def routes(scene, posts, sites, descriptions, houses):
    """Trace a 1.00 m path at each entry, reserving the wider public walk."""
    lane = sh.box(START, EDGE, END, INNER)
    assert (lane - scene.paving).area < 1e-6 and lane.disjoint(posts)
    center = sh.LineString(scene.station(ROUTE))
    assert lane.contains(center.buffer(.34))
    assert center.distance(posts) > .34
    assert scene.strip.disjoint(scene.crossings.buffer(-.001))
    assert (scene.returns & scene.entrances).area < 1e-7
    # Every existing drive or approach continues across both new edges.
    # Use the actual widths at the curbward ends, including the BN 709 path.
    for mouth in sh.get_parts((scene.entrances | scene.yards) & sh.box(START, BACK, END, BACK+.01)):
        left, _, right, _ = mouth.bounds
        assert right-left > 1.15
        apron = sh.box(left+.015, CURB, right-.015, BACK)
        assert (apron - scene.paving).area < 1e-6
    curb = sh.polygons(scene.station(scene.terrain["Curb"][:, :, :2]))
    assert sh.distance(curb, scene.strip).min() > 0
    # Sample the whole slab including the R2/R3 boundary and the angled
    # entrances. Keep the toe and risers out of the straight approach probe.
    floor = np.vstack([scene.terrain["SiteSlab"], scene.terrain["ground"]])
    local = np.stack(np.meshgrid(np.linspace(START, END, 600), np.linspace(EDGE, INNER, 24)), axis=-1)
    z = _heights(floor, scene.world(local.reshape(-1, 2))).reshape(local.shape[:2])
    assert np.isfinite(z).all() and max(abs(np.diff(z, axis=i)).max() for i in (0, 1)) < .04
    print(f"Lane {INNER-EDGE:.2f} m, Lee route axis to nearest post edge {center.distance(posts):.3f} m")
    legs = {}
    for ref, h in zip(HOUSES, houses, strict=True):
        key = "VGIN:"+ref[4:]
        s, desc = sites[key], descriptions[key]
        assert s["road"] == 353652 and s["walk_material"] == "SiteSlab"
        (left, _, right, end), = desc["surround"]["paving"]
        x = (left+right)/2
        (entry, _), = desc["decisions"]["entrance_centers"]
        assert abs(entry-x) < .001 and right-left >= 1.15
        u, v = s["frame"]["right"]
        side, inward = np.array([[u, v], [-v, u]])
        door = np.array(foliage.world(s, (x, 0, 0))[:2])
        d = scene.station(door)
        start = door + inward*((5.895-d[1])/(inward@scene.axes[1]))
        finish = door + inward*(end-.85)
        line = sh.LineString(scene.station([start, finish]))
        assert line.buffer(.50, cap_style="flat").within(scene.paving), "Broken approach "+key
        assert line.distance(posts) > .50
        # Trace past the packaged leg's release point toward the first step.
        # A center probe alone would miss a slot or a high edge at the join.
        a = np.linspace(start, door+inward*(end-.32), 140)
        xy = (a[:, None, :] + np.linspace(-.50, .50, 13)[None, :, None]*side).reshape(-1, 2)
        levels = np.maximum(_heights(floor, xy), _heights(h, xy)).reshape(len(a), -1)
        rise = abs(np.diff(levels, axis=0)).max()
        assert np.isfinite(levels).all() and rise < .035, (key, rise)
        number = s["address"].split()[0]
        legs["Lee"+number] = [start.tolist(), finish.tolist(), scene.grade([start], "SiteSlab")[0]]
        print(f"{number} release after {line.length:.2f} m, peak sample rise {100*rise:.1f} cm")
    return legs


def verify(scene, transfer, actors):
    assert transfer.is_dir() and actors.is_file()
    foliage.LIVE = transfer
    manifest = load(transfer/"geometry/manifest.json")
    assert tuple(HOUSES) == foliage.FRONTS
    assert all(manifest[k]["sha"] == value for k, value in HOUSES.items())
    houses = list(foliage.fronts())
    posts = inventory(scene, load(actors))
    branches(scene, np.concatenate(houses), posts)
    garden(scene, np.concatenate(houses))
    legs = routes(scene, posts, load(transfer/"sites.json"), load(transfer/"descriptions.json"), houses)
    print(Counter(v["mesh"].split("/")[-1] for v in scene.rows.values()))
    print("New turf and loam areas", round(scene.strip.area+scene.returns.area, 2),
          round(sum(g.area for g in scene.soil.values()), 2), "m2")
    return legs
