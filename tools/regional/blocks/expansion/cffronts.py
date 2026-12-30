"""Block CF near Littlepage."""

from . import cfpublic
from .districtfronts import District, cornice, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, TEAL, Design, c, h
from .nfronts import porch
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2311228: (1, 0, "Whitewash"), 2311977: (1, 0, "Whitewash")}
PLANS = {
    **secondary(
        (
            2311239,
            2311241,
            2311249,
            2311263,
            2311265,
            2311267,
            2311268,
            2311273,
            2311984,
            2311989,
            2311994,
            2311995,
            2311996,
            2312004,
            2312009,
        )
    ),
    2311244: house(1, "Whitewash", align=1, fold="hip", bays=5),
    2311246: Design(
        BUFF,
        1,
        2,
        5,
        2,
        "Tar",
        "Sash",
        faces={1: BLUE, 4: BLUE},
        extra={4: (4, None)},
        workshop=True,
        raise_eave=0.867,
    ),
    2311250: house(7, MIST, align=7, fold="hip", bays=5),
    2311275: house(2, "Whitewash", align=2, extra={11: (3, 1)}),
    2311280: Design(
        TEAL,
        1,
        5,
        5,
        1,
        "Tar",
        "PortWine",
        extra={6: (2, None), 12: (2, None)},
        workshop=True,
        raise_eave=0.841,
    ),
    2311986: Design("Limewash", 1, 2, 3, None, "Zinc", garage=True, align=2),
    2311988: house(
        7, CREAM, bays=1, align=7, cross=True, extra={5: (2, None), 9: (1, None)}
    ),
    2311998: house(5, "Whitewash", align=5),
    2312002: house(7, MIST, align=7),
    2312005: house(9, CREAM, align=9, cross=True),
    2312012: house(7, "Whitewash", align=7),
    2312020: house(10, CREAM, align=10, extra={13: (2, None)}),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311228, 2311977):
            edges = walls(self.site(i))
            side = edges[1]
            z = self.grade(side, side.w / 2) + 3.06
            for wall in edges:
                j = h.Timber(mesh, wall)
                j.box(
                    "redroof" if i == 2311977 else "Ivory",
                    0,
                    wall.w,
                    z + 0.128,
                    z + 0.354,
                    0.045,
                    -0.018,
                )
            for u, v in (
                [(785.6, -13.53), (779.6, -13.53)]
                if i == 2311977
                else [(u, v) for u in (875.5, 870.7) for v in (-25, -30.6)]
            ):
                foot = cfpublic.surface(c.xyz(u, v, 0)[:2])[0] - 0.106
                h.column(h.Timber(mesh, c.east(u, v, 0)), 0, 0, foot, z, 0.176)
        if i in (2311246, 2311280):
            cornice(
                mesh,
                self.site(i),
                d,
                z - 3.47 - d.raise_eave,
                BLUE if i == 2311246 else "redroof",
            )
        if i == 2311246:
            mechanical(mesh, [(848.0, -36.0, 1.37), (853.0, -33.0, 1.06)], z)
            canopy(mesh, p, z - 1.259, BLUE, 1.636)
        if i == 2311250:
            porch(mesh, p, 1.766, z - 3.874, 6, "Zinc", ground=cfpublic)
        if i == 2311244:
            canopy(mesh, p, z - 3.991, "Sash", 1.636)
            h.Timber(mesh, p).box("redroof", 0, p.w, z - 3.385, z - 3.148, 0.237)

        return mesh, panels


group = Littlepage(
    "CF",
    cfpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311275, 2311988, 2311998, 2312002, 2312005, 2312012, 2312020),
)
POOL = (2311256, 2311258)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
