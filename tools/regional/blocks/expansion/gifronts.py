"""Block GI in the western and northern residential expansion."""

from . import gipublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    roof_lantern,
    secondary,
)
from .fronts import BUFF, MIST, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2307507: (0, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2307492: Design(
        "Whitewash",
        1,
        3,
        7,
        3,
        "Tar",
        workshop=True,
        extra={6: (2, 1), 4: (3, None), 7: (7, None)},
    ),
    2307494: Design(MIST, 1, 5, 4, 2, c.SLATE, align=5),
    2307496: Design(
        "Limewash", 1, 7, 5, 2, c.SLATE, align=7, extra={4: (2, None), 1: (4, None)}
    ),
    2307500: Design(
        BUFF, 1, 6, 7, 3, "Tar", storefront=True, extra={5: (5, 2), 7: (5, 2)}
    ),
    2307512: Design(
        c.BRICK, 1, 2, 3, 1, c.SLATE, align=2, pitch=0.791, extra={5: (3, None)}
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
        if i == 2307500:
            cornice(mesh, self.site(i), d, z - 3.79)
            mechanical(
                mesh,
                [
                    (1696.57, -862.88, 1.193),
                    (1700.7, -862.74, 1.12),
                    (1703.68, -857.27, 0.991),
                ],
                z,
            )
        if i == 2307512:
            dormer_row(mesh, self.site(i), d, z, 2, 0.712)
            u, v, _ = c.street(p.pt(4.7, 0, -3.2))
            roof_lantern(mesh, u, v, z + 2.507, 0.367)
            u, v, _ = c.street(p.pt(8.69, 0, -3.1))
            h.kit.stack(mesh, u, v, z - 0.219, z + 3.978, 0.917)

        return mesh, panels


group = Stafford("GI", gipublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
