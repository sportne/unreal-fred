"""Block BU north of Amelia."""

from . import bupublic
from .districtfronts import District, dormer_row, house, secondary, wing
from .fronts import CREAM, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2321570: (1, 4, "Zinc"), 2321588: (3, 2, "Zinc"), 2321601: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2321499,
            2321502,
            2321503,
            2321529,
            2321547,
            2321552,
            2321557,
            2321566,
            2321567,
            2321578,
            2321585,
        )
    ),
    2321496: house(3, "Whitewash", bays=2, align=3, cross=True),
    2321497: house(1, c.BRICK, align=1, cross=True, extra={0: (5, 2)}),
    2321508: house(3, "Whitewash", align=3, fold="hip"),
    2321516: house(5, "Whitewash", align=5, door=None, stories=1),
    2321521: Design("Whitewash", 1, 7, 3, None, "Zinc", align=7),
    2321523: house(
        1,
        "Whitewash",
        align=1,
        stories=1,
        cross=True,
        bays=1,
        paint="Mahogany",
        cover=True,
        extra={2: (1, None)},
    ),
    2321534: house(0, c.BRICK, align=0, stories=1, pitch=0.563, raise_eave=0.264),
    2321546: house(0, c.BRICK, align=0, stories=1, pitch=0.579, raise_eave=0.212),
    2321561: house(0, c.BRICK, align=0, stories=1, pitch=0.543, raise_eave=0.226),
    2321576: house(0, "Whitewash", align=0, stories=1, pitch=0.538, raise_eave=0.236),
    2321587: house(
        0, c.BRICK, align=0, stories=1, pitch=0.682, raise_eave=0.288, extra={3: (3, 1)}
    ),
    2321595: house(5, CREAM, align=5, cross=True),
    2321610: Design(
        "Whitewash",
        1,
        17,
        5,
        2,
        "Membrane",
        ribbon=True,
        extra={14: (7, 3), 19: (2, None), 15: (2, None), 0: (5, 2)},
        raise_eave=1.323,
    ),
}


class Canal(District):
    def build(self, key):
        if key != "VGIN:2321610":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321534, 2321546, 2321561, 2321576, 2321587):
            dormer_row(mesh, self.site(i), d, z, 2, 0.926)
            u, v, _ = c.street(p.pt(p.w - 0.862, 0, -4.363))
            h.kit.stack(mesh, u, v, z - 0.361, z + 4.42, 0.897)
        if i == 2321610:
            hall = Design(
                "Whitewash",
                2,
                7,
                5,
                2,
                c.SLATE,
                align=7,
                cross=True,
                pitch=0.374,
                extra={6: (7, 3), 12: (5, 2)},
            )
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, [*range(7), *range(13, 20)], d),
                    wing(key, list(range(6, 14)), hall),
                ),
            )
            h.kit.stack(mesh, 239.667, -673.552, z - 0.553, z + 9.471, 1.632)

        return mesh, panels


group = Canal(
    "BU",
    bupublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321497, 2321508, 2321534, 2321546, 2321561, 2321576, 2321587, 2321595),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
