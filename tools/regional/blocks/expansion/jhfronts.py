"""Block JH in the western and northern residential expansion."""

from . import jhpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2324552: (4, 3, "Zinc"), 2324563: (2, 3, "Zinc")}
PLANS = {
    **secondary((2324544, 2324548), aligned=True),
    2324562: house(0, c.BRICK, c.SLATE, 7, 2, align=0, pitch=0.615, cover=True),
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

            if i == 2324562:
                main = wing(key, [0, 1, 5, 6, 7, 8, 9], d)
                side = wing(
                    key,
                    [1, 2, 3, 4, 5],
                    Design(c.BRICK, 1, 2, 2, None, c.SLATE, align=2),
                )
                mesh, panels = self.sections(self.site(i), (main, side))
                dormer_row(mesh, main[0], main[1], z, 5, 1.062)
                for x in (0.59, p.w - 0.911):
                    u, v, _ = c.street(p.pt(x, 0, -4.382))
                    h.kit.stack(mesh, u, v, z - 1.11, z + 4.76)

        return mesh, panels


group = Stafford("JH", jhpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
