"""Block EA near Grove."""

from . import eapublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2310837: (1, 2, "Zinc"),
    2310883: (0, 4, "Zinc"),
    2312413: (2, 2, "Zinc"),
    2312439: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310872,
            2310877,
            2310885,
            2310898,
            2312399,
            2312404,
            2312408,
            2312409,
            2312410,
            2312415,
            2312418,
            2312419,
            2312420,
            2312428,
            2312429,
            2312430,
            2312434,
            2312435,
            2312436,
            2312438,
            2312445,
        )
    ),
    2310852: house(
        1, "Whitewash", align=1, extra={5: (3, 1), 14: (3, 1), 7: (3, None)}
    ),
    2310882: house(2, CREAM, align=0, extra={0: (2, None), 4: (3, 1), 6: (2, None)}),
    2310891: house(4, "Whitewash", align=4, extra={6: (3, 1), 8: (3, 1)}),
    2310899: house(2, BUFF, align=2, extra={4: (3, 1), 0: (2, None)}),
    2310904: house(6, c.BRICK, align=6, fold="hip", extra={8: (2, None)}),
    2312403: Design(
        "Whitewash",
        2,
        2,
        6,
        (1, 4),
        c.SLATE,
        "Sash",
        align=0,
        pitch=0.455,
        extra={
            0: (6, (1, 4)),
            4: (6, (1, 4)),
            6: (0, None),
            31: (0, None),
            16: (1, 0),
            22: (1, 0),
            28: (1, 0),
        },
    ),
    2312406: house(2, CREAM, align=2, cross=True),
    2312412: house(4, MIST, align=4, fold="hip"),
    2312417: house(8, "Whitewash", align=8, fold="hip"),
    2312426: house(8, CREAM, align=8, cross=True),
    2312427: house(4, "Whitewash", align=4, bays=5, pitch=0.617),
    2312437: house(10, CREAM, align=10, fold="hip", extra={14: (3, None)}),
    2312440: house(4, BUFF, align=4, fold="hip"),
    2312441: house(8, "Whitewash", align=8, fold="hip", extra={14: (2, None)}),
    2312442: house(4, c.BRICK, align=4, bays=5, pitch=0.61),
    2312443: house(10, BUFF, align=10, fold="hip"),
}


class Grove(District):
    def build(self, key):
        if key != "VGIN:2312403":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312403:
            fore = Design(
                BUFF,
                2,
                7,
                6,
                (1, 4),
                c.SLATE,
                align=7,
                fold="hip",
                extra={14: (0, None), 11: (1, 0)},
            )
            aft = Design(
                BUFF,
                2,
                37,
                6,
                (1, 4),
                c.SLATE,
                align=37,
                fold="hip",
                extra={39: (0, None), 33: (1, 0)},
            )
            main = wing(key, [*range(7), *range(14, 32), 39], d)
            mesh, panels = self.sections(
                self.site(i),
                (
                    main,
                    wing(key, list(range(6, 15)), fore),
                    wing(key, list(range(31, 40)), aft),
                ),
            )
            from dataclasses import replace

            for edge in (0, 4):
                plan = replace(d, front=edge)
                dormer_row(
                    mesh,
                    main[0],
                    plan,
                    self.grade(walls(main[0])[2], walls(main[0])[2].w / 2) + 6.82,
                    3,
                    0.793,
                )
        if i == 2310852:
            solar_bank(mesh, key, self.site(i), d, z, 8, 2)
        if i in (2312427, 2312442):
            dormer_row(mesh, self.site(i), d, z, 2, 0.772)
            u, v, _ = c.street(p.pt(1.092, 0, -3.12))
            h.kit.stack(mesh, u, v, z - 0.11, z + 3.053, 1.043)

        return mesh, panels


group = Grove(
    "EA",
    eapublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312406, 2312426, 2312417, 2312437),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
