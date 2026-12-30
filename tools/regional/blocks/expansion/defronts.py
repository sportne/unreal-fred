"""Block DE near Sunken Road."""

from . import depublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BLUE, BUFF, CREAM, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {2311233: (1, 2, "Zinc"), 2311983: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2311236,
            2311240,
            2311247,
            2311253,
            2311254,
            2311255,
            2311257,
            2311259,
            2311260,
            2311264,
            2311271,
            2311272,
            2311274,
            2311278,
            2311991,
            2311992,
            2311993,
            2312006,
            2312007,
            2312010,
            2312011,
            2312014,
            2312015,
            2312016,
            2312033,
            2312035,
            2312041,
        )
    ),
    2311235: house(
        7, c.BRICK, align=7, pitch=0.532, extra={9: (2, None), 4: (3, None)}
    ),
    2311238: Design(
        "Whitewash", 1, 0, 2, None, c.SLATE, align=0, cross=True, garage=True
    ),
    2311242: Design("Whitewash", 1, 3, 3, None, c.SLATE, align=3),
    2311245: house(3, "Whitewash", bays=7, door=2, align=3, pitch=0.492),
    2311251: house(1, c.BRICK, align=1, fold="hip"),
    2311270: house(3, CREAM, align=3, pitch=0.485, extra={5: (2, None)}),
    2311279: house(7, c.BRICK, align=7, cross=True, extra={9: (2, None), 0: (2, None)}),
    2311281: house(3, "Whitewash", align=3, pitch=0.439),
    2311987: house(3, BUFF, align=3, extra={1: (3, None)}, stories=1),
    2311990: house(9, "Whitewash", align=9, fold="hip"),
    2311997: house(7, BLUE, align=7, bays=1, extra={11: (1, None)}, cross=True),
    2312001: house(9, c.BRICK, align=9, extra={7: (1, None)}),
    2312003: house(1, c.BRICK, align=1, extra={2: (6, None)}),
    2312008: house(5, "Whitewash", align=5, fold="hip", extra={9: (1, None)}),
    2312017: house(9, CREAM, bays=5, align=9, fold="hip"),
    2312028: house(7, BUFF, align=7, cross=True, bays=5),
    2312049: house(
        11, c.BRICK, align=11, fold="hip", extra={10: (2, None), 5: (3, None)}
    ),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311235, 2311245, 2311270, 2311281):
            dormer_row(
                mesh, self.site(i), d, z, 3 if i in (2311245, 2311281) else 2, 1.017
            )
        if i == 2311251:
            w = h.plane(
                p.pt(p.w / 2 - 1.862, 0, 0)[:2], p.pt(p.w / 2 + 1.862, 0, 0)[:2]
            )
            porch(mesh, w, 2.011, z - 3.746, 2, c.SLATE, 0.526, ground=depublic)
        if i == 2312003:
            solar_bank(mesh, key, self.site(i), d, z, 5, 3)

        return mesh, panels


group = Sunken(
    "DE",
    depublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311990, 2312001, 2311279, 2312028),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
