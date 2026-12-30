"""Block AW by Jackson and Lafayette."""

from dataclasses import replace

from . import awpublic
from .civic import pediment
from .districtfronts import District, secondary
from .fronts import BUFF, CREAM, Design, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2316707: (3, 2, "Zinc"), 2316717: (3, 2, "Zinc")}
PLANS = {
    **secondary(()),
    2316704: Design(BUFF, 1, 0, 2, 0, "Zinc", align=1, pitch=0.324),
    2316720: Design(
        CREAM,
        2,
        7,
        3,
        1,
        "Zinc",
        align=3,
        pitch=0.534,
        faces={4: BUFF, 0: BUFF},
        extra={10: (5, 1), 3: (7, 3), 0: (2, None)},
        upper_only=(0,),
        raise_eave=1.146,
    ),
}


class Jackson(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if i == 0 and recipe.front == 7:
            # Raise the paired end windows clear of the smaller roof.
            level += 1.442
        super().facade(mesh, panels, wall, i, recipe, base, level, cap)

    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316720:
            street = walls(self.site(i))[3]
            for k in (1.5, 5.5):
                center = k * street.w / 7
                face = replace(street, origin=street.pt(center - 2.956, 0, 0), w=5.912)
                pediment(mesh, face, z - 0.039, 5.821, 2.433, 5.187, "Zinc", BUFF)
                j = h.Timber(mesh, face)
                for n in range(6):
                    height = z + 0.439 + n * 0.115
                    j.box(
                        "Sash",
                        2.433 + n * 0.034,
                        3.479 - n * 0.034,
                        height,
                        height + 0.077,
                        0.243,
                        0.178,
                    )
            for edge, rise in ((7, 1.782), (10, 1.168)):
                q = walls(self.site(i))[edge]
                pediment(
                    mesh,
                    q,
                    z - 0.083,
                    min(q.w - 0.063, 4.528),
                    rise,
                    4.673,
                    "Zinc",
                    BUFF,
                )

        return mesh, panels


group = Jackson("AW", awpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
