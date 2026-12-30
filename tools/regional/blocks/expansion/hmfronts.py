"""Block HM in the western and northern residential expansion."""

from dataclasses import replace

from . import hmpublic
from .districtfronts import (
    District,
    cornice,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {
    2308709: (2, 2, "Zinc"),
    2308719: (1, 2, "Zinc"),
    2308721: (0, 4, "Zinc"),
    2308738: (0, 2, "Zinc"),
    2308752: (0, 2, "Zinc"),
    2308770: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2308725,
            2308731,
            2308734,
            2308736,
            2308737,
            2308740,
            2308743,
            2308745,
            2308750,
            2308754,
            2308755,
            2308772,
            2308830,
            2308831,
            2308833,
            2308838,
            2308843,
        ),
        aligned=True,
    ),
    2308713: Design(CREAM, 1, 3, 3, 1, c.LIB + "pale", align=3),
    2308720: Design(
        MIST,
        1,
        7,
        25,
        6,
        "Tar",
        raise_eave=2.115,
        service_finish="Zinc",
        service_bays=tuple((7, k) for k in range(8, 18)),
        extra={0: (9, 2), 3: (15, None)},
    ),
    2308726: Design(
        "Limewash",
        1,
        0,
        9,
        2,
        "Zinc",
        align=11,
        pitch=0.151,
        raise_eave=1.933,
        extra={11: (11, 5)},
        service_bays=((0, 5), (0, 6), (11, 2), (11, 3), (11, 4)),
    ),
    2308729: Design(
        "Whitewash",
        1,
        2,
        13,
        8,
        c.LIB + "pale",
        align=2,
        pitch=0.232,
        raise_eave=1.052,
        service_bays=tuple((2, k) for k in range(1, 7)),
    ),
    2308735: Design(
        MIST,
        1,
        11,
        31,
        15,
        "Tar",
        raise_eave=2.863,
        service_bays=tuple((11, k) for k in (*range(3, 13), *range(16, 27))),
        extra={3: (13, 5), 10: (8, 2)},
        closed=(4, 8),
    ),
    2308739: Design(MIST, 1, 5, 3, None, "Zinc", align=5),
    2308741: Design(
        "Whitewash", 1, 3, 15, None, "Zinc", align=3, pitch=0.159, garage=True
    ),
    2308744: Design(MIST, 1, 7, 5, 1, c.LIB + "pale", align=7, raise_eave=1.72),
    2308746: Design("Whitewash", 1, 3, 3, None, "Zinc", align=3, garage=True),
    2308747: Design(
        BUFF,
        1,
        4,
        7,
        2,
        c.LIB + "pale",
        align=0,
        pitch=0.184,
        service_bays=((4, 4), (4, 5)),
    ),
    2308748: Design(
        "Limewash",
        1,
        0,
        7,
        4,
        "Membrane",
        raise_eave=1.252,
        service_bays=((0, 1), (0, 2)),
    ),
    2308749: Design(
        c.BRICK, 1, 6, 3, 1, "Membrane", extra={3: (3, 1)}, raise_eave=1.472
    ),
    2308756: Design(c.BRICK, 1, 1, 5, 2, "Tar", raise_eave=0.893),
    2308764: Design(
        "Whitewash",
        1,
        5,
        13,
        2,
        c.LIB + "pale",
        align=5,
        pitch=0.22,
        service_bays=tuple((5, k) for k in range(4, 13)),
    ),
    2308782: Design(
        MIST,
        1,
        0,
        7,
        2,
        "Zinc",
        align=0,
        pitch=0.215,
        service_bays=((0, 3), (0, 4), (0, 5)),
    ),
    2308788: Design("Limewash", 1, 1, 2, None, "Zinc", align=1),
    2308809: Design(BUFF, 1, 1, 3, 1, c.LIB + "pale", align=1),
    2308822: Design(BUFF, 1, 1, 3, 1, "Zinc", align=2, workshop=True),
    2308823: Design(
        c.BRICK,
        1,
        8,
        13,
        3,
        "Membrane",
        service_bays=tuple((8, k) for k in range(6, 11)),
        raise_eave=2.146,
    ),
    2308832: Design("Whitewash", 1, 0, 3, None, c.LIB + "pale", align=0),
    2308834: Design(
        "Whitewash",
        1,
        0,
        5,
        1,
        c.LIB + "pale",
        align=0,
        pitch=0.182,
        service_bays=((0, 2), (0, 3)),
    ),
    2308835: Design(
        "Limewash",
        1,
        2,
        5,
        1,
        c.LIB + "pale",
        align=2,
        pitch=0.182,
        service_bays=((2, 2), (2, 3)),
    ),
    2308836: Design(
        BUFF,
        1,
        3,
        21,
        9,
        "Membrane",
        raise_eave=3.591,
        service_finish="Zinc",
        service_bays=tuple((3, k) for k in range(10, 17)),
        extra={2: (7, 3), 4: (9, 4)},
        closed=(5, 6),
    ),
    2308837: Design(BUFF, 1, 4, 5, 1, "Membrane", raise_eave=1.498, extra={3: (9, 4)}),
    2308839: Design(
        MIST, 1, 10, 9, 4, "Membrane", raise_eave=2.251, service_bays=((10, 6), (10, 7))
    ),
    2308840: Design(
        MIST,
        1,
        6,
        9,
        None,
        "Membrane",
        raise_eave=1.613,
        extra={5: (5, 2)},
        service_bays=((6, 6), (6, 7)),
    ),
    2308841: Design(
        BUFF,
        1,
        6,
        9,
        4,
        "Zinc",
        align=6,
        pitch=0.093,
        raise_eave=1.616,
        extra={2: (5, 1), 11: (7, 3)},
    ),
    2308842: Design(
        "Whitewash",
        1,
        1,
        15,
        4,
        "Membrane",
        raise_eave=3.213,
        service_finish="Zinc",
        service_bays=tuple((1, k) for k in range(6, 12)),
        extra={0: (11, None)},
        closed=(2, 3, 7),
    ),
}


