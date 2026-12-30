"""M. South William, continuing to George."""

from . import mpublic
from .fronts import Design, c, h
from .westfronts import William, canopy, mechanical, tiers, walls

PLANS = {
    2317237: Design(
        c.BRICK,
        4,
        0,
        6,
        4,
        "Tar",
        "Sash",
        closed=(1, 2, 5, 6),
        extra={3: (3, None), 4: (3, 1), 7: (2, None)},
    ),
    2317243: Design("Limewash", 1, 3, 5, 2, "Zinc"),
    2317254: Design("InfillBrick", 1, 0, 1, 0, "Tar"),
    2317264: Design(
        c.BRICK,
        2,
        3,
        4,
        2,
        "Membrane",
        "PortWine",
        shop="SPICE",
        extra={0: (11, 6)},
        gable=6.45,
    ),
    2317266: Design("Limewash", 2, 3, 2, 0, c.SLATE, "navy", shop="TEA"),
    2317270: Design(c.BRICK, 2, 3, 1, None, "Tar"),
    2317273: Design(
        c.BRICK,
        2,
        7,
        3,
        1,
        "Membrane",
        "Sash",
        extra={0: (5, 2), 3: (4, 1)},
        ribbon=True,
    ),
    2317275: Design(c.BRICK, 2, 3, 1, None, "Tar"),
}
WINGS = {
    2317283: {
        28.9: Design(
            "Whitewash",
            2,
            7,
            5,
            2,
            "Membrane",
            "DeepPine",
            shop="STORIES",
            extra={6: (5, 2)},
        ),
        24.8: Design("InfillBrick", 1, 6, 8, 4, c.SLATE, "DeepPine", raise_eave=0.32),
    }
}


class SouthWilliam(William):
    def build(self, key):
        mesh, panels = super().build(key)
        owner = int(key[5:])
        if owner == 2317283:
            front = walls(tiers(owner)[28.9])
            level = self.grade(front[7], front[7].w / 2)
            canopy(mesh, front[7], level + 2.657, "DeepPine", 1.46, -1.46)
            canopy(mesh, front[6], level + 2.657, "DeepPine", 1.46)
            # Rotate the three recessed dormers onto the Charles slope.
            back = walls(tiers(owner)[24.8])[6]
            foot = self.grade(back, back.w / 2)
            from collections import defaultdict

            unit = defaultdict(list)
            c.dormer(unit, 0, 0, 0, 0.786, 1.188, 0.4, 4.94)
            for v in (28.65, 33.73, 38.81):
                x, y, z = c.xyz(211.66, v, foot + 4.092)
                for path, faces in unit.items():
                    for tri, uv, col in faces:
                        mesh[path].append(
                            (
                                tuple(
                                    (100 * x - a, -100 * y - b, 100 * z + d)
                                    for a, b, d in tri
                                ),
                                uv,
                                col,
                            )
                        )
            return mesh, panels
        edges = walls(h.footprint(key))
        wall = edges[PLANS[owner].front]
        level = self.grade(wall, wall.w / 2)
        if owner == 2317264:
            canopy(mesh, edges[2], level + 2.722, "Ivory", 1.43, 0.1, 22.05)
        if owner == 2317273:
            for edge in (edges[0], edges[3], edges[4], edges[7]):
                j = c.Joinery(mesh, edge)
                for z in (4.078, 6.042):
                    j.box("Ivory", 0, edge.w, level + z, level + z + 0.184, 0.122)
        if owner == 2317237:
            mechanical(
                mesh,
                [(u, v, 1.12) for v in (73, 80, 92) for u in (278, 283)],
                level + 13.52,
            )
            for i in (0, 4, 7):
                edge = edges[i]
                j = c.Joinery(mesh, edge)
                for z in (3.17, 9.927, 13.19):
                    j.box("InfillBrick", 0, edge.w, level + z, level + z + 0.18, 0.178)
        return mesh, panels


group = SouthWilliam("M", mpublic, PLANS, WINGS)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"M": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
