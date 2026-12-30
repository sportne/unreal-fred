"""Block FX near William and Augustine."""

from . import fxpublic
from .civic import pediment, steps
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2309631: (3, 2, "Zinc"),
    2309658: (1, 4, "Zinc"),
    2309676: (1, 2, "Zinc"),
    2309686: (3, 2, "Zinc"),
    2309698: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309638,
            2309640,
            2309643,
            2309650,
            2309651,
            2309654,
            2309656,
            2309663,
            2309666,
            2309667,
            2309672,
            2309673,
            2309674,
            2309677,
            2309678,
            2309679,
            2309681,
            2309683,
            2309694,
        ),
        aligned=True,
    ),
    2309627: house(1, MIST, align=1, extra={3: (2, None), 0: (2, None)}),
    2309634: house(3, "Whitewash", align=3, fold="hip", stories=1),
    2309635: Design("Whitewash", 1, 0, 2, None, "Zinc", garage=True, align=1),
    2309639: house(2, c.BRICK, align=2, stories=1, pitch=0.649),
    2309644: house(0, CREAM, align=0, stories=1),
    2309649: house(1, "Whitewash", align=1, fold="hip"),
    2309655: house(2, c.BRICK, align=3, stories=1),
    2309660: Design("Limewash", 1, 1, 1, None, "Zinc", align=0),
    2309664: house(3, CREAM, align=3, fold="hip", bays=5, stories=1),
    2309669: house(
        7, "Whitewash", align=7, fold="hip", extra={9: (2, None), 0: (3, None)}
    ),
    2309688: house(
        25,
        CREAM,
        raise_eave=0.47,
        align=25,
        fold="hip",
        extra={23: (3, None), 0: (2, None)},
    ),
    2309689: Design("Whitewash", 1, 0, 2, None, "Zinc", align=3),
    2309695: house(9, MIST, align=9),
    2309699: house(7, "Whitewash", align=0),
    2309703: Design(
        c.BRICK,
        1,
        2,
        3,
        1,
        c.LIB + "tan",
        "Cardinal",
        align=1,
        raise_eave=3.24,
        pitch=0.526,
        chapel=True,
        portal=True,
        landing=0.352,
        portal_width=1.394,
        extra={0: (3, None), 1: (8, None), 3: (0, None)},
    ),
}


class Stafford(District):
    def piece(self, shape, recipe, porch=None):
        mesh, panels = super().piece(shape, recipe, porch)
        if recipe is PLANS[2309703]:
            # Only the nave's double door has painted raised panels. Its
            # arched fanlight uses RetailDark, separate from the leaf inserts.
            for insert in ("RetailGlass", "Mahogany"):
                mesh[c.LIB + recipe.paint].extend(mesh.pop(c.LIB + insert))
        return mesh, panels

    def church(self, key):
        from dataclasses import replace

        from .nfronts import cupola

        site = self.site(2309703)
        a = h.outline(key)

        def mid(i, t):
            return tuple(x * (1 - t) + y * t for x, y in zip(a[i], a[i + 1]))

        # Keep the mapped internal court clear between the nave and hall.
        b = mid(4, 0.594)
        e = mid(6, 0.233)
        f = mid(6, 0.538)
        nave = h.sh.Polygon([b, a[5], a[6], e])
        link = h.sh.Polygon([a[4], b, e, f, a[2], a[3]], site.interiors)
        hall = h.sh.Polygon([a[0], a[1], a[2], f, *a[7:]])
        n = PLANS[2309703]
        p = walls(nave)[n.front]
        w = walls(link)
        k = max(range(len(w)), key=lambda j: c.street((*w[j].n, 0))[0] * -1)
        # The public side of the connector is its short eastern gable.
        linkstyle = Design(
            "Whitewash", 1, k, 3, None, c.SLATE, align=k, cross=True, raise_eave=0.78
        )
        hallstyle = Design(
            c.BRICK,
            2,
            6,
            3,
            1,
            c.SLATE,
            align=0,
            fold="hip",
            extra={2: (0, None), 3: (5, None)},
        )
        mesh, panels = self.sections(
            site, [(nave, n), (link, linkstyle), (hall, hallstyle)]
        )
        z = self.grade(p, p.w / 2) + 3.47 + n.raise_eave
        entry = next(
            q for q in panels if q.mat == "HouseDoor" and q.indices == (2, 1, 0)
        )
        h.Timber(mesh, entry).box(
            "PortWine", -0.012, 0.012, 0.023, entry.h - entry.w / 2 - 0.031, 0.082, 0.068
        )
        # A wide portico plinth narrows to a flight between the inner posts.
        steps(
            mesh, entry, 2.407, 1.832, 4, tread=0.377, rise=0.108, platform=p.w + 0.145
        )
        face = replace(p, origin=p.pt(0, 0, 1.938))
        j = h.Timber(mesh, p)
        for x in (0.47, p.w * 0.32, p.w * 0.68, p.w - 0.47):
            h.column(j, x, 1.712, entry.origin[2] - 0.143, z - 0.321, 0.17)
        j.box("Ivory", -0.078, p.w + 0.078, z - 0.326, z - 0.074, 2.083, -0.026)
        pediment(mesh, face, z, p.w, 0.263 * p.w, 2.285, c.LIB + "tan")
        u, v, _ = c.street(p.pt(p.w / 2, 0, -2.54))
        cupola(mesh, u, v, z + 0.263 * p.w + 0.265)
        return mesh, panels

    def build(self, key):
        if key == "VGIN:2309703":
            return self.church(key)
        if key == "VGIN:2309688":
            a = wing(key, [*range(9), *range(17, 26)], PLANS[2309688])
            b = wing(
                key,
                list(range(8, 18)),
                Design(
                    "Whitewash", 1, 9, 4, None, c.SLATE, align=8, extra={17: (0, None)}
                ),
            )
            return self.sections(self.site(2309688), [a, b])
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309639:
            dormer_row(mesh, self.site(i), d, z, 2, 0.743)

        return mesh, panels


group = Stafford(
    "FX",
    fxpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309627, 2309644, 2309649, 2309669, 2309695),
)
POOL = (2309668, 2309671)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
