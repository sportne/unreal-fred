"""Block GU in the western and northern residential expansion."""

from . import gupublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import BLUE, CREAM, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2320535: Design(
        "Whitewash",
        1,
        27,
        12,
        (2, 6, 10),
        "Membrane",
        workshop=True,
        raise_eave=1.386,
        extra={
            1: (8, None),
            4: (3, 1),
            12: (4, 2),
            18: (7, None),
            24: (3, 1),
            28: (24, (3, 11, 19)),
        },
    ),
    2320552: Design(
        CREAM,
        1,
        11,
        3,
        1,
        BLUE,
        align=11,
        fold="well",
        pitch=0.603,
        # The lot-side threshold is higher than the Princess Anne door.
        raise_eave=0.418,
        workshop=True,
        extra={0: (3, 1), 2: (2, None), 15: (3, None)},
    ),
    2320598: Design("Whitewash", 1, 0, 3, 1, "Tar", storefront=True),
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
        if i == 2320535:
            from .districtfronts import arcade

            # The short diner-facing elevation turns into the 84 m parking
            # frontage. Keep both runs on the same head and column spacing.
            front = walls(self.site(i))[28]
            top = z - 0.864
            arcade(mesh, p, top, d.bays, self.grade)
            arcade(mesh, front, top, d.extra[28][0], self.grade)
            joint = h.Timber(mesh, p)
            joint.box(
                "Ivory",
                p.w - 0.052,
                p.w + 2.384,
                top - 0.36,
                top - 0.004,
                2.384,
                -0.052,
            )
            joint.box(
                "Flashing",
                p.w - 0.046,
                p.w + 2.415,
                top - 0.009,
                top + 0.109,
                2.415,
                -0.046,
            )
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            units = [
                (321.62, -1788.17, 1.882),
                (331.36, -1781.59, 1.342),
                (344.18, -1784.17, 1.574),
                (357.43, -1774.64, 1.935),
                (369.67, -1766.39, 1.428),
            ]
            mechanical(mesh, units, z)
        if i == 2320552:
            from .folded import FoldedRoof

            top = FoldedRoof(self.site(i), 0, d.fold, z, p.n, d.pitch)
            level = top.height(c.xyz(279.63, -1807.16, 0)[:2])
            j = h.Timber(mesh, c.east(279.63, -1807.16, level))
            j.box("Ivory", -4.51, 4.51, -0.185, 0.092, 2.698, -2.698)
            mechanical(mesh, [(279.54, -1806.23, 0.932)], level + 0.091)
            # Bring the folded metal skirt down over the window heads and
            # return it along the two shallow projecting bays.
            for edge, wall in enumerate(walls(self.site(i))):
                trim = h.Timber(mesh, wall)
                trim.box(BLUE, 0, wall.w, z - 0.568, z + 0.042, 0.243)
                trim.box("Aquamarine", 0, wall.w, z - 0.635, z - 0.557, 0.272)
                if edge in (0, 11):
                    x = wall.w / 2
                    trim.box(
                        "Aquamarine", x - 1.937, x + 1.937, z - 0.796, z - 0.563, 1.17
                    )
                    trim.box("Ivory", x - 1.887, x + 1.887, z - 0.835, z - 0.785, 1.122)
                    trim.box(BLUE, x - 1.937, x + 1.937, z - 0.564, z - 0.491, 1.19)

        return mesh, panels


group = Stafford("GU", gupublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
