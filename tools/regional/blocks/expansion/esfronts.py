"""Block ES near Germania."""

from . import espublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import Design, c
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
    2321984: Design(
        "Stone",
        1,
        0,
        3,
        1,
        "Tar",
        "Sash",
        workshop=True,
        raise_eave=1.031,
        extra={3: (3, 1), 8: (3, None)},
    ),
    2321989: Design(
        "Limewash",
        1,
        0,
        3,
        None,
        "Tar",
        "Sash",
        garage=True,
        leaf_width=0.899,
        raise_eave=1.392,
        extra={2: (3, None), 1: (3, 1)},
    ),
    2321995: Design(
        c.BRICK,
        1,
        0,
        7,
        2,
        "Tar",
        "Sash",
        workshop=True,
        leaf_width=0.92,
        raise_eave=1.041,
        extra={4: (4, 1), 5: (5, None), 6: (10, (3, 7))},
    ),
    2322001: house(6, "Whitewash", align=6, fold="hip", stories=1),
}


class Germania(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321984, 2321989, 2321995):
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), "Sash")
        if i == 2321995:
            canopy(mesh, p, z - 1.39, "Sash", 2.046)
            q = walls(self.site(i))[4]
            canopy(mesh, q, z - 1.39, "Sash", 1.761)

        return mesh, panels


group = Germania("ES", espublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
