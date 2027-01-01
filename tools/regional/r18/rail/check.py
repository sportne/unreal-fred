"""Check emitted local-cm triangles against the adopted decks and crossings."""

from hashlib import sha256
import json
from sources import ROOT, OUT, tile, PIVOT, SCALE, np, sh
from corridor import MATERIALS, JOINS, CLOTH, RR, RUNS
from clearance_test import elevation
import charles


def normal(t):
    return np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])


def read(raw, row, key):
    assert sha256(raw).hexdigest() == row["sha"]
    t = np.frombuffer(raw, "<f4").reshape(-1, 3, 8)
    assert len(t) == row["triangles"] and np.isfinite(t).all()
    i = 0
    result = {}
    for mat, n in row["slots"]:
        xyz = t[i : i + n, :, :3].astype(float)
        assert np.linalg.norm(normal(xyz), axis=1).min() > 0.01
        uv = t[i : i + n, :, 3:5]
        assert abs(np.linalg.det((uv[:, 1:] - uv[:, :1]).astype(float))).min() > 1e-10
        result[mat] = xyz / SCALE + PIVOT[key]
        i += n
    assert i == len(t)
    return result


def inputs():
    bridge = json.loads((ROOT / "tools/regional/r16/bridges/release.json").read_bytes())
    decks = {}
    for k in ("C315", "C321"):
        raw = (ROOT / f"Saved/R16/Bridges/Bridge_{k}.bin").read_bytes()
        decks[k] = read(raw, bridge["inputs"]["meshes"][k], k)
    parts = {}
    rows = json.loads((OUT / "plan.json").read_bytes())["meshes"]
    for k, row in rows.items():
        tile_key = k[:4]
        assert row["label"] == f"SM_WP_{tile_key}_rail_block"
        assert row["hidden"] == (k == "C315_solid") and row["hide_original"] == (k == "C321")
        assert row["origin"] == ((np.array(PIVOT[tile_key]) - [0, 0, 10]) * SCALE).tolist()
        parts[k] = read((OUT / row["file"]).read_bytes(), row, tile_key)
    return parts, decks


def check_endpoints(parts, decks):
    # All four head corners per rail in both the new and old asset.
    for s, (y, z) in JOINS.items():
        k = "C321" if s > 0 else "C315"
        w, lo, hi = (0.038, 0.246, 0.301) if s < -200 else (0.04, 0.312, 0.378)
        for mesh in (parts[k], decks[k]):
            xyz = mesh[MATERIALS["Silver"]].reshape(-1, 3)
            points = [
                RR.pos(s, u + y + dy, z + h)
                for u in (-3.234, -1.726, 1.726, 3.234)
                for dy in (-w, w)
                for h in (lo, hi)
            ]
            err = max(np.linalg.norm(xyz - p, axis=1).min() for p in points)
            assert err < 0.0002, (k, s, err)

    # Reused C321 boundary vertices must have the same XYZ and winding.
    def edges(t):
        e = np.rint(t * 10000).astype("<i4").view("V12").reshape(-1, 3)
        pairs = np.stack((e, np.roll(e, -1, 1)), 2).reshape(-1, 2)
        keys = np.sort(pairs, axis=1).view("V24")
        _, i, n = np.unique(keys, return_index=True, return_counts=True)
        return set(pairs[i[n == 1]].view("V24").ravel().tolist())

    assert edges(tile("C321")["rail"]) == edges(parts["C321"][CLOTH])
    print("R16/R17 railhead joints and C321 perimeter match")


def clearance(upper, lower):
    # Exact minimum over intersections, including crossings far from any
    # original vertex. Treat upright walls via their closed floor/cap.
    upper = upper[abs(normal(upper)[:, 2]) > 1e-7]
    lower = lower[abs(normal(lower)[:, 2]) > 1e-7]
    u, l = sh.polygons(upper[:, :, :2]), sh.polygons(lower[:, :, :2])
    i, j = sh.STRtree(l).query(u, predicate="intersects")
    xy, k = sh.get_coordinates(sh.intersection(u[i], l[j]), return_index=True)
    return min(elevation(upper[i[k]], xy) - elevation(lower[j[k]], xy))


