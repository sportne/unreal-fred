"""Block GG in the western and northern residential expansion."""

from shapely.ops import split

from . import ggpublic
from .civic import pediment
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .folded import FoldedRoof
from .fronts import BUFF, MIST, Design, c, h
from .southfronts import parts
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2310487: (0, 4, "Zinc")}
PLANS = {
    **secondary((2307473, 2307476, 2307478, 2307481), aligned=True),
    # The 1.1 m spine fills the hole between the C314 workshop roofs.
    2307475: Design(
        "Ivory", 1, 0, 0, None, "Tar", closed=(0, 1, 2, 3), raise_eave=0.863
    ),
    2307486: Design(
        "Whitewash",
        1,
        9,
        3,
        1,
        "Membrane",
        storefront=True,
        workshop=True,
        paint="Sash",
        extra={0: (6, None), 6: (4, 1), 3: (3, None)},
    ),
    2307491: Design(
        BUFF,
        2,
        3,
        9,
        4,
        c.SLATE,
        align=3,
        fold="well",
        pitch=0.888,
        extra={0: (5, None), 1: (9, 4), 2: (5, 2)},
    ),
    2310491: house(6, MIST, align=6, stories=1),
}


SEACOBECK = {
    2307480: (
        Design(
            "Ivory", 1, 3, 8, None, "Tar", align=3, pitch=0.104,
            closed=(0, 4), extra={5: (8, 2)}, ribbon=True,
            service_bays=tuple((3, k) for k in range(8)) + ((5, 4), (5, 6)),
        ),
        house(
            4, "Ivory", bays=1, align=7, pitch=0.356, shutters=False,
            closed=(0, 6), extra={3: (2, None), 5: (2, None), 7: (5, None)},
        ),
        house(
            9, "Ivory", stories=1, door=None, align=9, pitch=0.183,
            shutters=False, closed=(6,), extra={0: (2, None), 3: (1, None)},
        ),
    ),
}


def office():
    # The short projection in the published eave is the open portico.
    pts = [p.origin[:2] for p in walls(parts(2307480)[1])]
    return h.sh.Polygon(pts[:5] + pts[7:]), h.sh.Polygon(pts[4:8])


def workshop(plan, spine, street):
    # Continue the return to the street, then follow the surveyed spine.
    # Keep the hole in the C314 plan for its separate Regional02 owner.
    pts = [p.origin[:2] for p in walls(plan)]
    edge = h.sh.LineString(pts[3:5])
    joint = edge.interpolate(edge.project(h.sh.Point(pts[11]))).coords[0]
    row = h.sh.Polygon(pts[:4] + [joint] + pts[11:])
    rear = h.sh.Polygon([joint] + pts[4:12], plan.interiors)
    line = h.sh.LineString([spine.pt(x, 0, -0.564)[:2] for x in (-16, 45)])
    west, east = sorted(
        (h.sh.orient_polygons(s) for s in split(rear, line).geoms),
        key=lambda s: s.area,
    )
    lot = Design(
        "Ivory", 1, 0, 7, 3, c.SLATE, align=0, pitch=0.242,
        closed=tuple(range(1, 8)), extra={8: (2, None)}, ribbon=True,
        service_bays=((0, 0), (0, 1), (0, 5), (0, 6)),
    )
    outer = Design(
        "Ivory", 1, 8, 5, None, c.SLATE, align=8, pitch=0.175,
        closed=tuple(range(5)), extra={5: (4, None), 10: (4, 1), 11: (2, None)},
        service_bays=((5, 0), (5, 1), (5, 2), (5, 3), (10, 2)), ribbon=True,
    )
    return ((row, street), (west, lot), (east, outer))


def flue(mesh, p, x, depth, low, high, radius):
    j = h.Timber(mesh, p)
    j.box("Ivory", x - radius, x + radius, low, high, -depth + radius, -depth - radius)
    r = radius + 0.062
    j.box("Stone", x - r, x + r, high - 0.018, high + 0.136, -depth + r, -depth - r)


