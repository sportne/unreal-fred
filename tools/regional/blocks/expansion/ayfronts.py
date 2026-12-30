"""Block AY by Jackson and Lafayette."""

from . import aypublic
from .districtfronts import District, cornice, secondary
from .fronts import CREAM, Design, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
    2311866: Design(
        CREAM,
        1,
        9,
        3,
        1,
        "Membrane",
        extra={2: (1, 0), 12: (7, 3)},
        ribbon=True,
        raise_eave=0.826,
    ),
}


class Jackson(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311866:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            mechanical(
                mesh,
                [
                    (607.3, 263.71, 1.419),
                    (601.21, 270.282, 1.468),
                    (605.291, 273.412, 1.196),
                ],
                z,
            )
            j = h.Timber(mesh, p)
            x = p.w / 2
            j.box("Ivory", x - 2.17, x + 2.17, z - 1.492, z - 1.169, 2.046)
            j.box("Sash", x - 2.215, x + 2.215, z - 1.169, z - 1.088, 2.105)

        return mesh, panels


group = Jackson("AY", aypublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
