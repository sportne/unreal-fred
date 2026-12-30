"""Block AR along the western streets."""

from . import arpublic
from .civic import pediment
from .districtfronts import District, house, secondary
from .fronts import BLUE, CREAM, MIST, c, h
from .jfronts import rooflights
from .rfronts import YELLOW
from .vfronts import OLIVE
from .westfronts import dormers, walls

PROTECTED = (2312849, 2312904, 2312934, 2312936, 2312945)
PORCHES = {
    2312779: (0, 2, "Zinc"),
    2312879: (0, 5, "redroof"),
    2312913: (3, 2, "Zinc"),
    2312918: (3, 2, "Zinc"),
    2312927: (4, 2, "Zinc"),
    2312941: (2, 2, "Zinc"),
    2312953: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2312771,
            2312807,
            2312810,
            2312819,
            2312829,
            2312831,
            2312842,
            2312843,
            2312857,
            2312859,
            2312861,
            2312862,
            2312866,
            2312867,
            2312869,
            2312870,
            2312875,
            2312877,
            2312878,
            2312880,
            2312883,
            2312893,
            2312894,
            2312910,
            2312912,
            2312917,
            2312925,
            2312940,
            2312951,
            2312958,
        )
    ),
    2312770: house(0, c.BRICK, fold="hip", extra={3: (1, 0)}),
    2312787: house(0, CREAM, "Zinc", fold="hip"),
    2312788: house(3, CREAM, stories=1, door=None),
    2312797: house(0, MIST, fold="hip"),
    2312798: house(8, MIST, stories=1, door=None, fold="hip"),
    2312803: house(5, c.BRICK, bays=5, fold="hip"),
    2312809: house(3, CREAM, fold="hip", raise_eave=0.596),
    2312822: house(0, "Whitewash", "Zinc", bays=5, fold="hip", pitch=0.494),
    2312830: house(1, OLIVE, cross=True, pitch=0.641),
    2312837: house(5, "Whitewash", cross=True, pitch=0.692),
    2312839: house(1, CREAM, cross=True),
    2312846: house(9, BLUE, cross=True, pitch=0.623),
    2312847: house(3, "Whitewash", cross=True),
    2312851: house(0, CREAM, "pale", fold="hip"),
    2312886: house(6, "Whitewash", bays=1, cross=True),
    2312891: house(0, MIST, fold="hip", extra={18: (1, 0)}, pitch=0.558),
    2312911: house(3, YELLOW, pitch=0.514),
    2312916: house(7, OLIVE, cross=True),
    2312924: house(9, MIST, cross=True),
    2312939: house(6, CREAM, cross=True),
    2312947: house(9, MIST, cross=True),
    2312959: house(2, OLIVE, "redroof", cross=True),
    2312967: house(6, BLUE, cross=True, extra={7: (5, 2)}),
}


class Hawke(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312911:
            dormers(
                mesh,
                (506.8, 510.043),
                -459.881,
                z + 0.529,
                -1,
                0.704,
                0.989,
                0.359,
                3.235,
            )
        if i == 2312924:
            rooflights(mesh, key, self, 5, 1)
        if i == 2312837:
            pediment(mesh, p, z - 0.051, 7.344, 2.196, 0.42, c.SLATE, "Whitewash")
        if i == 2312891:
            h.kit.stack(mesh, 542.33, -456.113, z - 0.54, z + 3.717)
        if i == 2312967:
            wall = walls(self.site(i))[0]
            j = c.Joinery(mesh, wall)
            for x in (0.34, wall.w - 0.34):
                h.column(j, x, 1.01, z - 6.963, z - 0.437, 0.141)
            for level in (z - 3.587, z - 0.457):
                j.box("Ivory", 0, wall.w, level, level + 0.243, 1.15)
                j.box(
                    "sage", -0.061, wall.w + 0.061, level + 0.243, level + 0.379, 1.23
                )

        return mesh, panels


group = Hawke(
    "AR",
    arpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312770, 2312803, 2312846, 2312837),
)
POOL = (2312853, 2312860, 2312896, 2312902)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
