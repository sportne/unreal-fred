"""Block EO near Germania."""

from . import eopublic
from .civic import steps
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .southfronts import parts
from .westfronts import canopy, walls

PROTECTED = (2321826,)
PORCHES = {}
PLANS = {
    **secondary((2321805, 2321806, 2321968, 2321977, 2321979, 2321982)),
    2321824: Design(
        "Stone", 1, 0, 1, None, "Membrane", closed=(0, 1, 2, 3), raise_eave=0.923
    ),
    2321827: Design(
        MIST, 1, 2, 4, 1, "Tar", leaf_width=0.891, workshop=True, raise_eave=1.06
    ),
    2321828: house(7, c.BRICK, align=7, fold="hip", stories=1),
    2321853: Design(
        "Stone", 1, 2, 0, None, "Membrane", closed=(0, 1, 2, 3), raise_eave=15.462
    ),
    2321856: Design("Whitewash", 1, 0, 3, None, "Tar"),
    2321886: Design(
        "Stone",
        1,
        0,
        8,
        1,
        "Tar",
        workshop=True,
        raise_eave=2.283,
        extra={3: (9, 3), 4: (11, (4, 8)), 7: (6, 2)},
    ),
    2321891: Design(
        BUFF,
        1,
        0,
        3,
        1,
        "Membrane",
        extra={1: (6, 2), 3: (4, 2)},
        workshop=True,
        raise_eave=1.393,
    ),
    2321901: Design(MIST, 1, 1, 3, 1, "Tar", ribbon=True, raise_eave=0.874),
    2321911: Design(
        "Whitewash",
        1,
        2,
        9,
        4,
        "Membrane",
        extra={5: (9, 4), 6: (5, 1)},
        workshop=True,
        raise_eave=1.891,
    ),
    2321916: Design(BUFF, 1, 5, 4, 1, "Tar", raise_eave=0.87),
    2321923: Design("Limewash", 1, 2, 13, (4, 8), "Tar", raise_eave=1.207, ribbon=True),
    2321962: Design(CREAM, 1, 1, 2, 0, "Tar", raise_eave=0.28),
    2321963: Design(
        c.BRICK,
        1,
        1,
        10,
        2,
        "Membrane",
        "Sash",
        extra={0: (3, 1), 2: (9, 4)},
        raise_eave=1.394,
    ),
    2321966: Design(
        c.BRICK,
        2,
        16,
        6,
        2,
        "Tar",
        extra={10: (2, 0), 12: (2, 1), 18: (2, 0)},
        raise_eave=0.418,
    ),
    2321971: Design(
        c.BRICK,
        5,
        4,
        1,
        0,
        "Membrane",
        "Sash",
        extra={
            2: (1, None),
            3: (1, None),
            5: (1, None),
            6: (1, None),
            7: (1, None),
            8: (0, None),
            15: (0, None),
            26: (0, None),
        },
    ),
    2321973: Design("Whitewash", 1, 5, 2, None, "Tar"),
    2321975: Design("Stone", 1, 0, 1, None, "Tar"),
    2321993: Design(
        c.BRICK,
        8,
        4,
        2,
        1,
        "Membrane",
        "Sash",
        extra={
            2: (12, None),
            6: (12, None),
            12: (12, None),
            13: (0, None),
            20: (10, None),
        },
    ),
}


WINGS = {
    2321822: (
        Design(
            "InfillBrick",
            2,
            3,
            13,
            6,
            "sage",
            "Mahogany",
            align=3,
            pitch=0.168,
            extra={5: (14, None)},
        ),
        Design(
            "InfillBrick",
            1,
            2,
            8,
            3,
            c.SLATE,
            "Sash",
            align=2,
            pitch=0.208,
            raise_eave=0.439,
        ),
        Design(
            CREAM,
            2,
            1,
            5,
            2,
            "pale",
            "Sash",
            align=0,
            pitch=0.439,
            extra={0: (5, None), 2: (5, None)},
        ),
    ),
}


