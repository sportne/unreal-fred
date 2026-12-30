"""Block HS in the western and northern residential expansion."""

from dataclasses import replace

from . import hspublic
from .campusfronts import Campus, hall
from .civic import lantern
from .districtfronts import (
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .southfronts import parts
from .westfronts import walls

PROTECTED = (2320635,)
PORCHES = {
    2310171: (1, 2, "Zinc"),
    2310178: (0, 2, "Zinc"),
    2310187: (3, 6, "Zinc"),
    2310188: (0, 2, "Zinc"),
    2310207: (0, 4, "Zinc"),
    2310219: (0, 2, "Zinc"),
    2310222: (3, 4, "Zinc"),
    2310230: (1, 2, "Zinc"),
    2310308: (1, 4, "Zinc"),
    2310346: (3, 4, "Zinc"),
    2310351: (2, 4, "Zinc"),
    2310457: (0, 2, "Zinc"),
    2310472: (3, 6, "Zinc"),
    2310475: (5, 2, "Zinc"),
    2310697: (1, 4, "Zinc"),
    2310735: (4, 2, "Zinc"),
    2319894: (0, 4, "Zinc"),
    2319910: (1, 4, "Zinc"),
    2319956: (0, 2, "Zinc"),
    2319958: (1, 2, "Zinc"),
    2319964: (6, 2, "Zinc"),
    2319974: (6, 2, "Zinc"),
    2319995: (2, 4, "Zinc"),
    2320003: (2, 2, "Zinc"),
    2320634: (3, 2, "Zinc"),
    2320645: (5, 2, "Zinc"),
    2320646: (5, 2, "Zinc"),
    2320650: (0, 2, "Zinc"),
    2320656: (0, 2, "Zinc"),
    2320660: (2, 2, "Zinc"),
    2320678: (1, 2, "Zinc"),
    2320680: (1, 2, "Zinc"),
    2320694: (2, 2, "Zinc"),
    2320696: (3, 2, "Zinc"),
    2320700: (2, 2, "Zinc"),
    2320709: (2, 2, "Zinc"),
    2320712: (4, 2, "Zinc"),
    2320717: (2, 2, "Zinc"),
    2320713: (1, 2, "Zinc"),
    2320722: (3, 2, "Zinc"),
    2320791: (2, 2, "Zinc"),
    2320815: (2, 2, "Zinc"),
    2320824: (2, 2, "Zinc"),
    2320829: (1, 2, "Zinc"),
    2320852: (2, 2, "Zinc"),
}

PLANS = {
    **secondary(
        (
            2310159,
            2310209,
            2310223,
            2310224,
            2310226,
            2310260,
            2310304,
            2310396,
            2310427,
            2310437,
            2310462,
            2310464,
            2310509,
            2310870,
            2310871,
            2310895,
            2319899,
            2319902,
            2319961,
            2319982,
            2319986,
            2319992,
            2320639,
            2320649,
            2320654,
            2320655,
            2320675,
            2320676,
            2320679,
            2320684,
            2320687,
            2320689,
            2320697,
            2320698,
            2320719,
            2320738,
            2320740,
            2320744,
            2320746,
            2320749,
            2320752,
            2320754,
            2320761,
            2320764,
            2320771,
            2320779,
            2320806,
            2320807,
        ),
        aligned=True,
    ),
    2310158: hall(5, 5, 3, 2, c.SLATE, extra={15: (5, 2)}),
    2310177: hall(2, 3, 2, 1, c.SLATE),
    2310190: hall(5, 5, 4, 2, c.SLATE, extra={13: (5, 2)}),
    2310195: hall(10, 7, 3, 3, c.SLATE, extra={2: (5, 2)}),
    2310215: hall(3, 3, 3, 1, c.SLATE, extra={13: (5, 2)}),
    2310221: hall(0, 1, 2, 0, c.SLATE),
    2310225: hall(0, 1, 3, None, c.SLATE),
    2310234: hall(0, 3, 1, None, "Tar", closed=(1, 2)),
    2310235: hall(1, 3, 2, 1, c.SLATE),
    2310238: hall(8, 3, 3, 1, c.SLATE, extra={15: (5, 2)}),
    2310266: hall(5, 3, 2, 1, c.SLATE),
    2310270: hall(5, 3, 2, 1, c.SLATE),
    2310325: hall(
        32, 7, 4, 3, "Membrane", extra={5: (5, None), 18: (5, None), 57: (5, 2)}
    ),
    2310349: hall(14, 5, 3, 2, "Tar", extra={27: (5, 2), 39: (5, 2)}, raise_eave=1.923),
    2310364: hall(3, 3, 2, 1, c.SLATE),
    2310373: hall(22, 9, 3, 4, c.SLATE, extra={0: (7, 3), 18: (7, 3)}),
    2310433: hall(3, 5, 4, 2, c.SLATE, extra={25: (3, 1)}),
    2310461: hall(
        21, 5, 4, None, c.SLATE, extra={4: (5, None), 34: (5, 2)}, raise_eave=1.216
    ),
    2310474: hall(
        0, 9, 4, 4, c.SLATE, extra={3: (7, 3), 17: (7, 3)}, fold=1, pitch=0.269
    ),
    2310514: hall(11, 5, 3, 2, "Tar", extra={16: (9, 4)}),
    2310593: hall(2, 5, 3, 2, c.SLATE, extra={8: (5, 2)}),
    2310597: hall(27, 5, 2, 2, "Tar", extra={0: (5, 2), 47: (5, 2)}, ribbon=True),
    2310643: hall(5, 3, 1, 1, c.SLATE),
    2310659: hall(0, 5, 3, 2, c.SLATE, extra={16: (9, 4)}),
    2310699: hall(2, 9, 2, 4, "Membrane", extra={25: (7, 3)}, ribbon=True),
    2310702: None,
    2310751: hall(7, 5, 3, 2, c.SLATE, extra={12: (7, 3)}),
    2310788: hall(0, 15, 3, 7, c.SLATE, extra={8: (5, 2)}),
    2310798: hall(2, 5, 3, 2, "Tar", extra={13: (5, 2), 42: (7, 3), 69: (5, 2)}),
    2319979: None,
    2310846: None,
    2310847: hall(0, 7, 4, 3, c.SLATE, extra={20: (5, None)}),
    2310855: hall(0, 11, 4, 5, "Tar", extra={7: (5, 2)}),
    2310888: hall(2, 11, 4, None, c.SLATE, extra={16: (5, 2)}),
    2310902: hall(0, 5, 4, 2, "Membrane"),
    2311186: hall(1, 7, 3, 3, "Tar", extra={6: (5, 2)}),
    2311266: hall(2, 7, 3, 3, c.SLATE, extra={17: (3, 1)}),
    2319919: hall(0, 3, 2, None, "Membrane"),
    2319935: hall(
        11,
        7,
        3,
        3,
        c.SLATE,
        extra={28: (7, 3), 33: (5, 2)},
        raise_eave=1.432,
        ribbon=True,
    ),
    2319937: hall(13, 9, 3, 4, "Tar", extra={5: (5, 2), 27: (9, 4)}, raise_eave=1.124),
    2319955: None,
    2319960: Design(BUFF, 1, 1, 3, None, "Tar"),
    2319962: house(3, CREAM, bays=5, door=3, align=11, stories=1),
    2319963: house(0, c.BRICK, align=0, stories=1),
    2319968: Design(
        CREAM,
        2,
        0,
        3,
        None,
        c.SLATE,
        align=0,
        fold="hip",
        pitch=0.56,
        extra={2: (3, 1)},
    ),
    2319972: house(6, c.BRICK, align=7, stories=1),
    2319981: Design(
        CREAM, 2, 63, 7, 3, c.SLATE, align=63, fold="hip", extra={4: (3, 1)}
    ),
    2319989: house(4, "Whitewash", align=5, fold="hip"),
    2319996: house(4, MIST, align=6),
    2320008: house(2, "Whitewash", align=2, bays=5),
    2320136: hall(
        57,
        1,
        2,
        0,
        "Membrane",
        extra={2: (11, 5), 19: (5, 2), 31: (7, 3), 49: (5, 2), 71: (3, 1), 77: (13, 6)},
        raise_eave=1.119,
        ribbon=True,
    ),
    2320138: Design(BUFF, 1, 0, 3, None, "Membrane"),
    2320146: Design(BUFF, 1, 0, 3, None, "Tar"),
    2320152: Design(BUFF, 1, 1, 3, None, "Tar"),
    2320633: house(1, CREAM, align=1, stories=1),
    2320638: house(3, c.BRICK, align=4, stories=1),
    2320641: house(1, CREAM, align=1, stories=1),
    2320642: house(3, CREAM, align=2, stories=1),
    2320644: house(1, MIST, align=0, stories=1),
    2320648: Design("Whitewash", 1, 1, 5, None, c.SLATE, align=1),
    2320651: house(3, BUFF, align=2, stories=1),
    2320652: house(1, "Whitewash", align=0, stories=1),
    2320659: house(2, c.BRICK, align=1, fold="hip"),
    2320682: house(2, "Whitewash", align=2, stories=1),
    2320686: house(3, CREAM, bays=1, align=4, stories=1),
    2320691: house(2, c.BRICK, bays=1, align=1, stories=1),
    2320692: house(1, MIST, bays=1, align=2, stories=1),
    2320699: house(2, CREAM, bays=1, align=1, stories=1),
    2320705: house(4, BUFF, bays=1, align=5, stories=1),
    2320710: house(5, "Whitewash", bays=1, align=1, stories=1),
    2320716: house(2, c.BRICK, align=1, stories=1, bays=1),
    2320724: house(5, MIST, align=4, stories=1),
    2320735: house(3, BUFF, align=4, stories=1, bays=1),
    2320741: house(3, CREAM, align=2, stories=1, bays=1),
    2320767: house(1, "Whitewash", align=5, stories=1, bays=1),
    2320770: house(3, MIST, align=0, stories=1, bays=1),
    2320783: house(2, c.BRICK, align=1, stories=1, bays=1),
    2320787: house(1, CREAM, align=0, stories=1),
    2320790: house(4, BUFF, align=5, stories=1, bays=1),
    2320796: Design(CREAM, 1, 1, 3, None, "Zinc", align=1),
    2320809: house(1, "Whitewash", align=0, stories=1),
    2320814: house(2, MIST, align=1, bays=1, stories=1),
    2320822: house(2, c.BRICK, align=1, bays=1, stories=1),
    2320848: house(4, CREAM, align=5, bays=1, stories=1),
}

# Keep the three C314 roof steps. The arched lights along the low hall
# and narrow upper windows on the end blocks are estimates through trees.
WINGS = {
    2310237: (
        hall(
            11, 3, 4, 1, "Tar", closed=(2, 7, 9),
            extra={5: (3, None), 6: (5, None), 8: (3, None), 10: (5, None)},
            upper_only=(0, 4, 5, 8),
        ),
        hall(
            1, 7, 3, None, "Tar", closed=(0, 2), extra={3: (7, None)},
            upper_only=(1, 3), round_heads=(1, 3), tall_lights=(1, 3),
        ),
        hall(
            0, 7, 4, 3, "Tar", closed=(1, 2, 3),
            tall_lights=(0,),
        ),
    ),
}


class LowerCampus(Campus):
    def obstacles(self):
        # These two eave polygons are covered walks with open sides.
        return h.sh.STRtree(
            [self.site(i) for i in self.plans if i not in self.attached]
            + [shape for i in self.wings for shape in parts(i)]
            + list(self.retained)
        )

    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if recipe is PLANS[2310699] and i in (0, 2):
            # Keep the upper sills above the roof of the straight arcade.
            # The door leaf still uses the grade at its own threshold.
            level += 0.208
        if recipe is PLANS[2310847] and 4 <= i <= 20:
            # The arcade follows a terrace six metres below the principal
            # entrance. Fit the lower bays to grade under the gallery roof.
            lower = hall(11, 3, 1, 1, "Tar", extra={6: (3, None), 16: (2, None)})
            ground = self.grade(wall, wall.w / 2)
            lights = []
            super().facade(mesh, lights, wall, i, lower, base, ground, level)
            panels.extend(replace(q, indices=(*q.indices[:2], -1)) for q in lights)
            base = level
        super().facade(mesh, panels, wall, i, recipe, base, level, cap)

    def build(self, key):
        if key in ("VGIN:2310699", "VGIN:2310847"):
            mesh, panels = super().build(key)
            target = (2, 4, 0) if key == "VGIN:2310699" else (11, 1, -1)
            door = next(p for p in panels if p.indices == target and p.mat == "HouseDoor")
            trim = h.Timber(mesh, door)
            for x in (-1, 1):
                center = x * (door.w / 2 + 0.062)
                trim.box(
                    "Ivory",
                    center - 0.067,
                    center + 0.067,
                    0.018,
                    door.h + 0.041,
                    door.depth + 0.089,
                    door.depth - 0.016,
                )
            return mesh, panels
        if key != "VGIN:2310237":
            return super().build(key)
        # This owner lives in the C314 publication, outside Campus.site().
        shapes = parts(2310237)
        designs = []
        for shape, d, z in zip(shapes, WINGS[2310237], (59.8, 57.1, 61.6), strict=True):
            p = walls(shape)[d.front]
            rise = z - self.grade(p, p.w / 2) - d.floors * 3.35 - 0.12
            designs.append((shape, replace(d, raise_eave=rise)))
        mesh, panels = self.sections(h.sh.union_all(shapes), designs)
        for shape, d in designs:
            p = walls(shape)[d.front]
            cornice(mesh, shape, d, self.grade(p, p.w / 2), levels=False)

        # A capped brick parapet and two low, square stairheads.
        for p in walls(shapes[0]):
            j = h.Timber(mesh, p)
            j.box(c.BRICK, 0, p.w, 59.76, 60.28, 0.005, -0.328)
            j.box("Ivory", -0.045, p.w + 0.045, 60.26, 60.44, 0.112, -0.417)
        for u, v in ((1259.3, -294.1), (1257.8, -258.3)):
            lantern(mesh, u, v, 59.8, 2.72, 1.84, 1.21, c.BRICK, "Tar", 4, False)

        # Long low monitor inside the lower roof, parallel to the return.
        p = walls(shapes[1])[3]
        j = h.Timber(mesh, p)
        j.box("Zinc", 3.92, p.w - 3.92, 57.04, 58.06, -2.83, -6.16)
        j.box("Ivory", 3.78, p.w - 3.78, 58.04, 58.27, -2.69, -6.30)
        return mesh, panels


group = LowerCampus(
    "HS", hspublic, PLANS, wings=WINGS, porches=PORCHES, protected=PROTECTED
)
POOL = (2319977, 2319973, 2319970, 2319976, 2320643, 2310828)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
