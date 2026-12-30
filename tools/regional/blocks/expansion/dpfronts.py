"""Block DP near Littlepage."""

from . import dppublic
from .civic import steps
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = (2309318,)
PORCHES = {2309223: (1, 3, "Zinc"), 2309246: (0, 2, "Zinc"), 2309250: (0, 2, "Zinc")}
PLANS = {
    **secondary((2309305, 2310926, 2310927, 2310928, 2310929, 2310932, 2310933)),
    2309228: house(
        1, c.BRICK, align=1, cross=True, pitch=0.494, extra={3: (3, 1)}, landing=0.585
    ),
    2309260: house(
        0,
        c.BRICK,
        bays=5,
        align=0,
        pitch=0.617,
        stories=1,
        raise_eave=0.609,
        extra={2: (5, None)},
    ),
    2309343: house(6, MIST, bays=1, align=6, extra={8: (1, None)}),
    2310920: house(1, BUFF, "pale", align=1, stories=1),
    2310931: house(4, CREAM, align=4, cross=True),
    2310936: house(6, "Whitewash", bays=2, align=6, extra={4: (1, None)}),
    2310939: house(4, BUFF, align=4, extra={6: (2, None)}),
    2311288: house(1, "Whitewash", "pale", align=1, stories=1),
    2311293: house(2, CREAM, align=2, fold="hip"),
    2311487: house(4, BUFF, align=3, extra={3: (5, None)}),
    2311507: house(6, MIST, align=6, fold="hip"),
}


class Littlepage(District):
    def visitor(self):
        from math import cos, sin, tau

        shape = self.site(2309228)
        edges = walls(shape)
        v = [q.origin[:2] for q in edges]
        facade = edges[1]

        # Intersect the two short returns with the long street-facing wall.
        def cross(k):
            x, y = v[k]
            return facade.pt(
                (y - facade.origin[1]) * facade.n[0]
                - (x - facade.origin[0]) * facade.n[1],
                0,
                0,
            )[:2]

        l, r = cross(7), cross(4)

        def ring(pts, recipe):
            from dataclasses import replace

            start = pts.index(min(pts))
            order = pts[start:] + pts[:start]

            def idx(j):
                return (j - start) % len(pts)

            return h.sh.Polygon(order), replace(
                recipe,
                front=idx(recipe.front),
                align=idx(recipe.align),
                extra={idx(k): v for k, v in recipe.extra.items()},
            )

        center = ring(
            [v[7], l, r, v[4], v[5], v[6]],
            house(
                1,
                c.BRICK,
                align=1,
                cross=True,
                pitch=0.494,
                extra={4: (3, 1), 0: (0, None), 2: (0, None)},
                landing=0.585,
            ),
        )
        low = house(
            1, c.BRICK, align=1, pitch=0.424, stories=1, door=None, raise_eave=0.512
        )
        west = ring([v[0], v[1], l, v[7]], low)
        east = ring([v[4], r, v[2], v[3]], low)
        mesh, panels = self.sections(shape, [west, center, east])
        front = h.plane(l, r)
        entry = next(
            q
            for q in panels
            if q.mat == "HouseDoor" and q.origin[2] > self.grade(q, 0) + 0.23
        )
        steps(mesh, entry, 1.735, 4.782, 4, rise=0.14)
        j = h.Timber(mesh, front)
        mid = front.w / 2
        z = self.grade(front, mid) + 6.82
        height = mid * 0.494
        j.strip("Whitewash", ((0, z), (front.w, z), (mid, z + height)), 0.046, -0.051)
        j.box("Ivory", -0.126, front.w + 0.126, z - 0.145, z + 0.119, 0.251, -0.167)
        for x in (0, front.w):
            j.bar("Ivory", x, z, mid, z + height, 0.188, 0.243)
            j.bar(c.SLATE, x, z + 0.095, mid, z + height + 0.095, 0.071, 0.279)
        for k in range(24):

            def arc(t, s, r):
                return front.pt(
                    mid + r * cos(t * tau / 24), z + 1.027 + r * sin(t * tau / 24), s
                )

            c.add(
                mesh,
                "Ivory",
                arc(k, 0.139, 0.55),
                arc(k + 1, 0.139, 0.55),
                arc(k + 1, 0.139, 0.421),
                arc(k, 0.139, 0.421),
            )
            c.add(
                mesh,
                "Sash",
                arc(k, 0.111, 0.421),
                arc(k + 1, 0.111, 0.421),
                arc(0, 0.111, 0),
            )
        top = entry.origin[2] + entry.h
        for side in (-1, 1):
            x = mid + 0.864 * side
            j.box(
                "Ivory",
                x - 0.136,
                x + 0.136,
                entry.origin[2] - 0.079,
                top + 0.183,
                0.196,
                -0.024,
            )
        j.box(
            "Ivory", mid - 1.152, mid + 1.152, top + 0.071, top + 0.345, 0.315, -0.103
        )
        for off in (1.778, front.w - 1.778):
            u, v, _ = c.street(front.pt(off, 0, -9.837))
            h.kit.stack(mesh, u, v, z - 0.247, z + 3.896, 1.058)
        return mesh, panels

    def build(self, key):
        if key == "VGIN:2309228":
            return self.visitor()
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309260:
            from dataclasses import replace

            for side in (0, 2):
                dormer_row(mesh, self.site(i), replace(d, front=side), z, 3, 0.854)

        return mesh, panels


group = Littlepage("DP", dppublic, PLANS, porches=PORCHES, protected=PROTECTED)
LANDING = (2309219,)
REGIONAL = group.ids + LANDING
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
