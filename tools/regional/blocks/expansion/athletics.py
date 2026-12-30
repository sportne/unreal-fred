"""School playing grounds. Surveyed berm, approximate seating bays and floodlights."""

from .cemetery import sections
from .pool import PALETTE
from .public import GRAVEL, GRID, SLAB, Surface, central, kit, np, sh


def frame(data):
    a = np.asarray(data["axis"])
    ux, uy = a / np.linalg.norm(a)
    return np.array([[ux, uy], [-uy, ux]])


def markings(data):
    axis = frame(data)

    def line(a, b, width=0.11):
        return sh.LineString([a, b]).buffer(width / 2, cap_style="flat")

    def edge(plan):
        return plan.boundary.buffer(0.06, join_style="mitre")

    # Faded field boundaries and ten-yard intervals on the open turf.
    pieces = [edge(sh.box(-54.864, -24.384, 54.864, 24.384))]
    for x in np.arange(-5, 6) * 9.144:
        pieces.append(line((x, -24.384), (x, 24.384), 0.135 if abs(x) > 44 else 0.092))
    field = sh.transform(sh.union_all(pieces), lambda uv: uv @ axis + data["field"])
    pieces = [
        edge(sh.box(-14, -7.45, 14, 7.45)),
        line((0, -7.45), (0, 7.45)),
        edge(sh.Point(0, 0).buffer(1.84, quad_segs=9)),
    ]
    for side in (-1, 1):
        pieces.append(
            edge(
                sh.box(
                    min(side * 14, side * 8.3), -2.4, max(side * 14, side * 8.3), 2.4
                )
            )
        )
        pieces.append(edge(sh.Point(side * 8.3, 0).buffer(1.78, quad_segs=9)))
        pieces.append(
            edge(sh.Point(side * 12.45, 0).buffer(6.74, quad_segs=14))
            & sh.box(-14, -7.45, 14, 7.45)
        )
    court = sh.transform(sh.union_all(pieces), lambda uv: uv @ axis + data["court"])
    return field, court


def build(ground, data):
    spec = data["athletics"]
    note = (
        data["source"]
        + " Stands, number and arrangement of lights and faded lines are inferred."
    )
    rows, meshes = [], {}
    field, court = markings(spec)
    paint = Surface("YD_AS_Play", "field paint", note, ground)
    paint.lay(field, ["ground"], kit.STRIPE, lift=0.014)
    paint.slots[PALETTE] = [
        (p, t, [(0.36, 0.39, 0.26)] * 3) for p, t, _ in paint.slots.pop(kit.STRIPE)
    ]
    paint.lay(court, ["ground"], kit.STRIPE, lift=0.014)
    paint.emit(rows, meshes)
    axis, center = frame(spec), np.array(spec["field"])
    mesh = Surface("YD_AS_Stand", "grandstand", note, ground)
    local = ground.surface(center @ GRID)[0]
    mesh.origin = np.r_[center @ GRID, local]
    band = sections(mesh)
    metal = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Zinc"
    dark = "/Game/MarketSquare/Exteriors_3L1/MI_3L_dark"
    white = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Ivory"

    def surface(uv):
        z = central._heights(
            ground.layers()["ground"], (np.asarray(uv) @ axis + center) @ GRID
        )
        if not np.isfinite(z).all():
            raise ValueError("Unsupported stand")
        return z

    def box(x, y, width, depth, z0, z1, mat):
        pair = np.array([[x - width / 2, y], [x + width / 2, y]]) @ axis + center
        band(pair, np.zeros(2), axis[1], depth, z0, z1, mat)

    for x0, x1, side, count, bays in [
        (-31, 31, 1, 8, 8),
        (-22, -5, -1, 5, 2),
        (5, 22, -1, 5, 2),
    ]:
        # Split the main terrace at changes in slope. Each concrete course
        # returns into the surveyed berm, with a narrow metal seat on top.
        length = (x1 - x0) / bays
        for i in range(bays):
            x = x0 + (i + 0.5) * length
            y = side * (27 + 0.795 * np.arange(count))
            uv = np.array(
                [
                    [x + dx, r + dy]
                    for r in y
                    for dx in [-length / 2, 0, length / 2]
                    for dy in [-0.40, 0.40]
                ]
            )
            grade = surface(uv).reshape(count, -1)
            base = max(grade.max(axis=1) - np.arange(count) * 0.406) + 0.14
            for j, r in enumerate(y):
                level = base + j * 0.406
                box(x, r, length - 0.012, 0.791, grade[j].min() - 0.21, level, SLAB)
                box(
                    x,
                    r + side * 0.13,
                    length - 0.87,
                    0.32,
                    level - 0.014,
                    level + 0.058,
                    metal,
                )
            for shift in (-0.43, 0.43):
                box(
                    x + shift * length,
                    y[-1],
                    0.078,
                    0.078,
                    level - 0.05,
                    level + 0.855,
                    dark,
                )
            for h in (0.43, 0.83):
                box(
                    x,
                    y[-1],
                    length - 0.012,
                    0.079,
                    level + h - 0.04,
                    level + h + 0.04,
                    dark,
                )
    for side in (-1, 1):
        for x in (-34.55, 34.55):
            y = side * 29.85
            z = surface([[x, y]])[0]
            box(x, y, 0.64, 0.64, z - 0.28, z + 0.56, GRAVEL)
            box(x, y, 0.225, 0.225, z + 0.48, z + 14.6, metal)
            box(x, y, 3.56, 0.16, z + 14.45, z + 14.68, dark)
            for dx in (-1.32, -0.44, 0.44, 1.32):
                box(x + dx, y, 0.74, 0.46, z + 14.56, z + 15.23, dark)
                box(x + dx, y - 0.24 * side, 0.66, 0.055, z + 14.61, z + 15.16, white)
    mesh.emit(rows, meshes)
    return rows, meshes
