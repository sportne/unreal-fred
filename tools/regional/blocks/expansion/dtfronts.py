"""Block DT near Pelham."""

from . import dtpublic
from .civic import steps
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .westfronts import mechanical, walls

PROTECTED = (2321756, 2321790)
PORCHES = {
    2321679: (2, 4, "Zinc", False, 0.22, 0.096),
    2321701: (2, 2, "Zinc"),
    2321728: (2, 4, "Zinc", False, 0.22, 0.096),
    2321745: (2, 2, "Zinc"),
    2321791: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321066,
            2321139,
            2321144,
            2321154,
            2321620,
            2321631,
            2321650,
            2321658,
            2321660,
            2321672,
            2321683,
            2321687,
            2321692,
            2321722,
            2321723,
            2321724,
            2321737,
            2321738,
            2321741,
            2321751,
            2321758,
            2321773,
            2321786,
            2321793,
            2321794,
            2321798,
            2321803,
            2321807,
            2321808,
        )
    ),
    2321119: house(7, CREAM, align=7, stories=1, fold="hip"),
    2321134: house(7, "Whitewash", align=7, fold="hip", stories=1),
    2321613: house(
        3, "Whitewash", align=3, bays=1, extra={1: (2, None), 5: (1, None)}, fold="hip"
    ),
    2321617: house(1, MIST, align=1, cross=True),
    2321624: house(1, CREAM, align=1, cross=True),
    2321633: house(1, c.BRICK, align=1),
    2321639: house(3, "Whitewash", bays=2, align=3, stories=1),
    2321654: house(2, c.BRICK, bays=7, align=2, fold="hip", extra={1: (3, None)}),
    2321678: house(2, "Whitewash", align=2, cross=True),
    2321691: house(6, MIST, align=6, cross=True),
    2321696: house(2, CREAM, align=2, fold="hip"),
    2321704: house(2, "Whitewash", align=2, cross=True),
    2321710: house(5, BUFF, align=5),
    2321712: house(5, MIST, align=5, stories=1),
    2321725: house(6, c.BRICK, align=6),
    2321736: house(4, "Whitewash", bays=2, align=2, extra={3: (1, None)}),
    2321744: house(6, CREAM, bays=1, align=6, stories=1, extra={4: (1, None)}),
    2321762: house(4, MIST, align=4, cross=True),
    2321774: Design(
        c.BRICK, 2, 30, 3, 1, c.SLATE, "Sash", align=30, cross=True, extra={11: (3, 1)}
    ),
    2321792: house(8, BUFF, bays=3, align=8, stories=1),
    2321796: house(2, CREAM, align=2, cross=True),
    2321799: house(0, MIST, bays=2, align=0, fold="hip", extra={3: (4, None)}),
    2321800: house(4, "Whitewash", align=4, cross=True),
    2321804: Design(
        c.BRICK,
        1,
        11,
        5,
        2,
        "Membrane",
        "Sash",
        extra={2: (3, 1), 9: (3, None), 3: (6, None)},
        raise_eave=1.415,
    ),
    2321810: house(
        24,
        "Whitewash",
        align=25,
        stories=1,
        fold="hip",
        pitch=0.187,
        extra={16: (2, None), 18: (3, None), 6: (7, 3), 27: (7, 3), 26: (7, None)},
        raise_eave=0.914,
    ),
    2321813: house(5, CREAM, align=5, stories=1),
    2321818: house(
        2, "Whitewash", align=3, fold="hip", extra={3: (6, None)}, stories=1
    ),
}


