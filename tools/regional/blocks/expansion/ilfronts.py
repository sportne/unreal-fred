"""Block IL in the western and northern residential expansion."""

from . import ilpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2324411: (2, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2324384: house(1, CREAM, leaf_width=0.916, bays=1, align=0, stories=1),
    2324389: house(8, CREAM, bays=1, align=8, stories=1),
    2324410: Design(
        BUFF,
        2,
        4,
        9,
        (1, 6),
        "Tar",
        "Sash",
        extra={2: (3, 1), 6: (3, 1), 14: (9, None), 12: (3, None)},
        balconies=(14, 12),
        alternating=(14, 12),
    ),
    2324469: house(
        6,
        "Whitewash",
        align=15,
        fold=2,
        pitch=0.471,
        gable=5.731,
        extra={10: (5, 2)},
        balconies=(10,),
        alternating=(10,),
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

            if i == 2324410:
                cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), levels=False)
                j = h.Timber(mesh, p)
                j.box(
                    "Whitewash",
                    0.411,
                    p.w - 0.411,
                    z - 0.051,
                    z + 1.044,
                    -0.686,
                    -9.954,
                )
                j.box("Tar", 0.366, p.w - 0.366, z + 1.044, z + 1.167, -0.638, -10.011)
                mechanical(
                    mesh,
                    [
                        c.street(p.pt(t, 0, -4.919))[:2] + (0.936,)
                        for t in (3.13, 8.42, 13.84, 19.11, 24.49)
                    ],
                    z + 1.167,
                )
            if i in (2324410, 2324469):
                from dataclasses import replace

                from .ajfronts import balcony

                for q in panels:
                    if q.mat != "BalconyDoor":
                        continue
                    plane = replace(q, origin=q.pt(0, -0.263, q.depth))
                    j = h.Timber(mesh, plane)
                    balcony(j, 0, 0, "Ivory")
                    if i == 2324410:
                        for x in (-1.335, 1.335):
                            j.box(
                                "Ivory",
                                x - 0.069,
                                x + 0.069,
                                self.grade(plane, x, 1.16) - plane.origin[2] - 0.21,
                                3.186,
                                1.229,
                                1.091,
                            )
                        j.box("Ivory", -1.51, 1.51, 3.089, 3.274, 1.401, -0.025)
                        pts = [
                            plane.pt(x, 3.274, t)
                            for x, t in (
                                (-1.519, 1.408),
                                (1.519, 1.408),
                                (1.519, -0.028),
                                (-1.519, -0.028),
                            )
                        ]
                        for a, b in zip(pts, pts[1:] + pts[:1]):
                            c.add(mesh, c.SLATE, a, b, plane.pt(0, 3.958, 0.465))

        return mesh, panels


group = Stafford("IL", ilpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2324461, 2324466)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