def check_cut():
    frame = charles.CHARLES
    folder = OUT / "Charles"
    report = json.loads((folder / "index.json").read_bytes())
    corrected = {}
    for key in charles.ORIGINAL:
        row = report[key]
        raw = (folder / row["file"]).read_bytes()
        assert sha256(raw).hexdigest() == row["sha"]
        new = np.frombuffer(raw, "<f8").reshape(-1, 3, 3)
        old = charles.read(key)
        assert np.array_equal(old[:, :, :2], new[:, :, :2])
        delta = old[:, :, 2] - new[:, :, 2]
        assert delta.min() >= 0 and delta.max() > 0
        changes = old[delta > 0]
        s, y, _ = frame.local(changes).T
        assert abs(s).max() < 20.35 and abs(y).min() > 5.16 and abs(y).max() < 17.6
        if key == charles.GROUND:
            original = np.fromfile(ROOT / f"Saved/R18/geo/{key}.bin", "<f8").reshape(old.shape)
            assert np.array_equal(original[delta > 0], changes)
        corrected[key] = new

    # Check all the way out to the coping. A good centerline sample alone
    # would miss an angular wedge at the back of the walk.
    xy = (
        frame.xy
        + np.arange(-15, 15, 0.05)[:, None, None] * frame.t
        - np.arange(5.25, 7.56, 0.05)[None, :, None] * frame.n
    ).reshape(-1, 2)

    def surface(key):
        t = corrected[key]
        mask = (abs(t[:, :, 0] - 112.53) < 30) & (abs(t[:, :, 1] + 673.81) < 30)
        t = t[mask.any(1)]
        i, j = sh.STRtree(sh.polygons(t[:, :, :2])).query(sh.points(xy), predicate="intersects")
        z = np.full(len(xy), -np.inf)
        np.maximum.at(z, i, elevation(t[j], xy[i]))
        assert np.isfinite(z).all()
        return z

    walk = surface(charles.WALK)
    assert walk.max() < 11.43 and walk.min() > 11.09
    assert min(walk - surface(charles.GROUND)) > 0.010
    print(len(xy), "Charles sidewalk samples clear of terrain")


def check_track(parts):
    for key in ("C308", "C315", "C321"):
        source = parts[key].get(CLOTH, tile(key)["rail"])
        if key != "C321":
            source = np.vstack([source, tile("C314")["rail"]])
        for name, minimum in (("Silver", 0.26), ("Waterline", 0.10)):
            t = parts[key][MATERIALS[name]]
            top = t[normal(t)[:, 2] > 0.0001]
            gap = clearance(top, source)
            assert gap > minimum, (key, name, gap)
            print(f"{key} {name} top above original bed by >= {gap:.3f} m")
        count = sum(round((b - a) / 0.686) * 2 for k, a, b in RUNS if k == key)
        assert len(parts[key][MATERIALS["Waterline"]]) == count * 10


def check_crossings(parts, decks):
    t = np.vstack(list(parts["C315"].values()))
    road = tile("C315")["road"]
    # Only Charles crosses this run. The adjoining spans over Princess
    # Anne, Caroline and Sophia remain in the pinned station/viaduct mesh.
    d = clearance(t, road)
    print(f"Charles visible road clearance {d:.3f} m")
    assert d > 3.7
    c = np.vstack(list(parts["C315_solid"].values()))
    # The new walk shares a centimetre-high edge with the asphalt. Only
    # this seam may touch the road projection below the structure.
    low = c[:, :, 2].max(1) < 11.8
    assert clearance(c[~low], road) > 4
    walk = c[low]
    u, l = sh.polygons(walk[:, :, :2]), sh.polygons(road[:, :, :2])
    i, j = sh.STRtree(l).query(u, predicate="intersects")
    xy, k = sh.get_coordinates(sh.intersection(u[i], l[j]), return_index=True)
    right = -(xy - charles.CHARLES.xy) @ charles.CHARLES.n
    assert right.min() > 5.03 and right.max() < 5.11
    dz = elevation(walk[i[k]], xy) - elevation(road[j[k]], xy)
    assert dz.min() > 0.006 and dz.max() < 0.012, (dz.min(), dz.max())
    frame = charles.CHARLES
    xy = frame.xy + np.arange(-15, 15, 0.02)[:, None] * frame.t - 6.75 * frame.n
    i, j = sh.STRtree(u).query(sh.points(xy), predicate="intersects")
    z = np.full(len(xy), -np.inf)
    np.maximum.at(z, i, elevation(walk[j], xy[i]))
    assert z.min() > 11.12 and z.max() < 11.37 and np.max(abs(np.diff(z))) < 0.007
    print(f"Charles east walk: {len(z)} samples, {z.min():.3f} to {z.max():.3f} m")
    # Check the published road surface AND the lower girder edges under
    # Blue and Gray. Both should clear the entire new visual rail assembly.
    t = np.vstack(list(parts["C308"].values()))
    for upper in (tile("C314")["road"], np.vstack(list(decks["C315"].values()))):
        gap = clearance(upper, t)
        print(f"Blue and Gray clearance {gap:.3f} m")
        assert gap > 6.5


if __name__ == "__main__":
    assert __debug__
    parts, decks = inputs()
    check_endpoints(parts, decks)
    check_cut()
    check_crossings(parts, decks)
    check_track(parts)
