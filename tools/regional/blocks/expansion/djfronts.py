"""Block DJ near Littlepage."""

from . import djpublic
from .civic import pediment
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, Design, c, h
from .rfronts import YELLOW
from .westfronts import canopy, mechanical, walls

PROTECTED = (2311581,)
PORCHES = {}
PLANS = {
    **secondary((2311552, 2311557, 2311558, 2311566)),
    2311522: house(
        1,
        "Whitewash",
        align=1,
        stories=1,
        bays=7,
        pitch=0.612,
        raise_eave=0.534,
        extra={0: (3, None)},
    ),
    2311534: house(0, "Whitewash", align=1, stories=1, pitch=0.586, raise_eave=0.538),
    2311545: house(0, BUFF, "Zinc", align=1, stories=1),
    2311547: house(
        6,
        c.BRICK,
        "pale",
        align=13,
        fold=3,
        pitch=0.581,
        stories=1,
        extra={1: (3, None), 4: (3, None), 8: (2, None), 13: (3, 1)},
        faces={6: YELLOW, 8: YELLOW, 10: YELLOW, 12: YELLOW},
    ),
    2311560: house(0, CREAM, align=1, cross=False),
    2311572: house(
        8,
        c.BRICK,
        align=8,
        fold="hip",
        stories=1,
        pitch=0.494,
        faces={8: "Whitewash", 10: "Whitewash", 12: "Whitewash"},
        extra={12: (2, None), 7: (5, None)},
    ),
    2311593: house(
        6,
        "Whitewash",
        align=1,
        fold="hip",
        stories=1,
        extra={1: (5, None), 5: (4, None)},
    ),
    2311636: Design(
        c.BRICK,
        1,
        8,
        7,
        3,
        "Membrane",
        "Sash",
        extra={9: (9, 4), 7: (6, None), 0: (5, 2)},
        storefront=True,
        raise_eave=1.291,
    ),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311522, 2311534):
            from dataclasses import replace

            dormer_row(
                mesh,
                self.site(i),
                replace(d, front=1),
                z,
                4 if i == 2311522 else 3,
                0.978,
            )
        if i == 2311572:
            for v in (379.468, 387.714):
                h.kit.stack(mesh, 913.365, v, z - 0.201, z + 3.919, 0.914)
            pediment(mesh, p, z - 0.101, 5.394, 1.446, 3.307, c.SLATE, "Ivory")
        if i == 2311636:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2) + 0.32, levels=False)
            canopy(mesh, p, z - 0.756, "Sash", 1.581, 1.241, p.w - 1.241)
            mechanical(mesh, [(904.3, 332.6, 1.32), (916.1, 336.7, 1.54)], z + 0.321)

        return mesh, panels


group = Littlepage("DJ", djpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2311540, 2311543)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