class FallHill(District):
    porch_radius = 0.094

    def build(self, key):
        if key != "VGIN:2321774":
            return super().build(key)
        from dataclasses import replace

        shape = self.site(2321774)
        edges = walls(shape)
        pts = [e.origin[:2] for e in edges]
        pts.extend(
            (
                edges[32].pt(edges[32].w * 0.686, 0, 0)[:2],
                edges[7].pt(edges[7].w * 0.64, 0, 0)[:2],
            )
        )
        pts.extend(edges[30].pt(-9.654, 0, d)[:2] for d in (-4.148, -14.592))

        def part(ids, d, holes=()):
            first = min(ids, key=pts.__getitem__)
            start = ids.index(first)
            order = ids[start:] + ids[:start]
            ring = h.sh.Polygon([pts[k] for k in order], holes)
            return ring, replace(
                d,
                front=order.index(d.front),
                align=None if d.align is None else order.index(d.align),
                extra={order.index(k): v for k, v in d.extra.items()},
                closed=tuple(order.index(k) for k in d.closed),
            )

        core = part(
            [28, 29, 32, 33, 34, *range(8, 18), 36, 35],
            Design(
                c.BRICK,
                2,
                32,
                7,
                3,
                c.SLATE,
                "Sash",
                align=32,
                fold="well",
                pitch=0.417,
                landing=0.783,
                storefront=True,
                closed=(29, 33, 17, 36, 35),
                extra={28: (6, None), 11: (3, 1), 9: (3, None), 13: (3, None)},
            ),
        )
        end = part(
            [33, *range(8), 34],
            Design(
                c.BRICK,
                2,
                33,
                5,
                None,
                "Membrane",
                "Sash",
                raise_eave=1.616,
                extra={0: (5, None), 2: (2, None), 6: (4, None)},
                closed=(34,),
            ),
        )
        tower = part(
            [29, 30, 31, 32],
            Design(c.BRICK, 2, 30, 2, None, "Membrane", raise_eave=3.838, closed=(32,)),
        )
        north = part(
            [*range(17, 29), 35, 36],
            Design(
                c.BRICK,
                1,
                26,
                1,
                0,
                "Membrane",
                "Sash",
                raise_eave=1.328,
                closed=(28, 35, 36),
                extra={20: (7, None), 21: (3, None), 19: (5, None)},
            ),
            shape.interiors,
        )
        mesh, panels = self.sections(shape, (core, end, tower, north))
        for outline, d in (tower, north, end):
            p = walls(outline)[d.front]
            base = self.grade(p, p.w / 2)
            cornice(mesh, outline, d, base, levels=False)
            if outline is end[0]:
                mechanical(
                    mesh,
                    [(334.4, -892.6, 1.732), (326.8, -887.1, 1.347)],
                    base + 6.82 + d.raise_eave,
                )
        entry = next(
            p
            for p in panels
            if p.mat == "HouseDoor"
            and p.origin[2] > 20.15
            and p.indices[0] == core[1].front
        )
        steps(mesh, entry, 1.606, 8.194, 5, rise=0.14)
        # Broad steps serve the glass entrance. The lower colonnades
        # continue along the wall on either side of the projecting tower.
        for edge, start, extent, n in (
            (28, 0, edges[28].w, 6),
            (32, 0, edges[32].w * 0.686, 9),
        ):
            q = edges[edge]
            a = h.plane(q.pt(start, 0, 0)[:2], q.pt(start + extent, 0, 0)[:2])
            top = self.grade(a, a.w / 2) + 4.0
            j = h.Timber(mesh, a)
            for k in range(n):
                x = 0.28 + (a.w - 0.56) * k / (n - 1)
                if edge == 32 and abs(x - a.w / 2) < 4.3:
                    continue
                h.column(j, x, 2.231, self.grade(a, x, 2.231) - 0.136, top, 0.213)
            j.box("Ivory", -0.06, a.w + 0.06, top, top + 0.293, 2.571, -0.029)
            j.box("pale", -0.107, a.w + 0.107, top + 0.293, top + 0.39, 2.673, -0.079)
        east = edges[11]
        porch(
            mesh,
            east,
            1.927,
            self.grade(east, east.w / 2) + 3.14,
            4,
            c.SLATE,
            0.537,
            ground=dtpublic,
        )
        return mesh, panels


group = FallHill(
    "DT",
    dtpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321617, 2321624, 2321633, 2321691, 2321696, 2321762),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