def tyler_cap(mesh, edge, z, reach, rise, finish, end_inset=0):
    """Raise a shallow hipped range over the street side of the flat warehouse."""
    run = edge.w - end_inset
    a, b, c0, d = (
        edge.pt(x, z, -y) for x, y in ((0, 0), (run, 0), (run, reach), (0, reach))
    )
    u, v = (edge.pt(x, z + rise, -reach / 2) for x in (reach / 2, run - reach / 2))
    for face in ((a, b, v, u), (b, c0, v), (c0, d, u, v), (d, a, u)):
        c.add(mesh, finish, *face)


def high_lights(mesh, panels, p, i, base, level, cap, count):
    """Banks of clerestory lights leave space for structural piers."""

    def fill(left, right, lo, hi):
        c.add(
            mesh,
            MIST,
            *(
                p.pt(x, z, 0)
                for x, z in ((left, lo), (right, lo), (right, hi), (left, hi))
            ),
        )

    left = 0
    unit = p.w / count
    band = h.Timber(mesh, p)
    for bank in range(count):
        span = unit * (0.66 if bank % 2 else 0.72)
        start = (bank + 0.5) * unit - span / 2
        sill = level + (2.197 if bank % 2 else 1.836)
        head = level + 3.516
        for k in range(5):
            a = start + k * span / 5
            b = a + span / 5 - 0.183
            fill(left, a, base, cap)
            fill(a, b, base, sill)
            fill(a, b, head, cap)
            panels.append(
                h.cut(
                    mesh,
                    p,
                    MIST,
                    a,
                    b,
                    sill,
                    head,
                    (i, 5 * bank + k, 0),
                    "",
                    workshop=True,
                )
            )
            left = b
        band.box(
            "Flashing", start - 0.18, left + 0.18, head + 0.032, head + 0.219, 0.415
        )
        if bank:
            x = bank * unit
            band.box("Zinc", x - 0.24, x + 0.24, base, cap, 0.173)
    fill(left, p.w, base, cap)
    band.box("Stone", 0, p.w, base, level + 0.487, 0.062)


