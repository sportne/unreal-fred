"""Block EY near College."""

from dataclasses import replace

from . import eypublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .folded import FoldedRoof
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .southfronts import parts
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2310071: (1, 0, "Zinc"),
    2310934: (1, 2, "Zinc"),
    2310952: (1, 4, "Zinc"),
    2310975: (3, 2, "Zinc"),
    2310980: (3, 4, "Zinc"),
    2310997: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310001,
            2310050,
            2310056,
            2310058,
            2310059,
            2310064,
            2310068,
            2310099,
            2310935,
            2310938,
            2310941,
            2310942,
            2310943,
            2310944,
            2310967,
            2310968,
            2310970,
            2310982,
            2310986,
            2310991,
            2310994,
            2310996,
            2311028,
            2311038,
            2311040,
            2311081,
            2311084,
        )
    ),
    2309998: house(3, c.BRICK, "sage", align=7, fold="hip", extra={5: (3, None)}),
    2310081: house(6, MIST, align=6, door=None, bays=5),
    2310098: Design(
        BUFF, 1, 1, 5, 2, "redroof", align=1, pitch=0.363, extra={2: (3, None)}
    ),
    2310109: Design(
        BUFF,
        2,
        11,
        10,
        (2, 7),
        "sage",
        "Sash",
        align=11,
        fold="hip",
        extra={3: (5, 2), 5: (5, None), 0: (6, 2)},
    ),
    2310937: house(1, c.BRICK, "sage", align=5, pitch=0.477, extra={3: (3, None)}),
    2310940: house(1, CREAM, "Zinc", align=1, fold="hip", bays=5, extra={3: (2, None)}),
    2310956: Design("Whitewash", 1, 3, 3, None, "Zinc", garage=True, align=3),
    2310971: Design(
        c.BRICK,
        2,
        17,
        3,
        1,
        "sage",
        "Sash",
        align=17,
        extra={
            15: (3, None),
            19: (3, None),
            20: (0, None),
            43: (9, None),
            44: (0, None),
        },
    ),
    2310981: Design(BUFF, 1, 1, 3, 1, "Zinc", align=1, extra={7: (4, 2)}),
    2310984: Design(CREAM, 1, 1, 3, 1, "sage", align=1, fold="hip"),
    2311025: Design(
        c.BRICK,
        2,
        19,
        1,
        0,
        "sage",
        "Sash",
        fold="hip",
        align=49,
        extra={5: (3, 1), 9: (2, 1), 29: (2, 0), 33: (3, 1), 47: (3, 1), 51: (3, 1)},
        pitch=0.417,
    ),
    2311034: house(4, BUFF, align=0, fold="hip"),
    2311043: house(4, MIST, align=0, bays=2),
    2311050: Design(
        "InfillBrick",
        3,
        3,
        10,
        (2, 7),
        "tan",
        "Sash",
        align=3,
        pitch=0.266,
        balconies=(0, 3),
        alternating=(0, 3),
        extra={0: (10, (2, 7))},
    ),
    2311053: Design("Stone", 1, 1, 6, 2, "redroof", align=1, workshop=True),
    2311069: Design(
        CREAM, 2, 0, 5, 2, "sage", align=0, extra={4: (2, 1), 7: (3, None)}
    ),
    2311094: Design(
        c.BRICK,
        3,
        2,
        19,
        (4, 9, 14),
        "tan",
        "Sash",
        align=2,
        pitch=0.291,
        extra={8: (9, 4), 4: (5, None), 12: (5, None), 14: (0, None)},
    ),
    2311113: Design(
        "InfillBrick",
        3,
        2,
        10,
        (2, 7),
        "tan",
        "Sash",
        align=2,
        pitch=0.266,
        balconies=(0, 2),
        alternating=(0, 2),
        extra={0: (10, (2, 7))},
    ),
}


def apartments(front, back):
    return Design(
        "InfillBrick",
        3,
        front,
        3,
        1,
        "tan",
        "Sash",
        align=front,
        pitch=0.243,
        balconies=(front, back),
        alternating=(front, back),
        extra={back: (3, 1)},
    )


