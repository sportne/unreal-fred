"""Block HI in the western and northern residential expansion."""

import math
from collections import defaultdict
from dataclasses import replace
from itertools import pairwise

from . import hipublic
from .districtfronts import (
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, TEAL, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2307538: (1, 2, "Zinc"),
    2307543: (0, 2, "Zinc"),
    2307557: (1, 4, "Zinc"),
    2307561: (0, 2, "Zinc"),
    2319277: (3, 2, BLUE),
    2319278: (3, 2, BLUE),
}


def bar(front, bays, doors, aisle, back):
    return Design(
        c.BRICK,
        3,
        front,
        bays,
        doors,
        c.LIB + "pale",
        align=front,
        fold="hip",
        cover=True,
        balconies=aisle + back,
        alternating=back,
    )


PLANS = {
    **secondary(
        (
            2307488,
            2307490,
            2307503,
            2307508,
            2307509,
            2307510,
            2307513,
            2307514,
            2307519,
            2307520,
            2307526,
            2307532,
            2307533,
            2307537,
            2307541,
            2307542,
            2307558,
            2307560,
            2307562,
            2319261,
            2319266,
            2319287,
        ),
        aligned=True,
    ),
    2307483: Design(c.BRICK, 1, 3, 1, None, "Zinc", align=3),
    2307485: Design(
        c.BRICK, 1, 1, 3, 1, c.SLATE, "Sash", align=1, workshop=True, raise_eave=0.38
    ),
    2307487: Design(c.BRICK, 1, 2, 2, None, "Zinc", align=2),
    2307489: Design(MIST, 1, 0, 2, None, "Zinc", align=0),
    2307493: Design(MIST, 1, 1, 0, None),
    2307497: Design(
        c.BRICK,
        1,
        0,
        15,
        (3, 9),
        c.LIB + "pale",
        align=0,
        service_bays=((0, 5), (0, 10), (0, 11)),
        raise_eave=1.16,
    ),
    2307505: Design("Whitewash", 1, 2, 3, None, "Zinc", align=2),
    2307506: house(1, MIST, align=0, stories=1),
    2307515: bar(8, 7, (2, 4), (5, 8, 11), (0, 3)),
    2307517: Design(
        c.BRICK,
        1,
        5,
        3,
        1,
        c.LIB + "pale",
        align=0,
        extra={0: (9, 4)},
        raise_eave=0.471,
    ),
    2307518: house(1, c.BRICK, align=1),
    2307521: bar(2, 7, (2, 4), (0, 2, 4), (6, 9, 12)),
    2307523: house(1, CREAM, align=2),
    2307524: house(3, CREAM, align=3, stories=1),
    2307525: Design(BUFF, 1, 3, 9, None, "Zinc", align=3, garage=True),
    2307527: house(9, c.BRICK, align=9, bays=5),
    2307528: Design(BUFF, 1, 3, 3, None, "Zinc", align=3, garage=True),
    2307529: Design(c.BRICK, 1, 2, 5, 2, c.SLATE, align=3, extra={1: (9, 4)}),
    2307530: Design(CREAM, 1, 0, 4, None, "Zinc", align=0),
    2307531: Design(
        BUFF, 1, 6, 11, 5, c.SLATE, align=6, fold="hip", extra={0: (11, 5)}
    ),
    2307534: bar(3, 17, (3, 11), (0, 3), (5, 8, 11)),
    2307535: bar(8, 9, (2, 6), (7, 8, 10), (1, 3, 5)),
    2307540: house(2, "Whitewash", align=1, bays=1, stories=1),
    2307546: house(2, MIST, align=2, bays=5, stories=1),
    2307548: bar(3, 9, (2, 6), (1, 3, 5), (7, 9, 11)),
    2307550: Design(CREAM, 1, 1, 3, None, "Zinc", align=1),
    2307551: bar(8, 9, (2, 6), (6, 8, 10), (1, 2, 4)),
    2307552: Design(
        c.BRICK,
        1,
        8,
        7,
        3,
        "Membrane",
        workshop=True,
        extra={9: (5, 2)},
        raise_eave=1.174,
    ),
    2307553: bar(4, 7, (2, 4), (1, 4), (6, 9)),
    2307554: Design(BUFF, 2, 1, 9, 4, "Membrane", ribbon=True),
    2307556: bar(3, 15, (4, 10), (3,), (1,)),
    2307559: Design(
        "Whitewash", 1, 2, 11, 5, "Membrane", storefront=True, raise_eave=1.215
    ),
    2307563: Design(
        BUFF,
        1,
        7,
        41,
        (2, 7, 12, 17, 22, 27, 32, 37),
        "Membrane",
        "Sash",
        extra={6: (25, (2, 7, 12, 17, 22)), 8: (7, None), 12: (5, None), 5: (9, 4)},
        closed=(
            0,
            1,
            2,
            3,
            13,
            14,
            15,
            16,
            17,
            18,
            19,
            20,
            21,
            22,
            23,
            24,
            25,
            26,
            27,
            28,
            29,
            31,
        ),
        service_bays=((4, 4), (4, 5), (4, 15), (4, 16), (30, 2)),
        workshop=True,
        raise_eave=4.554,
    ),
    2319259: Design(BUFF, 1, 6, 9, 4, "Membrane", workshop=True, raise_eave=1.884),
    2319260: Design(c.BRICK, 1, 3, 5, 2, "Membrane", workshop=True, raise_eave=0.473),
    2319263: Design(c.BRICK, 5, 1, 10, None, "Tar", raise_eave=0.242),
    2319267: Design("Whitewash", 5, 8, 5, None, "Tar", raise_eave=0.143),
    2319268: Design(MIST, 1, 0, 3, None, "Zinc", align=0),
    2319269: Design(BUFF, 1, 1, 2, None, "Membrane"),
    2319273: Design(
        c.BRICK,
        5,
        8,
        3,
        None,
        "navy",
        align=8,
        fold="hip",
        pitch=0.75,
        raise_eave=1.923,
    ),
    2319275: Design(
        c.BRICK,
        5,
        11,
        7,
        None,
        "Tar",
        extra={4: (5, None), 19: (1, None), 25: (2, 0)},
        faces={24: "Ivory", 25: "Ivory"},
        ribbon=True,
    ),
    2319279: Design(
        c.BRICK, 1, 0, 2, None, c.SLATE, align=0, fold="hip", workshop=True, pitch=0.62
    ),
    2319288: Design(
        c.BRICK,
        2,
        49,
        3,
        1,
        c.SLATE,
        fold=(1137.0, 1157.0, 1176.0),
        pitch=0.399,
        align=46,
        closed=tuple(range(66, 72)),
        extra={4: (7, 3), 31: (7, 3), 7: (7, None)},
        full_lights=((49, 0), (49, 2)),
    ),
}


