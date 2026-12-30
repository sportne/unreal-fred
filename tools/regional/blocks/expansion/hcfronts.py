"""Block HC in the western and northern residential expansion."""

from . import hcpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, PAINT, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2322166: (1, 2, "Zinc"), 2322178: (1, 2, "Zinc"), 2322177: (0, 2, "Zinc")}
PLANS = {
    **secondary(
        (2320617, 2320620, 2322149, 2322153, 2322157, 2322164, 2322169), aligned=True
    ),
    2320607: house(0, c.BRICK, align=1, stories=1, fold="hip", extra={1: (4, None)}),
    2320615: Design("Limewash", 1, 0, 2, None, "Zinc", garage=True, align=3),
    2320621: house(1, CREAM, align=1, stories=1),
    2320629: house(1, c.BRICK, align=1, bays=5, stories=1),
    2322160: house(
        3, c.BRICK, c.LIB + "tan", align=3, bays=5, stories=1, extra={0: (3, None)}
    ),
    2322175: house(
        3, "Whitewash", align=3, pitch=0.533, stories=1, paint="Mahogany", cover=True
    ),
    2322182: house(
        9,
        c.BRICK,
        PAINT + "ReBrown_2bd4802a05e398c3",
        align=9,
        stories=1,
        paint="Ivory",
    ),
    2322183: house(5, CREAM, align=5, bays=5, stories=1),
    2322185: house(7, c.BRICK, stories=1, align=7, fold="hip", extra={9: (1, None)}),
    2322187: house(4, c.BRICK, align=4, stories=1),
}


def side_carport(mesh, grade):
    """A short shelter over the existing side drive on the Hanson curve."""
    lane = h.plane(
        c.xyz(449.0535, -2040.8845, 0)[:2], c.xyz(445.7015, -2060.4495, 0)[:2]
    )
    j = h.Timber(mesh, lane)
    top = grade(lane, 4, 0) + 2.932
    j.box("Zinc", 3.9, 9.6, top, top + 0.126, 1.78, -1.78)
    j.box("Ivory", 3.95, 9.55, top - 0.204, top, 1.733, -1.733)
    for d in (-1.565, 1.565):
        for s in (4.19, 9.31):
            foot = grade(lane, s, d)
            j.box(
                "Ivory",
                s - 0.081,
                s + 0.081,
                foot - 0.081,
                top - 0.173,
                d + 0.081,
                d - 0.081,
            )
            j.box(
                "Stone",
                s - 0.127,
                s + 0.127,
                foot - 0.139,
                foot + 0.221,
                d + 0.127,
                d - 0.127,
            )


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
        if i in (2320629, 2322160, 2322187):
            u, v, _ = c.street(p.pt(0.217 * p.w, 0, -4.013))
            h.kit.stack(mesh, u, v, z - 0.286, z + 3.714, 0.899)
        if i == 2322175:
            dormer_row(mesh, self.site(i), d, z, 2, 0.889)
        if i in (2322182, 2322185):
            u, v, _ = c.street(p.pt(0.32 * p.w, 0, -3.4))
            h.kit.stack(mesh, u, v, z - 0.218, z + 3.32, 0.821)
        if i == 2322185:
            side_carport(mesh, self.grade)

        return mesh, panels


group = Stafford(
    "HC",
    hcpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320607, 2320621, 2322160, 2322183, 2322187),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
