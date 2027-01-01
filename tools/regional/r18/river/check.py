"""Small offline checks against the extracted streamed meshes."""

import banks as b
from banks import np, sh
from shore_detail import ledges


def check_ledges():
    faces = {}
    ledges(faces, b.stage)
    triangles = np.concatenate(list(faces.values()))
    vertices, ids = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    directed = np.stack((ids, np.roll(ids, -1, axis=1)), axis=2).reshape(-1, 2)
    assert len(np.unique(directed, axis=0)) == len(directed)
    edge, count = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    # Eight groups of three open shells. The only exposed edges should be at
    # the bottoms of the submerged skirts, never at the water or on the crown.
    assert len(vertices) - len(edge) + len(triangles) == 24
    x, y, z = vertices[edge[count == 1]].reshape(-1, 3).T
    assert len(z) and (z < b.stage(x, y) - 0.9).all()


def read(label, folder="geo"):
    return np.fromfile(b.OUT / folder / (label + ".bin"), "<f8").reshape(-1, 3, 3)


def edges(t):
    e = t[:, [[0, 1], [1, 2], [2, 0]], :2].reshape(-1, 2, 2)
    swap = (e[:, 0, 0] > e[:, 1, 0]) | ((e[:, 0, 0] == e[:, 1, 0]) & (e[:, 0, 1] > e[:, 1, 1]))
    e[swap] = e[swap, ::-1]
    e, n = np.unique(e, axis=0, return_counts=True)
    return e[n == 1]


def heights(mesh, line):
    xy = np.linspace(*line, 301)
    lo, hi = xy.min(0), xy.max(0)
    mesh = mesh[((mesh[:, :, :2].max(1) >= lo) & (mesh[:, :, :2].min(1) <= hi)).all(1)]
    ids, tri = sh.STRtree(sh.polygons(mesh[:, :, :2])).query(sh.points(xy), predicate="intersects")
    a, d, e = mesh[tri].transpose(1, 0, 2)
    normal = np.cross(d - a, e - a)
    z = a[:, 2] - ((xy[ids] - a[:, :2]) * normal[:, :2]).sum(1) / normal[:, 2]
    v = np.full(len(xy), np.nan)
    v[ids] = z
    assert np.isfinite(v).all(), (line, xy[~np.isfinite(v)][:3])
    return v, np.linalg.norm(hi - lo) / 300


def check():
    check_ledges()
    source = b.json.loads((b.SOURCE / "index.json").read_bytes())
    records = b.json.loads((b.OUT / "geo/index.json").read_bytes())
    extras = b.json.loads((b.OUT / "extra/index.json").read_bytes())
    ground = []
    for label, row in records.items():
        t = read(label)
        old = b.read(source[label])
        assert row["sha"] == b.sha256(t).hexdigest() and len(t) == row["triangles"]
        if row.get("remesh"):
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]
            assert (n > 0).all() and np.array_equal(edges(t), edges(old))
            assert sum(m for _, m in row["slots"]) == len(t)
        else:
            assert np.array_equal(old[:, :, :2], t[:, :, :2])
        if label.startswith("SM_WP_C320"):
            sel = (
                np.ones(len(t), bool) if row.get("remesh") else (abs(t[:, :, 2] - old[:, :, 2]).max(1) > 1e-7)
            )
            ground.append(t[sel])
    for label, row in extras.items():
        t = read(label, "extra")
        assert sum(m for _, m in row["slots"]) == len(t)
        assert row["sha"] == b.sha256(t).hexdigest()
        assert np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).min() > 1e-6
    patches = {
        name: (read(name) if name in records else b.read(row))
        for name, row in source.items()
        if name.startswith("R8gDistant_C320_")
    }
    original = {k: v.copy() for k, v in patches.items()}
    for k, t in b.clear_backdrop(ground, patches):
        assert np.max(original[k] - t) < 1e-7

    def changed(label):
        a = read(label).reshape(-1, 3)
        d = b.read(source[label]).reshape(-1, 3)
        return {tuple(v) for v in a[abs(a[:, 2] - d[:, 2]) > 1e-7]}

    rendered = set().union(*(changed(k) for k in records if k.startswith("R8gTerrain_")))
    collision = changed("SM_WP_C320_terrain_block")
    assert rendered == collision
    contacts = 0
    reach = b.geometry()["river_reach"].buffer(0.01)
    for tile in b.TILES:

        def samples(layer, tile=tile):
            vertices = read(f"SM_WP_C{tile}_{layer}_block").reshape(-1, 3)
            return {(x, y): z for x, y, z in np.unique(vertices, axis=0)}

        top, bed = samples("terrain"), samples("riverbed")
        common = top.keys() & bed.keys()
        assert common and all(top[k] == bed[k] for k in common)
        contacts += len(common)
        label = f"SM_WP_C{tile}_water_pass"
        x, y, z = read(label).reshape(-1, 3).T
        zone = sh.contains_xy(reach, x, y) & (y > -1525) & ((x - 0.47 * y + 1900) > 45)
        assert abs((z - b.stage(x, y))[zone]).max() < 1e-6
    print(
        len(records),
        "meshes,",
        contacts,
        "shared bank vertices,",
        len(collision),
        "C320 changed points agree across render and collision",
    )
    for tile, lines in (
        (1, [((95.5, 170), (134.5, 170)), ((100.8, 162), (138.5, 162))]),
        (
            320,
            [
                ((-488.5, 1420), (-455.5, 1420)),
                ((-468.5, 1396), (-413.5, 1396)),
                ((-598.5, 1580), (-581.5, 1607)),
            ],
        ),
        (315, [((542, -808.5), (574, -795.38))]),
    ):
        top, bed = [read(f"SM_WP_C{tile}_{kind}_block") for kind in ("terrain", "riverbed")]
        for line in lines:
            z, dx = heights(np.concatenate((top, bed)), line)
            peak = np.max(abs(np.diff(z))) / dx
            assert peak < 0.7 and np.ptp(z) > 1
            print(line, "slope", round(peak, 3), "elevations", z[::30].round(2))


if __name__ == "__main__":
    check()
