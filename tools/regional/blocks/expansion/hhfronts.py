"""Block HH in the western and northern residential expansion."""

from . import hhpublic
from .civic import pediment
from .districtfronts import District
from .fronts import BUFF, MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    2307462: Design(
        "Whitewash",
        1,
        2,
        1,
        0,
        "Zinc",
        "DeepPine",
        align=1,
        extra={1: (1, None)},
        closed=(0, 3),
        raise_eave=-0.334,
    ),
    2307469: Design(
        BUFF, 1, 9, 5, 2, c.LIB + "tan", align=9, extra={8: (3, 1)}, workshop=True
    ),
    2307470: Design("Whitewash", 1, 1, 1, None, "Zinc", align=0),
    2307472: Design(
        MIST, 1, 2, 4, 1, c.LIB + "pale", align=2, service_bays=((2, 2), (2, 3))
    ),
    2307474: Design(
        BUFF, 1, 1, 7, 3, "Membrane", "Sash", storefront=True, raise_eave=1.373
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2307472":
            from .decks import service_apron

            service_apron(mesh, panels, self.grade)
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
        if i == 2307462:
            canopy(mesh, p, z - 0.423, "DeepPine", 0.716)
        if i == 2307474:
            from dataclasses import replace

            canopy(mesh, p, z - 1.169, "DeepPine", 1.303)
            j = h.Timber(mesh, p)
            j.box("DeepPine", 0, p.w, z - 0.557, z + 0.35, 0.167, -0.253)
            for disp in (-6.64, 0, 6.64):
                pediment(
                    mesh,
                    replace(p, origin=p.pt(disp, 0, 0.248)),
                    z + 0.285,
                    4.212,
                    1.227,
                    1.925,
                )

        return mesh, panels


group = Stafford("HH", hhpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