class Stafford(District):
    def obstacles(self):
        # Leave the canopy open for the approach to the recessed entry.
        row, _, end = parts(2307480)
        return h.sh.STRtree([self.site(i) for i in self.plans] + [row, office()[0], end])

    def seacobeck(self):
        row, tower, end = parts(2307480)
        street, main, low = SEACOBECK[2307480]
        rooms, portico = office()
        spine = walls(self.site(2307475))[0]
        wings = workshop(row, spine, street) + ((rooms, main), (end, low))
        whole = h.sh.union_all([row, tower, end])
        mesh, panels = self.sections(whole - portico, wings)

        # Two tall stacks bracket the central dormer and the white portico.
        edges = walls(rooms)
        p = edges[main.front]
        eave = self.grade(p, p.w / 2) + 6.82
        roof = FoldedRoof(rooms, 0, 1, eave, edges[main.align].n, main.pitch)
        dormer_row(mesh, rooms, main, eave, 1, 0.708, roof=roof)
        rear = edges[7]
        for x in (0.953, rear.w - 0.953):
            flue(mesh, rear, x, 5.841, eave + 0.59, eave + 3.756, 0.412)
        front = walls(portico)[1]
        j = h.Timber(mesh, front)
        z = self.grade(p, p.w / 2) + 3.068
        j.box("Ivory", 0, front.w, z - 0.271, z, 0.151, -5.644)
        pediment(mesh, front, z, front.w, 0.593, 5.644)
        # The grade climbs about 0.3 m under this porch. Slope the paving
        # from the two column bases to just below the recessed threshold.
        side = h.plane(front.origin[:2], front.pt(0, 0, -5.644)[:2])
        foot = self.grade(front, front.w / 2) + 0.062
        h.Timber(mesh, side).strip(
            "Stone",
            ((0, foot - 0.209), (side.w, foot - 0.209), (side.w, z - 3.042), (0, foot)),
            front.w,
        )
        for x in (0.296, front.w - 0.296):
            h.column(j, x, -0.197, foot - 0.021, z - 0.23, 0.174)
        for x in (1.278, 5.657, 10.151):
            flue(mesh, walls(end)[9], x, 4.244, 47.837, 49.784, 0.223)
        return mesh, panels

    def build(self, key):
        if key == "VGIN:2307480":
            return self.seacobeck()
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
        if i == 2307475:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), "Flashing")
        if i == 2307486:
            pediment(mesh, p, z, p.w, 1.875, 4.42, c.SLATE)
            # This gable ends on a flat membrane, so close its back and
            # the narrow gap between each roof slope and the membrane.
            j = h.Timber(mesh, p)
            j.strip(
                "Whitewash",
                ((0, z), (p.w, z), (p.w / 2, z + 1.988)),
                -4.33,
                -4.42,
            )
            for x in (0, p.w):
                j.box("Ivory", x - 0.062, x + 0.062, z - 0.04, z + 0.123, 0.13, -4.42)
            # A shallow metal eyebrow distinguishes the long drive-through
            # glazing on the highway side from the entrance on the short end.
            side = walls(self.site(i))[0]
            j = h.Timber(mesh, side)
            j.box("Flashing", 0, side.w, z - 0.872, z - 0.733, 0.687)
            j.box("Ivory", 0, side.w, z - 0.949, z - 0.872, 0.648)
        if i == 2307491:
            from dataclasses import replace

            top = FoldedRoof(self.site(i), 0, d.fold, z, p.n, d.pitch)
            # Only the mechanical well is tar, leaving the sash trim pale.
            level = top.height(c.xyz(1627.6, -782.33, 0)[:2])
            trim = mesh.pop(c.LIB + "pale")
            for face in trim:
                cap = all(abs(v[2] - level * 100) < 0.001 for v in face[0])
                mesh[c.LIB + ("Tar" if cap else "pale")].append(face)
            for k, n in [(0, 2), (1, 4), (2, 2), (3, 4)]:
                dormer_row(
                    mesh, self.site(i), replace(d, front=k), z, n, 0.762, roof=top
                )
            mechanical(
                mesh,
                [(1625.19, -782.31, 1.125), (1630.58, -782.41, 1.374)],
                level,
            )

        return mesh, panels


group = Stafford(
    "GG", ggpublic, PLANS, wings=SEACOBECK, porches=PORCHES, protected=PROTECTED
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
