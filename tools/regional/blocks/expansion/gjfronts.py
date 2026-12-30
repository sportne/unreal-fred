"""Block GJ in the western and northern residential expansion."""

from . import gjpublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, PAINT, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2309458: (0, 2, "Zinc"),
    2309468: (0, 2, "Zinc"),
    2309477: (5, 4, "Zinc"),
    2309484: (3, 2, "Zinc"),
    2309499: (1, 2, "Zinc"),
    2309509: (3, 2, "Zinc"),
    2309517: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (2309460, 2309465, 2309474, 2309490, 2309494, 2309495, 2309505), aligned=True
    ),
    2309463: house(
        4,
        "Whitewash",
        align=4,
        stories=1,
        extra={0: (3, None), 6: (3, None), 7: (4, None), 14: (5, None)},
        fold="hip",
    ),
    2309472: house(1, c.BRICK, align=1, stories=1),
    2309475: house(
        3,
        CREAM,
        align=3,
        bays=3,
        extra={5: (2, None), 7: (2, None)},
        ground_finish=c.BRICK,
        paint="DeepPine",
    ),
    2309481: house(
        4,
        c.BRICK,
        PAINT + "SoAsh_03f2c62ad6868ce5",
        align=4,
        stories=1,
        fold="hip",
        paint="Ivory",
        cover=True,
        extra={1: (1, None), 3: (1, None), 6: (2, None)},
    ),
    2309486: house(
        1,
        CREAM,
        align=1,
        stories=1,
        extra={3: (3, None)},
        paint="Mahogany",
        shield="DeepPine",
        pitch=0.48,
    ),
    2309487: house(5, "Whitewash", align=5),
    2309482: Design("Whitewash", 1, 1, 2, None, c.SLATE, align=1),
    2309492: house(7, c.BRICK, align=7, stories=1, bays=5),
    2309493: Design("Whitewash", 1, 1, 2, None, "Zinc", align=0),
    2309496: house(2, CREAM, align=2, fold="hip", extra={1: (5, None)}),
    2309501: house(7, c.BRICK, align=7, bays=7, stories=1),
    2309507: Design("Whitewash", 1, 1, 4, None, "Zinc", align=1),
    2309510: house(6, MIST, align=7, stories=1, extra={4: (1, None)}),
    2309515: house(13, "Whitewash", align=13, bays=7, stories=1),
    2309523: house(
        10, c.BRICK, align=10, fold="hip", extra={13: (1, None), 15: (1, None)}
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )
        if i == 2309475:
            solar_bank(mesh, key, self.site(i), d, z, 9, 1)
        # Trim the recessed ranch's paired windows and the return on the
        # next house. Both wing faces look out on Buckner.
        if i in (2309481, 2309486):
            edge = 6 if i == 2309481 else 3
            for pane in panels:
                if pane.indices[0] == edge:
                    h.shutters(mesh, pane, "Ivory" if i == 2309481 else "DeepPine")
        if i == 2309463:
            from dataclasses import replace

            pediment(
                mesh, replace(p, origin=p.pt(0, 0, 1.31)), z - 0.349, 3.824, 1.121, 2.84
            )
            for shift in (-1.69, 1.69):
                x = 0.5 * p.w + shift
                h.column(
                    h.Timber(mesh, p),
                    x,
                    1.186,
                    self.grade(p, x, 1.186) - 0.107,
                    z - 0.355,
                    0.129,
                )

        return mesh, panels


group = Stafford(
    "GJ",
    gjpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309472, 2309487, 2309496),
)
POOL = (2309470, 2309471, 2309459)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