from .arcades import Dropoff


def roof_band(mesh, plan, z, thickness, surface, fascia):
    """Carry the projecting metal edge along the actual drive canopy."""
    for triangle in h.sh.get_parts(h.sh.constrained_delaunay_triangles(plan)):
        pts = triangle.exterior.coords[:-1]
        if not triangle.exterior.is_ccw:
            pts = pts[::-1]
        c.add(mesh, surface, *((*q, z) for q in pts))
        c.add(mesh, "Ivory", *((*q, z - thickness) for q in reversed(pts)))
    for edge in walls(plan):
        j = h.Timber(mesh, edge)
        j.box(fascia, 0, edge.w, z - thickness, z, 0.019, -0.048)
        j.box("Ivory", -0.018, edge.w + 0.018, z - 0.116, z + 0.042, 0.103, -0.071)


def retail_run(mesh, w, bays, doors, z, grade):
    """Frame each existing entrance with an open arch between the display panes."""
    j = h.Timber(mesh, w)
    pitch = w.w / bays
    spring = z - 4.292
    r = 1.476
    start = 1.526
    for index, k in enumerate(doors):
        x = (k + 0.5) * pitch
        finish = c.BRICK if index % 3 != 1 else "Limewash"
        top = z + (1.276 if index % 2 else 1.847)
        for side in (-1, 1):
            a, b = sorted((x + side * r, x + side * 2.024))
            foot = min(grade(w, (a + b) / 2, d) for d in (0.04, 1.692))
            j.box(finish, a, b, foot - 0.21, spring, 1.749)
            j.box("Ivory", a - 0.073, b + 0.073, spring - 0.172, spring + 0.026, 1.829)
            j.box(finish, a, b, spring, spring + r + 0.287, 1.749)
        crown = [
            (
                x - r * math.cos(k * math.pi / 16),
                spring + r * math.sin(k * math.pi / 16),
            )
            for k in range(17)
        ]
        beam = spring + r + 0.287
        for a, b in pairwise(crown):
            j.strip(finish, (a, b, (b[0], beam), (a[0], beam)), 1.749)
            j.bar("Ivory", *a, *b, 0.161, 1.848)
        # The taller sign frames project above the white mechanical roof.
        j.box(finish, x - 2.024, x + 2.024, beam, top, 1.749, -0.207)
        j.box("Ivory", x - 2.178, x + 2.178, top, top + 0.228, 1.88, -0.317)
        j.box("Ivory", x - 2.117, x + 2.117, beam + 0.053, beam + 0.197, 1.817)
        j.box("Stone", x - 1.55, x + 1.55, beam + 0.588, top - 0.717, 1.793, 1.72)
        spans = [(start, x - 2.019)]
        if index == len(doors) - 1:
            spans.append((x + 2.019, w.w - 1.526))
        for a, b in spans:
            # Turn down the lip so the sloped cap reads from the sidewalk.
            low, high = spring + 0.247, spring + 1.72
            paint = TEAL if index % 3 != 2 else "Zinc"
            j.box("Ivory", a, b, low - 0.126, low, 1.493)
            j.box(paint, a, b, low, low + 0.473, 1.561)
            c.add(
                mesh,
                paint,
                w.pt(a, low + 0.473, 1.561),
                w.pt(b, low + 0.473, 1.561),
                w.pt(b, high, 0),
                w.pt(a, high, 0),
            )
            for u in (a, b):
                pts = [
                    w.pt(u, low + 0.473, 0),
                    w.pt(u, low + 0.473, 1.561),
                    w.pt(u, high, 0),
                ]
                c.add(mesh, paint, *pts[:: 1 if u == a else -1])
        start = x + 2.019


