"""Visual trial for the Caroline parking lot and Sophia service yards."""

from functools import cache

if __package__:
    from . import street
else:
    import street

np, sh = street.np, street.sh
ASPHALT = "/Game/MarketSquare/Streets/MI_3M_Asphalt"
PAINT = street.STRIPE
LOT = sh.Polygon(
    [
        (44.5, 49.4),
        (46.35, 47.6),
        (90.2, 47.6),
        (90.2, 52.3),
        (91.85, 52.3),
        (91.85, 57.9),
        (90.2, 57.9),
        (90.2, 88.1),
        (91.85, 88.1),
        (91.85, 94.5),
        (90.2, 94.5),
        (90.2, 112.35),
        (50.5, 112.35),
        (50.5, 93.1),
        (52.5, 93.1),
        (52.5, 83.15),
        (60.45, 83.15),
        (60.45, 75.4),
        (52.75, 75.4),
        (52.75, 67.9),
        (44.5, 67.9),
    ]
)
# Follow both slightly skewed C1 garage fronts to within 15 mm, under the
# projecting copings. Cut around the feet of the pilasters and drainpipes.
SERVICE = sh.Polygon(
    [
        (44.3, -45.94),
        (51.45, -45.96),
        (51.43, -51.59),
        (91.323, -51.73),
        (91.293, -59.77),
        (91.14, -59.77),
        (91.08, -64.85),
        (92.574, -64.85),
        (92.582, -34.83),
        (91.508, -34.83),
        (91.48, -43.08),
        (44.3, -42.92),
    ]
).difference(
    sh.union_all(
        [
            sh.box(u - 0.066, v - 0.13, u + 0.066, v + 0.13)
            for u, v in (
                (63.836, -51.57),
                (76.966, -51.61),
                (89.916, -51.65),
                (91.36, -59.19),
                (91.55, -42.68),
            )
        ]
        + [
            sh.box(u - 0.09, v - 0.11, u + 0.09, v + 0.11)
            for u, v in (
                (91.30, -51.96),
                (91.30, -59.54),
                (91.48, -42.85),
                (91.49, -35.06),
            )
        ]
    )
)
# Keep the station's William door approach unmarked.
PASSAGE = sh.Polygon(
    [
        (44.3, -34.65),
        (92.582, -34.82),
        (92.584, -26.54),
        (80.43, -26.54),
        (80.43, -26.89),
        (72.25, -26.89),
        (72.25, -26.18),
        (44.3, -26.18),
    ]
).difference(
    sh.union_all(
        [
            sh.box(u - 0.07, v - 0.14, u + 0.07, v + 0.14)
            for u, v in ((62.36, -34.66), (76.06, -34.71), (89.66, -34.76))
        ]
    )
)
STATION = sh.Polygon(
    [
        (72, -18.45),
        (82.6, -18.45),
        (82.6, -14.4),
        (85.6, -14.4),
        (85.6, -20.55),
        (87.8, -20.55),
        (87.8, -26.54),
        (92.584, -26.54),
        (92.576, -11.25),
        (72, -11.25),
    ]
).union(PASSAGE)


def markings():
    """Street-frame metres. East-west aisles alternate with paired rows."""
    lines = []

    def line(*points):
        lines.append(
            sh.LineString(points).buffer(0.05, cap_style="flat", join_style="mitre")
        )

    def row(x, y, count, pitch, depth, shift=0):
        for i in range(count + 1):
            u = x + pitch * i
            line((u, y), (u + shift, y + depth))

    # Head-in along Amelia and across from it. Short return by the rear wing.
    row(51.25, 106.5, 14, 2.75, 5.2)
    row(56.95, 94.8, 10, 2.7, 5.2)
    for i in range(5):
        y = 83.55 + i * 2.65
        line((53.2, y), (58.4, y))

    # Narrow hatched ends face the two connecting aisles. Draw shared
    # boundaries once and union the strokes before projecting onto grade.
    for y in (60.9, 77.8):
        row(67.35, y, 6, 2.6, 10.4)
        line((67.35, y + 5.2), (82.95, y + 5.2))
        for x, sign in ((67.35, -1), (82.95, 1)):
            end = x + sign * 1.15
            line((x, y), (end, y), (end, y + 10.4), (x, y + 10.4))
            for j in range(10):
                v = y + 0.38 + j * 1.04
                line((x, v), (x + sign * 0.575, v + 0.5), (end, v))

    row(46.15, 60.9, 5, 2.75, 5.2)
    row(46.5, 48.3, 13, 3.08, 5.05, 2.7)
    return sh.union_all(lines)


@cache
def _build():
    rows, meshes = [], {}
    for key, plan, material, repeat, lift in (
        ("B_Paving", LOT, ASPHALT, 4.0, 0.006),
        ("B_Paint", markings(), PAINT, 1.5, 0.012),
        ("C_Service", SERVICE, ASPHALT, 4.0, 0.006),
        ("C_Station", STATION, ASPHALT, 4.0, 0.006),
    ):
        mesh = "/Game/Blocks01/SM_YD_" + key
        origin, meshes[mesh] = street._overlay(
            plan, ["ground"], material, np.diag([-1.0, 1.0]) / repeat
        )
        origin[2] += 100 * (lift - street.LIFT)
        evidence = (
            "EagleView 17 and 26 March 2026, B rear lot. Limits, stalls and access estimated."
            if key.startswith("B")
            else "EagleView 26 March 2026, C Sophia yards. Unmarked paving and limits inferred."
        )
        rows.append(
            {
                "id": "YD_" + key,
                "mesh": mesh,
                "role": "parking " + key[2:].lower(),
                "xyz_cm": origin,
                "scale": [1, 1, 1],
                "rotation": [0, 0, 0],
                "evidence": evidence,
            }
        )
    return rows, meshes


def placements():
    return _build()[0]


def geometry():
    return _build()[1]
