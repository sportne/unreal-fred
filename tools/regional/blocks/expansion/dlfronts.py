"""Block DL near Littlepage."""

from . import dlpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    wing,
)
from .fronts import BLUE, CREAM, MIST, Design, c
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2311303: (1, 4, "Zinc")}
PLANS = {
    **secondary(
        (2311311, 2311313, 2311324, 2311336, 2311338, 2311352, 2311360, 2311362)
    ),
    2311309: house(5, CREAM, align=5, cross=True, extra={4: (4, None)}),
    2311312: house(3, MIST, align=3),
    2311322: house(3, "Whitewash", align=3, cross=True),
    2311326: house(1, BLUE, align=1, fold="hip", extra={4: (4, None)}),
    2311333: house(13, MIST, align=13, stories=1, door=None),
    2311397: Design(
        c.BRICK,
        3,
        3,
        18,
        None,
        "Membrane",
        "Sash",
        extra={2: (5, 2), 4: (6, None), 6: (0, None), 21: (6, None), 23: (4, None)},
    ),
}


class Littlepage(District):
    def build(self, key):
        if key != "VGIN:2311397":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311397:
            main, recipe = wing(key, [0, 1, 2, 3, 4, 5, 6, *range(21, 28)], d)
            projecting = Design(
                c.BRICK,
                3,
                13,
                5,
                2,
                c.SLATE,
                "Sash",
                align=13,
                fold="hip",
                pitch=0.312,
                extra={8: (4, None), 17: (4, None), 18: (4, None), 21: (0, None)},
            )
            fore = wing(key, list(range(6, 22)), projecting)
            mesh, panels = self.sections(self.site(i), [(main, recipe), fore])
            level = self.grade(p, p.w / 2)
            cornice(mesh, main, recipe, level, levels=False)
            mechanical(
                mesh,
                [(900.3, 551.6, 1.413), (910.2, 552.0, 1.105), (923.73, 553.72, 1.248)],
                z,
            )
            face = walls(self.site(i))[13]
            canopy(
                mesh,
                face,
                self.grade(face, face.w / 2) + 2.947,
                c.SLATE,
                1.528,
                2.813,
                face.w - 2.813,
            )

        return mesh, panels


group = Littlepage(
    "DL",
    dlpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311309, 2311312, 2311326),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