class Stafford(Dropoff):
    canopy = (2319288, 49, 54)

    def build(self, key):
        if key in ("VGIN:2319277", "VGIN:2319278"):
            # The two mapped strips share a single height above the drive,
            # between the ground-floor window heads and the sills above.
            plan = self.site(int(key[5:]))
            mesh = defaultdict(list)
            roof_band(mesh, plan, 46.85, 0.718, BLUE, BLUE)
            w = walls(plan)[3]
            j = h.Timber(mesh, w)
            for x in (0.323, w.w - 0.323):
                j.box(
                    c.BRICK,
                    x - 0.243,
                    x + 0.243,
                    self.grade(w, x, -0.396) - 0.232,
                    46.162,
                    -0.153,
                    -0.639,
                )
            return mesh, []
        if key == "VGIN:2307493":
            mesh = defaultdict(list)
            plan = self.site(2307493)
            center = plan.centroid.coords[0]
            base = hipublic.surface(center)[0]
            for p in walls(plan):
                j = h.Timber(mesh, p)
                j.box(MIST, 0, p.w, base - 1.2, base + 11.87, 0.017, -0.342)
                for y in (0.54, 6.33, 11.7):
                    j.box("Ivory", 0, p.w, base + y, base + y + 0.154, 0.147, -0.063)
                c.add(
                    mesh,
                    c.LIB + "pale",
                    p.pt(0, base + 11.87, 0),
                    p.pt(p.w, base + 11.87, 0),
                    (*center, base + 13.33),
                )
            return mesh, []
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
        if i in (2319263, 2319267, 2319273, 2319275):
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), levels=False)
            if i == 2319273:
                # Pale spandrels between the tower windows. Keep the brick
                # piers and stop short of the projecting sills and heads.
                for pane in panels:
                    edge, _, floor = pane.indices
                    if edge in (6, 7, 8) and floor:
                        h.Timber(mesh, pane).box(
                            "Ivory",
                            -0.758,
                            0.758,
                            -1.622,
                            -0.137,
                            pane.depth + 0.062,
                            pane.depth - 0.014,
                        )
            if i == 2319275:
                mechanical(
                    mesh,
                    [
                        (1540.27, -1225.73, 1.45),
                        (1530.33, -1219.44, 1.11),
                        (1536.12, -1213.4, 0.93),
                        (1539.81, -1195.63, 1.33),
                    ],
                    z,
                )
                for edge in (23, 10):
                    w = walls(self.site(i))[edge]
                    h.Timber(mesh, w).box(
                        "Whitewash", 3.6, 13.8, z + 0.01, z + 0.582, -3.153, -4.208
                    )
            if i == 2319267:
                for w in walls(self.site(i)):
                    h.Timber(mesh, w).box(
                        c.BRICK, 0, w.w, z - 18.28, z - 16.236, 0.066, -0.027
                    )
        if i == 2319288:
            from .folded import FoldedRoof

            panel = self.site(i)
            original = h.footprint(key)
            edges = walls(original)
            # Resolve the chamfers on the surveyed end as a round nose.
            front = walls(panel)[49]
            curve = [
                front.pt(
                    front.w * (0.5 - 0.5 * math.cos(k * math.pi / 16)),
                    0,
                    13.74 + 3.015 * math.sin(k * math.pi / 16),
                )[:2]
                for k in range(17)
            ]
            shelter = h.sh.Polygon(
                [front.origin[:2], *curve, front.pt(front.w, 0, 0)[:2]]
            )
            # Seat the back above the tall sidelights and below the roof trim.
            roof_band(mesh, shelter, z + 0.442, 0.886, c.SLATE, "Whitewash")
            for edge, x in ((49, 3.11), (49, 12.59), (53, 2.06), (53, 10.91)):
                w = edges[edge]
                j = h.Timber(mesh, w)
                j.box(
                    c.BRICK,
                    x - 0.327,
                    x + 0.327,
                    self.grade(w, x, -0.631) - 0.27,
                    z - 0.361,
                    -0.314,
                    -0.96,
                )
                j.box(
                    "Whitewash",
                    x - 0.404,
                    x + 0.404,
                    z - 0.766,
                    z - 0.416,
                    -0.224,
                    -1.046,
                )
            roof = FoldedRoof(panel, 0, d.fold, z, edges[46].n, d.pitch)
            for edge in (46, 52):
                dormer_row(mesh, panel, replace(d, front=edge), z, 2, 0.937, roof=roof)
            well = h.sh.Polygon(panel.interiors[0])
            for t in h.sh.get_parts(h.sh.constrained_delaunay_triangles(well)):
                coords = t.exterior.coords[:-1]
                c.add(
                    mesh,
                    "Whitewash",
                    *(
                        (*q, z + 0.104)
                        for q in coords[:: 1 if t.exterior.is_ccw else -1]
                    ),
                )
            mechanical(
                mesh,
                [
                    (1665.1, -1310, 1.794),
                    (1658.3, -1311, 1.623),
                    (1661.64, -1305, 0.926),
                ],
                z + 0.104,
            )
        if i == 2307563:
            cornice(mesh, self.site(i), d, z - d.raise_eave - 3.47, levels=False)
            for edge in (6, 7):
                w = walls(self.site(i))[edge]
                bays, doors = (d.bays, d.door) if edge == d.front else d.extra[edge]
                retail_run(mesh, w, bays, doors, z, self.grade)
                for x in range(5, int(w.w), 12):
                    for y in range(9, 42, 16):
                        center = w.pt(x, 0, -y)[:2]
                        if self.site(i).contains(h.sh.Point(center).buffer(2.3)):
                            u, v, _ = c.street((*center, 0))
                            mechanical(mesh, [(u, v, 1.337)], z)
        if i in PLANS and d.balconies:
            from .ajfronts import balcony
            from .folded import FoldedRoof

            roof = FoldedRoof(self.site(i), 0, d.fold, z, p.n)
            for panel in panels:
                if panel.mat == "BalconyDoor":
                    w = replace(panel, origin=panel.pt(0, -0.263, panel.depth))
                    balcony(h.Timber(mesh, w), 0, 0, "Ivory")
            for edge in d.balconies:
                w = walls(self.site(i))[edge]
                j = h.Timber(mesh, w)
                y = roof.height(w.pt(w.w / 2, 0, -4.1)[:2])
                j.box(
                    "Ivory",
                    w.w / 2 - 0.376,
                    w.w / 2 + 0.376,
                    z - 0.12,
                    y + 0.757,
                    -3.754,
                    -4.497,
                )

        return mesh, panels


group = Stafford("HI", hipublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2319270, 2319271, 2319280, 2319282, 2319283, 2319286)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
