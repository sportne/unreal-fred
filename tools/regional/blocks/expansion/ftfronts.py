"""Block FT near William and Augustine."""

from . import ftpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2309429: (1, 4, "Zinc"), 2309900: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (2309904, 2309905, 2309906, 2309908, 2309912, 2309914, 2309931), aligned=True
    ),
    2309436: house(3, c.BRICK, align=3, stories=1),
    2309901: house(3, CREAM, align=0),
    2309902: house(1, c.BRICK, align=1, fold="hip"),
    2309903: house(1, MIST, align=0, stories=1, bays=2, extra={5: (1, None)}),
    2309907: house(1, "Whitewash", align=1, stories=1),
    2309911: house(2, BUFF, align=5, bays=1, extra={0: (1, None), 4: (1, None)}),
    2309919: house(4, MIST, align=3, stories=1),
    2309927: house(4, "Whitewash", align=4, stories=1),
    2309933: house(2, CREAM, align=1, stories=1),
    2309935: Design("Whitewash", 1, 2, 1, None, "Zinc", garage=True, align=1),
    2309949: house(3, "Whitewash", align=0),
    2309956: house(5, "Whitewash", align=5, stories=1),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2309919, 2309933):
            u, v = (1643, 147) if i == 2309919 else (1641, 121)
            h.kit.stack(mesh, u, v, z - 0.118, z + 2.946, 0.888)

        return mesh, panels


group = Stafford(
    "FT",
    ftpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309901, 2309907, 2309919, 2309927, 2309949),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
