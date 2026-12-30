"""Block EN near Bunker."""

from . import enpublic
from .districtfronts import (
    cornice,
    secondary,
)
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2321935, 2321939, 2321967)),
    2321942: Design(
        "Whitewash", 1, 2, 3, 1, "Membrane", storefront=True, raise_eave=0.529
    ),
    2321952: Design(
        BUFF,
        1,
        3,
        9,
        4,
        "Membrane",
        workshop=True,
        extra={2: (5, 2), 4: (7, 2)},
        raise_eave=1.539,
    ),
    2321954: Design(CREAM, 1, 2, 3, 1, c.SLATE, align=2, fold="hip"),
    2321964: Design(
        "Whitewash",
        1,
        24,
        5,
        2,
        "Tar",
        "PortWine",
        raise_eave=1.478,
        extra={
            0: (16, (6, 12)),
            11: (6, 2),
            23: (5, None),
            25: (8, None),
            29: (6, None),
        },
        workshop=True,
    ),
}


from .arcades import Dropoff


class Bunker(Dropoff):
    canopy = (2321964, 24, 32)

    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321964:
            edge = self.shelter(mesh, z - 0.326, 0.617, "Tar", "redroof")
            for w in walls(self.site(i)):
                if w.w > 0.55:
                    h.Timber(mesh, w).box(
                        "redroof", 0, w.w, z - 0.218, z + 0.126, 0.127, -0.119
                    )
            for idx in (25, 28):
                w = edge[idx]
                j = h.Timber(mesh, w)
                x = w.w / 2 if idx == 25 else 0.67 * w.w
                base = self.grade(w, x) - 0.749
                j.box(
                    "Whitewash", x - 0.262, x + 0.262, base, z - 0.423, -0.085, -0.604
                )
                j.box("PortWine", x - 0.293, x + 0.293, base, z - 3.932, -0.027, -0.627)
            mechanical(
                mesh,
                [
                    (314, -1465, 1.266),
                    (309, -1454, 1.31),
                    (302, -1435, 1.267),
                    (301, -1423, 1.237),
                    (272, -1416, 0.83),
                ],
                z,
            )
        if i == 2321952:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
            canopy(mesh, p, z - 1.636, "Zinc", 1.718, p.w / 2 - 3.116, p.w / 2 + 3.116)

        return mesh, panels


group = Bunker("EN", enpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
