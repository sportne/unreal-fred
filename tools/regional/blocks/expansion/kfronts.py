"""K. Charles and Princess Anne between Amelia and Lewis."""

from dataclasses import replace

from . import kpublic
from .fronts import Block, Design, c, h

PLANS = {
    2317369: Design("Whitewash", 1, 2, 1, None, "Zinc"),
    2317373: Design(c.BRICK, 2, 7, 5, 2, c.SLATE, "Sash", shutters=True, landing=0.185),
    2317374: Design("Whitewash", 1, 12, 4, 1, "Zinc"),
    2317375: Design("cream", 1, 1, 1, None, "redroof"),
    2317381: Design(c.BRICK, 1, 2, 3, 1, "Zinc", "DeepPine"),
    2317382: Design("InfillBrick", 1, 0, 1, None, "Zinc"),
    2317389: Design(
        c.BRICK, 2, 1, 3, 1, c.SLATE, "Sash", cover=True, shutters=True, cross=True
    ),
    2317391: Design("InfillBrick", 1, 0, 1, 0, "Tar"),
    2317392: Design("WeatheredLime", 1, 19, 2, 1, "Tar"),
    2317396: Design(
        "Limewash", 2, 1, 5, 2, c.SLATE, "DeepPine", shutters=True, cover=True
    ),
    2317404: Design("Whitewash", 1, 2, 1, None, "Zinc"),
    2317409: Design("Whitewash", 1, 6, 2, None, "pale"),
    2317410: Design("InfillBrick", 1, 1, 2, 1, c.SLATE),
    2317411: Design(
        "Whitewash", 2, 0, 3, 0, c.SLATE, "navy", cover=True, details=((188.2, -199.8),)
    ),
    2317414: Design("Whitewash", 2, 1, 2, 0, "redroof", "Sash", cross=True),
    2317415: Design("cream", 1, 2, 1, 0, "Zinc"),
    2317420: Design("Whitewash", 1, 0, 1, 0, "pale"),
    2317429: Design(
        "Whitewash", 2, 8, 5, 2, c.SLATE, "Sash", shutters=True, cover=True
    ),
    2317431: Design("Limewash", 1, 1, 1, 0, "Zinc"),
    2317434: Design("Whitewash", 1, 1, 4, 0, c.SLATE, "Mahogany"),
    2317437: Design(
        "Whitewash",
        2,
        0,
        5,
        2,
        c.SLATE,
        "Sash",
        shutters=True,
        fold="hip",
        landing=0.29,
    ),
    2317444: Design("Whitewash", 1, 0, 1, None, "redroof"),
    2317450: Design("Whitewash", 1, 0, 1, None, "redroof"),
    2317461: Design(
        c.BRICK,
        2,
        6,
        3,
        1,
        c.SLATE,
        "Sash",
        extra={4: (3, None), 10: (2, None), 3: (3, None)},
        fold="hip",
        landing=0.53,
    ),
}
PORCHES = {2317397: (0, 2, "Zinc")}
POOL = (2317438, 2317442)
RETAINED = 2317419
# depth, number of rises, step width, shaft count, height of entablature
PORTICOS = {
    2317373: (2.34, 4, 2.38, 6, 6.38),
    2317437: (2.00, 2, 2.20, 6, 3.04),
    2317461: (2.36, 4, 2.32, 4, 2.83),
}


def portico(mesh, panel, wall, owner):
    depth, steps, width, posts, head = PORTICOS[owner]
    paint = "redroof" if owner == 2317461 else c.SLATE
    start = panel.origin[2] - 0.102
    if owner == 2317461:
        wall = replace(wall, origin=wall.pt(-0.79, 0, 0), w=wall.w + 1.58)
    j = c.Joinery(mesh, wall)
    x = wall.w / 2
    j.box(c.BRICK, 0, wall.w, start - 1.34, start - 0.082, depth)
    j.box("Stone", -0.03, wall.w + 0.03, start - 0.082, start, depth + 0.022)
    toe = depth + (steps - 1) * 0.346
    grade = min(
        kpublic.surface(wall.pt(x + offset, 0, toe)[:2])[0]
        for offset in (-width / 2, 0, width / 2)
    )
    rise = (start - grade) / steps
    if not 0.11 < rise < 0.184:
        raise ValueError(("Check porch pitch", owner, rise))
    for i in range(1, steps):
        tread = start - i * rise
        d = depth + i * 0.346
        j.box(
            "Stone",
            x - width / 2,
            x + width / 2,
            grade - 0.33,
            tread,
            d,
            d - 0.346 - 0.01,
        )
    if owner == 2317461:
        centers = (0.36, 1.47, wall.w - 1.47, wall.w - 0.36)
    else:
        centers = [
            min(max(0.32, n * wall.w / (posts - 1)), wall.w - 0.32)
            for n in range(posts)
        ]
    for s in centers:
        h.column(
            j,
            s,
            depth - 0.34,
            start,
            start + head,
            0.207 if owner == 2317373 else (0.171 if owner == 2317461 else 0.136),
        )
    height = start + head
    j.box("Ivory", -0.05, wall.w + 0.05, height, height + 0.22, depth + 0.05)
    j.box("cream", -0.12, wall.w + 0.12, height + 0.22, height + 0.305, depth + 0.14)
    if owner == 2317373:
        h.Timber(mesh, wall).strip(
            "Ivory",
            ((0, height + 0.305), (wall.w, height + 0.305), (x, height + 1.89)),
            depth + 0.1,
            -0.015,
        )
        for a, b in ((0, x), (wall.w, x)):
            j.bar("Ivory", a, height + 0.305, b, height + 1.89, 0.126, depth + 0.245)
            j.bar(paint, a, height + 0.414, b, height + 2.0, 0.106, depth + 0.29)
    elif owner == 2317461:
        # A low standing seam roof finishes just below the second storey sills.
        top = height + 0.305
        j.box(paint, -0.24, wall.w + 0.24, top, top + 0.136, depth + 0.26)

        def q(x, d):
            return wall.pt(x, top + 0.637 - d * 0.192, d)

        for a, b in (
            (-0.24, wall.w + 0.24),
            *((x * 0.51, x * 0.51 + 0.033) for x in range(14)),
        ):
            offset = 0.0 if a < 0 else 0.024
            pts = [
                q(x, d)
                for x, d in (
                    (a, depth + 0.26),
                    (b, depth + 0.26),
                    (b, -0.02),
                    (a, -0.02),
                )
            ]
            c.add(mesh, paint, *((u, v, z + offset) for u, v, z in pts))
        for x in (-0.24, wall.w + 0.24):
            side = [q(x, -0.02), q(x, depth + 0.26), wall.pt(x, top + 0.136, -0.02)]
            c.add(mesh, paint, *side[:: 1 if x > 0 else -1])
    else:
        j.box(paint, -0.18, wall.w + 0.18, height + 0.305, height + 0.412, depth + 0.21)


