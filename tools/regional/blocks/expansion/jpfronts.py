"""Block JP in the western and northern residential expansion."""

from . import jppublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2320547: house(
        3, c.BRICK, "DeepPine", 5, 1, align=3, pitch=0.527, shutters=False, cover=True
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

            if i == 2320547:
                left = wing(key, [0, 1, 2, 3, 4, 5, 8, 9], d)
                mesh, panels = self.piece(*left)
                dormer_row(mesh, left[0], left[1], z, 3, 0.806)
                p = walls(self.site(i))[5]
                j = h.Timber(mesh, p)
                for x in (0.521, p.w - 0.521):
                    for t in (0.52, 4.028):
                        j.box(
                            "InfillBrick",
                            x - 0.248,
                            x + 0.248,
                            self.grade(p, x, -t) - 0.134,
                            z,
                            -t + 0.211,
                            -t - 0.211,
                        )
                j.box("DeepPine", 0, p.w + 0.057, z - 0.07, z + 0.417, 0.133, -4.571)
                j.box("Ivory", 0, p.w + 0.067, z - 0.096, z + 0.069, 0.147, -4.593)

        return mesh, panels


group = Stafford("JP", jppublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
