"""Block HZ in the western and northern residential expansion."""

from . import hzpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BLUE, CREAM, MIST, PAINT, Design, c, h
from .westfronts import canopy, walls

PROTECTED = (2315774, 2315780)
PORCHES = {
    2315753: (2, 2, "Zinc"),
    2315766: (2, 2, "Zinc"),
    2315811: (3, 4, "Zinc"),
    2315819: (3, 4, "Zinc"),
    2315820: (0, 2, "Zinc"),
    2315822: (3, 2, "Zinc"),
    2315825: (3, 2, "Zinc"),
    2315829: (3, 2, "Zinc"),
    2315831: (1, 2, "Zinc"),
    2316173: (1, 2, "Zinc"),
    2316174: (1, 2, "Zinc"),
    2316175: (1, 2, "Zinc"),
    2316178: (1, 2, "Zinc"),
}
PLANS = {
    **secondary((2315759, 2315771, 2315773, 2315796), aligned=True),
    2315752: house(0, CREAM, PAINT + "SoAsh_03f2c62ad6868ce5", align=0, balconies=(0,)),
    2315761: house(0, "Whitewash", align=1, balconies=(0,)),
    2315765: house(0, CREAM, PAINT + "SoAsh_03f2c62ad6868ce5", bays=1, align=1),
    2315798: house(11, c.BRICK, align=11),
    2315802: house(11, MIST, align=8),
    2315810: house(5, CREAM, align=1),
    2315814: Design(
        CREAM,
        4,
        22,
        3,
        1,
        "tan",
        "Sash",
        align=22,
        fold="well",
        extra={0: (5, 2), 23: (9, 3)},
        balconies=(0,),
        alternating=(0,),
    ),
    2315817: house(7, c.BRICK, PAINT + "ReBrown_2bd4802a05e398c3", align=7, stories=1),
    2315828: house(3, "Whitewash", align=3, bays=5),
    2315835: house(2, "Whitewash", "Membrane", stories=3),
    2316176: house(3, CREAM, align=2),
    2316187: house(5, "Whitewash", "Membrane", bays=7, stories=3),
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

            from .ajfronts import balcony

            edges = walls(self.site(i))
            for q in panels:
                if q.mat == "BalconyDoor":
                    w = edges[q.indices[0]]
                    x = (
                        (q.indices[1] + 0.5)
                        * w.w
                        / (
                            d.bays
                            if d.front == q.indices[0]
                            else d.extra[q.indices[0]][0]
                        )
                    )
                    balcony(h.Timber(mesh, w), x, q.origin[2] - 0.263, "Ivory")
                    if i in (2315752, 2315761):
                        j = h.Timber(mesh, w)
                        for dx in (-1.247, 1.247):
                            top = q.origin[2] + 2.663
                            j.box(
                                "Ivory",
                                x + dx - 0.08,
                                x + dx + 0.08,
                                self.grade(w, x + dx, 1.18) - 0.159,
                                top,
                                1.278,
                                1.118,
                            )
                        canopy(
                            mesh, w, top - 0.073, "Zinc", 1.322, x - 1.409, x + 1.409
                        )
            if i == 2315814:
                from .campusfronts import vents
                from .folded import FoldedRoof

                rim = FoldedRoof(self.site(i), 0, d.fold, z, p.n, d.pitch)
                cap = rim.caps[0]
                vents(mesh, cap, rim.height(cap.representative_point().coords[0]), 6)
                canopy(mesh, p, z - 10.617, BLUE, 1.157, 1.18, p.w - 1.18)

        return mesh, panels


group = Stafford(
    "HZ",
    hzpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    north_setbacks={2316176: (958, 0.415)},
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
