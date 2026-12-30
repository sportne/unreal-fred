"""Grade-following garden wall. Field dimensions and pier sections inferred."""

from itertools import pairwise

from .public import GRAVEL, GRID, REPEAT, Surface, kit, np

# Paired piers mark the openings on George and Charles. Recess the west
# return to allow access to the adjacent service outbuilding.
RUNS = (
    ((-242.4, -110.2), (-211.2, -110.2), (-211.2, -64.9)),
    (
        (-211.2, -62.45),
        (-211.2, -60.45),
        (-248.85, -60.45),
        (-248.85, -76),
        (-250.39, -76),
        (-250.39, -110.2),
        (-245, -110.2),
    ),
)


def build(ground, source):
    mesh = Surface(
        "YD_M_Wall",
        "cemetery wall",
        source
        + " Low red brick enclosure with pale coping. Pier profile, returns and gates estimated.",
        ground,
    )
    mesh.origin = np.r_[[-231, -85] @ GRID, 20.0]

    band = sections(mesh)

    def elevations(points):
        return np.array([ground.surface(p @ GRID)[0] for p in points])

    for seq in RUNS:
        for start, end in pairwise(np.array(seq)):
            length = np.linalg.norm(end - start)
            axis = (end - start) / length
            normal = np.array([-axis[1], axis[0]])
            n = int(np.ceil(length / 1.5)) + 1
            points = np.linspace(start + 0.19 * axis, end - 0.19 * axis, n)
            grade = elevations(points)
            band(points, grade, normal, 0.34, -0.21, 0.78, kit.BRICK)
            band(points, grade, normal, 0.43, 0.76, 0.855, GRAVEL)
        for i, center in enumerate(np.array(seq)):
            gate = i in (0, len(seq) - 1)
            w, h = (0.55, 1.18) if gate else (0.49, 0.97)
            grade = np.full(2, ground.surface(center @ GRID)[0])

            def pier(width, lo, hi, material, center=center, grade=grade):
                points = np.array([center - [width / 2, 0], center + [width / 2, 0]])
                band(points, grade, np.array([0, 1]), width, lo, hi, material)

            pier(w, -0.25, h, kit.BRICK)
            pier(w + 0.1, h - 0.02, h + 0.078, GRAVEL)
            if gate:
                pier(w - 0.07, h + 0.067, h + 0.125, GRAVEL)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def sections(mesh):
    def quad(points, uv, material):
        p = np.asarray(points)
        world = np.c_[p[:, :2] @ GRID, p[:, 2]]
        xyz = (world - mesh.origin) * [100, -100, 100]
        tex = np.asarray(uv) / REPEAT.get(material, 2.4)
        tex -= np.rint(tex.mean(0))
        for tri in ([0, 1, 2], [0, 2, 3]):
            mesh.slots.setdefault(material, []).append(
                (xyz[tri].tolist(), tex[tri].tolist(), [(1.0, 1.0, 1.0)] * 3)
            )

    def band(points, datum, normal, width, bottom, top, material):
        offsets = width / 2 * normal
        sides = np.stack([points - offsets, points + offsets], axis=1)
        delta = np.linalg.norm(points - points[0], axis=1)
        base = np.dstack(
            [sides, np.broadcast_to(datum[:, None] + bottom, sides.shape[:2])]
        )
        lid = base + [0, 0, top - bottom]
        count = len(points) - 1
        for i in range(count):
            j = i + 1
            for k, order in [(0, (i, j)), (1, (j, i))]:
                a, b = order
                quad(
                    [base[a, k], base[b, k], lid[b, k], lid[a, k]],
                    [
                        (delta[a], -bottom),
                        (delta[b], -bottom),
                        (delta[b], -top),
                        (delta[a], -top),
                    ],
                    material,
                )
            cap = lid[i, 0], lid[j, 0], lid[j, 1], lid[i, 1]
            quad(cap, np.array(cap)[:, :2], material)
            sole = base[i, 1], base[j, 1], base[j, 0], base[i, 0]
            quad(sole, np.array(sole)[:, :2], material)
        for i, k in ((0, 1), (count, 0)):
            quad(
                [base[i, k], base[i, 1 - k], lid[i, 1 - k], lid[i, k]],
                [(0, 0), (width, 0), (width, bottom - top), (0, bottom - top)],
                material,
            )

    return band
