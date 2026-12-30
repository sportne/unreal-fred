"""Block GM in the western and northern residential expansion."""

from . import gmpublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, PAINT, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2307301: (1, 2, "Zinc"),
    2307309: (3, 2, "Zinc"),
    2307316: (1, 2, "Zinc"),
    2309685: (3, 4, "Zinc"),
    2309687: (0, 2, "Zinc"),
    2309700: (1, 2, "Zinc"),
    2309723: (0, 2, "Zinc"),
}
PLANS = {
    **secondary((2307298, 2307321, 2309661, 2309670, 2309680), aligned=True),
    2307295: house(
        1, c.BRICK, align=0, bays=1, extra={0: (7, None), 2: (2, 0), 3: (7, None)}
    ),
    2307300: house(
        2,
        "Whitewash",
        align=3,
        bays=2,
        extra={0: (7, None), 1: (1, 0), 3: (7, None)},
        cover=True,
        paint="PortWine",
        shield="navy",
    ),
    2307311: house(5, CREAM, align=5, stories=1),
    2307318: house(5, c.BRICK, align=5),
    2307324: house(3, "Whitewash", c.LIB + "tan", align=3, extra={5: (2, None)}),
    2307327: house(5, MIST, align=5),
    2309646: house(
        2,
        MIST,
        PAINT + "SoAsh_03f2c62ad6868ce5",
        align=2,
        stories=1,
        paint="Mahogany",
        shield="DeepPine",
    ),
    2309662: house(
        1,
        CREAM,
        align=0,
        extra={5: (1, None)},
        ground_finish=c.BRICK,
        paint="Ivory",
        cover=True,
    ),
    2309682: house(1, c.BRICK, align=1),
    2309684: house(3, "Whitewash", align=3, stories=1, bays=5, extra={4: (2, None)}),
    2309692: house(4, MIST, c.LIB + "tan", align=4, stories=1),
    2309704: house(5, c.BRICK, align=3, bays=1, extra={3: (3, None), 10: (1, None)}),
    2309708: house(3, "Whitewash", align=3, extra={5: (2, None)}),
    2309713: house(4, BUFF, align=4, bays=1, extra={2: (1, None)}),
    2309731: house(6, c.BRICK, align=6, bays=3, extra={7: (3, None)}),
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
        if i == 2309684:
            pediment(mesh, p, z - 0.336, 3.639, 1.083, 2.874)
        if i in (2307318, 2307327, 2309731, 2309646):
            u, v, _ = c.street(p.pt(0.18 * p.w, 0, -3.627))
            h.kit.stack(mesh, u, v, z - 0.23, z + 3.284, 0.813)
        if i == 2309662:
            for pane in panels:
                if pane.indices[0] == 0:
                    h.shutters(mesh, pane, "DeepPine")

        return mesh, panels


group = Stafford(
    "GM",
    gmpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2307311, 2307318, 2307327, 2309646, 2309682, 2309692, 2309731),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
