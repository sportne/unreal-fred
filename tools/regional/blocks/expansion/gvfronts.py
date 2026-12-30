"""Block GV in the western and northern residential expansion."""

from . import gvpublic
from .districtfronts import (
    District,
    secondary,
    wing,
)
from .fronts import Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2322196: (1, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2322199: Design(
        c.BRICK,
        1,
        8,
        7,
        6,
        c.SLATE,
        align=8,
        extra={5: (3, 1), 14: (8, None), 16: (3, None)},
        tall_lights=(8, 14),
        raise_eave=1.321,
        pitch=0.412,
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
        if i == 2322199:
            a = wing(
                key,
                [*range(6, 11), 13, 14, 15],
                Design(
                    c.BRICK,
                    1,
                    8,
                    7,
                    6,
                    c.SLATE,
                    align=8,
                    extra={10: (0, None), 14: (8, None), 15: (0, None)},
                    # The hall windows rise to the eave on the two long
                    # faces (source edges 8 and 14, renumbered in this wing).
                    full_lights=tuple(
                        (edge, k) for edge, n in ((3, 6), (7, 8)) for k in range(n)
                    ),
                    raise_eave=1.321,
                    pitch=0.412,
                ),
            )
            b = wing(
                key,
                [*range(7), 15, 16],
                Design(
                    c.BRICK,
                    1,
                    5,
                    3,
                    1,
                    c.SLATE,
                    align=4,
                    extra={6: (0, None), 16: (3, None)},
                    raise_eave=1.241,
                    pitch=0.472,
                ),
            )
            # Give the small river-end projection its own lower gable. The
            # main ridge should stop at the end wall above the entrance.
            end = wing(
                key,
                [10, 11, 12, 13],
                Design(
                    c.BRICK,
                    1,
                    11,
                    1,
                    None,
                    c.SLATE,
                    align=10,
                    extra={13: (0, None)},
                    raise_eave=0.942,
                    pitch=0.412,
                ),
            )
            mesh, panels = self.sections(self.site(i), [a, b, end])
            x = p.w * 6.5 / 7
            canopy(mesh, p, z - 1.619, "Whitewash", 2.389, x - 1.549, x + 1.517)
            for dx in (-1.272, 1.272):
                j = h.Timber(mesh, p)
                ground = self.grade(p, x + dx, 0.918)
                j.box(
                    "Ivory",
                    x + dx - 0.04,
                    x + dx + 0.04,
                    ground + 0.898,
                    ground + 0.971,
                    2.49,
                    -0.011,
                )
                for t in (0.2, 2.31):
                    j.box(
                        "Ivory",
                        x + dx - 0.04,
                        x + dx + 0.04,
                        self.grade(p, x + dx, t) - 0.11,
                        ground + 0.949,
                        t + 0.04,
                        t - 0.04,
                    )

        return mesh, panels


group = Stafford("GV", gvpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
