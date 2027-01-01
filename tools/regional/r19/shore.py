"""Visual soil only, either side of the R18 pond footbridge. Offline, in metres."""
import json
from pathlib import Path
import sys

from prepare import OUT, TYPE, np, smooth

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r18/canal"))
from canal import Grade, channel, sh, xyz

BANK = OUT / "bank"
ORIGIN = np.array([-1000., 1000., 0.])
CM = np.array([100., -100., 100.])
FIRST, LAST = 2021., 2181.


def read(name, folder=BANK):
    return np.fromfile(folder / (name + ".bin"), dtype=TYPE)


def metres(points):
    return points / CM + ORIGIN


def soften(x, sigma):
    # One sample every 25 cm along the R18 channel.
    radius = int(np.ceil(3 * sigma / .25))
    k = np.exp(-.5 * (.25 * np.arange(-radius, radius+1) / sigma)**2)
    return np.convolve(np.pad(x, radius, mode="edge"), k / k.sum(), mode="valid")


def original(soil, sign):
    """Recover the three R18 rails and exact section ends despite UE reordering."""
    s = np.arange(626., 3088., 1.25)
    p, r, _, _ = channel(s)
    q, ids = np.unique(metres(soil["xyz"].reshape(-1, 3)), axis=0, return_inverse=True)
    station = sh.STRtree(sh.points(p)).nearest(sh.points(q[:, :2]))
    delta = q[:, :2] - p[station]
    dist = sign * (delta * r[station]).sum(1)
    keep = (dist > 0) & (s[station] >= FIRST) & (s[station] <= LAST)
    order = np.lexsort((dist[keep], station[keep]))
    assert np.array_equal(s[station[keep]][order], np.repeat(np.arange(FIRST, LAST+.1, 1.25), 3))
    rails = q[keep][order].reshape(-1, 3, 3)
    removed = soil["id"][keep[ids.reshape(-1, 3)].all(1)]
    assert len(removed) == 4 * (len(rails)-1)
    return rails, removed


def joins(new, soil, removed):
    """Fade the R18 split normals into the rounded profile at the four joins."""
    # Each station has two faces on the wet slope and two on the dry return.
    # Use the old face incident on each shared edge, including its hard crest.
    faces = new.reshape(-1, 2, 2, 3, 12)
    kept = soil[~np.isin(soil["id"], removed)]
    for end in (0, -1):
        for band in (0, 1):
            q = faces[end, band].reshape(-1, 12)
            edge = np.unique(q[q[:, 7] == 0, :3], axis=0)
            assert len(edge) == 2
            a, b = ((kept["xyz"] == p).all(2).any(1) for p in edge)
            adjacent, = kept[a & b]
            assert (adjacent["n"] == adjacent["n"][0]).all()
            panel = faces[:6, band] if end == 0 else faces[-6:, band]
            mix = panel[..., 7:8] * 4
            n = adjacent["n"][0] * (1-mix) + panel[..., 9:] * mix
            panel[..., 9:] = n / np.linalg.norm(n, axis=-1, keepdims=True)


