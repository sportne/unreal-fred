"""X. Caroline to Sophia, Charlotte to Wolfe."""

from collections import defaultdict
from itertools import pairwise

from . import xpublic
from .decks import concrete_floor
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .southfronts import Charlotte
from .westfronts import canopy, mechanical, walls

PLANS = {
    2317067: Design("Whitewash", 1, 0, 1, None, "Tar"),
    2317072: Design(
        BUFF,
        7,
        2,
        8,
        4,
        "Membrane",
        "Sash",
        extra={8: (8, 4)},
        closed=(0, 4, 6, 10),
        ribbon=True,
    ),
    2317080: Design("InfillBrick", 1, 1, 3, None, "Tar"),
    2317084: Design("Ivory", 1, 0, 1, None, "Zinc"),
    2317086: Design(
        c.BRICK, 2, 0, 1, 0, c.SLATE, "Mahogany", cross=True, extra={8: (2, None)}
    ),
    2317134: Design("Whitewash", 1, 0, 2, 1, "pale", "navy", shop="TEA"),
    2317136: Design("InfillBrick", 4, 2, 12, None, "Tar"),
    2317147: Design(
        CREAM, 2, 0, 7, 3, c.SLATE, "Sash", shutters=True, extra={9: (4, 1)}
    ),
    2317151: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317156: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317166: Design(
        c.BRICK, 1, 0, 3, 1, c.SLATE, "DeepPine", details=((-63.711, 380.85),)
    ),
}
WINGS = {
    2317116: (
        Design(CREAM, 2, 0, 3, 1, c.SLATE, "Mahogany", cross=True),
        Design(MIST, 2, 0, 5, 2, c.SLATE, "Sash", shutters=True),
        Design("InfillBrick", 1, 2, 1, None, "Tar"),
    )
}


def deck(shape):
    mesh = defaultdict(list)
    concrete_floor(mesh, shape, xpublic)
    west, south, east, north = walls(shape)
    # Two offset floors. Keep the long dark bays open between real piers.
    for wall in (west, east, north, south):
        j = h.Timber(mesh, wall)
        count = round(wall.w / 5.11)
        for i in range(count):
            x = i * wall.w / count
            j.box(c.BRICK, x, x + 0.721, 6.856, 23.74, 0.005, -0.729)
        for i in range(count):
            a, b = i * wall.w / count, (i + 1) * wall.w / count
            u = c.street(wall.pt((a + b) / 2, 0, 0))[0]
            top = 22.27 if u > -70.84 else 22.80
            for k in range(4):
                z = top - 3.077 * k
                j.box("InfillBrick", a, b, z - 0.317, z + 0.89, 0.081, -0.459)
                j.box("Stone", a, b, z + 0.89, z + 0.983, 0.102, -0.485)
    for wall, height in ((west, 22.27), (east, 22.8)):
        j = h.Timber(mesh, wall)
        for i in range(4):
            z = height - 3.077 * i
            j.box("Stone", 0.264, wall.w - 0.264, z - 0.311, z, -0.303, -19.008)
        j.box(c.BRICK, 0.492, 4.219, 7.2, height + 2.7, -0.221, -4.745)
        j.box("pale", 0.391, 4.346, height + 2.7, height + 2.92, -0.133, -4.816)
    pts = [
        c.xyz(u, v, z)
        for u, v, z in (
            (-68, 414, 22.284),
            (-68, 421.22, 22.284),
            (-73, 421.22, 22.826),
            (-73, 414, 22.826),
        )
    ]
    c.add(mesh, "Stone", *pts)
    return mesh, []


class East(Charlotte):
    def build(self, key):
        if key == "VGIN:2317136":
            return deck(h.footprint(key))
        mesh, panels = super().build(key)
        if key == "VGIN:2317072":
            front = walls(h.footprint(key))[2]
            j = c.Joinery(mesh, front)
            level = self.grade(front, front.w / 2)
            for k in range(7):
                z = level + k * 3.35
                if k:
                    row = sorted(
                        (p for p in panels if p.indices[0] == 2 and p.indices[2] == k),
                        key=lambda p: p.indices[1],
                    )
                    # Connect the glazing with dark spandrels, keeping the full
                    # jambs and glazed openings free.
                    for left, right in pairwise(row):
                        a = (left.indices[1] + 0.5) * front.w / 8 + left.w / 2
                        b = (right.indices[1] + 0.5) * front.w / 8 - right.w / 2
                        j.box("Sash", a, b, z + 0.912, z + 2.631, 0.041, -0.059)
                    j.box("Sash", -0.083, front.w + 0.083, z + 0.563, z + 0.876, 0.228)
                j.box("Sash", -0.083, front.w + 0.083, z + 2.656, z + 2.822, 0.228)
            mechanical(mesh, [(-23, 456, 1.23), (-23, 449, 0.93)], level + 23.57)
        if key == "VGIN:2317147":
            p = walls(h.footprint(key))[0]
            porch(
                mesh,
                p,
                1.355,
                self.grade(p, p.w * 0.5) + 2.963,
                8,
                c.SLATE,
                ground=xpublic,
            )
        if key == "VGIN:2317116":
            from .southfronts import parts

            front = walls(parts(2317116)[1])[0]
            canopy(mesh, front, self.grade(front, front.w / 2) + 2.74, "DeepPine", 1.17)
        return mesh, panels


group = East("X", xpublic, PLANS, WINGS)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"X": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
