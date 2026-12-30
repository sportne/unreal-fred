"""Block HF in the western and northern residential expansion."""

from dataclasses import replace
from itertools import pairwise

from . import hfpublic
from .districtfronts import (
    District,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, PAINT, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2319300, 2319318, 2320065, 2320077), aligned=True),
    2319290: Design(
        c.BRICK,
        4,
        9,
        13,
        6,
        "Membrane",
        "Sash",
        ribbon=True,
        extra={0: (27, 13), 17: (29, 14), 20: (11, 5)},
        raise_eave=1.239,
        portal=True,
    ),
    2319295: Design(
        c.BRICK,
        5,
        8,
        3,
        1,
        c.SLATE,
        "Sash",
        extra={
            22: (3, 1),
            2: (13, None),
            5: (14, None),
            26: (13, None),
            29: (13, None),
            33: (5, 2),
            51: (5, 2),
        },
        raise_eave=0.35,
    ),
    2319297: Design("Limewash", 1, 0, 2, None, "Zinc", align=0, fold="hip"),
    2319299: Design(c.BRICK, 1, 5, 3, None, c.SLATE, align=5, fold="hip"),
    2319305: Design(BUFF, 1, 0, 3, None, c.SLATE, align=0, fold="hip"),
    2319306: Design(
        c.BRICK,
        1,
        31,
        5,
        2,
        c.SLATE,
        align=37,
        fold="hip",
        cover=True,
        extra={7: (3, 1), 1: (5, 2)},
    ),
    2319308: Design("Whitewash", 1, 3, 3, 1, c.LIB + "pale", align=3),
    2319309: Design("Limewash", 1, 3, 3, None, c.LIB + "pale", align=3),
    2319317: Design(BUFF, 1, 7, 3, 1, "Membrane"),
    2319319: Design(BUFF, 1, 1, 2, None, c.SLATE, align=1),
    2319322: Design(
        c.BRICK,
        2,
        2,
        5,
        2,
        c.SLATE,
        align=2,
        fold="hip",
        extra={4: (5, None), 8: (3, 1)},
        cover=True,
    ),
    2319998: Design(CREAM, 2, 2, 9, 4, c.LIB + "pale", align=2, fold="hip", cover=True),
    2320001: Design(
        c.BRICK,
        3,
        4,
        33,
        (4, 12, 20, 28),
        c.LIB + "pale",
        align=4,
        fold="hip",
        extra={0: (25, (5, 12, 20))},
        cover=True,
    ),
    2320012: Design(
        BUFF,
        2,
        0,
        17,
        (4, 11),
        c.LIB + "pale",
        align=0,
        fold="hip",
        extra={2: (17, (4, 12))},
        cover=True,
    ),
    2320016: Design("Whitewash", 1, 5, 3, 1, c.LIB + "pale", align=5),
    2320043: Design(
        c.BRICK,
        2,
        6,
        17,
        (4, 12),
        c.LIB + "pale",
        align=6,
        fold="hip",
        raise_eave=1.76,
        extra={4: (17, (4, 11)), 1: (9, 4), 3: (9, 4)},
        cover=True,
    ),
    2320081: Design(
        c.BRICK,
        2,
        15,
        5,
        2,
        PAINT + "SwRoof_925a609ac5808624",
        "Sash",
        extra={25: (5, 2), 4: (3, 1)},
        cover=True,
    ),
}


def gabled_edge(mesh, shape, z, finish, gables):
    """Insert raised gable tips directly in the eave, without roof overlays."""
    points, heights = [], {}
    for edge, wall in enumerate(walls(shape)[: len(shape.exterior.coords) - 1]):
        points.append(wall.origin[:2])
        if edge not in gables:
            continue
        count, width, rise, paint = gables[edge]
        j = h.Timber(mesh, wall)
        for k in range(count):
            center = wall.w * (k + 0.5) / count
            offsets = (center - width * 0.5, center, center + width * 0.5)
            vertices = [wall.pt(x, z + r, 0) for x, r in zip(offsets, (0, rise, 0))]
            points.extend(v[:2] for v in vertices)
            heights[vertices[1][:2]] = rise
            c.add(mesh, paint, *reversed(vertices))
            for end in offsets[::2]:
                j.bar("Ivory", end, z, center, z + rise, 0.159, 0.207)
                j.bar(finish, end, z + 0.103, center, z + rise + 0.103, 0.079, 0.253)
    return h.sh.Polygon(points, shape.interiors), heights