def rebuild(soil, land, pool, sign):
    old, removed = original(soil, sign)
    s = np.arange(FIRST, LAST+.1, .25)
    p, r, w, h = channel(s)
    r *= sign

    def at(distance):
        return p + r * distance[:, None]

    # Measure the actual contact with both meshes. Avoid extrapolating this
    # local fit across reaches with islands, changes in pool level or road decks.
    x = np.arange(.1, 9., .04)
    xy = p[:, None] + r[:, None] * x[None, :, None]
    z = land(xy)
    dry = z >= h[:, None]
    assert np.isfinite(z).all() and (np.diff(dry.astype(int), axis=1) == 1).sum() == len(s)
    assert not dry[:, 0].any() and dry[:, -1].all() and np.ptp(h) == 0
    contact = x[dry.argmax(axis=1)] - .02
    # Round both sides of sharp returns. Cap the extra soil along shallow
    # stretches, then break up the contour with small correlated variations.
    rng = np.random.default_rng(1900 + sign)
    edge = soften(np.clip(soften(contact, 1.15), contact-.63, contact+.04), .58)
    edge -= .26 + .07*np.sin(.72*s+sign) + .055*soften(rng.standard_normal(len(s)), .32)
    # At acute points the existing terrain can still poke through the
    # averaged shoreline. Extend each correction smoothly to nearby rows.
    excess = np.maximum(0, edge - contact + .12)
    correction = np.zeros_like(excess)
    for i in np.flatnonzero(excess):
        np.maximum(correction, excess[i]*np.exp(-.5*((s-s[i])/1.0)**2), out=correction)
    edge -= soften(correction, .23)*1.06
    crest = edge + .27
    rise = .086 + .017*np.sin(1.1*s+sign) + .012*soften(rng.standard_normal(len(s)), .45)
    rails = np.stack([xyz(at(edge-.4), h-rise*.4/.27), xyz(at(crest), h+rise),
                      xyz(at(w+1.11), h+.055)], axis=1)
    # Join both old cross sections exactly. The rear rail remains buried.
    ends = np.minimum(s-FIRST, LAST-s)
    fade = np.clip(ends/2, 0, 1)
    for i, section in ((0, old[0]), (-1, old[-1])):
        use = (ends < 2) & (abs(s-s[i]) < 2)
        rails[use] += (section - rails[i]) * (1-fade[use, None, None])
    # Recompute the line through the adjusted toe and lip at the pool level.
    water = pool(rails[:, 0, :2])
    depth = water - rails[:, 0, 2]
    fraction = depth / (rails[:, 1, 2] - rails[:, 0, 2])
    assert ((fraction > 0) & (fraction < 1)).all()
    line = rails[:, 0, :2] + fraction[:, None]*(rails[:, 1, :2] - rails[:, 0, :2])
    # UV1 stores signed distance from water and the varying soil width.
    # UV2.x blends from the original R18 soil to this study over six metres.
    width = .19 + .14*np.sin(s*.62+sign) + .13*np.sin(s*1.43) + .14*soften(rng.standard_normal(len(s)), .42)
    uv = np.empty((*rails.shape[:2], 3))
    uv[:, :, 0] = ((rails[:, :, :2] - line[:, None]) * r[:, None]).sum(2)
    uv[:, :, 1] = (fade * width + (1-fade)*.65)[:, None]
    uv[:, :, 2] = np.clip(ends/6, 0, 1)[:, None]
    profile = np.concatenate([rails, uv], axis=2)
    quads = np.stack((profile[:-1, :-1], profile[1:, :-1], profile[1:, 1:], profile[:-1, 1:]), axis=2)
    t = quads[:, :, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3, 6)
    if sign == 1:
        t = t[:, ::-1]
    new = np.zeros((len(t), 3, 12), dtype="<f4")
    new[:, :, :3] = (t[:, :, :3] - ORIGIN) * CM
    # Keep the original T_MS_Soil_C projection inside its central loam area.
    uv0 = new[:, :, :2].astype(float) / 150
    size = np.maximum(np.ptp(uv0, axis=1, keepdims=True).max(axis=2, keepdims=True), .55)
    center = .5 * (uv0.min(axis=1, keepdims=True) + uv0.max(axis=1, keepdims=True))
    new[:, :, 3:5] = .5 + .62*(uv0-center)/size
    new[:, :, 5:8] = t[:, :, 3:]
    a, b, c = new[:, :, :3].astype(float).transpose(1, 0, 2)
    flat = np.cross(c-a, b-a)
    assert (flat[:, 2] > 1).all()
    flat /= np.linalg.norm(flat, axis=1)[:, None]
    n = smooth(new[:, :, :3])
    new[:, :, 9:] = np.where(n[:, :, 2:] > 0, n, flat[:, None])
    joins(new, soil, removed)
    check(metres(new[:, :, :3]), land, pool, rails[:, 2], sign)
    return removed, new


def check(tris, land, pool, rear, sign):
    # Sample the actual transferred float32 triangles and the original R18 water.
    back = rear[:-1, None] + np.diff(rear, axis=0)[:, None]*np.arange(8)[None, :, None]/8
    bury = (land(back[:, :, :2]) - back[:, :, 2]).min()
    assert bury > .05, bury
    p, r, _, _ = channel(np.arange(FIRST+.05, LAST, .1))
    xy = p[:, None] + sign*r[:, None]*np.arange(1., 9.01, .05)[None, :, None]
    wet = pool(xy)
    ground = land(xy)
    margin = Grade(tris)(xy)
    dry = np.fmax(ground, margin) > wet + .005
    spills = np.maximum.accumulate(dry, axis=1) & (wet > np.fmax(ground, margin) + .005)
    assert not spills.any(), spills.sum()
    lift = np.nanmax(margin - np.fmax(wet, ground))
    assert lift < .15, lift
    print(f"Bank {sign} checked {wet.size} samples, rear buried {bury:.3f} m, maximum rise {lift:.3f} m")


def build():
    cat = json.loads((OUT/"actors.json").read_bytes())
    terrain = []
    for name, row in cat.items():
        if name.startswith("R8gTerrain_C320_"):
            assert row["origin"] == [-100000, -100000, -1000]
            terrain.append(read(name, OUT)["xyz"])
    land = Grade(metres(np.concatenate(terrain + [read("SM_R18_Canal_Banks_C320")["xyz"]])))
    pool = Grade(metres(read("water")["xyz"]))
    soil = read("soil")
    removed, new = map(np.concatenate, zip(*(rebuild(soil, land, pool, k) for k in (1, -1))))
    path = sh.STRtree(sh.polygons(read("path")["xyz"][:, :, :2]))
    assert not path.query(sh.polygons(new[:, :, :2]), predicate="intersects").size
    assert len(np.unique(removed)) == len(removed) and np.isfinite(new).all()
    return removed, new


if __name__ == "__main__":
    assert __debug__
    removed, new = build()
    removed.tofile(BANK/"shore.ids")
    new.tofile(BANK/"shore.bin")
    print(f"Replace {len(removed)} soil triangles with {len(new)}")
