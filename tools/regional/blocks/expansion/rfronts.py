"""R. Lewis and Amelia between Prince Edward and Charles."""

from . import rpublic
from .fronts import BUFF, CREAM, MIST, PAINT, Block, Design, c, h
from .jfronts import rooflights
from .nfronts import porch
from .westfronts import dormers, east_dormers, walls

YELLOW = PAINT + "SpCream_ca0db26109b2f791"
PLANS = {
    2312765: Design(
        "Whitewash",
        2,
        0,
        3,
        1,
        c.SLATE,
        "Mahogany",
        cross=True,
        cover=True,
        shutters=True,
    ),
    2312776: Design(
        "InfillBrick",
        2,
        2,
        1,
        0,
        c.SLATE,
        "Sash",
        pitch=0.396,
        extra={0: (2, None), 4: (2, None)},
        details=((283.73, -237.89), (283.73, -233.11), (283.73, -228.53)),
    ),
    2317351: Design(CREAM, 2, 1, 3, 1, c.SLATE, "DeepPine", cover=True),
    2317353: Design("InfillBrick", 1, 1, 3, None, "Tar"),
    2317355: Design(
        c.BRICK,
        2,
        2,
        5,
        2,
        c.SLATE,
        "Sash",
        shutters=True,
        extra={0: (3, 1), 4: (3, 1), 7: (4, 2), 9: (4, 1)},
    ),
    2317357: Design(
        c.BRICK, 2, 2, 5, 2, c.SLATE, "Sash", extra={1: (5, 2)}, shutters=True
    ),
    2317359: Design(MIST, 1, 1, 2, 1, c.SLATE),
    2317362: Design("Whitewash", 1, 3, 2, None, "Tar"),
    2317363: Design(
        c.BRICK,
        2,
        2,
        1,
        0,
        c.SLATE,
        "Sash",
        fold="hip",
        extra={0: (1, None), 4: (1, None)},
    ),
    2317364: Design("Limewash", 1, 3, 3, None, "Membrane"),
    2317366: Design(YELLOW, 2, 2, 5, 2, c.SLATE, "DeepPine", shutters=True, cross=True),
    2317367: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317370: Design(MIST, 2, 0, 5, 2, c.SLATE, "Mahogany", fold="hip", shutters=True),
    2317377: Design(
        "Whitewash", 2, 6, 1, 0, "pale", "navy", fold="hip", extra={4: (1, None)}
    ),
    2317385: Design("Whitewash", 1, 2, 2, None, "Zinc"),
    2317386: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2317387: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317390: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317394: Design(
        MIST, 2, 6, 3, 1, c.SLATE, "Sash", fold="hip", extra={8: (3, None)}
    ),
    2317399: Design("Whitewash", 1, 0, 1, None, "pale"),
    2317400: Design("Whitewash", 1, 0, 2, None, "Membrane"),
    2317403: Design("Whitewash", 1, 2, 1, None, "pale"),
    2317405: Design(
        BUFF, 2, 6, 3, 1, "pale", "Sash", extra={4: (1, None), 8: (1, None)}
    ),
    2317406: Design("Limewash", 1, 4, 2, None, "Zinc"),
    2317412: Design(CREAM, 1, 5, 3, 1, c.SLATE, "DeepPine", cover=True),
    2317422: Design(YELLOW, 2, 6, 5, 2, c.SLATE, "Sash", shutters=True),
}
PORCHES = {
    2317365: (2, 4, c.SLATE),
    2317378: (6, 2, "pale"),
    2317393: (4, 2, c.SLATE),
    2317417: (2, 2, "pale"),
}


class West(Block):
    def build(self, key):
        if key == "VGIN:2317355":
            pts = h.outline(key)

            def wing(*indices):
                return h.sh.Polygon([pts[i] for i in indices])

            main = wing(0, 1, 2, 3, 4, 8, 9)
            north = wing(9, 10, 11, 0)
            south = wing(4, 5, 6, 7, 8)
            mesh, lights = self.sections(
                h.footprint(key),
                [
                    (
                        main,
                        Design(
                            c.BRICK,
                            2,
                            2,
                            5,
                            2,
                            c.SLATE,
                            "Sash",
                            shutters=True,
                            extra={5: (4, None)},
                        ),
                    ),
                    (
                        north,
                        Design(
                            "InfillBrick", 2, 1, 4, 1, c.SLATE, "Sash", shutters=True
                        ),
                    ),
                    (
                        south,
                        Design(
                            "InfillBrick", 2, 3, 4, 2, c.SLATE, "Sash", shutters=True
                        ),
                    ),
                ],
            )
            for outline, edge, facing, front in (
                (south, 3, -1, -144.44),
                (south, 1, 1, -137.1),
                (north, 1, 1, -159.16),
            ):
                p = walls(outline)[edge]
                grade = self.grade(p, p.w / 2)
                dormers(
                    mesh,
                    (260.11, 264.8, 269.49),
                    front,
                    grade + 7.218,
                    facing,
                    0.675,
                    0.947,
                    0.371,
                    3.231,
                )
            return mesh, lights
        mesh, lights = super().build(key)
        owner = int(key[5:])
        edges = walls(h.footprint(key))
        if owner in (2312776, 2317363, 2317370, 2317405):
            p = edges[self.plans[owner].front]
            grade = self.grade(p, p.w / 2)
            porch(
                mesh,
                p,
                1.422,
                grade + 2.924,
                4,
                c.SLATE,
                1.23 if owner == 2317370 else 0,
                rpublic,
            )
        if owner == 2317363:
            for u, v in ((282, -178.1), (282, -185.28), (272.92, -182.1)):
                h.kit.stack(mesh, u, v, 26.75, 30.13)
        if owner == 2317366:
            rooflights(mesh, key, self, 6, 2)
        if owner == 2317405:
            wall = edges[6]
            j = c.Joinery(mesh, wall)
            level = self.grade(wall, 3.26)
            for k in range(4):
                h.column(
                    j,
                    0.34 + k * (wall.w - 0.68) / 3,
                    1.082,
                    level + 3.26,
                    level + 6.14,
                    0.116,
                )
            j.box("Ivory", -0.088, wall.w + 0.088, level + 6.14, level + 6.34, 1.38)
            j.box("pale", -0.18, wall.w + 0.18, level + 6.34, level + 6.417, 1.47)
            for t in (0.31, 0.58, 0.91):
                j.box(
                    "Ivory",
                    0.14,
                    wall.w - 0.14,
                    level + 3.3 + t,
                    level + 3.36 + t,
                    1.13,
                    1.05,
                )
        if owner == 2317422:
            east_dormers(
                mesh, 214.917, (-237.41, -231.35), 27.62, 1.642, 1.107, 0.416, 4.358
            )
        return mesh, lights


group = West("R", rpublic, PLANS, PORCHES)
HIDE = ()
BLOCKS = {"R": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
