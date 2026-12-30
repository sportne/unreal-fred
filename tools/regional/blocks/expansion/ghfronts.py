"""Block GH in the western and northern residential expansion."""

from . import ghpublic
from .districtfronts import (
    District,
    roof_lantern,
    secondary,
)
from .fronts import Design, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2307545,), aligned=True),
    2307544: Design(
        "RoseInfill",
        1,
        1,
        5,
        2,
        c.SLATE,
        align=1,
        fold="hip",
        extra={2: (3, None), 3: (5, None)},
        storefront=True,
    ),
    2307547: Design(
        "RoseInfill",
        1,
        1,
        3,
        None,
        c.SLATE,
        align=1,
        garage=True,
        extra={2: (3, 1), 3: (6, None)},
        pitch=0.455,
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
        if i in (2307544, 2307547):
            u, v, top = {
                2307544: (1583.52, -968.78, z + 1.734),
                2307547: (1573.665, -987.076, z + 1.91),
            }[i]
            roof_lantern(mesh, u, v, top, 0.439)
            # Project light lintels from the brick, following each individual
            # opening head on the sloped garage apron.
            for pane in panels:
                if pane.mat == "HouseDoor":
                    continue
                j = c.Joinery(mesh, pane)
                half = pane.w * 0.5 + 0.142
                j.box(
                    "Stone",
                    -half,
                    half,
                    pane.h + 0.018,
                    pane.h + 0.204,
                    pane.depth + 0.073,
                )

        return mesh, panels


group = Stafford("GH", ghpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
