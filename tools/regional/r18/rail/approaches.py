"""Structural returns and an open arcade on the approach west of Charles."""

from sources import np
from shape import intervals, rectangle

# The south bank meets the fascia near -464 m. The opposite side remains
# exposed all the way to the first crosshead over Charles.
PIERS = np.linspace(-601, -478, 14)
SKEW = (-437.6, -416.9)
APPROACH = np.linspace(PIERS[-1], SKEW[0], 5)[1:-1]


def supports(mesh, solid):
    from corridor import points, stations

    def sweep(mat, path, section, collision=False):
        yz = np.array([section(s) for s in path] if callable(section) else [section] * len(path))
        rings = points(stations(path), yz[:, :, 0], yz[:, :, 1])
        mesh.tube(mat, rings)
        if collision:
            solid.tube("formed", rings)

    def bar(mat, a, b, left, right, bottom, top, collision=False, pitch=4):
        sweep(mat, intervals(a, b, pitch), rectangle(left, right, bottom, top), collision)

    # Original edge sheets hang 1.50 m below the deck with no underface.
    # Keep the overhead clear along the arcades and underneath Charles.
    bar("formed", -606.5, -416.6, -6.46, 6.46, -0.38, -0.115)
    for sign in (-1, 1):
        y = sign * 6.5
        for mat, w, h, t in (
            ("Buff", 0.28, -1.52, -0.39),
            ("Joint", 0.32, -0.48, -0.31),
            ("Aged", 0.29, -0.35, 0.96),
            ("formed", 0.33, 0.89, 1.08),
        ):
            bar(mat, -606.45, -416.55, y - w, y + w, h, t, pitch=2.5)
        y = sign * 5.91
        arcade = np.r_[PIERS, APPROACH if sign > 0 else APPROACH[:1]]
        for s in np.r_[arcade, SKEW]:
            # Carry the pier rhythm through the long flat fascia.
            edge = sign * 6.79
            bar("Joint", s - 0.031, s + 0.031, edge - 0.026, edge + 0.026, -1.51, 0.91)
            bar("formed", s - 0.34, s + 0.34, edge - 0.069, edge + 0.069, -0.54, -0.36)
            footing = -6.5
            for mat, w, r, h, t in (
                ("Buff", 0.4, 0.41, footing, -1.3),
                ("Aged", 0.495, 0.49, footing, -3.25),
                ("formed", 0.47, 0.49, -1.78, -1.58),
                ("Buff", 0.61, 0.56, -1.6, -0.82),
                ("formed", 0.8, 0.6, -0.9, -0.36),
            ):
                bar(mat, s - w, s + w, y - r, y + r, h, t, True)
        if sign > 0:
            arcade = np.r_[arcade, SKEW[0]]
        for a, b in zip(arcade, arcade[1:]):
            half, mid = (b - a) / 2 - 0.42, (a + b) / 2

            def arc(s, mid=mid, half=half, y=y):
                z = -0.79 - 0.84 * (1 - np.sqrt(max(0, 1 - ((s - mid) / half) ** 2)))
                return rectangle(y - 0.39, y + 0.39, z, -0.36)

            stops = mid - half * np.cos(np.linspace(0, np.pi, 11))
            sweep("Buff", stops, arc, True)

            def arch_band(s, arc=arc, sign=sign):
                z = arc(s)[0][1]
                edge = sign * 6.79
                return rectangle(edge - 0.056, edge + 0.056, z - 0.05, z + 0.145)

            sweep("formed", stops, arch_band)

    # The Charles road opening is free of piers. Components are overhead.
    for y in (-4.55, -2.0, 2.0, 4.55):
        bar("Aged", SKEW[0], SKEW[1], y - 0.19, y + 0.19, -0.93, -0.36)
        bar("formed", SKEW[0], SKEW[1], y - 0.255, y + 0.255, -0.95, -0.84)
    for s in SKEW:
        bar("Buff", s - 0.64, s + 0.64, -5.98, 5.98, -1.30, -0.34)
