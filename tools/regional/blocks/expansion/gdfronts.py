"""Block GD in the western and northern residential expansion."""

from . import gdpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import MIST, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {2319942: (0, 3, "Zinc"), 2319967: (4, 2, "Zinc")}
PLANS = {
    **secondary(
        (2319936, 2319944, 2319950, 2319952, 2319953, 2319971, 2319975, 2319983),
        aligned=True,
    ),
    2319938: house(
        0,
        c.BRICK,
        align=0,
        fold="hip",
        extra={2: (3, None), 5: (3, None), 7: (0, None), 10: (0, None)},
    ),
    2319940: Design("Whitewash", 1, 0, 1, None, "Zinc", garage=True, align=1),
    2319943: house(1, MIST, align=1),
    2319945: Design("Whitewash", 1, 3, 3, None, "Zinc", align=4),
    2319948: Design(
        "Whitewash", 1, 1, 2, None, c.SLATE, align=0, fold="hip", garage=True
    ),
    2319949: house(2, c.BRICK, align=2, fold="hip", extra={0: (1, None), 4: (1, None)}),
    2319957: house(0, c.BRICK, align=0),
    2319959: house(6, "Whitewash", align=6, bays=5),
    2319965: house(4, MIST, align=4),
    2319966: house(0, c.BRICK, align=0, bays=5, pitch=0.456),
    2319969: Design("Whitewash", 1, 4, 1, None, "Zinc", align=1, garage=True),
    2319980: house(6, c.BRICK, align=6, fold="hip", extra={8: (2, None), 4: (1, None)}),
    2319988: house(4, "Whitewash", align=4, bays=5),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2319938:
            a = wing(key, [*range(8), *range(10, 18)], d)
            b = wing(
                key,
                [7, 8, 9, 10],
                Design(
                    c.BRICK,
                    1,
                    7,
                    3,
                    None,
                    c.SLATE,
                    garage=True,
                    align=7,
                    extra={10: (0, None)},
                    pitch=0.623,
                ),
            )
            mesh, panels = self.sections(self.site(i), [a, b])
            e = walls(b[0])[b[1].front]
            dormer_row(mesh, *b, self.grade(e, e.w / 2) + 3.47, 3, 0.844)
            porch(
                mesh,
                walls(self.site(i))[5],
                1.712,
                z - 3.931,
                4,
                "Zinc",
                ground=gdpublic,
            )
        if i == 2319966:
            dormer_row(mesh, self.site(i), d, z, 4, 0.909)
            for v in (-1089.2, -1103.4):
                h.kit.stack(mesh, 1073.62, v, z - 0.212, z + 4.631, 1.096)
        if i == 2319957:
            h.kit.stack(mesh, 1078.7, -1075.4, z - 0.24, z + 3.958, 0.974)

        return mesh, panels


group = Stafford(
    "GD",
    gdpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2319943, 2319957, 2319959, 2319966, 2319980),
)
POOL = (2319978,)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
