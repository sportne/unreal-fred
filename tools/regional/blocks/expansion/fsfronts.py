"""Block FS near William and Augustine."""

from . import fspublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2309940, 2309988)
PORCHES = {
    2309918: (1, 2, "Zinc"),
    2309941: (0, 2, "Zinc"),
    2309981: (3, 2, "Zinc"),
    2309977: (1, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309915,
            2309917,
            2309920,
            2309921,
            2309925,
            2309932,
            2309934,
            2309945,
            2309947,
            2309953,
            2309963,
            2309964,
            2309966,
            2309974,
            2309980,
        ),
        aligned=True,
    ),
    2309910: house(3, CREAM, align=0, bays=2, stories=1),
    2309916: house(1, MIST, align=1, stories=1),
    2309923: house(3, BUFF, align=4),
    2309924: house(3, "Whitewash", align=4, stories=1, extra={1: (1, None)}),
    2309929: house(2, c.BRICK, align=3, bays=2, stories=1, extra={0: (1, None)}),
    2309944: house(0, CREAM, align=1, stories=1),
    2309948: house(6, "Whitewash", align=6, stories=1),
    2309954: house(0, MIST, align=3, stories=1),
    2309958: house(6, BUFF, align=7, stories=1),
    2309970: Design("Whitewash", 1, 1, 1, None, "Zinc", garage=True, align=0),
    2309972: house(4, c.BRICK, align=4, gable=4.863, stories=1),
    2309978: house(5, CREAM, align=0),
    2309990: house(7, MIST, align=4, bays=2, extra={5: (1, None), 9: (2, None)}),
    2309997: house(7, c.BRICK, align=7, gable=4.611, stories=1),
    2310005: house(5, "Whitewash", align=0, bays=2, stories=1),
    2310013: house(7, c.BRICK, align=0, pitch=0.662, extra={2: (3, None)}),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309954:
            h.kit.stack(mesh, 1601, 115, z - 0.12, z + 2.93, 0.817)

        return mesh, panels


group = Stafford(
    "FS",
    fspublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309916, 2309948, 2309972, 2309997),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
