"""Block GO in the western and northern residential expansion."""

from . import gopublic
from .districtfronts import (
    District,
    secondary,
)
from .fronts import Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2320334,), aligned=True),
    2320378: Design(
        c.BRICK,
        1,
        1,
        4,
        1,
        "Membrane",
        garage=True,
        raise_eave=1.838,
        extra={
            3: (4, 1),
            5: (2, None),
            7: (3, 1),
            9: (1, None),
            0: (8, None),
            12: (7, None),
            13: (13, None),
        },
        workshop=True,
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
        if i == 2320378:
            from dataclasses import replace

            a = walls(self.site(i))[13]
            j = h.Timber(mesh, replace(a, origin=a.pt(0.5 * a.w, z, -15.982)))
            j.box("Ivory", -24.313, 24.313, 2.824, 3.103, 4.477, -4.477)
            j.box("Flashing", -24.171, 24.171, -0.113, 0.276, 4.331, -4.331)
            for sign in (-1, 1):
                x = sign * 24.049
                j.box("Whitewash", x - 0.146, x + 0.146, 0.271, 2.838, 4.212, -4.212)
                for k in range(-10, 10):
                    x = 2.4 * k
                    j.box(
                        "Ivory",
                        x,
                        x + 0.119,
                        0.272,
                        2.831,
                        4.271 * sign + 0.094,
                        4.271 * sign - 0.094,
                    )
                    j.box(
                        "RetailGlass",
                        x + 0.119,
                        x + 2.4,
                        0.273,
                        2.828,
                        4.245 * sign + 0.028,
                        4.245 * sign - 0.028,
                    )

        return mesh, panels


group = Stafford("GO", gopublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
