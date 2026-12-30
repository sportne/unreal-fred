"""Block IZ in the western and northern residential expansion."""

from . import izpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2307057: (0, 3, "Zinc"), 2307059: (2, 2, "Zinc")}
from .beatson import Nolan

RUNS = (
    ((-0.6, -0.8), (2307097, 2307095)),
    ((0, -1), (2307102, 2307103, 2307110, 2307115)),
    ((0, -1), (2307124, 2307127, 2307130, 2307134, 2307137, 2307141)),
)
town = Nolan("IZ", izpublic, RUNS, corners=None)
PLANS = {
    **town.units,
    **secondary((2307060,), aligned=True),
    2307052: house(0, BUFF, "Tar", 4, 1, storefront=True, shutters=False),
    2307058: house(8, CREAM, c.SLATE, 3, 2, align=14, fold="hip"),
    2307067: house(
        5,
        "Whitewash",
        "Tar",
        13,
        2,
        ground_finish=BUFF,
        shutters=False,
        workshop=True,
        extra={8: (5, 2), 11: (13, 6)},
    ),
    2307121: house(
        8,
        CREAM,
        "Tar",
        5,
        2,
        workshop=True,
        shutters=False,
        extra={13: (6, 3), 7: (4, None)},
    ),
}


class Stafford(District):
    def build(self, key):
        if key in town.targets:
            return town.build(key)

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

            if i in (2307067, 2307121):
                from .districtfronts import roof_rim

                roof_rim(mesh, self.site(i), z, "Zinc" if i == 2307067 else c.SLATE)
                for q in panels:
                    if q.mat == "HouseDoor":
                        j = h.Timber(mesh, q)
                        j.box("Sash", -2.805, 2.805, 2.681, 2.93, 2.441, -0.015)

        return mesh, panels


group = Stafford("IZ", izpublic, PLANS, porches=PORCHES, protected=PROTECTED)
STRIPS = (
    2307054,
    2307088,
    2307089,
    2307093,
    2307100,
    2307109,
    2307113,
    2307122,
    2307125,
    2307129,
)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
