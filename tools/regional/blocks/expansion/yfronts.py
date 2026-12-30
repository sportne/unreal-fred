"""Y. Prince Edward to Princess Anne north of Wolfe."""

from . import ypublic
from .civic import steps
from .fronts import BUFF, CREAM, MIST, Block, Design, c, h
from .rfronts import YELLOW
from .westfronts import canopy, mechanical, walls

PLANS = {
    2316825: Design(MIST, 2, 3, 2, 1, c.SLATE, "Sash", cross=True),
    2316840: Design("Whitewash", 1, 1, 2, None, "Zinc"),
    2316844: Design(
        YELLOW, 2, 5, 1, 0, c.SLATE, "Mahogany", extra={3: (1, None), 7: (1, None)}
    ),
    2316846: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2316849: Design("Whitewash", 1, 1, 2, None, "Zinc"),
    2316866: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2316871: Design("Whitewash", 2, 1, 3, 1, c.SLATE, "DeepPine", cross=True),
    2316872: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2316873: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2316879: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2316883: Design(CREAM, 2, 3, 5, 2, c.SLATE, "Sash", shutters=True),
    2316885: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2316890: Design("Ivory", 1, 0, 1, None, "Tar"),
    2316892: Design(
        c.BRICK,
        1,
        1,
        9,
        4,
        "Membrane",
        "Sash",
        extra={0: (13, 6), 2: (11, 4)},
        raise_eave=2.04,
    ),
    2316894: Design(CREAM, 1, 1, 3, None, "Tar"),
    2316899: Design(MIST, 2, 3, 3, 1, c.SLATE, "Sash", cross=True),
    2316904: Design("Ivory", 1, 0, 1, None, "Tar"),
    2316916: Design("Whitewash", 1, 1, 2, None, "Zinc"),
    2316919: Design("Whitewash", 1, 0, 2, None, "Tar"),
    2316923: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2316930: Design(
        c.BRICK,
        2,
        5,
        1,
        0,
        c.SLATE,
        "Sash",
        cross=True,
        landing=1.006,
        raise_eave=0.806,
        extra={3: (1, None), 7: (1, None)},
    ),
    2317019: Design(
        BUFF,
        1,
        8,
        5,
        2,
        "Membrane",
        "Sash",
        extra={0: (6, 2), 5: (8, 4)},
        raise_eave=2.13,
    ),
    2317068: Design(
        "InfillBrick",
        1,
        6,
        6,
        3,
        "Tar",
        "Mahogany",
        extra={7: (5, 2)},
        raise_eave=0.681,
    ),
}
PORCHES = {2316848: (1, 6, "Zinc"), 2316896: (3, 8, "pale")}
PROTECTED = (2316833, 2316881)


class Service(Block):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2316930":
            p = next(p for p in panels if p.mat == "HouseDoor")
            steps(mesh, p, 1.027, 2.386, 7)
        if key == "VGIN:2317019":
            edges = walls(h.footprint(key))
            z = self.grade(edges[8], edges[8].w * 0.5)
            canopy(mesh, edges[0], z + 3.09, "Ivory", 3.52, 1.02, 27.63)
            mechanical(
                mesh, [(149, 423, 1.96), (159, 423, 1.676), (172, 426, 1.355)], z + 5.60
            )
        if key == "VGIN:2316892":
            p = walls(h.footprint(key))[1]
            z = self.grade(p, p.w * 0.5)
            mechanical(mesh, [(275, v, 0.829) for v in (429, 441, 454)], z + 5.51)
        return mesh, panels


group = Service(
    "Y", ypublic, PLANS, PORCHES, [h.footprint(f"VGIN:{i}") for i in PROTECTED]
)
HIDE = ()
BLOCKS = {"Y": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
