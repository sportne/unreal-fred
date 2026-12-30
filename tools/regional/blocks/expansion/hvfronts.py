"""Block HV in the western and northern residential expansion."""

from . import hvpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2317827: house(
        4,
        CREAM,
        align=4,
        fold="well",
        extra={0: (5, 2), 17: (3, 1)},
        faces={17: c.BRICK, 19: c.BRICK, 21: c.BRICK, 23: c.BRICK},
    ),
    2322278: house(1, "Whitewash", bays=5, align=1),
    2322287: house(3, "Whitewash", align=3, leaf_width=0.858),
    2324641: house(
        0,
        c.BRICK,
        align=0,
        bays=7,
        fold="hip",
        extra={10: (3, 1)},
        faces={2: CREAM, 4: CREAM},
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

            if i in (2317827, 2324641):
                edges = walls(self.site(i))
                for edge in (0, 17, 23) if i == 2317827 else (0, 10):
                    wall = edges[edge]
                    u, v, _ = c.street(wall.pt(wall.w * 0.23, 0, -2.17))
                    h.kit.stack(mesh, u, v, z - 0.16, z + 4.711, 1.066)
                if i == 2317827:
                    from .campusfronts import colonnade

                    colonnade(mesh, p, self.grade, 7.063, 2.326, 3.156)
            if i == 2322287:
                porch(mesh, p, 1.293, z - 3.922, 4, "Zinc", 0.418, ground=hvpublic)

        return mesh, panels


def preview_module(views):
    """Keep the full district for inventories and mixed routes."""
    if views and views <= {"HVChatham", "HVHedge", "HVEstate"}:
        return "hvchatham"
    if views and views <= {"HVCarter", "HVGordon", "HVAir"}:
        return "hvcarter"
    return "hvfronts"


def local_group(*owners):
    return Stafford("HV", hvpublic, {i: PLANS[i] for i in owners}, porches=PORCHES, protected=PROTECTED)


group = local_group(*PLANS)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