def slopes(mesh, area, z, finish, heights):
    for patch in h.sh.get_parts(h.sh.constrained_delaunay_triangles(area)):
        xy = list(patch.exterior.coords)[:-1]
        if not patch.exterior.is_ccw:
            xy.reverse()
        c.add(mesh, finish, *[(*q, z + heights.get(q, 0)) for q in xy])


def court_roofs(mesh, shape, z, finish):
    # The ridge turns around the actual garden. The rear stairs of the plan
    # create six separate end gables, continuing around to the parking side.
    profile = {i: (1, 9.91, 2.837, "Whitewash") for i in (0, 2, 4, 6, 8, 10)}
    profile.update({i: (1, 10.91, 3.082, c.BRICK) for i in (15, 16, 20, 22, 25)})
    roof, heights = gabled_edge(mesh, shape, z, finish, profile)
    p = walls(shape)[15]
    stations = [
        (-15.46, 62.9),
        (-15.4, 50.8),
        (-19.94, 50.8),
        (-20, 39.3),
        (-24.57, 39.3),
        (-24.57, 28.6),
        (-29, 28.6),
        (-29, 17.8),
        (-35.8, 17.8),
        (-35.8, 8.1),
        (-33.2, 3.2),
        (-24, 3.2),
        (-17.9, 3.4),
        (-13.5, 8.4),
        (-6, 5),
        (7.6, 5),
        (8.28, 33),
        (9.48, 63.5),
        (3, 60.42),
        (-10.75, 60.42),
    ]
    ridge = h.sh.Polygon([p.pt(x, 0, -y)[:2] for x, y in stations]).segmentize(6)
    if not roof.covers(ridge.exterior) or not ridge.contains(shape.interiors[0]):
        raise ValueError("Cowan court ridge outside the apartment range")
    for q in ridge.exterior.coords:
        heights[q] = min(3.42, shape.boundary.distance(h.sh.Point(q)) * 0.72)
    slopes(mesh, roof - ridge, z, finish, heights)
    slopes(mesh, roof & ridge, z, finish, heights)
    for i in (0, 2, 4, 6, 8):
        edge = walls(shape)[i]
        j = h.Timber(mesh, edge)
        j.box(c.BRICK, edge.w - 1.72, edge.w - 1.06, z - 0.09, z + 3.764, -1.21, -1.98)
        j.box(
            "Stone", edge.w - 1.798, edge.w - 0.982, z + 3.74, z + 3.9, -1.122, -2.067
        )


def apartment_roofs(mesh, shape, z, finish):
    profile = {i: (3, 5.32, 1.94, "Whitewash") for i in (2, 5, 26, 29, 36, 39, 45, 48)}
    profile.update({i: (1, 6.18, 2.16, "Whitewash") for i in (8, 22, 33, 51)})
    roof, heights = gabled_edge(mesh, shape, z, finish, profile)
    p = walls(shape)[5]

    def inset(points):
        r = h.sh.Polygon([p.pt(x, 0, -y)[:2] for x, y in points]).segmentize(6)
        if not shape.contains(r):
            raise ValueError("Service roof crosses courtyard")
        return r

    # Long mechanical wells with a separate lowered deck and metal return
    # behind each hip. Space the grouped vents down both legs of the U.
    for y in (4.6, 41):
        well = inset([(-40, y), (40, y), (40, y + 6), (-40, y + 6)])
        roof = roof - well
        for a, b in pairwise(well.exterior.coords):
            heights[a] = 2.803
            c.add(
                mesh,
                "Zinc",
                (*a, z + 1.17),
                (*a, z + 2.803),
                (*b, z + 2.803),
                (*b, z + 1.17),
            )
        slopes(mesh, well, z + 1.17, "pale", {})
        j = h.Timber(mesh, p)
        for x in (-31, -19, 17, 31):
            j.box(
                "Whitewash",
                x - 1.38,
                x + 1.38,
                z + 1.12,
                z + 2.314,
                -y - 1.79,
                -y - 4.21,
            )
            j.box(
                "Flashing",
                x - 1.27,
                x + 1.27,
                z + 2.314,
                z + 2.424,
                -y - 1.919,
                -y - 4.07,
            )
    # Short cross range and octagonal end, hipped separately.
    crest = inset([(50, 12), (53, 24), (70, 25), (70, 26), (53, 27), (50, 39)])
    heights.update({q: 3.04 for q in crest.exterior.coords})
    slopes(mesh, roof - crest, z, finish, heights)
    slopes(mesh, crest, z, finish, heights)


