"""Block CZ near Sunken Road."""

from collections import defaultdict

from . import czpublic
from .civic import pediment
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .folded import FoldedRoof
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = (2311122, 2311137)
PORCHES = {2311124: (1, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2311130,
            2311133,
            2311138,
            2311140,
            2311143,
            2311144,
            2311146,
            2311147,
            2311150,
            2311154,
            2311155,
            2311156,
            2311158,
            2311160,
            2311161,
            2311164,
            2311166,
            2311168,
        )
    ),
    2311121: house(3, "Whitewash", align=3, cross=True),
    2311128: house(3, c.BRICK, align=3, fold="hip", extra={0: (7, 3), 7: (3, None)}),
    2311129: house(1, "Whitewash", align=1, cross=True),
    2311131: house(3, c.BRICK, align=3, bays=2, extra={1: (2, None)}),
    2311134: house(3, MIST, align=3, cross=True),
    2311135: house(9, BLUE, align=9, stories=1, door=None),
    2311139: house(3, CREAM, align=3, cross=True),
    2311141: house(0, "Whitewash", bays=5, align=0, extra={5: (3, 1)}),
    2311145: house(3, c.BRICK, align=3, cross=True),
    2311151: house(11, BUFF, align=11, fold="hip"),
    2311152: house(3, "Whitewash", align=3),
    2311157: house(3, BLUE, align=3, cross=True),
    2311159: house(3, c.BRICK, bays=1, extra={5: (1, None)}, align=3, cross=True),
    2311162: house(3, c.BRICK, align=3, bays=2, extra={1: (2, None), 4: (2, 1)}),
    2311163: Design(BLUE, 1, 3, 2, None, "Zinc", align=3, garage=True),
    2311165: house(
        13, "Whitewash", align=13, bays=1, cross=True, extra={15: (2, None)}
    ),
    2311167: house(15, c.BRICK, align=15, bays=2, cross=True),
    2311169: house(
        13, "Whitewash", align=13, bays=1, cross=True, extra={15: (2, None)}
    ),
    2311171: house(13, c.BRICK, align=13, bays=2, cross=True),
    2311188: Design(
        BUFF,
        2,
        3,
        7,
        (1, 5),
        c.SLATE,
        "Sash",
        align=3,
        fold="well",
        pitch=0.835,
        extra={2: (5, 2), 5: (3, 1), 1: (10, 5)},
    ),
}


# Front edge of the projecting entry, in the original wall numbering.
BAYS = {2311159: 5, 2311165: 13, 2311167: 13}


def bay_gable(group, owner, edge):
    """Terminate the main gable behind the bay and give it a lower roof."""
    shape = group.site(owner)
    d = group.plans[owner]
    faces = walls(shape)
    pts = [p.origin[:2] for p in faces]
    main = h.sh.Polygon(pts[:edge] + pts[edge + 2 :])
    bay = h.sh.Polygon(pts[edge - 1 : edge + 3])
    if not main.union(bay).equals(shape) or main.intersection(bay).area > 0:
        raise ValueError(("Check gable division", owner))

    # Keep the original wall runs, grade and openings below both roofs.
    mesh, panels = defaultdict(list), []
    front = faces[d.front]
    level = group.grade(front, front.w / 2)
    base = min(group.grade(p, p.w / 2) for p in faces) - 1
    eave = level + d.floors * 3.35 + 0.12
    cap = eave - 0.245
    for i, p in enumerate(faces):
        group.facade(mesh, panels, p, i, d, base, level, cap)

    a, b = faces[d.align].n
    x, y = faces[edge].n
    roof = FoldedRoof(main, 0, 1, eave, (-b, a) if d.cross else (a, b), d.pitch)
    lower = FoldedRoof(bay, 0, 1, eave, (-y, x), 0.361)
    roof.mesh(mesh, d.roof)
    lower.mesh(mesh, d.roof)
    for p in walls(main):
        roof.verge(mesh, p, d.wall, cap)
    # The main gable wall closes the joint behind the lower ridge.
    for p in faces[edge - 1 : edge + 2]:
        lower.verge(mesh, p, d.wall, cap)
    return mesh, panels


class Sunken(District):
    def build(self, key):
        i = int(key[5:])
        if i in BAYS:
            return bay_gable(self, i, BAYS[i])
        mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311188:
            from dataclasses import replace

            dormer_row(mesh, self.site(i), d, z, 3, 0.706)
            dormer_row(mesh, self.site(i), replace(d, front=5), z, 1, 0.814)
            # The plateau sits on the shorter axis of the eave boundary.
            top = FoldedRoof(self.site(i), 0, d.fold, z, p.n, d.pitch)
            units = [(912.63, 20.51, 1.325), (918.72, 20.19, 1.034)]
            mechanical(mesh, units, top.height(c.xyz(915, 20, 0)[:2]))
            east = walls(self.site(i))[2]
            pediment(mesh, east, z - 0.074, 6.672, 2.767, 3.653, c.SLATE, "Ivory")
            for q in walls(self.site(i)):
                h.Timber(mesh, q).box("Ivory", 0, q.w, z - 0.233, z + 0.032, 0.196)

        return mesh, panels


group = Sunken(
    "CZ",
    czpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311121, 2311129, 2311134, 2311139, 2311145, 2311151, 2311152, 2311157),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
