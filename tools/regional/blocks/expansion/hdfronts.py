"""Block HD in the western and northern residential expansion."""

from . import hdpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2322197: (2, 2, "Zinc"),
    2322205: (3, 2, "Zinc"),
    2322202: (3, 2, "Zinc"),
    2322213: (3, 2, "Zinc"),
    2322220: (1, 2, "Zinc"),
    2322241: (3, 2, "Zinc"),
    2322248: (0, 2, "Zinc"),
    2322255: (1, 2, "Zinc"),
    2322259: (2, 2, "Zinc"),
    2322261: (0, 4, "Zinc"),
    2322267: (4, 2, "Zinc"),
    2322268: (3, 4, "Zinc"),
    2322270: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2322204,
            2322207,
            2322209,
            2322210,
            2322216,
            2322219,
            2322226,
            2322234,
            2322235,
            2322236,
            2322237,
            2322240,
            2322242,
            2322244,
            2322245,
            2322249,
            2322250,
            2322251,
            2322252,
            2322253,
            2322256,
            2322257,
        ),
        aligned=True,
    ),
    2322198: house(0, "Whitewash", align=0, extra={2: (3, None), 3: (3, None)}),
    2322206: house(3, c.BRICK, align=3, stories=1, fold="hip"),
    2322212: house(1, "Whitewash", align=1, stories=1),
    2322214: house(4, BUFF, align=4, fold="hip", stories=1, extra={5: (3, None)}),
    2322215: Design("Whitewash", 1, 1, 2, None, "Zinc", align=1, garage=True),
    2322217: house(1, MIST, align=1, stories=1),
    2322221: house(1, c.BRICK, align=1, stories=1),
    2322223: house(1, CREAM, align=1, stories=1, fold="hip"),
    2322228: house(0, "Whitewash", align=0, stories=1),
    2322230: house(3, c.BRICK, align=5, stories=1, extra={1: (1, None)}),
    2322231: house(0, CREAM, align=0, stories=1),
    2322232: house(9, "Whitewash", align=9, extra={7: (1, None), 11: (1, None)}),
    2322233: Design("Limewash", 1, 2, 4, None, "Zinc", align=2),
    2322239: Design(
        "Whitewash", 1, 1, 2, None, c.SLATE, align=0, service_bays=((1, 0),)
    ),
    2322243: house(5, MIST, align=5, fold="hip", stories=1),
    2322247: Design("Whitewash", 1, 1, 2, None, "Zinc", align=0, garage=True),
    2322254: Design("Whitewash", 1, 1, 2, None, c.SLATE, align=1),
    2322258: house(3, c.BRICK, align=3, stories=1, bays=5),
    2322262: house(4, CREAM, align=4, extra={5: (3, None)}),
    2322263: house(5, MIST, align=5, stories=1),
    2322264: house(2, "Whitewash", align=5, bays=1, stories=1, extra={4: (2, None)}),
    2322265: house(6, c.BRICK, align=7, bays=1, stories=1),
    2322266: house(5, BUFF, align=5, fold="hip", stories=1),
    2322269: house(
        5, "Whitewash", align=5, pitch=0.584, extra={3: (1, 0), 7: (1, None)}
    ),
    2322271: Design(c.BRICK, 1, 7, 8, None, c.LIB + "pale", align=6),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2322215":
            from .decks import service_apron

            service_apron(mesh, panels, self.grade)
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
        if i == 2322269:
            dormer_row(mesh, self.site(i), d, z, 2, 0.871)
        if i == 2322271:
            from .folded import FoldedRoof

            pts = h.outline(key)
            a = walls(self.site(i))
            north = a[7].pt(13.246, 0, 0)[:2]
            south = a[1].pt(a[1].w - 13.246, 0, 0)[:2]
            nave = h.sh.Polygon([south, *pts[2:], north])
            wing = h.sh.Polygon([pts[0], pts[1], south, north])
            main = Design(
                c.BRICK,
                1,
                7,
                4,
                (1, 2),
                c.LIB + "pale",
                "Mahogany",
                align=6,
                pitch=0.387,
                extra={6: (6, None), 0: (0, None)},
                raise_eave=1.87,
                cover=True,
            )
            low = Design(
                c.BRICK,
                1,
                3,
                5,
                2,
                c.LIB + "pale",
                align=3,
                pitch=0.124,
                raise_eave=0.667,
                extra={2: (0, None), 0: (6, None)},
            )
            mesh, panels = self.sections(self.site(i), [(nave, main), (wing, low)])
            w = walls(nave)[7]
            z = self.grade(w, w.w / 2) + 3.47 + main.raise_eave
            roof = FoldedRoof(nave, 0, 1, z, walls(nave)[6].n, main.pitch)
            mid = w.w / 2
            base = roof.height(w.pt(mid, 0, -1.861)[:2])
            j = h.Timber(mesh, w)
            j.box(
                "Ivory",
                mid - 0.563,
                mid + 0.563,
                base - 1.1,
                base + 1.154,
                -1.289,
                -2.433,
            )
            j.box(
                "Whitewash",
                mid - 0.61,
                mid + 0.61,
                base + 1.14,
                base + 1.269,
                -1.252,
                -2.47,
            )
            side = walls(wing)[3]
            cap = FoldedRoof(
                wing,
                0,
                1,
                self.grade(side, side.w / 2) + 3.47 + low.raise_eave,
                side.n,
                low.pitch,
            )
            curb = h.Timber(mesh, side)
            for depth in (-11.361, -14.399):
                unit = cap.height(side.pt(1.633, 0, depth)[:2]) + 0.157
                curb.box(
                    "Flashing",
                    0.561,
                    2.705,
                    unit - 0.461,
                    unit,
                    depth + 1.018,
                    depth - 1.018,
                )
                curb.box(
                    "Zinc",
                    0.644,
                    2.622,
                    unit - 0.047,
                    unit + 0.724,
                    depth + 0.936,
                    depth - 0.936,
                )
            corners = [
                w.pt(mid + dx, base + 1.268, -1.861 + dy)
                for dx, dy in [
                    (-0.473, 0.473),
                    (0.473, 0.473),
                    (0.473, -0.473),
                    (-0.473, -0.473),
                ]
            ]
            for b, e in zip(corners, corners[1:] + corners[:1]):
                c.add(mesh, "Ivory", b, e, w.pt(mid, base + 6.32, -1.861))

        return mesh, panels


group = Stafford(
    "HD",
    hdpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2322206, 2322212, 2322217, 2322228, 2322230, 2322232, 2322243, 2322269),
)
POOL = (2322218,)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