# The published divisions run north to south through each attached row
# and downhill to uphill through the three offset apartment ranges.
WINGS = {
    2310069: (
        Design(
            BUFF,
            3,
            0,
            2,
            0,
            c.SLATE,
            "Sash",
            align=0,
            pitch=0.346,
            extra={4: (2, None), 5: (3, None)},
        ),
        Design(
            BUFF,
            3,
            0,
            3,
            2,
            "tan",
            "Mahogany",
            align=0,
            pitch=0.508,
            extra={4: (3, None)},
        ),
        Design(
            BUFF,
            2,
            4,
            4,
            1,
            "sage",
            align=4,
            pitch=0.565,
            extra={0: (1, None), 2: (3, 1), 5: (3, None), 6: (8, None)},
        ),
    ),
    2310965: (
        Design(
            BUFF, 2, 4, 3, 0, "Zinc", "Sash", align=4, pitch=0.505, extra={5: (3, None)}
        ),
        Design("InfillBrick", 3, 4, 3, 2, "redroof", align=4, pitch=0.361),
        Design(BUFF, 2, 2, 3, 0, "pale", "Mahogany", align=2, pitch=0.481),
        Design(BUFF, 3, 4, 2, 1, "redroof", "Sash", align=4, pitch=0.266),
        Design(
            "InfillBrick",
            2,
            6,
            2,
            0,
            "Zinc",
            "Sash",
            align=6,
            pitch=0.359,
            extra={5: (4, None)},
        ),
    ),
    2310972: (
        Design(
            CREAM,
            1,
            4,
            2,
            0,
            "Zinc",
            "Mahogany",
            align=7,
            pitch=0.315,
            extra={7: (4, None)},
        ),
        Design(
            c.BRICK,
            2,
            3,
            3,
            0,
            "redroof",
            align=3,
            pitch=0.236,
            extra={5: (4, None), 12: (2, None)},
        ),
    ),
    2310998: (
        Design(
            CREAM,
            2,
            0,
            3,
            1,
            "pale",
            "Sash",
            align=10,
            pitch=0.251,
            ground_finish="InfillBrick",
            extra={5: (3, None), 10: (3, None)},
        ),
        Design("InfillBrick", 1, 2, 3, 1, "Zinc", align=1, pitch=0.223),
    ),
    2311045: (apartments(3, 1), apartments(11, 5), apartments(3, 1)),
}


