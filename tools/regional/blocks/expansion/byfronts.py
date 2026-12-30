"""Block BY by Princess Elizabeth."""

from . import bypublic
from .districtfronts import District, cornice, dormer_row, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .vfronts import OLIVE
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2316425: (0, 4, "Zinc"),
    2316502: (2, 2, "Zinc"),
    2316518: (2, 2, "Zinc"),
    2316529: (2, 2, "Zinc"),
    2316538: (2, 2, "Zinc"),
    2316573: (0, 2, "Zinc"),
    2316584: (0, 2, "Zinc"),
}
PLANS = {
    **secondary((2316428, 2316480, 2316499, 2316569, 2316586, 2316590)),
    2316451: house(
        2, BUFF, align=2, fold="hip", pitch=0.458, raise_eave=0.776, extra={5: (3, 1)}
    ),
    2316479: house(5, CREAM, align=5, cross=True),
    2316496: house(4, c.BRICK, "redroof", align=4, extra={3: (5, 2)}, balconies=(4,)),
    2316501: house(
        2, CREAM, align=2, cross=True, bays=2, raise_eave=0.371, extra={4: (3, 1)}
    ),
    2316516: house(
        2, "Whitewash", align=2, cross=True, bays=2, raise_eave=0.137, extra={4: (3, 1)}
    ),
    2316528: house(
        0, CREAM, align=0, cross=True, bays=2, raise_eave=0.316, extra={4: (3, 1)}
    ),
    2316534: house(2, OLIVE, align=2, cross=True),
    2316537: house(0, "Whitewash", align=0, cross=True, bays=2, extra={4: (3, 1)}),
    2316542: house(4, c.BRICK, align=4, cross=True),
    2316548: house(0, MIST, bays=2, align=0, cross=True),
    2316560: house(4, CREAM, align=4, cross=True),
    2316572: house(2, c.BRICK, align=2, cross=True),
    2316580: house(2, MIST, align=2, cross=True, bays=2),
    2316585: house(7, CREAM, align=7, fold="hip", extra={0: (3, 1)}),
    2316593: house(2, CREAM, align=2, cross=True, bays=2),
    2316600: Design(
        BUFF,
        4,
        2,
        19,
        (3, 9, 15),
        "Membrane",
        "Sash",
        ribbon=True,
        balconies=(2,),
        alternating=(2,),
        extra={0: (5, 2), 3: (5, 2), 10: (9, None), 17: (3, 1)},
    ),
    2316606: Design(
        BUFF, 4, 7, 5, 2, "Membrane", "Sash", ribbon=True, extra={6: (5, 2)}
    ),
    2316618: Design(c.BRICK, 2, 18, 9, (2, 6), "Tar", extra={19: (7, 3)}, ribbon=True),
}


class Frederick(District):
    def build(self, key):
        i = int(key[5:])
        mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316600, 2316606):
            from dataclasses import replace

            from .ajfronts import balcony

            cornice(mesh, self.site(i), d, z - 13.52, "Ivory", False)
            for opening in panels:
                if opening.mat == "BalconyDoor":
                    seat = replace(opening, origin=opening.pt(0, -0.263, opening.depth))
                    balcony(h.Timber(mesh, seat), 0, 0, "Zinc")
            places = (
                [
                    (u, v, 1.427)
                    for v in range(749, 793, 7)
                    for u in ((158, 165) if v < 787 else (163,))
                ]
                if i == 2316600
                else [(149, 736, 1.472), (154, 736, 1.458)]
            )
            mechanical(mesh, places, z)
        if i == 2316451:
            dormer_row(mesh, self.site(i), d, z, 1, 0.972)
        if i in (2316501, 2316516, 2316528, 2316537):
            level = z - d.raise_eave - 6.82
            door = next(
                q for q in panels if q.mat == "HouseDoor" and q.indices[0] == d.front
            )
            x = (d.door + 0.5) * p.w / d.bays
            for a, b in ((0, x - 0.546), (x + 0.546, p.w)):
                h.Timber(mesh, p).box(
                    c.BRICK, a, b, door.origin[2] - 0.426, level + 0.373, 0.042, -0.056
                )
        if i == 2316496:
            floor = z - 3.47
            j = h.Timber(mesh, p)
            porch(mesh, p, 1.427, floor - 0.073, 4, "Ivory", ground=bypublic)
            for n in range(4):
                x = 0.34 + n * (p.w - 0.68) / 3
                h.column(j, x, 1.077, floor + 0.179, z - 0.448, 0.129)
            j.box("Ivory", 0, p.w, z - 0.448, z - 0.218, 1.436)
            j.box("redroof", -0.114, p.w + 0.114, z - 0.218, z - 0.119, 1.50)
            j.box(
                "Ivory", 0.064, p.w - 0.064, floor + 1.102, floor + 1.178, 1.283, 1.194
            )
            for n in range(34):
                x = 0.182 + n * (p.w - 0.364) / 33
                j.box(
                    "Ivory",
                    x - 0.028,
                    x + 0.028,
                    floor + 0.146,
                    floor + 1.11,
                    1.255,
                    1.201,
                )

        return mesh, panels


group = Frederick(
    "BY",
    bypublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    north_setbacks={
        2316585: (731, 2.237),
        2316590: (731, 1.364),
        2316600: (731, 2.362),
        2316606: (731, 2.362),
        2316618: (731, 1.459),
    },
    porch_ids=(2316479, 2316534, 2316542, 2316560, 2316572),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
