"""Block HB in the western and northern residential expansion."""

from . import hbpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2320561,)
PORCHES = {
    2320480: (0, 2, "Zinc"),
    2320482: (0, 2, "Zinc"),
    2320485: (1, 2, "Zinc"),
    2320544: (0, 4, "Zinc"),
    2320594: (2, 2, "Zinc"),
    2320597: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320491,
            2320499,
            2320501,
            2320511,
            2320513,
            2320519,
            2320528,
            2320549,
            2320558,
            2320564,
            2320565,
            2320569,
            2320584,
            2320587,
        ),
        aligned=True,
    ),
    2320493: house(1, "Whitewash", align=1, stories=1),
    2320506: Design("Limewash", 1, 1, 3, None, "Zinc", align=1),
    2320509: house(7, CREAM, bays=1, align=10, stories=1, extra={9: (1, None)}),
    2320518: house(3, c.BRICK, align=3, stories=1, pitch=0.613),
    2320523: house(13, "Whitewash", align=13, fold="hip"),
    2320530: house(
        3, MIST, align=7, stories=1, bays=1, extra={1: (1, None), 5: (1, None)}
    ),
    2320539: house(5, "Whitewash", align=5, stories=1, pitch=0.567),
    2320546: house(3, c.BRICK, align=4, stories=1, paint="Ivory"),
    2320548: house(7, CREAM, align=7, extra={9: (1, None)}, stories=1, fold="hip"),
    2320553: house(3, "Whitewash", align=3, stories=1, pitch=0.646),
    2320559: house(
        9,
        MIST,
        align=0,
        bays=1,
        stories=1,
        extra={11: (1, None)},
        paint="Mahogany",
        cover=True,
    ),
    2320570: house(5, c.BRICK, align=5, stories=1, paint="DeepPine"),
    2320574: Design("Whitewash", 1, 0, 6, None, "Zinc", align=0),
    2320578: house(7, BUFF, align=0, stories=1, extra={9: (1, None)}),
    2320580: house(2, CREAM, align=2, stories=1, bays=5, extra={1: (3, None)}),
    2320596: house(5, "Whitewash", align=5, stories=1),
    2320608: house(9, MIST, align=0, stories=1, bays=1, extra={11: (1, None)}),
}


def screened_ends(mesh, p, top, grade):
    """Keep the entire middle porch bay open for the walk to the door."""
    pitch = (p.w - 0.68) / 3
    for side in (1, -1):
        x = 0.34 if side == 1 else p.w - 0.34
        outer = p.pt(x, 0, 0.916)[:2]
        for end in (p.pt(x + side * pitch, 0, 0.916)[:2], p.pt(x, 0, 0)[:2]):
            span = h.plane(outer, end)
            j = h.Timber(mesh, span)
            bottom = min(grade(span, s, 0) for s in (0, span.w)) - 0.103
            sill = top - 2.175
            j.box("Whitewash", 0, span.w, bottom, sill, 0.057, -0.057)
            j.box("Ivory", 0, span.w, sill - 0.039, sill + 0.067, 0.092, -0.092)
            j.box("Ivory", 0, span.w, top - 0.082, top + 0.031, 0.084, -0.084)
            # Dark open mesh between painted rails. Reduce the wire count
            # for street viewing and keep the recessed windows visible.
            n = round(span.w / 0.109)
            for k in range(1, n):
                s = span.w * k / n
                half = 0.041 if k == n // 2 else 0.008
                j.box(
                    "Ivory" if k == n // 2 else "Sash",
                    s - half,
                    s + half,
                    sill,
                    top - 0.059,
                    half,
                    -half,
                )
            for k in range(1, 15):
                z = sill + k * (top - sill) / 15
                j.box("Sash", 0, span.w, z - 0.008, z + 0.008, 0.019, 0.004)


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
        if i in (2320518, 2320539, 2320553):
            dormer_row(mesh, self.site(i), d, z, 2, 0.789)
        if i in (2320546, 2320570):
            screened_ends(mesh, p, z - 0.528, self.grade)

        return mesh, panels


group = Stafford(
    "HB",
    hbpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320518, 2320539, 2320546, 2320570),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
