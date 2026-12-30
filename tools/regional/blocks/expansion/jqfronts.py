"""Block JQ in the western and northern residential expansion."""

from . import jqpublic
from .districtfronts import (
    District,
    house,
    roof_lantern,
    secondary,
)
from .fronts import Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2322073: (0, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2322066: Design("Ivory", 1, 0, 0, None),
    2322076: house(0, "Limewash", c.SLATE, 5, 1, align=0, fold="hip"),
}


from collections import defaultdict

from .decks import concrete_floor
from .folded import FoldedRoof


def pavilion(site, grade, hip=True):
    mesh = defaultdict(list)
    concrete_floor(mesh, site, grade)
    w = walls(site)
    z = max(grade.surface(p.pt(0, 0, 0)[:2])[0] for p in w) + 2.946
    covering = FoldedRoof(site, 0, "hip" if hip else 1, z, w[0].n, 0.357)
    covering.mesh(mesh, c.SLATE)
    for i, p in enumerate(w):
        j = h.Timber(mesh, p)
        j.box("Sash", 0, p.w, z - 0.203, z + 0.018, 0.068, -0.187)
        if i not in (0, 2):
            continue
        count = round(p.w / 3.48) + 1
        for k in range(count):
            x = 0.264 + k * (p.w - 0.528) / (count - 1)
            ground = grade.surface(p.pt(x, 0, -0.261)[:2])[0]
            j.box(
                "Stone",
                x - 0.19,
                x + 0.19,
                ground - 0.132,
                ground + 0.297,
                -0.079,
                -0.446,
            )
            j.box("Flashing", x - 0.129, x + 0.129, ground + 0.288, z, -0.129, -0.392)
    return mesh, []


class Stafford(District):
    def build(self, key):
        if key == "VGIN:2322066":
            combined = (
                self.site(2322066).union(self.site(2322067)).minimum_rotated_rectangle
            )
            return pavilion(combined, jqpublic, False)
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

            if i == 2322076:
                roof_lantern(mesh, -20.07, -1627.1, z + 2.295, 0.521)

        return mesh, panels


group = Stafford("JQ", jqpublic, PLANS, porches=PORCHES, protected=PROTECTED)
REGIONAL = group.ids + (2322067,)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
