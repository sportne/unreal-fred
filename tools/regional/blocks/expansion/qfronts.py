"""Q. Prince Edward to Princess Anne, south of Hanover."""

from . import qpublic
from .civic import lantern, walls
from .fronts import BUFF, CREAM, Design, c, h, sh
from .nfronts import porch
from .southfronts import Charlotte, parts

PLANS = {
    2317006: Design(
        CREAM,
        2,
        2,
        1,
        0,
        "redroof",
        "Mahogany",
        extra={9: (4, 2)},
        shutters=True,
        raise_eave=0.481,
    ),
    2317031: Design("Whitewash", 1, 3, 1, None, "Tar"),
    2317038: Design("Whitewash", 2, 0, 5, 2, "redroof", "DeepPine", shutters=True),
    2317044: Design("Limewash", 1, 1, 2, None, c.SLATE),
    2317052: Design("InfillBrick", 1, 1, 2, 1, "Tar"),
    2317070: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2317071: Design(CREAM, 2, 0, 3, 1, "redroof", "Sash", shutters=True, cover=True),
    2317077: Design("Limewash", 1, 1, 1, None, "Tar"),
    2317085: Design("Whitewash", 1, 5, 1, None, "Zinc"),
    2317093: Design("InfillBrick", 1, 0, 1, None, "Zinc"),
    2317097: Design(
        "CoalBrick", 1, 3, 5, 2, "Tar", "Sash", ribbon=True, extra={0: (5, 2)}
    ),
    2317104: Design(c.BRICK, 1, 0, 4, 2, "Tar"),
    2317105: Design("Ivory", 1, 1, 1, None, "Tar"),
    2317106: Design("Whitewash", 1, 0, 2, None, "Zinc"),
    2317107: Design(
        CREAM,
        2,
        10,
        3,
        1,
        "redroof",
        "Sash",
        extra={7: (4, 1)},
        shutters=True,
        cover=True,
    ),
    2317110: Design("Whitewash", 1, 1, 2, None, "Zinc"),
    2317112: Design("Whitewash", 2, 8, 3, 1, c.SLATE, "navy"),
    2317117: Design(
        c.BRICK,
        2,
        19,
        5,
        2,
        c.SLATE,
        "Sash",
        shutters=True,
        fold="hip",
        extra={15: (3, 1), 17: (3, None), 0: (2, 1)},
    ),
    2317119: Design("Whitewash", 1, 1, 3, 1, c.SLATE),
    2317124: Design("Whitewash", 1, 2, 1, None, "Tar"),
    2317125: Design(
        "Whitewash", 2, 2, 3, 1, c.SLATE, "Mahogany", shutters=True, cover=True
    ),
    2317127: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317128: Design(CREAM, 2, 2, 3, 1, "redroof", "Sash", shutters=True),
    2317137: Design(c.BRICK, 2, 15, 3, 1, c.SLATE, "Mahogany", shutters=True),
    2317142: Design(CREAM, 2, 1, 1, None, c.SLATE),
    2317149: Design(
        "Whitewash", 2, 15, 1, 0, c.SLATE, "Sash", extra={13: (2, None), 2: (2, None)}
    ),
    2317158: Design(
        "Whitewash",
        1,
        2,
        5,
        2,
        c.SLATE,
        "Mahogany",
        cover=True,
        chapel=True,
        raise_eave=3.19,
        pitch=0.336,
    ),
    2317161: Design(c.BRICK, 2, 6, 5, None, "Tar"),
    2317165: Design("InfillBrick", 2, 0, 1, None, "Tar"),
    2317171: Design("InfillBrick", 1, 6, 1, None, "Tar"),
    2317174: Design(c.BRICK, 1, 4, 2, None, "Tar"),
}
PORCHES = {
    2317028: (0, 4, "redroof"),
    2317113: (2, 4, c.SLATE),
    2317115: (3, 2, c.SLATE),
    2317144: (3, 4, c.SLATE),
    2317153: (7, 5, c.SLATE),
}
WINGS = {
    2317139: (
        Design(
            c.BRICK,
            2,
            27,
            5,
            2,
            "Tar",
            "Mahogany",
            extra={2: (8, 5), 24: (5, 1), 33: (1, None)},
            raise_eave=1.64,
            round_heads=(27,),
        ),
        Design("InfillBrick", 2, 1, 6, 2, "Membrane"),
        Design(BUFF, 2, 1, 8, 4, "pale", "Mahogany", fold="hip", raise_eave=1.083),
    )
}
PROTECTED = (2317057, 2317129, 2317132)
POOL = (2317100,)


class Hanover(Charlotte):
    def build(self, key):
        if key == "VGIN:2317104":
            # The public surface owns the inset pool and the adjacent terrace.
            mask = sh.Polygon(
                [
                    c.xyz(u, v, 0)[:2]
                    for u, v in ((243.2, 279), (254, 279), (254, 300), (243.2, 300))
                ]
            )
            return self.piece(
                sh.orient_polygons(h.footprint(key).intersection(mask)), PLANS[2317104]
            )
        mesh, panels = super().build(key)
        if key == "VGIN:2317139":
            wall = walls(parts(2317139)[0])[27]
            z = self.grade(wall, wall.w * 0.5) + 8.46
            j = h.Timber(mesh, wall)
            a, b = wall.w * 0.5, wall.w
            j.strip(
                c.BRICK, ((0, z - 0.014), (b, z - 0.014), (a, z + 5.23)), 0.017, -19.6
            )
            for end in (0, b):
                j.bar("Ivory", end, z, a, z + 5.23, 0.175, 0.103)
                points = [
                    wall.pt(x, y, d)
                    for x, y, d in (
                        (end, z + 0.08, 0.126),
                        (a, z + 5.31, 0.126),
                        (a, z + 5.31, -19.62),
                        (end, z + 0.08, -19.62),
                    )
                ]
                c.add(mesh, c.SLATE, *points[:: 1 if end == 0 else -1])
            for u in (154.93, 165.69):
                lantern(mesh, u, 252.68, z + 0.16, 2.38, 4.51, 4.226, c.BRICK, n=4)
            lantern(
                mesh,
                185.56,
                250.877,
                z + 0.14,
                2.881,
                2.765,
                2.45,
                c.BRICK,
                "redroof",
                16,
                False,
            )
            for p in panels:
                if p.indices[0] == 27 and p.mat == "HouseDoor":
                    entry = c.Joinery(mesh, p)
                    for side in (-0.948, 0.948):
                        h.column(entry, side, 0.583, -0.165, 2.844, 0.134)
                    entry.box("Ivory", -1.247, 1.247, 2.844, 3.055, 1.007)
                    entry.box(c.SLATE, -1.28, 1.28, 3.055, 3.158, 1.073)
                    entry.strip(
                        "Ivory", ((-1.264, 3.158), (1.264, 3.158), (0, 3.902)), 1.036
                    )
                    for x in (-1.345, 1.345):
                        entry.bar(c.SLATE, x, 3.15, 0, 3.95, 0.118, 1.163)
        if key == "VGIN:2317117":
            edge = walls(h.footprint(key))[19]
            porch(
                mesh,
                edge,
                1.483,
                self.grade(edge, edge.w / 2) + 6.52,
                4,
                "Ivory",
                1.573,
            )
            h.kit.stack(mesh, 261.64, 262.12, 27.49, 30.945)
        return mesh, panels


group = Hanover("Q", qpublic, PLANS, WINGS, PORCHES)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {"Q": tuple(sorted((*group.ids, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