def gazebo(mesh, walls):
    # The small octagonal plan needs a bearing at each corner.
    center = c.xyz(158.15, -176.98, 24.28)
    for p in walls:
        j = h.Timber(mesh, p)
        h.column(j, 0, 0, kpublic.surface(p.origin[:2])[0] - 0.072, 22.83, 0.106)
        j.box("Ivory", 0, p.w, 22.83, 23.03, 0.111, -0.111)
        a, b = p.pt(0, 23.03, 0), p.pt(p.w, 23.03, 0)
        c.add(mesh, "sage", a, b, center)
        underside = [(x, y, z - 0.055) for x, y, z in (center, b, a)]
        c.add(mesh, "Ivory", *underside)
        c.add(mesh, "Flashing", underside[2], underside[1], b, a)


class West(Block):
    def build(self, key):
        owner = int(key[5:])
        pts = h.outline(key)
        if owner == 2317397:
            from collections import defaultdict

            mesh = defaultdict(list)
            gazebo(
                mesh, [h.plane(p, pts[(i + 1) % len(pts)]) for i, p in enumerate(pts)]
            )
            return mesh, []
        if owner == 2317373:
            # Low garage and tall house retain the two ends of the source plan.
            main, rear = (
                h.sh.Polygon([pts[i] for i in indices])
                for indices in (
                    (6, 7, 8, 9, 10, 5),
                    (0, 1, 2, 3, 4, 5, 10, 11, 12, 13, 14, 15),
                )
            )
            if not main.union(rear).equals(h.footprint(key)):
                raise ValueError("Check Amelia division")
            mesh, panels = self.piece(main, replace(self.plans[owner], front=1))
            garage, doors = self.piece(
                rear,
                Design(
                    c.BRICK,
                    1,
                    0,
                    3,
                    1,
                    c.SLATE,
                    "DeepPine",
                ),
            )
            height = self.grade(h.plane(pts[0], pts[1]), 3.89) + 3.47
            for v in (-163.51, -160.93, -158.35):
                c.dormer(garage, 187.4, v, height + 0.217, 0.59, 0.99, 0.39, 5.31)
            for path, faces in garage.items():
                mesh[path].extend(faces)
            panels.extend(doors)
            for u in (164.69, 178.32):
                h.kit.stack(mesh, u, -147.28, 29.05, 30.79, 0.98)
        elif owner == 2317461:
            # The surveyed eave projects across the accessible Lewis walk.
            # Set the narrow return back inside the estimated lot line.
            points = list(pts)
            for i in (11, 12):
                u, v, _ = c.street((*points[i], 0))
                if not -243.5 < v < -243.3:
                    raise ValueError("Recheck Lewis eave")
                points[i] = c.xyz(u, -241.45, 0)[:2]
            mesh, panels = self.piece(h.sh.Polygon(points), self.plans[owner])
        else:
            mesh, panels = super().build(key)
        if owner in PORTICOS:
            i = self.plans[owner].front
            wall = h.plane(pts[i], pts[i + 1])
            door = next(p for p in panels if p.mat == "HouseDoor")
            portico(mesh, door, wall, owner)
        if owner == 2317389:
            for v in (-148.67, -154.52, -160.71):
                c.dormer(mesh, 149.26, v, 26.19, 0.609, 0.76, 0.28, 2.48)
        if owner == 2317411:
            h.kit.stack(mesh, 179.5, -200, 29.0, 30.95)
        if owner == 2317429:
            for v in (-185.1, -199.54):
                h.kit.stack(mesh, 117.73, v, 27.06, 30.28)
        return mesh, panels


group = West("K", kpublic, PLANS, PORCHES, retained=(h.footprint("VGIN:2317419"),))
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {"K": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
