"""Block AT along the western streets."""

from . import atpublic
from .districtfronts import District, dormer_row, house, pavilion, secondary, wing
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .rfronts import YELLOW
from .westfronts import mechanical, walls

PROTECTED = (2316826, 2316882, 2316932)
PORCHES = {2316796: (1, 2, "Zinc"), 2317032: (4, 5, "Zinc"), 2317058: (0, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2316801,
            2316832,
            2316838,
            2316851,
            2316856,
            2316858,
            2316859,
            2316860,
            2316861,
            2316863,
            2316864,
            2316880,
            2316888,
            2316903,
            2316914,
            2316918,
            2316936,
            2316986,
            2317007,
            2317018,
            2317033,
            2317035,
        )
    ),
    2316811: house(1, "Ivory", "Zinc", stories=1, align=0, cross=False, door=None),
    2316835: house(5, "Whitewash", "Zinc", align=6, pitch=0.302, extra={9: (4, 2)}),
    2316839: house(
        4,
        CREAM,
        "Zinc",
        align=4,
        pitch=0.253,
        door=None,
        extra={13: (5, 2), 22: (3, 1)},
    ),
    2316855: house(7, YELLOW, "Zinc", bays=5, align=7),
    2316877: house(1, "Whitewash", stories=1, bays=5, align=1),
    2316908: house(1, "Whitewash", bays=5, align=1),
    2316915: house(1, CREAM, stories=1, align=0, cross=False),
    2316921: house(1, "Whitewash", "Zinc", stories=1, align=2, door=None),
    2316967: Design("Whitewash", 1, 43, 12, 6, "Membrane"),
    2316972: house(1, "Whitewash", "Zinc", cross=True, align=1, landing=0.142),
    2316976: house(0, BUFF, stories=1, door=None, fold="hip", align=0),
    2316996: house(
        3, "Ivory", "pale", stories=1, bays=1, fold="hip", align=3, landing=0.142
    ),
    2316997: Design("Whitewash", 1, 2, 5, 2, "Zinc", garage=True, align=2),
    2317002: house(
        7,
        c.BRICK,
        bays=11,
        stories=3,
        align=7,
        pitch=0.411,
        extra={8: (7, 3), 6: (7, 3)},
        raise_eave=1.061,
    ),
    2317005: Design("Ivory", 1, 0, 0, None, "pale"),
    2317029: house(10, BLUE, fold="hip", align=10),
    2317034: house(0, "Whitewash", "Tar", stories=1, door=None, bays=2),
    2317047: house(2, "Whitewash", cross=True, align=2),
    2317062: house(0, "Whitewash", bays=5, align=0, pitch=0.676, raise_eave=0.838),
    2317094: house(13, c.BRICK, cross=True, align=13, pitch=0.381, extra={16: (3, 1)}),
}


class Hawke(District):
    def build(self, key):
        i = int(key[5:])
        if i == 2317005:
            return pavilion(self.site(i), atpublic)
        if i not in (2316967, 2317062, 2317094):
            mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316972, 2316996):
            # One stone tread bridges the crossfall at the two narrow doors.
            door = next(p for p in panels if p.mat == "HouseDoor")
            j = c.Joinery(mesh, door)
            j.box(
                "Stone",
                -0.735,
                0.735,
                -0.621,
                -0.102,
                door.depth + 0.468,
                door.depth - 0.011,
            )
        if i == 2317002:
            dormer_row(mesh, self.site(i), d, z, 8, 1.239)
            for wall in walls(self.site(i)):
                j = h.Timber(mesh, wall)
                j.box("Ivory", 0, wall.w, z - 7.938, z - 7.741, 0.173, -0.043)
        if i == 2317062:
            a, main = wing(key, [0, 1, 2, 5, 6, 7], d)
            b, south = wing(
                key,
                [2, 3, 4, 5],
                house(
                    2, "Whitewash", stories=1, bays=5, align=2, pitch=0.464, door=None
                ),
            )
            mesh, panels = self.sections(self.site(i), ((a, main), (b, south)))
            dormer_row(mesh, a, main, z, 5)
            porch(mesh, p, 2.258, z - 4.164, 6, c.SLATE, ground=atpublic)
            for x in (1.121, p.w - 1.121):
                u, v, _ = c.street(p.pt(x, 0, -5.52))
                h.kit.stack(mesh, u, v, z + 1.993, z + 5.297, 0.971)
        if i == 2317094:
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, list(range(7, 24)) + list(range(5)), d),
                    wing(
                        key,
                        [4, 5, 6, 7],
                        house(6, BUFF, align=6, pitch=0.589, stories=1, bays=5),
                    ),
                ),
            )
        if i == 2316967:
            # Extend the courtyard eave to the skew flat wing. Joining corner
            # 54 directly to 39 cuts diagonally across both workshop ridges.
            pts = h.outline(key)
            fraction = (pts[54][1] - pts[39][1]) / (pts[81][1] - pts[39][1])
            joint = (
                h.sh.LineString([pts[39], pts[81]])
                .interpolate(fraction, normalized=True)
                .coords[0]
            )
            parts = (
                wing(
                    key,
                    list(range(3, 37)),
                    Design(
                        CREAM,
                        1,
                        13,
                        2,
                        1,
                        "Zinc",
                        raise_eave=2.379,
                        align=9,
                        fold=4,
                        cross=True,
                        pitch=0.412,
                        extra={9: (3, 1), 17: (3, 1), 35: (9, 4)},
                    ),
                ),
                wing(
                    key,
                    [2, 3, 36, 37],
                    Design("Whitewash", 1, 2, 3, None, "Membrane", raise_eave=0.364),
                ),
                wing(
                    key,
                    list(range(81, 92)) + [0, 1, 2, 37, 38, 39],
                    Design(
                        "Whitewash",
                        2,
                        91,
                        14,
                        (3, 10),
                        "Membrane",
                        extra={0: (10, 4), 1: (7, 2), 87: (5, 2)},
                    ),
                ),
                (
                    h.sh.Polygon([*pts[39:55], joint]),
                    Design(
                        MIST,
                        1,
                        43 - 39,
                        13,
                        None,
                        "Zinc",
                        align=43 - 39,
                        pitch=0.244,
                        raise_eave=0.856,
                    ),
                ),
                (
                    h.sh.Polygon([joint, *pts[54:82]]),
                    Design(
                        CREAM,
                        1,
                        72 - 53,
                        9,
                        (2, 6),
                        "Zinc",
                        fold=2,
                        align=72 - 53,
                        pitch=0.259,
                        extra={68 - 53: (3, 1), 59 - 53: (3, 1), 67 - 53: (2, None)},
                        raise_eave=1.424,
                    ),
                ),
            )
            mesh, panels = self.sections(self.site(i), parts)
            # Tall brick flue at the road end, piercing the first workshop ridge.
            edge = walls(self.site(i))[4]
            x, y, _ = c.street(edge.pt(edge.w - 2.131, 0, -1.738))
            base = self.grade(edge, edge.w - 2.131)
            h.kit.stack(mesh, x, y, base + 3.832, base + 15.624, 1.868)
            q = walls(parts[2][0])[parts[2][1].front]
            mechanical(
                mesh,
                [
                    (494.09, 268.19, 1.844),
                    (519.425, 270.44, 1.322),
                    (534.431, 282.27, 2.056),
                    (544.138, 272.225, 1.624),
                ],
                self.grade(q, q.w / 2) + 6.832,
            )

        return mesh, panels


group = Hawke("AT", atpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