class Germania(District):
    def courtyard(self):
        from dataclasses import replace

        from .folded import FoldedRoof

        main, west, end = parts(2321822)
        hall, low, gable = WINGS[2321822]
        # Keep the surveyed T intact. Carry both sides of the projecting
        # arm back to the long eave to locate the raised hip at the elbow.
        pts = [p.origin[:2] for p in walls(main)]
        edge = h.sh.LineString([pts[9], pts[0]])
        for i in (4, 7):
            pts.append(edge.interpolate(edge.project(h.sh.Point(pts[i]))).coords[0])
        spine = h.sh.Polygon([pts[i] for i in (0, 1, 2, 3, 4, 10)])
        elbow = h.sh.Polygon([pts[i] for i in (4, 7, 11, 10)])
        east = h.sh.Polygon([pts[i] for i in (7, 8, 9, 11)])
        arm = h.sh.Polygon(pts[4:8])
        wing = Design(
            "InfillBrick",
            2,
            1,
            3,
            1,
            "sage",
            "Mahogany",
            align=0,
            pitch=0.223,
            landing=0.372,
            raise_eave=1.14,
            extra={0: (10, None), 2: (10, None)},
        )
        hip = Design(
            "InfillBrick",
            2,
            3,
            3,
            None,
            "sage",
            align=3,
            fold="hip",
            pitch=0.317,
            raise_eave=1.714,
        )
        flat = Design(
            "InfillBrick",
            3,
            2,
            5,
            None,
            "Membrane",
            extra={1: (5, None), 3: (5, None)},
            raise_eave=1.027,
        )
        side = [p.origin[:2] for p in walls(west)]
        service = h.sh.Polygon(side[1:9])
        cap = h.sh.Polygon([side[i] for i in (0, 1, 8, 9)])
        small = Design(BUFF, 1, 0, 3, None, "Membrane", raise_eave=0.589)
        pieces = (
            (spine, hall),
            (arm, wing),
            (elbow, hip),
            (east, flat),
            (service, low),
            (cap, small),
            (end, gable),
        )
        mesh, panels = self.sections(h.sh.union_all((main, west, end)), pieces)
        door = next(
            p for p in panels if p.mat == "HouseDoor" and p.indices == (1, 1, 0)
        )
        # Across this flight the uphill end of the bottom treads disappears
        # into the bank while the downhill end remains exposed.
        steps(mesh, door, 1.098, 2.17, 7, tread=0.297, rise=0.158)
        for shape, spec, count in ((spine, hall, 4), (arm, wing, 3)):
            faces = walls(shape)
            p = faces[spec.front]
            z = self.grade(p, p.w / 2) + 6.82 + spec.raise_eave
            q = faces[spec.align]
            roof = FoldedRoof(shape, 0, 1, z, q.n, spec.pitch)
            ((a, b, left, right, _),) = roof.cells
            for k in range(count):
                x = left + (right - left) * (k + 0.5) / count
                pt = roof.xy(((a + b) / 2, x))
                peak = roof.height(pt)
                j = h.Timber(mesh, h.plane(pt, (pt[0] - q.n[1], pt[1] + q.n[0])))
                j.box("Zinc", -0.277, 0.277, peak - 0.19, peak + 0.357, 0.236, -0.236)
                j.box("sage", -0.336, 0.336, peak + 0.348, peak + 0.431, 0.302, -0.302)
        for shape, spec in ((east, flat), (cap, small)):
            p = walls(shape)[spec.front]
            cornice(mesh, shape, spec, self.grade(p, p.w / 2), levels=False)
        p = walls(end)[gable.front]
        dormer_row(mesh, end, replace(gable, front=0), self.grade(p, p.w / 2) + 6.82, 3)
        return mesh, panels

    def dormers(self, mesh, panels, shape, p, d, eave):
        from dataclasses import replace

        from .folded import FoldedRoof

        roof = FoldedRoof(shape, 0, d.fold or 1, eave, p.n, d.pitch)
        for i in range(4):
            x = p.w * (i + 1.68) / 6.24 if d.fold else p.w * (i + 1.04) / 4.76
            q = replace(p, origin=p.pt(x, 0, -1.246))
            j = h.Timber(mesh, q)
            z = roof.height(q.origin[:2])
            depth = 1.671 / d.pitch
            for s in (-0.802, 0.802):
                corner = q.pt(s, 0, -depth)[:2]
                if roof.height(corner) < z + 1.552 or not shape.contains(
                    h.sh.Point(corner)
                ):
                    raise ValueError(("Check dormer", i, s))
            for lo, hi in [(-0.741, -0.468), (0.468, 0.741)]:
                j.box("Ivory", lo, hi, z - 0.045, z + 1.569, 0, -depth)
            j.box("Ivory", -0.468, 0.468, z - 0.051, z + 0.162, 0, -depth)
            j.box("Ivory", -0.468, 0.468, z + 1.485, z + 1.569, 0, -depth)
            j.box(c.SLATE, -0.814, 0.814, z + 1.567, z + 1.638, 0.085, -depth)
            panels.append(
                h.cut(
                    mesh,
                    q,
                    "Ivory",
                    -0.468,
                    0.468,
                    z + 0.162,
                    z + 1.485,
                    (d.front, i, 4),
                    "",
                    arched=True,
                )
            )

    def build(self, key):
        if key == "VGIN:2321822":
            return self.courtyard()
        if key not in ("VGIN:2321971", "VGIN:2321993"):
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (
            2321824,
            2321886,
            2321891,
            2321901,
            2321911,
            2321916,
            2321923,
            2321963,
        ):
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
        if i in (2321886, 2321891, 2321911):
            x = p.w * (d.door + 0.5) / d.bays
            canopy(mesh, p, self.grade(p, x) + 2.95, "Ivory", 2.316, x - 3.18, x + 3.18)
        if i == 2321853:
            x = p.w / 2
            j = h.Timber(mesh, p)
            j.box("Stone", x - 2.453, x + 2.453, z - 0.114, z + 2.523, -3.197, -8.107)
            j.box("pale", x - 2.639, x + 2.639, z + 2.519, z + 2.801, -3.047, -8.279)
            for q in walls(self.site(i)):
                j = h.Timber(mesh, q)
                j.box("Ivory", 0, q.w, z - 0.296, z + 0.193, 0.152, -0.112)
                for k in range(6):
                    center = (k + 0.5) * q.w / 6
                    for jx in range(5):
                        t = z - 2.103 + jx * 0.157
                        j.box("Sash", center - 0.45, center + 0.45, t, t + 0.092, 0.073)
        if i == 2321971:
            core = wing(key, [*range(2, 9), 15, *range(21, 27)], d)
            cap = wing(
                key,
                [*range(27, 36), 0],
                Design(c.BRICK, 3, 35, 4, None, "Tar", extra={0: (0, None)}),
            )
            west = wing(
                key,
                [26, 27, 0, 1, 2],
                Design(
                    c.BRICK,
                    3,
                    1,
                    7,
                    3,
                    c.SLATE,
                    "Mahogany",
                    align=1,
                    pitch=0.532,
                    fold="hip",
                    extra={2: (0, None), 26: (6, None), 27: (0, None)},
                ),
            )
            south = wing(
                key,
                list(range(8, 16)),
                Design(
                    c.BRICK,
                    3,
                    8,
                    7,
                    3,
                    c.SLATE,
                    "Mahogany",
                    align=8,
                    pitch=0.515,
                    extra={15: (0, None), 14: (5, None)},
                ),
            )
            garage = wing(
                key,
                list(range(15, 22)),
                Design(
                    BUFF,
                    2,
                    19,
                    7,
                    3,
                    "Membrane",
                    "Sash",
                    extra={16: (9, 6), 20: (6, None), 21: (0, None)},
                ),
            )
            mesh, panels = self.sections(self.site(i), (core, west, south, garage, cap))
            for shape, recipe in (core, west, south, garage):
                q = walls(shape)[recipe.front]
                base = self.grade(q, q.w / 2)
                cornice(mesh, shape, recipe, base)
                if recipe.floors == 3:
                    self.dormers(mesh, panels, shape, q, recipe, base + 10.17)
            canopy(mesh, p, z - 13.98, "Ivory", 1.897)
        if i == 2321993:
            from dataclasses import replace

            from .ajfronts import balcony

            main = wing(key, [*range(14), *range(19, 24)], d)
            rows = (2, 6, 12, 15)
            main = main[0], replace(main[1], balconies=rows, alternating=rows)
            entry = wing(
                key,
                list(range(13, 20)),
                Design(
                    BUFF,
                    1,
                    16,
                    7,
                    3,
                    "Membrane",
                    "Sash",
                    raise_eave=0.755,
                    extra={19: (0, None)},
                    storefront=True,
                ),
            )
            mesh, panels = self.sections(self.site(i), (main, entry))
            for light in panels:
                if light.mat == "BalconyDoor":
                    deck = replace(light, origin=light.pt(0, -0.263, light.depth))
                    balcony(h.Timber(mesh, deck), 0, 0, "Sash")
            for shape, recipe in (main, entry):
                q = walls(shape)[recipe.front]
                cornice(mesh, shape, recipe, self.grade(q, q.w / 2), levels=False)
            canopy(
                mesh,
                q,
                self.grade(q, q.w / 2) + 2.992,
                "Sash",
                2.947,
                q.w / 2 - 3.116,
                q.w / 2 + 3.116,
            )
            j = h.Timber(mesh, p)
            j.box(c.BRICK, 0.097, p.w - 0.097, z - 0.26, z + 2.764, -0.097, -5.911)
            j.box("pale", 0, p.w, z + 2.761, z + 3.005, -0.04, -5.992)

        return mesh, panels


group = Germania(
    "EO", eopublic, PLANS, wings=WINGS, porches=PORCHES, protected=PROTECTED
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
