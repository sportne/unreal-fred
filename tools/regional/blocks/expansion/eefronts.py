"""Block EE near Bunker."""

from . import eepublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = (2321852,)
PORCHES = {
    2321326: (4, 2, "Zinc"),
    2321331: (1, (0.45, 1.48), "Zinc"),
    2321857: (0, 0, "Zinc"),
    2321883: (2, 0, "Whitewash"),
}
PLANS = {
    **secondary((2321336, 2321834, 2321849, 2321858, 2321861, 2321866, 2321870)),
    2321329: house(0, CREAM, align=0, stories=1),
    2321341: house(0, MIST, align=1, stories=1),
    2321344: house(1, c.BRICK, door=2, align=1, pitch=0.58, stories=1),
    2321840: house(0, "Whitewash", align=0, stories=1),
    2321845: Design(CREAM, 1, 3, 2, None, "Zinc", garage=True, align=3),
    2321846: house(0, BUFF, align=0, fold="hip"),
    2321860: Design(
        CREAM, 1, 6, 8, 4, "Tar", workshop=True, extra={7: (5, 1)}, raise_eave=1.097
    ),
    2321865: house(0, "Whitewash", align=0, stories=1),
    2321872: Design(
        "Limewash",
        1,
        2,
        10,
        4,
        "Zinc",
        storefront=True,
        align=2,
        pitch=0.243,
        raise_eave=0.848,
    ),
}


class Bunker(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321344:
            dormer_row(mesh, self.site(i), d, z, 2, 0.964)
        if i == 2321860:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
        if i == 2321872:
            canopy(mesh, p, z - 1.207, "redroof", 1.395)
            h.Timber(mesh, p).box("redroof", 0, p.w, z - 0.352, z - 0.114, 0.174)
        if i == 2321883:
            p = walls(self.site(i))[2]
            z = self.grade(p, p.w / 2) + 3.063
            for w in walls(self.site(i)):
                h.Timber(mesh, w).box("redroof", 0, w.w, z - 0.25, z - 0.037, 0.062)
            for x in (2.419, p.w - 2.419):
                for y in (2.54, 7.526):
                    h.Timber(mesh, p).box(
                        "Whitewash",
                        x - 0.192,
                        x + 0.192,
                        z - 4.16,
                        z + 0.032,
                        -y + 0.192,
                        -y - 0.192,
                    )

        return mesh, panels


group = Bunker(
    "EE",
    eepublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321329, 2321840),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
