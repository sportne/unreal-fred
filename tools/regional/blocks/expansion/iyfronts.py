"""Block IY in the western and northern residential expansion."""

from . import iypublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {
    2307284: (1, 4, "Zinc"),
    2307291: (0, 2, "Zinc"),
    2307297: (0, 2, "Zinc"),
    2307302: (2, 2, "Zinc"),
    2307334: (3, 2, "Zinc"),
    2307340: (1, 4, "Zinc"),
    2307344: (3, 4, "Zinc"),
    2307371: (1, 3, "Zinc"),
    2307390: (0, 6, "Zinc"),
    2307436: (3, 2, "Zinc"),
    2307449: (0, 4, "Zinc"),
    2307454: (0, 4, "Zinc"),
    2307455: (2, 2, "Zinc"),
}
from .beatson import Nolan

RUNS = (
    ((1, 0), (2307214, 2307221, 2307230)),
    ((1, 0), (2307246, 2307260, 2307264, 2307268, 2307272)),
)
town = Nolan("IY", iypublic, RUNS, corners=None)
PLANS = {
    **town.units,
    **secondary((2307258, 2307383, 2307429, 2307431, 2307439), aligned=True),
    2307171: house(
        2, BUFF, "Tar", 6, 1, storefront=True, shutters=False, raise_eave=0.711
    ),
    2307288: house(
        5, "Whitewash", "Tar", 5, 1, storefront=True, shutters=False, raise_eave=1.256
    ),
    2307296: house(0, CREAM, c.SLATE, 5, 2, align=0, door=1, pitch=0.445),
    2307305: house(
        0, "Limewash", c.SLATE, 5, 2, align=0, door=1, fold="hip", gable=6.534
    ),
    2307299: house(
        1,
        MIST,
        "Tar",
        3,
        1,
        storefront=True,
        shutters=False,
        raise_eave=0.991,
        closed=(2, 3),
    ),
    2307314: house(
        1,
        "InfillBrick",
        "Tar",
        3,
        1,
        storefront=True,
        shutters=False,
        raise_eave=1.116,
        closed=(0, 3),
    ),
    2307304: house(
        1,
        MIST,
        "Tar",
        3,
        1,
        storefront=True,
        shutters=False,
        raise_eave=0.991,
        door=None,
        closed=(1, 2),
    ),
    2307307: house(
        1,
        "Whitewash",
        "Tar",
        3,
        1,
        storefront=True,
        shutters=False,
        raise_eave=0.989,
        closed=(0, 2),
    ),
    2307313: house(
        1,
        BUFF,
        "Tar",
        3,
        1,
        storefront=True,
        shutters=False,
        raise_eave=0.989,
        closed=(0, 2),
    ),
    2307320: house(
        1,
        "InfillBrick",
        "Tar",
        3,
        1,
        storefront=True,
        shutters=False,
        raise_eave=1.116,
        door=None,
        closed=(0, 1),
    ),
    2307335: Design("Ivory", 1, 0, 0, None, "Tar"),
    2307339: house(1, CREAM, c.SLATE, 3, 2, align=1, leaf_width=0.884, fold="hip"),
    2307356: house(
        3,
        "InfillBrick",
        c.SLATE,
        3,
        1,
        align=3,
        storefront=True,
        shutters=False,
        fold="hip",
        pitch=0.38,
        raise_eave=1.817,
    ),
    2307381: house(9, "Whitewash", c.SLATE, 5, 2, align=9, fold="hip"),
    2307404: house(
        0, CREAM, "Tar", 11, 2, door=(3, 7), shutters=False, extra={1: (5, None)}
    ),
    2307432: house(4, BUFF, "Zinc", 3, 2, align=4, fold="hip"),
    2307434: house(
        2,
        BUFF,
        "Tar",
        7,
        1,
        storefront=True,
        shutters=False,
        raise_eave=2.79,
        extra={0: (8, None)},
    ),
    2307451: house(2, CREAM, c.SLATE, 3, 2, align=2, fold="hip"),
    2307457: house(2, MIST, c.SLATE, 3, 2, align=2, fold="hip"),
}


class Stafford(District):
    def build(self, key):
        if key in town.targets:
            return town.build(key)

        if key == "VGIN:2307335":
            from collections import defaultdict

            mesh = defaultdict(list)
            p = walls(self.site(2307335))[0]
            z = self.grade(p, p.w / 2) + 4.761
            j = h.Timber(mesh, p)
            j.box("Zinc", 0, p.w, z, z + 0.52, 0.047, -15.996)
            j.box("Ivory", -0.032, p.w + 0.032, z - 0.106, z + 0.037, 0.088, -16.04)
            for x in (0.635, 4.727, 8.795, p.w - 0.635):
                for t in (2.855, 13.622):
                    foot = self.grade(p, x, -t)
                    j.box(
                        "InfillBrick",
                        x - 0.241,
                        x + 0.241,
                        foot - 0.137,
                        z,
                        -t + 0.241,
                        -t - 0.241,
                    )
                    j.box(
                        "Ivory",
                        x - 0.336,
                        x + 0.336,
                        z - 0.373,
                        z,
                        -t + 0.336,
                        -t - 0.336,
                    )
            return mesh, []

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

            if i == 2307296:
                dormer_row(mesh, self.site(i), d, z, 3, 0.881)
            if i in (2307299, 2307307, 2307313, 2307314):
                canopy(mesh, p, z - 0.947, "Zinc", 0.966)
            if i == 2307404:
                mechanical(mesh, [(1996, -581, 1.08), (2004, -588, 1.122)], z)
            if i == 2307434:
                canopy(mesh, p, z - 2.982, "DeepPine", 2.158, 6.02, 20.23)
                mechanical(mesh, [(1961, -640, 1.943), (1954, -645, 1.275)], z)
            if i == 2307356:
                j = h.Timber(mesh, p)
                j.box("Zinc", 0.099, p.w - 0.099, z - 0.216, z + 0.193, 0.256, -0.512)

        return mesh, panels


group = Stafford("IY", iypublic, PLANS, porches=PORCHES, protected=PROTECTED)
STRIPS = (
    2307216,
    2307223,
    2307235,
    2307241,
    2307252,
    2307255,
    2307259,
    2307266,
    2307270,
)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
