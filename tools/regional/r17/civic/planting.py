"""City Hall's recessed end bays. Soft planting only, metres from the portico."""

from math import cos, sin, tau
from random import Random

from blocks.expansion import public
from blocks.expansion.fronts import c, sh

SOIL = "/Game/MarketSquare/StreetLife/M_MS_Soil"
HEDGE = "/Game/MarketSquare/Square/MI_Market_hedge"
LEAF = "/Game/MarketSquare/Square/MI_Market_leaf"


def mulch(mesh, group, wall, side):
    # Taper the margins down to the existing O_Paths concrete infill.
    corners = [
        (8.66, -1.11),
        (12.85, -1.11),
        (12.85, 0.39),
        (11.43, 0.66),
        (8.66, 0.51),
    ]
    xy = [wall.pt(wall.w / 2 + side * u, 0, d)[:2] for u, d in corners]
    bed = sh.Polygon(public.np.array(xy) @ public.GRID.T)
    bed = bed.buffer(-0.24).buffer(0.24, quad_segs=3)
    inside = bed.buffer(-0.096, quad_segs=3)
    lo, hi = public.np.array(bed.bounds).reshape(2, 2)
    for region in (inside, bed - inside):
        for uv, points, z in public._pieces(group.ground.GROUND, region, ["ground"]):
            edge = sh.distance(sh.points(uv), bed.boundary)
            z += public.kit.LIFT + 0.003 + 0.024 * public.np.minimum(edge / 0.096, 1)
            # Only use the central loam of the Market Square soil map.
            tex = 0.5 + (uv - (lo + hi) / 2) * [0.63, -0.63] / (hi - lo)
            xyz = public.np.dstack((points, z)) * [100, -100, 100]
            for q, tc in zip(xyz, tex, strict=True):
                mesh[SOIL].append((q.tolist(), tc.tolist(), [(1.0, 1.0, 1.0)] * 3))


def shrub(mesh, center, radius, height, rng):
    """Rough clipped crown with folded sprays breaking the sunlit edge."""
    x, y, z = center
    n = 9
    phase = rng.uniform(0, tau)
    rings = []
    for width, rise in ((0.62, -0.09), (0.99, 0.35), (0.94, 0.71), (0.56, 0.926)):
        ring = []
        for i in range(n):
            t = phase + tau * (i + rng.uniform(-0.115, 0.115)) / n
            r = radius * width * rng.uniform(0.91, 1.07)
            ring.append(
                (
                    x + r * cos(t),
                    y + r * sin(t),
                    z + height * (rise + rng.uniform(-0.05, 0.05)),
                )
            )
        if rings:
            lower = rings[-1]
            for i, point in enumerate(ring):
                c.add(mesh, HEDGE, lower[i - 1], lower[i], point, ring[i - 1])
        rings.append(ring)
    for i, point in enumerate(ring):
        c.add(mesh, HEDGE, ring[i - 1], point, (x, y, z + height))
        for layer in rings[2:]:
            a, b, h = layer[i]
            dx, dy = a - x, b - y
            c.add(
                mesh,
                LEAF if rng.random() < 0.48 else HEDGE,
                (a - 0.14 * dx, b - 0.14 * dy, h - 0.085),
                (a + 0.13 * dy, b - 0.13 * dx, h + 0.011),
                (a + 0.19 * dx, b + 0.19 * dy, h + rng.uniform(0.05, 0.104)),
                (a - 0.13 * dy, b + 0.13 * dx, h + 0.018),
            )


def foundation_beds(mesh, group, wall):
    # Keep both ends behind the column line. Only the lowest foliage sits
    # below the outer windows, leaving the corner and stair routes open.
    rng = Random(2317207)
    for side in (-1, 1):
        mulch(mesh, group, wall, side)
        for offset, depth, radius, height in (
            (9.45, -0.23, 0.655, 0.96),
            (10.81, -0.055, 0.59, 0.695),
            (12.095, -0.31, 0.604, 0.824),
        ):
            u = wall.w / 2 + side * offset
            z = group.grade(wall, u, depth)
            shrub(mesh, wall.pt(u, z, depth), radius, height, rng)