class College(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if recipe not in WINGS[2311045] or i not in recipe.balconies:
            return super().facade(mesh, panels, wall, i, recipe, base, level, cap)
        # A pair of stacked balconies frames each entrance. Set two pairs
        # of sash windows beyond them on either side of each long wall.
        flank = (wall.w - 9.3) / 2
        gap = flank - 6.36
        pair = replace(recipe, front=i, bays=2, door=None, balconies=())
        pier = replace(pair, bays=0)
        for x, width, style in (
            (0, 3.18, pair),
            (3.18, gap, pier),
            (flank - 3.18, 3.18, pair),
            (flank, 9.3, recipe),
            (flank + 9.3, 3.18, pair),
            (flank + 12.48, gap, pier),
            (wall.w - 3.18, 3.18, pair),
        ):
            span = replace(wall, origin=wall.pt(x, 0, 0), w=width)
            super().facade(mesh, panels, span, i, style, base, level, cap)

    def build(self, key):
        if key not in ("VGIN:2310971", "VGIN:2311094"):
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
        if i == 2310069:
            for shape, spec in zip(parts(i)[1:], WINGS[i][1:], strict=True):
                p = walls(shape)[spec.front]
                eave = self.grade(p, p.w / 2) + 3.35 * spec.floors + 0.12
                if spec.roof == "tan":
                    dormer_row(mesh, shape, spec, eave, 2)
                else:
                    # The projecting bay turns a little, but both pairs sit
                    # on the same plane, parallel to the long southern eave.
                    roof = FoldedRoof(shape, 0, 1, eave, p.n, spec.pitch)
                    dormer_row(mesh, shape, spec, eave, 2, 0.98, roof=roof)
                    dormer_row(
                        mesh, shape, replace(spec, front=2), eave, 2, 1.53, roof=roof
                    )
        if i == 2310971:
            west = wing(
                key,
                [*range(16), 44, 45],
                Design(
                    c.BRICK,
                    2,
                    3,
                    5,
                    2,
                    "sage",
                    "Mahogany",
                    align=3,
                    pitch=0.252,
                    extra={0: (9, None), 7: (1, None), 15: (0, None)},
                ),
            )
            east = wing(
                key,
                list(range(20, 44)),
                Design(
                    c.BRICK,
                    2,
                    31,
                    5,
                    2,
                    "sage",
                    "Mahogany",
                    align=31,
                    pitch=0.252,
                    extra={43: (0, None)},
                ),
            )
            court = wing(key, [*range(15, 21), 43, 44], d)
            mesh, panels = self.sections(self.site(i), (west, east, court))
            for shape, recipe in (west, east):
                q = walls(shape)[recipe.front]
                dormer_row(mesh, shape, recipe, self.grade(q, q.w / 2) + 6.82, 3, 1.243)
        if i == 2311094:
            leg = wing(key, [*range(15), 39], d)
            main = wing(
                key,
                list(range(14, 40)),
                Design(
                    c.BRICK,
                    3,
                    35,
                    11,
                    (3, 7),
                    "tan",
                    "Sash",
                    align=35,
                    pitch=0.283,
                    extra={
                        15: (5, None),
                        19: (5, None),
                        21: (5, None),
                        25: (5, None),
                        27: (5, None),
                        31: (5, None),
                        33: (11, (3, 7)),
                        37: (11, (3, 7)),
                        39: (0, None),
                    },
                ),
            )
            pieces = []
            for (shape, recipe), ids in (
                (leg, (2, 8, 12, 4)),
                (main, (33, 35, 37, 15, 19, 21, 25, 27, 31)),
            ):
                corners = h.outline(key)
                xy = [q.origin[:2] for q in walls(shape)]
                faces = tuple(xy.index(corners[k]) for k in ids)
                pieces.append(
                    (shape, replace(recipe, balconies=faces, alternating=faces))
                )
            mesh, panels = self.sections(self.site(i), pieces)
        if i in (2311094, 2311050, 2311113, 2311045):
            from .ajfronts import balcony

            # Where the court turns, leave daylight around windows in the
            # perpendicular return. A continuous cheek would block a jamb.
            approaches = h.sh.STRtree(
                [
                    h.sh.Polygon(
                        [
                            a.pt(sign * (a.w / 2 + 0.094), 0, t)[:2]
                            for sign, t in ((-1, 0), (1, 0), (1, 1.33), (-1, 1.33))
                        ]
                    )
                    for a in panels
                    if a.indices[2] > 0
                ]
            )
            for q in panels:
                if q.mat == "BalconyDoor":
                    deck = replace(q, origin=q.pt(0, -0.263, q.depth))
                    edge = h.Timber(mesh, deck)
                    balcony(edge, 0, 0, "Sash", 0.852 if i == 2311094 else 1.39)
                    if i == 2311094:
                        # The rail sits just inside the masonry reveals on
                        # this court. Keep all leaves and jambs clear.
                        for x in (-0.889, 0.889):
                            pier = h.sh.Polygon(
                                [
                                    deck.pt(x + r, 0, t)[:2]
                                    for r, t in (
                                        (-0.094, -0.03),
                                        (0.094, -0.03),
                                        (0.094, 1.35),
                                        (-0.094, 1.35),
                                    )
                                ]
                            )
                            if not approaches.query(pier, predicate="intersects").size:
                                edge.box(
                                    "InfillBrick",
                                    x - 0.093,
                                    x + 0.093,
                                    0.025,
                                    3.305,
                                    1.345,
                                    -0.025,
                                )
                        if q.indices[2] == 2:
                            edge.box(
                                "Stone", -1.008, 1.008, 3.187, 3.429, 1.478, -0.042
                            )

        return mesh, panels


group = College(
    "EY",
    eypublic,
    PLANS,
    wings=WINGS,
    stacks={
        2310069: (
            (1338.64, 143.21, 46.79, 49.94, 0.943),
            (1338.41, 149.08, 47.76, 51.15, 0.916),
            (1337.22, 160.22, 44.92, 48.93, 0.898),
            (1337.18, 168.34, 45.01, 48.71, 0.898),
        ),
        2310965: (
            (1291.18, 146.97, 46.15, 49.04, 0.878),
            (1290.85, 157.06, 43.74, 46.91, 0.836),
            (1292.55, 163.09, 46.17, 49.34, 0.926),
            (1291.98, 167.65, 43.18, 46.41, 0.814),
        ),
    },
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309998, 2311034),
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
