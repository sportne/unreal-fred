"""Block DN near Littlepage."""

from . import dnpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2311424, 2311434, 2311438, 2311445, 2311452)),
    2311442: Design(
        "Whitewash",
        1,
        2,
        9,
        (1, 4, 7),
        c.SLATE,
        "Sash",
        align=2,
        extra={0: (2, 0), 3: (4, None), 9: (4, None)},
        faces={0: c.BRICK, 3: c.BRICK, 9: c.BRICK},
        cover=True,
    ),
    2311439: Design("Whitewash", 1, 1, 1, None, "redroof", align=1),
    2311462: house(3, "Whitewash", align=3, cross=True),
    2311471: house(5, "Whitewash", align=5, cross=True),
    2311479: house(7, CREAM, align=7, fold="hip", extra={6: (5, None)}),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311442:
            for e in (3, 9):
                q = walls(self.site(i))[e]
                j = h.Timber(mesh, q)
                j.box("Ivory", -0.073, q.w + 0.073, z - 0.209, z + 0.027, 0.221)
                for k in range(5):
                    r = 0.824 - 0.101 * k
                    j.box(
                        "Ivory",
                        q.w * 0.5 - r,
                        q.w * 0.5 + r,
                        z + 0.485 + k * 0.167,
                        z + 0.573 + k * 0.167,
                        0.152,
                    )

        return mesh, panels


group = Littlepage(
    "DN",
    dnpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311462, 2311471),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
