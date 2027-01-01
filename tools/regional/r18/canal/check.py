"""Offline checks of the canal transfer against the existing city."""

import json
import sys

from canal import MATERIALS, OUT, ROLL, ROOT, Canal, Grade, channel, clip_tile, np, sh


def transfer(c):
    index = json.loads((OUT / "index.json").read_bytes())
    assert len(index) == 4
    banks, water = [], []
    for role in ["Pool", "Banks"]:
        seam = []
        for tile in (319, 320):
            item = index[f"Canal_{role}_C{tile}"]
            assert item["collision"] == (role == "Banks")
            suffix = "water_pass" if role == "Pool" else "riverbed_block"
            assert item["label"] == f"SM_WP_C{tile}_{suffix}"
            xyz = np.fromfile(OUT / item["file"], "<f8").reshape(-1, 3, 3)
            assert sum(v for _, v in item["slots"]) == len(xyz)
            idx = 0
            for name, count in item["slots"]:
                (key,) = [k for k, v in MATERIALS.items() if v.format(tile) == name]
                original = clip_tile(np.concatenate(c.parts[key]), tile)
                assert np.array_equal(xyz[idx : idx + count], original)
                idx += count
                if key == "pool":
                    water.append(original)
                elif key in ("earth", "gravel", "towpath"):
                    banks.append(original)
            assert (xyz[:, :, 0].max() if tile == 319 else xyz[:, :, 0].min()) == -2000
            seam.append(np.unique(xyz[xyz[:, :, 0] == -2000].round(6), axis=0))
        assert np.array_equal(*seam)
        print(role, "shared seam points", len(seam[0]))
    return Grade(np.concatenate(water)), Grade(np.concatenate(banks))


def bridge_fascias(c):
    """The long steel girders must sit inside both edges of each slab."""
    steel = np.concatenate(c.parts["steel"]).reshape(-1, 3)
    slabs = np.concatenate(c.parts["slab"]).reshape(-1, 3)
    for a, b in c.decks:
        axis = b[:2] - a[:2]
        length = np.linalg.norm(axis)
        side = np.array([-axis[1], axis[0]]) / length

        def local(points):
            d = points - a
            u = d[:, :2] @ axis / length
            v = d[:, :2] @ side
            z = d[:, 2] - u * (b[2] - a[2]) / length
            on_span = (u >= -0.1) & (u <= length + 0.1) & (abs(v) < 2)
            return v[on_span & (z < -0.05)]

        fascia, girder = local(slabs), local(steel)
        assert len(fascia) and len(girder)
        for sign in (-1, 1):
            gap = (sign * fascia).max() - (sign * girder).max()
            assert 0.02 <= gap <= 0.03, (a, sign, gap)


def reach(c, pool, banks):
    # Sample between cross sections, including bends and the tile boundary.
    # Exclude deck tops, intake and upstream bed transition.
    s = np.arange(625.25, 3088, 0.5)
    p, r, _w, h = channel(s)
    xy = p[:, None] + r[:, None] * np.linspace(-6, 6, 25)[None, :, None]
    level = pool(xy)
    depth = level - np.fmax(c.grade(xy), banks(xy))
    assert np.nanmax(np.abs(level - h[:, None])) < 0.015
    assert (depth > 0.01).any(axis=1).all()
    assert np.nanmax(depth) < 1.4
    print(
        "Wet sections",
        len(s),
        "estimated median center depth",
        round(float(np.nanmedian(depth[:, 12])), 2),
    )
    # Both long outside edges of the water ribbon must enter solid ground.
    t = np.concatenate(c.parts["pool"])

    # Upward winding may reverse triangle order. Find boundary vertices directly.
    coords = np.unique(t.reshape(-1, 3), axis=0)
    bed = Grade(np.concatenate(c.parts["waterline"]))
    grade = np.fmax(c.grade(coords[:, :2]), np.fmax(bed(coords[:, :2]), banks(coords[:, :2])))
    assert np.isfinite(grade).all()
    assert (grade - coords[:, 2] > 0.08).all()


def approaches(c, pool, banks):
    sys.path.insert(0, str(ROOT / "tools/regional/r16"))
    import roads

    links, _, road, _ = roads.sources()
    for rid in (353011, 353202, 626133, 353552, 666100):
        (owner,) = links[rid]["owners"]
        f = slice(owner["start"], owner["start"] + owner["count"])
        tri = road[owner["mesh"]][0][f] + [0, 0, 10]
        points = np.vstack((tri.reshape(-1, 3), tri.mean(axis=1)))
        deck = points[:, 2] - pool(points[:, :2])
        assert np.nanmin(deck) > 1.45
        assert np.nanmin(points[:, 2] - banks(points[:, :2])) > 0.35
        print(rid, "sampled pavement above water", round(float(np.nanmin(deck)), 2))


def walk(c, pool):
    trees = json.loads((OUT / "trees.json").read_bytes())
    removed = {(t["x"], t["y"]) for t in trees}
    assert len(removed) == len({t["id"] for t in trees}) == len(trees)
    stems = np.fromfile(ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    xy = stems[:, :2] / [100, -100]
    idx = (xy[:, 0] > -2400) & (xy[:, 0] < -480) & (xy[:, 1] > 350) & (xy[:, 1] < 1530)
    xy = xy[idx].round(2)
    gone = np.array([tuple(p) in removed for p in xy])
    assert sum(gone) == len(removed)
    radius = stems[idx, 3:5].max(axis=1) * 0.5
    routes = [(p, 1.36) for p in c.walks.values()]
    routes += [(np.array([a, b]), 1.29) for a, b in c.decks]
    conflict = np.zeros(len(xy), bool)
    for points, width in routes:
        trail = sh.LineString(points[:, :2]).buffer(width, cap_style="flat")
        conflict |= sh.dwithin(sh.points(xy), trail, radius)
    assert not (conflict & ~gone).any()
    submerged = xy[gone & ~conflict]
    assert (pool(submerged) - c.grade(submerged) > 0.02).all()
    print("Stem conflicts", sum(conflict), "pavement and decks,", len(submerged), "pool")
    for key, p in c.walks.items():
        u = np.arange(8)[None, :, None] / 8
        probe = (p[:-1, None, :] + u * np.diff(p, axis=0)[:, None, :]).reshape(-1, 3)
        drift = probe[:, 2] - c.grade(probe[:, :2])
        assert drift.min() > 0.01
        grade = abs(np.diff(p[:, 2])) / np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)
        assert grade.max() < 0.20
        print(
            "Towpath",
            key,
            "length",
            round(sh.LineString(p).length),
            "max center grade",
            round(grade.max(), 2),
        )
    # Two real endpoints on the raised playing surface. Test the new
    # collision representation at short walking intervals along the chord.
    a, b = c.walks[1756][[155, 164]]
    p = np.linspace(a, b, 101)
    top = Grade(np.concatenate(c.parts["towpath"]))(p[:, :2])
    assert np.max(np.abs(top - p[:, 2])) < 0.01
    assert np.min(top - c.grade(p[:, :2])) > 0.03
    for a, b in c.decks:
        pts = np.linspace(a, b, 101)
        assert np.nanmin(pts[:, 2] - pool(pts[:, :2])) > 1.2
        assert np.nanmin(pts[:, 2] - c.grade(pts[:, :2])) > -0.02
        assert abs(b[2] - c.grade(b[None, :2])[0]) < 0.05


if __name__ == "__main__":
    assert __debug__
    c = Canal()
    c.build()
    bridge_fascias(c)
    pool, banks = transfer(c)
    reach(c, pool, banks)
    walk(c, pool)
    approaches(c, pool, banks)
