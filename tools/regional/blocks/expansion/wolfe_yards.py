"""Wolfe Street courtyard hardware and forecourt markings."""

from .pool import PALETTE
from .public import GRID, Surface, kit, np, sh
from .yards import stalls


def post(mesh, xy, base):
    mesh.origin = np.r_[xy @ GRID, base]
    angles = np.linspace(0, 2 * np.pi, 13)

    def ring(z, r):
        return np.c_[
            r * np.cos(angles), r * np.sin(angles), np.full_like(angles, z)
        ] * [100, -100, 100]

    faces = mesh.slots.setdefault(PALETTE, [])

    def taper(lo, hi, r0, r1, color):
        a, b = ring(lo, r0), ring(hi, r1)
        for i in range(len(a) - 1):
            for p in [
                (a[i], a[i + 1], b[i + 1]),
                (a[i], b[i + 1], b[i]),
                (b[i], b[i + 1], [0, 0, hi * 100]),
            ]:
                faces.append(
                    (np.asarray(p).tolist(), [(0, 0), (1, 0), (1, 1)], [color] * 3)
                )

    taper(-0.16, 0.18, 0.38, 0.33, (0.29, 0.28, 0.26))
    taper(0.17, 0.26, 0.36, 0.35, (0.62, 0.61, 0.6))
    taper(0.23, 0.49, 0.149, 0.106, (0.17, 0.17, 0.19))
    taper(0.48, 8.99, 0.079, 0.044, (0.58, 0.59, 0.58))
    taper(8.98, 9.1, 0.05, 0.113, (0.48, 0.31, 0.09))
    taper(9.1, 9.2, 0.113, 0.018, (0.58, 0.42, 0.12))


def deck(mesh, rows):
    for level, plan in rows:
        zone = stalls(*plan, width=0.15)
        parts = sh.get_parts(sh.constrained_delaunay_triangles(zone))
        uv = sh.get_coordinates(sh.orient_polygons(parts)).reshape(-1, 4, 2)[:, :3]
        xyz = np.dstack((uv @ GRID, np.full(uv.shape[:2], level + 0.012)))
        mesh.add(kit.STRIPE, xyz, uv)


def build(ground, data):
    key = next(iter(data["streets"]))
    rows, meshes = [], {}
    source = data["source"]
    if "flag" in data:
        mesh = Surface(
            "YD_" + key + "_Mast",
            "flagpole",
            source + " Court flagpole. Mast and stone base dimensions estimated.",
            ground,
        )
        xy = np.asarray(data["flag"])
        post(mesh, xy, ground.surface(xy @ GRID)[0])
        mesh.emit(rows, meshes)
    if "deck" in data:
        mesh = Surface(
            "YD_" + key + "_Top",
            "deck stripes",
            source
            + " Open upper garage divided into two concrete slabs. Bay count estimated.",
            ground,
        )
        deck(mesh, data["deck"])
        mesh.emit(rows, meshes)
    if "loading" in data:
        mesh = Surface(
            "YD_" + key + "_Loading",
            "loading paint",
            source + " Parallel yellow marks at service canopy. Spacing inferred.",
            ground,
        )
        plan = sh.union_all([sh.box(*bounds) for bounds in data["loading"]])
        mesh.lay(plan, ["ground"], kit.STRIPE, lift=0.014)
        mesh.slots[PALETTE] = [
            (p, t, [(0.83, 0.52, 0.065)] * 3) for p, t, _ in mesh.slots.pop(kit.STRIPE)
        ]
        mesh.emit(rows, meshes)
    return rows, meshes
