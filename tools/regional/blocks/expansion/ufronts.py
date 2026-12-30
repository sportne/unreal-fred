"""U. Charles to Princess Anne above Lewis."""

from . import upublic
from .fronts import BUFF, CREAM, MIST, Block, Design, c, h
from .westfronts import dormers, mechanical, walls

PLANS = {
    2317465: Design("Whitewash", 1, 1, 2, None, "Membrane"),
    2317467: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317472: Design(MIST, 2, 1, 5, 2, c.SLATE, "Mahogany", shutters=True, fold="hip"),
    2317479: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317487: Design("Whitewash", 1, 1, 2, None, "Tar"),
    2317488: Design("Ivory", 1, 1, 1, None, "Tar"),
    2317490: Design("Whitewash", 2, 0, 3, 1, c.SLATE, "Sash", shutters=True),
    2317493: Design(
        CREAM, 2, 2, 5, 2, c.SLATE, "Sash", shutters=True, fold="hip", extra={1: (6, 3)}
    ),
    2317513: Design(
        BUFF, 2, 4, 3, 1, c.SLATE, "Sash", extra={3: (3, None)}, shutters=True
    ),
    2317516: Design(
        BUFF,
        1,
        0,
        6,
        2,
        "Tar",
        "Sash",
        raise_eave=0.907,
        ribbon=True,
        extra={2: (5, 2)},
    ),
    2317522: Design("Whitewash", 1, 0, 1, 0, c.SLATE, "DeepPine", cross=True),
    2317527: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2317534: Design(
        "Whitewash", 3, 2, 5, 2, "pale", "DeepPine", shutters=True, landing=0.164
    ),
}
PORCHES = {
    2317459: (1, 4, c.SLATE),
    2317478: (0, 4, c.SLATE),
    2317494: (4, 2, "Zinc"),
    2317512: (2, 4, c.SLATE),
    2317533: (2, 2, "pale"),
}


class Court(Block):
    def build(self, key):
        if key == "VGIN:2317490":
            pts = h.outline(key)
            seam = tuple(a + (b - a) * 0.482 for a, b in zip(pts[0], pts[5]))
            main = h.sh.Polygon([seam, *pts[:4]])
            rear = h.sh.Polygon([seam, *pts[3:]])
            return self.sections(
                h.footprint(key),
                [
                    (main, self.plans[2317490]),
                    (rear, Design("Whitewash", 1, 1, 3, None, c.SLATE)),
                ],
            )
        mesh, lights = super().build(key)
        if key == "VGIN:2317472":
            wall = walls(h.footprint(key))[1]
            dormers(
                mesh,
                (170.54,),
                -269.21,
                self.grade(wall, wall.w / 2) + 7.127,
                1,
                0.86,
                1.188,
                0.452,
                5.478,
            )
            for u in (165.61, 175.41):
                for v in (-271.81, -276.838):
                    h.kit.stack(mesh, u, v, 26.42, 29.94)
        if key == "VGIN:2317516":
            p = walls(h.footprint(key))[0]
            mechanical(
                mesh,
                [(163, -313, 0.845), (174, -313, 0.768), (175.89, -319, 1.026)],
                self.grade(p, p.w / 2) + 4.377,
            )
        if key == "VGIN:2317534":
            door = next(p for p in lights if p.mat == "HouseDoor")
            j = c.Joinery(mesh, door)
            start = door.depth + 1.317
            j.box(
                c.BRICK, -0.91, 0.91, -1.17, -0.214, start - 0.028, door.depth - 0.015
            )
            j.box("Stone", -0.94, 0.94, -0.214, -0.102, start, door.depth - 0.014)
            # The crossfall is steeper on the northern half of each tread.
            # Keep the landing level and ease the last steps into the path.
            for k in range(1, 4):
                a = start + (k - 1) * 0.34
                b = a + 0.34
                top = lambda x, k=k: -0.102 - 0.112 * k - 0.044 * x * k / 3
                pts = [
                    door.pt(x, z, d)
                    for d in (a, b)
                    for x in (-0.735, 0.735)
                    for z in (-1.053, top(x))
                ]
                for face in ((5, 7, 3, 1), (4, 6, 7, 5), (0, 4, 5, 1), (6, 2, 3, 7)):
                    c.add(mesh, "Stone", *(pts[i] for i in face))
            for u in (133.15, 137.6):
                h.kit.stack(mesh, u, -338.21, 29.55, 32.352)
        return mesh, lights


group = Court("U", upublic, PLANS, PORCHES)
HIDE = ()
BLOCKS = {"U": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
