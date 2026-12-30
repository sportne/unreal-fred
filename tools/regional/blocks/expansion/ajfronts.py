"""Washington and Amelia apartments. Balcony runs follow the surveyed bays."""

from dataclasses import replace

from . import ajpublic
from .civic import steps
from .districtfronts import District
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import mechanical, walls

PLANS = {
    2312487: Design(CREAM, 3, 1, 3, 1, "Tar"),
    2312488: Design(CREAM, 2, 2, 2, None, "Tar"),
    2312491: Design(
        BUFF,
        5,
        23,
        7,
        3,
        "Tar",
        balconies=(8, 16, 23, 26, 34, 36),
        alternating=(8, 16, 23, 26, 34, 36),
        extra={8: (5, 2), 16: (5, 2), 26: (3, 1), 36: (5, 2), 37: (9, 4)},
    ),
    2312506: Design(
        CREAM,
        5,
        11,
        3,
        1,
        c.SLATE,
        "Sash",
        fold="well",
        landing=0.481,
        balconies=(0, 4, 7, 9, 13, 15, 18, 22, 25, 27, 31, 33),
        alternating=(0, 4, 7, 9, 13, 18, 22, 25, 27, 31),
        extra={2: (2, 1), 20: (3, 1), 29: (3, 1)},
    ),
}


def balcony(j, x, z, paint, w=1.39):
    j.box("Ivory", x - w, x + w, z - 0.133, z + 0.182, 1.293, -0.02)
    for i in range(13):
        s = x - w + 0.081 + i * (w - 0.081) / 6
        j.box(paint, s - 0.031, s + 0.031, z + 0.179, z + 1.027, 1.226, 1.17)
    j.box(paint, x - w, x + w, z + 1.027, z + 1.109, 1.271, 1.135)
    for a in (x - w + 0.064, x + w - 0.064):
        j.box(paint, a - 0.061, a + 0.061, z + 1.003, z + 1.089, 1.135, -0.016)
        j.box(paint, a - 0.043, a + 0.043, z + 0.093, z + 1.006, 0.504, 0.413)


def court_steps(mesh, p):
    """Estimated split flight from the Amelia landing to the brick cross path."""
    # The bank falls 28% toward the court and 13% across the stair.
    # Follow its contours so the last riser meets the walk at both ends.
    def edge(i, side):
        x = side * (1.72 + 0.116 * i)
        return x, 3.29 + 0.41 * i + 0.444 * x

    def at(point, z):
        x, d = point
        return p.pt(x, z, p.depth + d)

    def face(material, a, b, bottom, top):
        c.add(mesh, material, at(a, bottom), at(b, bottom), at(b, top), at(a, top))

    # Keep the portico's short upper flight. The intermediate landing
    # begins just under its last tread and opens onto both lower runs.
    left, right = (-1.72, 1.26), (1.72, 1.26)
    top, rise = -0.552, 0.165
    face(c.BRICK, right, left, -1.06, top)
    for i in range(8):
        a, b = edge(i, -1), edge(i, 1)
        z = top - i * rise
        c.add(mesh, "Ivory", at(left, z), at(a, z), at(b, z), at(right, z))
        face("Ivory", a, b, z - (rise if i < 7 else 0.29), z)
        for start, end in ((left, a), (b, right)):
            face("Ivory", start, end, z - 0.078, z)
            face(c.BRICK, start, end, z - 0.79, z - 0.078)
        left, right = a, b

    j = c.Joinery(mesh, p)
    for side in (-1, 0, 1):
        posts = []
        for i in (0, 2, 4, 6, 7):
            x, d = edge(i, side)
            posts.append((x - side * 0.137, d - 0.173, top - i * rise))
        runs = [(posts[0], posts[-1])]
        if side:
            # Carry the outer rails back across the landing.
            # Keep the centre free for the turn out of the portico.
            posts.insert(0, (posts[0][0], 1.397, top))
            runs.insert(0, (posts[0], posts[1]))
        for x, d, z in posts:
            j.box(
                "Ivory",
                x - 0.044,
                x + 0.044,
                z - 0.025,
                z + 0.93,
                p.depth + d + 0.044,
                p.depth + d - 0.044,
            )
        for start, end in runs:
            rail = h.plane(at(start[:2], 0)[:2], at(end[:2], 0)[:2])
            a, b = (p.origin[2] + post[2] + 0.93 for post in (start, end))
            h.Timber(mesh, rail).strip(
                "Ivory",
                ((0, a - 0.04), (rail.w, b - 0.04), (rail.w, b + 0.04), (0, a + 0.04)),
                0.052,
                -0.052,
            )


class Washington(District):
    def build(self, key):
        mesh, panels = super().build(key)
        owner = int(key[5:])
        if owner in (2312491, 2312506):
            edges = walls(self.site(owner))
            d = PLANS[owner]
            front = edges[d.front]
            level = self.grade(front, front.w / 2)
            eave = level + d.floors * 3.35 + 0.12
            if owner == 2312491:
                mechanical(
                    mesh,
                    [
                        (u, v, r)
                        for u, v, r in (
                            (569.3, -22.3, 1.36),
                            (572.8, -33.3, 1.795),
                            (567.114, -53.71, 1.44),
                            (558.036, -63.642, 1.466),
                            (572.18, -64.421, 1.944),
                        )
                    ],
                    eave,
                )
                for i, p in enumerate(edges):
                    j = h.Timber(mesh, p)
                    # The rising rear service path meets the middle of the first storey.
                    for k in range(2 if i == 37 else 1, d.floors + 1):
                        z = level + 3.35 * k
                        j.box("Ivory", 0, p.w, z - 0.146, z + 0.023, 0.151, -0.08)
            else:
                p = next(p for p in panels if p.indices == (11, 1, 0))
                # Short flight on the level shoulder of the drive.
                steps(
                    mesh,
                    p,
                    0.681,
                    1.972,
                    3,
                    "Ivory",
                    tread=0.294,
                    rise=0.182,
                    platform=5.7,
                )
                court_steps(mesh, p)
                j = c.Joinery(mesh, p)
                for s in (-1.994, -1.328, 1.328, 1.994):
                    h.column(j, s, 0.621, -0.102, 3.064, 0.191)
                j.box("Ivory", -2.89, 2.89, 3.064, 3.358, 0.943)
                j.box(c.SLATE, -2.96, 2.96, 3.358, 3.466, 1.003)
                for u in (532.771, 549.162):
                    y = h.Timber(mesh, c.east(u, -94.3, eave + 2.594))
                    y.box(c.SLATE, -7.184, 7.184, -0.036, 0.116, 0.856, -0.856)
            for p in panels:
                if p.mat == "BalconyDoor":
                    at_wall = replace(p, origin=p.pt(0, -0.263, p.depth))
                    balcony(
                        h.Timber(mesh, at_wall),
                        0,
                        0,
                        "Ivory" if owner == 2312491 else "Sash",
                    )
        return mesh, panels


group = Washington("AJ", ajpublic, PLANS)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
