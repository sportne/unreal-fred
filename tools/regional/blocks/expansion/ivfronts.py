"""Block IV in the western and northern residential expansion."""

from . import ivpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, Design
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2308844, 2308845, 2308847, 2308849, 2308853), aligned=True),
    2308079: house(3, "Whitewash", "Zinc", 3, 1, align=5, shutters=False),
    2308273: house(1, "Limewash", "Tar", 3, 1, workshop=True, shutters=False),
    2308277: house(0, BUFF, "Zinc", 4, 1, align=0, shutters=False),
    2308316: Design(
        "Whitewash",
        1,
        1,
        8,
        1,
        "Zinc",
        align=1,
        pitch=0.183,
        service_bays=((1, 2), (1, 3), (1, 6)),
        raise_eave=1.574,
        service_finish="Sash",
    ),
    2308337: Design(
        BUFF,
        1,
        10,
        8,
        2,
        "Tar",
        extra={2: (8, None)},
        service_bays=((10, 0), (10, 4), (10, 5)),
        workshop=True,
        raise_eave=1.474,
    ),
    2308453: house(10, CREAM, "Tar", 4, 1, storefront=True, shutters=False),
    2308518: house(0, "Whitewash", "Zinc", 2, 1, align=1, shutters=False),
    2308524: Design("Limewash", 1, 3, 2, None, "Tar", raise_eave=-0.67),
    2308569: house(0, BUFF, "Zinc", 2, 1, align=0, shutters=False),
    2308578: house(4, "Limewash", "Tar", 5, 1, shutters=False, workshop=True),
    2308846: Design(
        "Whitewash",
        1,
        1,
        6,
        2,
        "Tar",
        garage=True,
        raise_eave=0.874,
        service_finish="Sash",
    ),
    2308848: Design(
        "Limewash",
        1,
        3,
        3,
        1,
        "Tar",
        garage=True,
        extra={7: (2, None)},
        raise_eave=0.972,
        service_finish="Sash",
    ),
    2308850: Design(
        "Whitewash",
        1,
        3,
        4,
        3,
        "Tar",
        garage=True,
        raise_eave=0.918,
        service_finish="DeepPine",
    ),
    2308851: Design(
        "Whitewash",
        1,
        1,
        3,
        0,
        "Tar",
        garage=True,
        raise_eave=1.282,
        service_finish="Sash",
    ),
    2308852: Design(
        "InfillBrick", 1, 1, 4, 2, "Zinc", align=1, pitch=0.302, raise_eave=1.15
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

            from .decks import service_apron

            service_apron(mesh, panels, self.grade)
            if i == 2308337:
                mechanical(
                    mesh, [(1854, 864, 1.42), (1862, 868, 1.45), (1822, 847, 1.633)], z
                )
            if i == 2308316:
                canopy(mesh, p, z - 0.752, "Zinc", 1.51, 10.91, 23.2)

        return mesh, panels


group = Stafford("IV", ivpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