class Stafford(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if (
            recipe.floors == 5
            and 37 < wall.w < 49
            and abs(c.street((*wall.n, 0))[0]) > 0.7
            and recipe.front != i
            and i not in recipe.extra
        ):
            recipe = replace(recipe, wall="Whitewash")
        super().facade(mesh, panels, wall, i, recipe, base, level, cap)

    def build(self, key):
        if key == "VGIN:2319295":
            shape = self.site(2319295)
            d = PLANS[2319295]
            front = walls(shape)[d.front]
            z = self.grade(front, front.w / 2) + 3.35 * d.floors + 0.12 + d.raise_eave
            parts = []
            for ids, face, end, other in (
                (
                    list(range(7)) + list(range(45, 52)),
                    51,
                    6,
                    {2: (13, None), 5: (14, None)},
                ),
                (list(range(25, 41)), 33, 40, {26: (13, None), 29: (13, None)}),
                (
                    list(range(6, 26)) + list(range(40, 46)),
                    8,
                    25,
                    {22: (3, 1), 45: (0, None)},
                ),
            ):
                piece, part = wing(
                    key,
                    ids,
                    replace(
                        d,
                        front=face,
                        roof="Tar",
                        bays=5 if face != 8 else 3,
                        door=2 if face != 8 else 1,
                        extra={**other, end: (0, None)},
                    ),
                )
                edge = walls(piece)[part.front]
                base = self.grade(edge, edge.w / 2)
                parts.append(
                    (piece, replace(part, raise_eave=z - base - 0.12 - 3.35 * d.floors))
                )
            mesh, panels = self.sections(shape, parts)
            del mesh[c.LIB + "Tar"]
            apartment_roofs(mesh, shape, z, d.roof)
            return mesh, panels
        if key == "VGIN:2319290":
            from .decks import garage

            shape = self.site(2319290)
            roof = 56.0
            mesh, panels = garage(
                shape,
                hfpublic,
                roof,
                4,
                step=3.54,
                openings=(0, 9, 17),
                ramp=(0, 31, 61, 15, 22),
            )
            for k in (0, 9, 17, 20):
                p = walls(shape)[k]
                j = h.Timber(mesh, p)
                n = round(p.w / 5.084)
                for t in range(n):
                    x = t * p.w / n
                    j.box(
                        "Ivory",
                        x + 0.116,
                        x + 0.396,
                        roof - 10.84,
                        roof + 0.791,
                        0.079,
                        -0.027,
                    )
                for l in range(4):
                    z = roof - 3.54 * l
                    j.box("Ivory", 0, p.w, z - 0.25, z + 0.069, 0.101, 0.024)
            for edge, x in ((6, 5.2), (20, 6.28)):
                j = h.Timber(mesh, walls(shape)[edge])
                j.box(
                    c.BRICK, x - 2.66, x + 2.66, roof - 0.02, roof + 3.25, -1.48, -6.711
                )
                j.box(
                    "Stone", x - 2.78, x + 2.78, roof + 3.25, roof + 3.517, -1.36, -6.83
                )
            return mesh, panels
        if key == "VGIN:2320081":
            mesh, panels = self.piece(
                self.site(2320081), replace(PLANS[2320081], roof="Tar")
            )
            del mesh[c.LIB + "Tar"]
        else:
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
        if i == 2320081:
            court_roofs(mesh, self.site(i), z, d.roof)
        if i in (2319306, 2320001, 2320012, 2320043, 2319998):
            from .folded import FoldedRoof

            panel = self.site(i)
            edge = walls(panel)[d.align]
            roof = FoldedRoof(panel, 0, d.fold, z, edge.n, d.pitch)
            for t in range(3, int(edge.w) - 2, 6):
                pt = edge.pt(t, 0, -4.2)[:2]
                if panel.contains(h.sh.Point(pt).buffer(0.6)):
                    h.Timber(mesh, edge).box(
                        "Ivory",
                        t - 0.33,
                        t + 0.33,
                        z - 0.1,
                        roof.height(pt) + 0.58,
                        -3.84,
                        -4.56,
                    )

        return mesh, panels


group = Stafford("HF", hfpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (
    2319291,
    2319292,
    2319294,
    2319296,
    2319298,
    2319301,
    2319304,
    2320005,
    2320010,
    2320075,
)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
