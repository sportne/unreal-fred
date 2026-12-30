"""Block HA in the western and northern residential expansion."""

from . import hapublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2320604: (2, 2, "Zinc"), 2320619: (1, 2, "Zinc"), 2320624: (3, 2, "Zinc")}
PLANS = {
    **secondary((2320577, 2320581, 2322152), aligned=True),
    2320589: Design(
        "Whitewash",
        1,
        5,
        13,
        (3, 9),
        "Tar",
        workshop=True,
        raise_eave=1.323,
        extra={0: (4, 1), 4: (3, None), 6: (6, 1), 10: (8, None)},
    ),
    2320592: Design(
        "Whitewash",
        2,
        7,
        4,
        1,
        c.SLATE,
        align=7,
        pitch=0.52,
        service_bays=((7, 2), (7, 3)),
    ),
    2320593: Design(
        "Limewash", 1, 1, 3, 1, c.LIB + "pale", align=1, pitch=0.45, workshop=True
    ),
    2320602: house(3, MIST, align=3, extra={5: (1, None)}, pitch=0.539),
    2320606: Design(
        "Whitewash",
        1,
        0,
        6,
        2,
        c.LIB + "pale",
        align=0,
        fold=2,
        extra={1: (3, None), 2: (6, 2)},
        raise_eave=0.878,
        workshop=True,
    ),
    2320614: Design(
        CREAM, 2, 8, 4, 2, c.SLATE, align=8, pitch=0.461, service_bays=((8, 0), (8, 1))
    ),
    2320622: Design("Whitewash", 1, 0, 3, None, "Zinc", align=0, garage=True),
    2320625: house(5, "Whitewash", align=0, bays=1, extra={3: (2, None)}),
    2322156: house(
        8,
        c.BRICK,
        align=8,
        bays=5,
        fold="hip",
        extra={2: (4, None), 4: (3, None), 6: (3, None)},
    ),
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
        if i in (2320592, 2320602, 2320614):
            dormer_row(mesh, self.site(i), d, z, 2, 0.873)
        if i == 2320589:
            from .fronts import check_panel

            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            for k in range(18):
                x = p.w / 2 + (k - 9) * 1.62
                for a, b in [(-15.58, -12.15), (-11.88, -8.45)]:
                    check_panel(
                        self.site(i),
                        key,
                        [
                            p.pt(x + s, 0, t)
                            for s, t in [(0, a), (1.547, a), (1.547, b), (0, b)]
                        ],
                    )
                    h.Timber(mesh, p).box(
                        "Sash", x, x + 1.547, z + 0.017, z + 0.124, b, a
                    )
        if i == 2320606:
            canopy(mesh, walls(self.site(i))[1], z - 1.139, "DeepPine", 1.412)

        return mesh, panels


group = Stafford("HA", hapublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
