"""Block IM in the western and northern residential expansion."""

from . import impublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, Design, c, h
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2324577: (1, 2, "Zinc"),
    2324581: (0, 2, "Zinc"),
    2324582: (4, 2, "Zinc"),
    2324587: (0, 2, "Zinc"),
    2324590: (4, 2, "Zinc"),
    2324593: (0, 2, "Zinc"),
    2324599: (9, 2, "Zinc"),
    2324603: (2, 2, "Zinc"),
    2324608: (0, 2, "Zinc"),
}
PLANS = {
    **secondary((2324586, 2324592, 2324595, 2324596, 2324597), aligned=True),
    2324569: Design(CREAM, 1, 1, 1, None, "Zinc", align=0),
    2324575: house(0, c.BRICK, align=0, fold="hip", bays=5),
    2324580: house(0, "Whitewash", align=9),
    2324588: Design(
        "Whitewash",
        1,
        3,
        1,
        None,
        "Zinc",
        align=9,
        garage=True,
        extra={5: (1, None)},
        service_bays=((5, 0),),
    ),
    2324594: house(0, CREAM, align=13, fold="hip"),
    2324598: Design(
        "Whitewash",
        2,
        9,
        3,
        1,
        "Zinc",
        "Sash",
        extra={10: (5, 2), 2: (3, 1)},
        align=10,
        fold=2,
        pitch=0.414,
        gable=5.231,
    ),
    2324605: Design(CREAM, 1, 2, 1, None, "Zinc", align=1),
    2324606: house(0, YELLOW, align=0, fold="hip"),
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

            if i in (2324598, 2324606):
                u, v, _ = c.street(p.pt(1.886, 0, -3.215))
                h.kit.stack(mesh, u, v, z - 0.334, z + 4.144, 0.916)
            if i == 2324588:
                from .decks import service_apron

                service_apron(mesh, panels, self.grade)

        return mesh, panels


group = Stafford(
    "IM",
    impublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    wings={
        2324601: (
            Design(CREAM, 1, 3, 1, None, "Zinc", align=3),
            house(0, "Whitewash", align=1),
        )
    },
)
POOL = (2324609, 2324610)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
