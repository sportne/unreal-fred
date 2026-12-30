"""Block CE by Weedon and Littlepage."""

from . import cepublic
from .districtfronts import District, cornice, dormer_row, house, secondary, wing
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = (2311940, 2311960)
PORCHES = {
    2311173: (4, 2, "Zinc"),
    2311930: (3, 2, "Zinc"),
    2311925: (1, 4, "Zinc"),
    2311942: (1, 2, "Zinc"),
    2311964: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311184,
            2311936,
            2311939,
            2311943,
            2311948,
            2311952,
            2311953,
            2311957,
            2311958,
            2311963,
            2311966,
        )
    ),
    2311170: house(1, c.BRICK, align=1, fold="hip", extra={0: (5, 2)}),
    2311172: house(1, CREAM, align=1, cross=True, extra={3: (1, None)}),
    2311175: Design("Whitewash", 1, 0, 2, None, "Zinc", align=0, garage=True),
    2311177: house(3, MIST, align=3, cross=True, shutters=False, pitch=0.582),
    2311182: Design(CREAM, 1, 3, 2, None, "Zinc", align=3),
    2311192: Design(BUFF, 1, 5, 9, 4, "Zinc", align=5, garage=True, pitch=0.311),
    2311200: Design(c.BRICK, 2, 3, 5, 2, "Tar", "Sash", extra={0: (7, 3)}, ribbon=True),
    2311218: Design(c.BRICK, 2, 5, 5, None, "Membrane", extra={23: (1, 0)}),
    2311924: house(5, "Whitewash", align=5, cross=True, bays=5, shutters=False),
    2311928: house(3, CREAM, OLIVE, align=3, cross=True, shutters=False, pitch=0.591),
    2311933: house(1, c.BRICK, align=1, fold="hip"),
    2311941: house(8, CREAM, align=8, fold="hip"),
    2311954: house(1, MIST, align=1, cross=True, bays=2, extra={3: (1, None)}),
    2311969: Design(
        CREAM,
        1,
        11,
        9,
        4,
        "tan",
        "PortWine",
        align=11,
        pitch=0.547,
        workshop=True,
        raise_eave=0.653,
    ),
    2311970: Design(
        "InfillBrick",
        1,
        3,
        3,
        1,
        "Tar",
        "Sash",
        extra={2: (9, 4), 1: (5, 2)},
        workshop=True,
        raise_eave=1.636,
    ),
    2311971: Design(
        "Whitewash",
        1,
        7,
        3,
        1,
        "tan",
        "Sash",
        align=7,
        pitch=0.35,
        extra={4: (3, 1)},
        workshop=True,
        raise_eave=0.784,
    ),
}


class Marye(District):
    def build(self, key):
        if key != "VGIN:2311218":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311218:
            from dataclasses import replace

            parts = [wing(key, [4, 5, 6, 7, *range(21, 27)], d)]
            for indices, edge, end in (
                ([*range(5), *range(26, 32)], 26, 29),
                (list(range(7, 22)), 20, 17),
            ):
                profile = house(
                    edge,
                    c.BRICK,
                    align=edge,
                    pitch=0.448,
                    bays=7,
                    extra={end: (3, None)},
                    shutters=False,
                )
                shape, plan = wing(key, indices, profile)
                faces = {
                    i: "Whitewash"
                    for i, w in enumerate(walls(shape))
                    if c.street((*w.n, 0))[1] < -0.92
                }
                parts.append(
                    (shape, replace(plan, faces=faces, balconies=(plan.front,)))
                )
            mesh, panels = self.sections(self.site(i), parts)
            for shape, plan in parts[1:]:
                wall = walls(shape)[plan.front]
                z = self.grade(wall, wall.w / 2) + 3.35
                j = h.Timber(mesh, wall)
                j.box("Ivory", 0, wall.w, z - 0.131, z + 0.182, 1.703, -0.068)
                j.box("Ivory", 0, wall.w, z + 2.977, z + 3.225, 1.751, -0.068)
                j.box(
                    c.SLATE, -0.04, wall.w + 0.04, z + 3.225, z + 3.346, 1.821, -0.068
                )
                for k in range(8):
                    x = 0.21 + (wall.w - 0.42) * k / 7
                    foot = self.grade(wall, x, 1.464) - 0.107
                    for a, b in ((foot, z - 0.127), (z + 0.179, z + 2.983)):
                        h.column(j, x, 1.464, a, b, 0.152)
                j.box(
                    "Ivory", 0.169, wall.w - 0.169, z + 1.113, z + 1.193, 1.565, 1.449
                )
                for k in range(84):
                    x = 0.186 + (wall.w - 0.372) * k / 83
                    j.box(
                        "Ivory",
                        x - 0.026,
                        x + 0.026,
                        z + 0.172,
                        z + 1.119,
                        1.536,
                        1.476,
                    )
        if i in (2311177, 2311924, 2311928):
            depth, count, color, peak = {
                2311177: (1.746, 2, "Zinc", 0),
                2311924: (1.631, 6, c.SLATE, 0),
                2311928: (1.993, 2, OLIVE, 0.786),
            }[i]
            porch(mesh, p, depth, z - 3.968, count, color, peak=peak, ground=cepublic)
        if i == 2311969:
            dormer_row(mesh, self.site(i), d, z, 4, 1.083)
            porch(mesh, p, 2.371, z - 0.965, 10, "Whitewash", ground=cepublic)
        if i in (2311200, 2311970):
            cornice(
                mesh,
                self.site(i),
                d,
                z - 0.12 - d.floors * 3.35 - d.raise_eave,
                "Sash",
                False,
            )

        return mesh, panels


group = Marye(
    "CE",
    cepublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311170, 2311172, 2311941),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
