"""W. Charlotte to Wolfe between Caroline and Princess Anne."""

from . import wpublic
from .civic import lantern, pediment, walls
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .southfronts import Charlotte
from .westfronts import mechanical

PLANS = {
    2317013: Design(
        c.BRICK,
        2,
        2,
        3,
        1,
        c.SLATE,
        "Sash",
        fold="well",
        extra={9: (4, 1), 10: (5, 1)},
    ),
    2317041: Design("Ivory", 1, 1, 1, None, "Tar"),
    2317056: Design("Whitewash", 1, 1, 4, None, "pale"),
    2317089: Design(
        c.BRICK,
        2,
        2,
        3,
        1,
        c.SLATE,
        "Sash",
        fold="well",
        extra={14: (3, 1), 18: (10, 5), 19: (5, 3)},
        raise_eave=1.092,
    ),
    2317092: Design("Whitewash", 1, 1, 1, None, "Tar"),
}
PORCHES = {2317059: (0, 4, c.SLATE)}
WINGS = {
    2317054: (
        Design("Whitewash", 1, 6, 3, 1, "pale", "Sash", closed=(7,)),
        Design(
            BUFF,
            2,
            6,
            8,
            3,
            "pale",
            "DeepPine",
            extra={5: (4, 1)},
            fold="hip",
            shutters=True,
        ),
    ),
    2317126: (
        Design(
            BUFF,
            4,
            14,
            6,
            2,
            "Membrane",
            "Sash",
            extra={16: (3, 1), 19: (9, 4), 2: (10, 5)},
            shop="STORIES",
            raise_eave=0.48,
        ),
        Design(
            MIST,
            2,
            8,
            3,
            1,
            c.SLATE,
            "Mahogany",
            sections=((CREAM, "navy", "TEA"), (MIST, "Sash", "ARTS")),
            shop="ARTS",
        ),
    ),
}


class Court(Charlotte):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2317089":
            edges = walls(h.footprint(key))
            z = self.grade(edges[2], edges[2].w / 2) + 7.912
            lantern(mesh, 76.15, 396.41, z + 2.62, 1.228, 1.512, 1.69)
            for i in (2, 14):
                pediment(mesh, edges[i], z + 0.338, 8.069, 1.612, 5.326)
            ends = h.outline(key)
            pediment(mesh, h.plane(ends[6], ends[11]), z - 0.059, 9.633, 2.138, 5.955)
            mechanical(
                mesh, [(71.512, 389.27, 0.846), (71.923, 400.383, 0.766)], z + 2.58
            )
        if key == "VGIN:2317013":
            front = walls(h.footprint(key))[2]
            z = self.grade(front, front.w / 2) + 6.82
            pediment(mesh, front, z - 0.053, 9.722, 2.228, 7.263)
            mechanical(
                mesh, [(68.41, 458.24, 1.022), (72.744, 455.11, 0.846)], z + 2.58
            )
        if key == "VGIN:2317126":
            z = next(p.origin[2] for p in panels if p.mat == "HouseDoor") + 14.206
            mechanical(mesh, [(26, 395, 1.46), (34, 395, 1.48), (43, 385, 1.171)], z)
        return mesh, panels


group = Court("W", wpublic, PLANS, WINGS, PORCHES)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"W": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
