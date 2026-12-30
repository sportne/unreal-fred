"""Block GS in the western and northern residential expansion."""

from . import gspublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2322075: (0, 2, "Zinc"),
    2322082: (2, 2, "Zinc"),
    2322071: (1, 2, "Zinc"),
    2322079: (3, 2, "Zinc"),
    2322086: (4, 2, "Zinc"),
    2322089: (1, 2, "Zinc"),
    2322093: (3, 2, "Zinc"),
    2322105: (3, 4, "Zinc"),
    2322113: (2, 0, "Zinc"),
}
PLANS = {
    **secondary(
        (2322068, 2322077, 2322081, 2322084, 2322094, 2322099, 2322102), aligned=True
    ),
    2322061: house(1, "Whitewash", align=1, stories=1),
    2322069: house(0, MIST, align=5, stories=1),
    2322074: house(0, CREAM, align=0),
    2322078: house(0, "Whitewash", align=1, stories=1),
    2322080: house(
        1, "Whitewash", align=1, fold="hip", extra={3: (2, None), 4: (5, None)}
    ),
    2322083: house(7, MIST, align=7, stories=1),
    2322085: house(
        3, c.BRICK, align=3, fold="hip", bays=5, extra={1: (3, None), 6: (2, None)}
    ),
    2322087: house(7, CREAM, align=0, bays=1, stories=1, extra={3: (1, None)}),
    2322090: house(7, MIST, align=6, stories=1),
    2322091: house(2, "Whitewash", align=2),
    2322092: house(4, "Whitewash", align=0, bays=1, stories=1, extra={5: (1, None)}),
    2322097: house(2, MIST, align=3),
    2322100: house(7, "Whitewash", align=7, fold="hip"),
    2322104: house(5, CREAM, align=4, stories=1),
    2322112: house(
        2, "Whitewash", "redroof", align=2, extra={3: (3, None)}, balconies=(2,)
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i == 2322113:
            from collections import defaultdict

            from .cyfronts import gallery

            p = walls(self.site(2322112))[2]
            mesh = defaultdict(list)
            left, right = 0.14, p.w - 0.14
            level = self.grade(p, p.w / 2)
            gallery(mesh, p, left, right, level, "Whitewash", self)
            # Carry the lower porch across the two lawn strips. Follow the
            # crossfall, leaving a short step from the walk to the door.
            j = h.Timber(mesh, p)

            def deck(x):
                return level + 0.043 + (p.w / 2 - x) * 0.02

            j.strip(
                "Stone",
                (
                    (left, level - 0.26),
                    (right, level - 0.26),
                    (right, deck(right)),
                    (left, deck(left)),
                ),
                2.089,
            )
            for k in range(4):
                x = left + 0.251 + (right - left - 0.502) * k / 3
                j.box(
                    "Ivory",
                    x - 0.19,
                    x + 0.19,
                    deck(x) - 0.02,
                    deck(x) + 0.135,
                    2.039,
                    1.659,
                )

        return mesh, panels


group = Stafford(
    "GS",
    gspublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2322061, 2322074, 2322091, 2322097, 2322100, 2322104),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
