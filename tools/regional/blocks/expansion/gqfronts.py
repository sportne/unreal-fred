"""Block GQ in the western and northern residential expansion."""

from dataclasses import replace

from . import gqpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import BLUE, BUFF, MIST, Design, c, h
from .rfronts import YELLOW
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {
    2320425: (1, 4, "Zinc"),
    2322049: (0, 2, "redroof"),
    2322054: (0, 2, "redroof"),
}
PLANS = {
    **secondary((2320411, 2320420, 2320421, 2322040), aligned=True),
    2320410: house(1, MIST, align=1, stories=1),
    2320413: Design(
        "CoalBrick",
        1,
        1,
        4,
        3,
        "Tar",
        garage=True,
        ribbon=True,
        paint="Ivory",
        service_finish="Zinc",
        extra={0: (4, 2), 3: (4, None), 9: (4, None)},
    ),
    2320429: Design("Whitewash", 1, 2, 3, None, c.SLATE, garage=True, align=2),
    2320438: house(3, BLUE, align=0),
    2320443: house(11, MIST, align=0, stories=1, bays=1, extra={9: (1, None)}),
    2320461: Design(
        BUFF,
        1,
        8,
        5,
        4,
        "Tar",
        garage=True,
        extra={11: (4, 1), 3: (8, None), 7: (4, None)},
    ),
    2320474: Design("Limewash", 1, 1, 1, None, "Zinc", align=2, garage=True),
    2322046: house(2, YELLOW, align=2, bays=5, pitch=0.577, extra={0: (4, None)}),
}


class Stafford(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        # Side lights on the tan garage sit close to the adjoining warehouse
        # and the ochre house. The wider lights face out to the open court.
        if recipe.garage and recipe.front == 3 and i in (1, 6):
            recipe = replace(recipe, ribbon=False)
        return super().facade(mesh, panels, wall, i, recipe, base, level, cap)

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
        if i in (2322049, 2322054):
            edges = walls(self.site(i))
            front, _, back, _ = edges
            level = self.grade(front, front.w / 2) + 3.06
            # Carry the rusty metal edge of the open shelters down past
            # the pale soffit so it reads from Forbes, below the roof.
            for edge in edges:
                c.Joinery(mesh, edge).box(
                    "Oxide", 0, edge.w, level - 0.076, level + 0.205, 0.074
                )
            for x in (0.263, back.w - 0.263):
                h.column(
                    h.Timber(mesh, back),
                    x,
                    -0.22,
                    self.grade(back, x) - 0.143,
                    level + 0.066,
                    0.118,
                )
        if i == 2320461:
            a = wing(
                key,
                list(range(6, 13)),
                Design(
                    BUFF,
                    1,
                    8,
                    5,
                    4,
                    "Tar",
                    garage=True,
                    ribbon=True,
                    paint="navy",
                    service_finish="Flashing",
                    extra={6: (3, None), 7: (5, None), 11: (4, 1), 12: (0, None)},
                ),
            )
            b = wing(
                key,
                [*range(7), *range(12, 20)],
                Design(
                    "Whitewash",
                    1,
                    3,
                    8,
                    1,
                    c.SLATE,
                    align=0,
                    workshop=True,
                    paint="Sash",
                    extra={0: (7, 3), 18: (5, None), 19: (5, None), 6: (0, None)},
                ),
            )
            mesh, panels = self.sections(self.site(i), [a, b])
            canopy(mesh, p, z - 0.653, "navy", 1.271)
        if i == 2322046:
            dormer_row(mesh, self.site(i), d, z, 2, 0.836)

        return mesh, panels


group = Stafford("GQ", gqpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
