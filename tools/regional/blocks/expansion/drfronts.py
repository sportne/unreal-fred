"""Block DR around Cobblestone."""

from . import drpublic
from .cobblestone import Cobblestone, apartment
from .districtfronts import (
    house,
    secondary,
)
from .fronts import BUFF, Design, c, h
from .westfronts import walls


class RailCourt(Cobblestone):
    def build(self, key):
        if key != "VGIN:2315800":
            return super().build(key)
        from dataclasses import replace

        shape = self.site(2315800)
        edges = walls(shape)

        def ring(offset):
            west, east = edges[3], edges[1]
            return (
                west.pt(west.w * (1 - offset), 0, 0)[:2],
                east.pt(east.w * offset, 0, 0)[:2],
            )

        def section(a, b, plan):
            left, right = ring(a)
            end_left, end_right = ring(b)
            pts = [left, right, end_right, end_left]
            start = pts.index(min(pts))

            def idx(i):
                return (i - start) % 4

            return h.sh.Polygon(pts[start:] + pts[:start]), replace(
                plan,
                front=idx(plan.front),
                align=idx(plan.align),
                extra={idx(j): x for j, x in plan.extra.items()},
            )

        brick = Design(
            c.BRICK,
            2,
            0,
            5,
            2,
            "Zinc",
            "Sash",
            align=0,
            pitch=0.301,
            extra={1: (4, None), 3: (4, None), 2: (0, None)},
        )
        south = section(0, 0.192, brick)
        mid = section(
            0.192,
            0.523,
            Design(
                BUFF,
                1,
                1,
                6,
                None,
                "Zinc",
                align=1,
                pitch=0.212,
                extra={0: (0, None), 2: (0, None)},
            ),
        )
        bays = section(0.523, 1, PLANS[2315800])
        mesh, panels = self.sections(shape, (south, mid, bays))
        for pane in panels:
            if pane.w < 2.6:
                continue
            q = h.plane(
                pane.pt(-2.146, 0, pane.depth)[:2], pane.pt(2.146, 0, pane.depth)[:2]
            )
            top = pane.origin[2] + pane.h + 0.277
            j = h.Timber(mesh, q)
            for s in (0.145, 4.147):
                j.box("Sash", s - 0.057, s + 0.057, top - 0.118, top, 0.936, -0.034)
            for k in range(7):
                j.box(
                    "Sash",
                    0,
                    q.w,
                    top,
                    top + 0.081,
                    0.147 + k * 0.142,
                    0.014 + k * 0.142,
                )
        return mesh, panels


PROTECTED = ()
PORCHES = {2315744: (1, 4, "Zinc")}
PLANS = {
    **secondary(()),
    2315738: apartment(2315738),
    2315749: house(
        1, "Whitewash", roof="tan", align=1, stories=1, bays=5, extra={3: (5, 2)}
    ),
    2315776: apartment(2315776),
    2315800: Design(
        BUFF,
        1,
        1,
        5,
        None,
        "Zinc",
        align=1,
        pitch=0.212,
        garage=True,
        service_finish="Sash",
        extra={0: (0, None), 2: (3, None)},
    ),
}

group = RailCourt("DR", drpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2315756, 2315758)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
