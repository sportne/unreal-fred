"""Block IE in the western and northern residential expansion."""

from . import iepublic
from .districtfronts import (
    District,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2315702,)
PORCHES = {
    2315767: (1, 2, "Zinc"),
    2315778: (1, 2, "Zinc"),
    2315784: (1, 2, "Zinc"),
    2315794: (2, 2, "Zinc"),
    2315813: (0, 2, "Zinc"),
    2315830: (3, 2, "Zinc"),
    2316179: (0, 2, "Zinc"),
    2316215: (2, 2, "Zinc"),
}
# The short eaves diverge from their bearing walls by up to 20 cm.
# Fit a ledger across the join without moving the surveyed roof corners.
LEDGERS = {
    2315767: (2315797, 3, 0.01, 2.54, 0.23),
    2315784: (2315797, 16, 5.23, 7.88, 0.18),
    2315830: (2316226, 23, 1.91, 4.91, 0.08),
}
PLANS = {
    **secondary((2315772, 2315775, 2316238, 2316251, 2316310), aligned=True),
    2315705: house(2, c.BRICK, align=0, stories=1),
    # Estimate entrance bays from the three Dunmore porticos and the
    # short porches on the ends of the two apartment buildings.
    2315797: Design(
        c.BRICK,
        2,
        20,
        3,
        1,
        "Zinc",
        align=1,
        extra={
            0: (5, 2),
            3: (3, 0),
            14: (3, 0),
            16: (3, 2),
            19: (5, 2),
            28: (3, 1),
            39: (3, 1),
        },
    ),
    2315834: Design(
        CREAM, 2, 1, 3, 1, c.SLATE, align=1, extra={0: (5, 2), 6: (3, 1)}
    ),
    2316226: None,
    2316317: house(4, MIST, align=3),
}


class PrinceEdward(District):
    def build(self, key):
        if key != "VGIN:2316226":
            mesh, panels = super().build(key)
            i = int(key[5:])
            if i in LEDGERS:
                owner, face, a, b, depth = LEDGERS[i]
                wall = walls(self.site(owner))[face]
                edge = walls(self.site(i))[PORCHES[i][0]]
                z = self.grade(edge, edge.w / 2) + 3.06
                c.Joinery(mesh, wall).box("Ivory", a, b, z - 0.04, z + 0.16, depth)
            return mesh, panels
        from math import cos, pi, sin

        from .fronts import PAINT

        roof = PAINT + "SoAsh_03f2c62ad6868ce5"
        nave = wing(
            key,
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 27, 28, 29, 30, 31, 32, 33],
            Design(
                CREAM,
                1,
                30,
                7,
                3,
                roof,
                "Mahogany",
                align=30,
                raise_eave=4.081,
                pitch=0.388,
                # Inferred side entry in the covered recess off the lot.
                extra={0: (5, 2), 8: (3, 1), 33: (5, 2)},
                tall_lights=(0, 30),
                round_heads=(0, 30),
            ),
        )
        hall = wing(
            key,
            list(range(12, 28)),
            Design(
                BUFF,
                2,
                26,
                5,
                2,
                roof,
                align=19,
                fold="hip",
                extra={12: (5, 2), 19: (7, 3), 23: (3, 1)},
            ),
        )
        mesh, panels = self.sections(self.site(2316226), [nave, hall])
        p = walls(self.site(2316226))[30]
        z = self.grade(p, p.w / 2) + 7.551
        u, v, _ = c.street(p.pt(4.231, 0, -5.173))
        j = h.Timber(mesh, c.east(u, v, 0))
        for a, b, r in ((z - 0.312, z + 6.491, 1.914), (z + 6.478, z + 9.122, 1.251)):
            j.box("Whitewash", -r, r, a, b, r, -r)
            j.box(
                "Ivory", -r - 0.21, r + 0.21, b - 0.197, b + 0.128, r + 0.21, -r - 0.21
            )
            j.box(
                "Flashing",
                -r - 0.23,
                r + 0.23,
                b + 0.128,
                b + 0.221,
                r + 0.23,
                -r - 0.23,
            )
        ring = [
            c.xyz(u + 1.391 * cos(k * pi / 4), v + 1.391 * sin(k * pi / 4), z + 9.314)
            for k in range(8)
        ]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            c.add(mesh, "Ivory", a, b, c.xyz(u, v, z + 16.38))
        from .campusfronts import colonnade

        colonnade(mesh, p, self.grade, 8.013, 2.33, 5.223)
        return mesh, panels


group = PrinceEdward("IE", iepublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
