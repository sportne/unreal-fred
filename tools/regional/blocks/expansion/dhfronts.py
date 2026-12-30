"""Block DH near Sunken Road."""

from . import dhpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, CREAM, MIST, c
from .westfronts import walls

PROTECTED = ()
# The longer gallery returns around the bay. Five posts place the three
# middle supports between the openings instead of across the door.
PORCHES = {2310624: (0, 4, "Zinc"), 2312276: (0, 5, "Zinc")}
PLANS = {
    **secondary(
        (
            2310579,
            2310614,
            2310629,
            2310631,
            2310635,
            2312247,
            2312249,
            2312250,
            2312264,
            2312265,
            2312266,
            2312280,
            2312287,
            2312300,
            2312302,
            2312306,
            2312311,
            2312319,
            2312321,
            2312323,
            2312324,
            2312331,
            2312340,
            2312344,
            2312347,
        )
    ),
    2312346: house(
        3,
        "Whitewash",
        align=0,
        bays=1,
        stories=1,
        garage=True,
        door=None,
        shutters=False,
    ),
    2310568: house(0, CREAM, align=0, cross=True),
    2310589: house(0, c.BRICK, align=0, fold="hip"),
    2310603: house(0, "Whitewash", align=0, pitch=0.462),
    2310612: house(0, CREAM, align=0, cross=True),
    2310628: house(3, "Whitewash", align=3, cross=True, extra={0: (3, 1)}),
    2312235: house(3, c.BRICK, align=3, fold="hip", extra={5: (1, None), 0: (2, None)}),
    2312242: house(
        3, "Whitewash", bays=1, align=3, stories=1, extra={1: (2, None), 5: (2, None)}
    ),
    2312244: house(0, CREAM, align=0, bays=2, stories=1),
    2312259: house(1, c.BRICK, align=1, fold="hip", extra={4: (2, None)}),
    2312263: house(0, "Whitewash", align=0, stories=1, cross=True),
    2312272: house(4, MIST, align=4, pitch=0.461),
    2312284: house(0, CREAM, align=0),
    2312286: house(2, BLUE, align=2, pitch=0.449),
    2312314: house(4, "Whitewash", align=4, extra={6: (2, None)}, pitch=0.384),
    2312325: house(6, MIST, align=6, pitch=0.454),
    2312336: house(2, "Whitewash", align=2, pitch=0.497),
    2312345: house(6, CREAM, align=6, extra={4: (1, None)}),
    2312353: house(
        9,
        "Whitewash",
        bays=1,
        align=9,
        cross=True,
        extra={7: (1, None), 11: (1, None), 4: (2, None), 6: (1, None)},
    ),
}


class Sunken(District):
    def build(self, key):
        if key == "VGIN:2312284":
            from .czfronts import bay_gable

            return bay_gable(self, 2312284, 3)
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2310603, 2312314, 2312336):
            dormer_row(mesh, self.site(i), d, z, 3, 1.128)

        return mesh, panels


group = Sunken(
    "DH",
    dhpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2312235,
        2312242,
        2310568,
        2310612,
        2312263,
        2312272,
        2312286,
        2312314,
        2312325,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
