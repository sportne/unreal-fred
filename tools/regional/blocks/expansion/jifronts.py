"""Block JI in the western and northern residential expansion."""

from dataclasses import replace

from . import jipublic
from .civic import steps
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2315730: (3, 4, "Zinc")}
PLANS = {
    **secondary((2315713,), aligned=True),
    2315736: house(
        3,
        BUFF,
        "Tar",
        7,
        3,
        workshop=True,
        paint="DeepPine",
        shutters=False,
        cover=True,
        extra={1: (13, 6), 2: (6, None), 7: (3, 0)},
    ),
}


def field_stair(mesh, door):
    # The flight is observed, its bay and dimensions estimated. Match the
    # covered entrance datum, then descend to the sloping field 6.15 m out.
    landing, width, count, run, rise = 1.5, 2.12, 16, 0.31, 0.17
    steps(mesh, door, landing, width, count, tread=run, rise=rise)
    j = c.Joinery(mesh, door)
    top = door.depth + landing
    for x in (-width / 2 + 0.078, width / 2 - 0.078):
        # Continue the guards to the brickwork and support the long rails.
        for k in range(3, count - 1, 3):
            d = top + k * run
            z = -0.102 - k * rise
            j.box(
                "Ivory", x - 0.047, x + 0.047, z - 0.058, z + 0.928, d + 0.047, d - 0.047
            )
        j.box(
            "Ivory", x - 0.052, x + 0.052, -0.155, 0.824, door.depth + 0.096, door.depth - 0.013
        )
        for z in (0.35, 0.823):
            j.box(
                "Ivory", x - 0.054, x + 0.054, z - 0.035, z + 0.036,
                top - 0.028, door.depth - 0.012,
            )
        edge = h.plane(
            door.pt(x, 0, top)[:2], door.pt(x, 0, top + (count - 1) * run)[:2]
        )
        a = door.origin[2] + 0.35
        b = a - (count - 1) * rise
        h.Timber(mesh, edge).strip(
            "Ivory",
            ((0, a - 0.035), (edge.w, b - 0.035), (edge.w, b + 0.036), (0, a + 0.036)),
            0.054,
            -0.054,
        )


class Stafford(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if recipe is PLANS[2315736] and i == 1:
            bays, door = recipe.extra[i]
            recipe = replace(
                recipe, front=i, bays=bays, door=door, landing=2.2, cover=False
            )
        super().facade(mesh, panels, wall, i, recipe, base, level, cap)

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

            if i == 2315736:
                # The school's multi-pane frames are white, unlike the steel
                # workshop sash used to lay out the lights.
                mesh[c.LIB + "Ivory"].extend(mesh.pop(c.LIB + "Sash"))
                field_stair(mesh, next(p for p in panels if p.indices == (1, 6, 0)))
                # Close the narrow surveyed gap to the porch above the heads.
                porch = walls(self.site(2315730))[3]
                flashing = self.grade(porch, porch.w / 2) + 3.25
                back = walls(self.site(i))[7]
                h.Timber(mesh, back).box(
                    "Zinc", 0, back.w, flashing - 0.023, flashing + 0.074, 0.51, -0.012
                )
                for wall in walls(self.site(i)):
                    j = h.Timber(mesh, wall)
                    for floor in range(3):
                        t = z - 3.35 * floor
                        j.box("Ivory", 0, wall.w, t - 0.247, t + 0.083, 0.198, -0.016)
                mechanical(
                    mesh,
                    [
                        (331, 1063, 1.53),
                        (338, 1061, 1.267),
                        (344, 1058, 1.371),
                        (357, 1062, 0.851),
                    ],
                    z,
                )

        return mesh, panels


group = Stafford("JI", jipublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
