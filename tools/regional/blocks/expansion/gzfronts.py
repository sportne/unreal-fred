"""Block GZ in the western and northern residential expansion."""

from . import gzpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, PAINT, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2320479: (3, 4, "Zinc"), 2320484: (0, 4, "Zinc"), 2320527: (1, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2320454,
            2320473,
            2320476,
            2320487,
            2320495,
            2320500,
            2320521,
            2320525,
            2320534,
            2320542,
        ),
        aligned=True,
    ),
    2320458: house(
        1, CREAM, align=7, bays=1, stories=1, extra={3: (1, None), 5: (1, None)}
    ),
    2320460: Design(
        "Limewash",
        1,
        1,
        4,
        2,
        "Membrane",
        extra={0: (6, 3), 3: (4, 2), 2: (6, None)},
        service_finish="PortWine",
        service_bays=((0, 1), (0, 2), (1, 0)),
        raise_eave=0.791,
    ),
    2320467: Design("Limewash", 1, 1, 2, None, "Zinc", align=1, garage=True),
    2320472: house(
        1,
        "Whitewash",
        PAINT + "SoAsh_03f2c62ad6868ce5",
        align=1,
        stories=1,
        pitch=0.664,
        shield="DeepPine",
        paint="Mahogany",
    ),
    2320478: house(3, MIST, align=3, stories=1),
    2320492: house(
        5,
        BUFF,
        align=5,
        cross=True,
        bays=1,
        stories=1,
        extra={3: (1, None), 7: (1, None)},
        cover=True,
        paint="DeepPine",
    ),
    2320497: house(7, "Whitewash", align=7, stories=1, bays=3, pitch=0.592),
    2320503: house(1, MIST, align=1, stories=1, pitch=0.646),
    2320505: house(
        7, "Whitewash", align=0, stories=1, bays=1, extra={5: (1, None), 9: (1, None)}
    ),
    2320520: house(9, CREAM, align=9, stories=1, fold="hip", extra={0: (5, None)}),
    2320532: house(5, MIST, align=2, stories=1, extra={3: (1, None)}),
    2320533: house(
        1, c.BRICK, align=1, stories=1, fold="hip", extra={2: (1, None), 6: (1, None)}
    ),
    2320545: house(
        7, CREAM, align=0, stories=1, bays=1, extra={5: (1, None), 9: (1, None)}
    ),
    2320555: house(7, "Whitewash", align=7, stories=1, pitch=0.613),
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
        if i in (2320472, 2320497, 2320503, 2320555):
            dormer_row(mesh, self.site(i), d, z, 2, 0.74)
        # Return the shutters around the exposed Wallace gable and either
        # side of the projecting entrance on the buff cottage.
        if i in (2320472, 2320492):
            for pane in panels:
                if pane.indices[0] in ((0,) if i == 2320472 else (3, 7)):
                    h.shutters(mesh, pane, "DeepPine" if i == 2320472 else "navy")

        return mesh, panels


group = Stafford(
    "GZ",
    gzpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320472, 2320503, 2320520, 2320533, 2320555),
)
POOL = (2320508, 2320512)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
