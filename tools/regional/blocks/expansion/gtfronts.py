"""Block GT in the western and northern residential expansion."""

from . import gtpublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2322096: (2, 4, "Zinc"),
    2322101: (0, 2, "Zinc"),
    2322111: (6, 2, "Zinc"),
    2322106: (1, 4, "Zinc"),
    2322119: (0, 2, "Zinc"),
    2322120: (0, 2, "Zinc"),
    2322123: (0, 2, "Zinc"),
    2322134: (2, 4, "Zinc"),
    2322137: (0, 4, "Zinc"),
    2322130: (0, 2, "Zinc"),
    2322143: (0, 2, "Zinc"),
    2322146: (1, 2, "Zinc"),
    2322159: (0, 2, "Zinc"),
    2322174: (2, 4, "Zinc"),
    2322176: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2322114,
            2322116,
            2322117,
            2322121,
            2322122,
            2322124,
            2322127,
            2322128,
            2322129,
            2322131,
            2322132,
            2322139,
            2322140,
            2322142,
            2322162,
            2322170,
        ),
        aligned=True,
    ),
    2322095: house(2, "Whitewash", align=2, bays=3),
    2322098: house(0, CREAM, align=3, bays=1, stories=1, extra={2: (1, None)}),
    2322103: house(1, MIST, align=0, stories=1),
    2322107: Design("Whitewash", 1, 2, 3, None, "Zinc", align=2),
    2322108: house(1, "Whitewash", align=1, stories=1),
    2322109: house(0, MIST, align=1),
    2322118: house(1, CREAM, align=1, fold="hip"),
    2322125: house(0, "Whitewash", align=5, stories=1),
    2322126: house(2, "Whitewash", "redroof", align=1, stories=1, extra={1: (3, None)}),
    2322133: house(2, MIST, align=5, bays=1, extra={4: (1, None)}),
    2322138: house(10, "Whitewash", align=7, bays=1),
    2322141: house(2, CREAM, align=1),
    2322144: house(15, c.BRICK, align=0, bays=1, extra={19: (1, None)}),
    2322145: house(6, MIST, align=6, fold="hip"),
    2322148: house(4, "Whitewash", align=1, bays=1, extra={5: (3, None)}),
    2322150: house(7, CREAM, align=2, bays=1),
    2322168: house(4, CREAM, align=3, extra={3: (4, None), 12: (2, None)}),
    2322172: house(2, MIST, align=1),
    2322186: house(2, c.BRICK, align=2, extra={3: (3, None), 5: (1, None)}),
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
        if i == 2322141:
            solar_bank(mesh, key, self.site(i), d, z, 7, 2)

        return mesh, panels


group = Stafford(
    "GT",
    gtpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2322095, 2322108, 2322126, 2322141, 2322145, 2322168, 2322186),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