class Stafford(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if recipe is PLANS[2308720] and i == 3:
            return high_lights(mesh, panels, wall, i, base, level, cap, 3)
        if recipe is PLANS[2308720] and i in (1, 5):
            recipe = replace(recipe, workshop=True)
        if (
            recipe is PLANS[2308735]
            or recipe is PLANS[2308836]
            or recipe is PLANS[2308842]
        ) and i != recipe.front:
            recipe = replace(recipe, workshop=True)
        return super().facade(mesh, panels, wall, i, recipe, base, level, cap)

    def build(self, key):
        if key == "VGIN:2308744":
            from .folded import FoldedRoof
            from .fronts import check_panel

            east = wing(
                key,
                [3, 4, 5, 6],
                Design(
                    "Whitewash",
                    1,
                    4,
                    3,
                    1,
                    c.LIB + "pale",
                    align=4,
                    pitch=0.242,
                    raise_eave=2.73,
                    workshop=True,
                    extra={6: (0, None)},
                ),
            )
            west = wing(
                key,
                [0, 1, 2, 3, 6, 7],
                Design(
                    MIST,
                    1,
                    7,
                    5,
                    1,
                    "Zinc",
                    align=7,
                    pitch=0.124,
                    raise_eave=1.029,
                    workshop=True,
                    extra={3: (0, None)},
                ),
            )
            mesh, panels = self.sections(self.site(2308744), (east, west))
            shape, d = east
            p = walls(shape)[d.front]
            z = self.grade(p, p.w / 2) + 3.47 + d.raise_eave
            roof = FoldedRoof(shape, 0, 1, z, p.n, d.pitch)
            # A single raised curb under each roof light avoids doubled
            # coplanar glazing in the oblique view from the tank field.
            for x in (3.2, 6.27, 9.34, 12.41):
                pts = [
                    p.pt(x + t, 0, -s)[:2]
                    for t, s in (
                        (-0.549, 1.893),
                        (0.549, 1.893),
                        (0.549, 6.264),
                        (-0.549, 6.264),
                    )
                ]
                check_panel(shape, key, pts)
                top = [(*q, roof.height(q) + 0.179) for q in pts]
                c.add(mesh, "RetailDark", *top)
                for a, b in zip(top, top[1:] + top[:1]):
                    c.add(
                        mesh,
                        "Flashing",
                        (*a[:2], a[2] - 0.226),
                        (*b[:2], b[2] - 0.226),
                        b,
                        a,
                    )
            canopy(mesh, p, z - 2.04, "Zinc", 2.783)
            h.Timber(mesh, p).box("Sash", 0, p.w, z - 2.101, z - 1.809, 2.812, 2.661)
            return mesh, panels
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )
        if i == 2308720:
            # The long recessed frontage and the two stepped end returns
            # meet a much larger black flat roof over the loading yard.
            edges = walls(self.site(i))
            tyler_cap(mesh, edges[3], z, 11.707, 1.464, "pale")
            # Both ends skew away from a right angle. Keep their hips
            # clear of the street range and inside the east return.
            tyler_cap(mesh, edges[1], z, 14.92, 2.017, "Zinc", 0.069)
            tyler_cap(mesh, edges[5], z, 10.44, 1.528, "Zinc", 0.481)
            canopy(mesh, p, z - 1.941, "Zinc", 2.396, p.w * 0.308, p.w * 0.735)
        if i in (2308735, 2308836, 2308842):
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), levels=False)
            j = h.Timber(mesh, p)
            if i == 2308842:
                for x in range(7, 66, 10):
                    for y in (10, 24, 43, 53):
                        j.box(
                            "Flashing",
                            x - 0.617,
                            x + 0.617,
                            z,
                            z + 0.621,
                            -y + 0.471,
                            -y - 0.471,
                        )
                        j.box(
                            "Sash",
                            x - 0.64,
                            x + 0.64,
                            z + 0.621,
                            z + 0.681,
                            -y + 0.49,
                            -y - 0.49,
                        )
            if i == 2308836:
                j.box("Flashing", 21.61, 57.48, z, z + 1.174, -34.37, -56.44)
                j.box("RetailGlass", 21.51, 57.58, z + 1.174, z + 1.275, -34.27, -56.54)
                for k in range(10):
                    x = 21.6 + k * 3.982
                    j.box(
                        "Flashing",
                        x - 0.086,
                        x + 0.086,
                        z + 1.264,
                        z + 1.413,
                        -34.25,
                        -56.56,
                    )
            canopy(mesh, p, z - 2.746, "Zinc", 2.71, p.w * 0.54, p.w * 0.773)

        return mesh, panels


group = Stafford("HM", hmpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2308732, 2308733, 2308765, 2308775, 2308776)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
