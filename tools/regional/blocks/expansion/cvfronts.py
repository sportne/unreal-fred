"""Block CV near the canal."""

from . import cvpublic
from .districtfronts import (
    District,
    house,
    secondary,
    wing,
)
from .fronts import Design, c, h
from .westfronts import canopy, walls

PROTECTED = (2321795,)
PORCHES = {2321787: (0, 0, "Sash")}
PLANS = {
    **secondary(()),
    2321788: house(1, c.BRICK, stories=1, align=1, fold="hip", shutters=False),
    2321789: Design(
        c.BRICK,
        1,
        0,
        2,
        0,
        "Sash",
        "Sash",
        align=4,
        pitch=0.488,
        raise_eave=0.984,
        extra={6: (2, None)},
    ),
    2321797: Design(
        c.BRICK,
        2,
        14,
        7,
        3,
        c.SLATE,
        "Sash",
        align=14,
        pitch=0.396,
        extra={2: (5, None), 3: (0, None), 15: (0, None)},
    ),
}


WINGS = {
    2321801: (
        Design(
            c.BRICK,
            1,
            4,
            9,
            (2, 7),
            "tan",
            "Sash",
            align=4,
            pitch=0.268,
            extra={0: (9, 3), 5: (4, None), 3: (0, None)},
            raise_eave=2.464,
            workshop=True,
        ),
        Design(
            c.BRICK,
            1,
            4,
            14,
            (2, 7, 11),
            "pale",
            "Sash",
            align=4,
            pitch=0.236,
            extra={0: (12, (6, 9)), 1: (3, 1), 5: (0, None)},
            raise_eave=2.641,
            workshop=True,
        ),
    )
}


def stack(mesh):
    """Brick shaft on the plaza. Center and changing diameter are estimates."""
    from math import cos, sin, tau

    u, v = 41, -879
    grade = cvpublic.surface(c.xyz(u, v, 0)[:2])[0]

    def ring(z, r):
        return [
            c.xyz(u + r * cos(k * tau / 24), v + r * sin(k * tau / 24), grade + z)
            for k in range(24)
        ]

    a = ring(-0.37, 1.878)
    for z, r, finish in (
        (0.657, 1.878, c.BRICK),
        (0.784, 1.61, "Stone"),
        (2.733, 1.61, c.BRICK),
        (2.904, 1.439, "Stone"),
        (19.867, 0.886, c.BRICK),
        (20.238, 1.094, c.BRICK),
        (20.835, 1.094, c.BRICK),
        (20.92, 1.162, "Sash"),
        (20.983, 0.835, "Sash"),
        (19.563, 0.835, "Sash"),
    ):
        b = ring(z, r)
        for i in range(len(a)):
            c.add(mesh, finish, a[i - 1], a[i], b[i], b[i - 1])
        a = b
    for i in range(len(a)):
        c.add(mesh, "Sash", a[i - 1], a[i], c.xyz(u, v, grade + 19.56))


class Canal(District):
    def build(self, key):
        if key != "VGIN:2321797":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i == 2321797:
            parts = [wing(key, [2, 3, 14, 15], PLANS[i])]
            for vertices, front, other, cut in (
                ([0, 1, 2, *range(15, 24)], 1, 15, 2),
                (list(range(3, 15)), 3, 13, 14),
            ):
                plan = Design(
                    c.BRICK,
                    2,
                    front,
                    13,
                    (2, 10),
                    c.SLATE,
                    "Sash",
                    align=front,
                    pitch=0.396,
                    extra={other: (13, (2, 10)), cut: (0, None)},
                )
                parts.append(wing(key, vertices, plan))
            mesh, panels = self.sections(self.site(i), parts)
            edges = walls(self.site(i))
            for index, bays, slots in (
                (1, 13, (2, 6, 10)),
                (3, 13, (2, 6, 10)),
                (14, 7, (3,)),
            ):
                q = edges[index]
                for slot in slots:
                    x = q.w * (slot + 0.5) / bays
                    canopy(
                        mesh,
                        q,
                        self.grade(q, x) + 2.737,
                        "Sash",
                        1.467,
                        x - 1.347,
                        x + 1.347,
                    )
        if i == 2321787:
            # Continuous loading canopy at the kink in the west elevation.
            edges = walls(self.site(i))
            top = self.grade(edges[0], edges[0].w / 2) + 3.06
            for index, p in enumerate(edges):
                j = h.Timber(mesh, p)
                j.box("Sash", 0, p.w, top - 0.122, top + 0.231, 0.061, -0.051)
                if index in (0, 4):
                    for x in (0.31, p.w - 0.31):
                        z = self.grade(p, x, -0.183)
                        j.box(
                            "Sash", x - 0.105, x + 0.105, z - 0.477, top, -0.085, -0.297
                        )
                        j.box(
                            "Stone",
                            x - 0.161,
                            x + 0.161,
                            z - 0.421,
                            z + 0.337,
                            -0.037,
                            -0.352,
                        )
        if i == 2321789:
            stack(mesh)

        return mesh, panels


group = Canal("CV", cvpublic, PLANS, porches=PORCHES, protected=PROTECTED, wings=WINGS)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
