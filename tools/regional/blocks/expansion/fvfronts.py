"""Block FV near William and Augustine."""

from . import fvpublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = (2310155,)
PORCHES = {
    2309521: (0, 2, "Zinc"),
    2309550: (2, 2, "Zinc"),
    2309645: (1, 2, "Zinc"),
    2309659: (3, 2, "Zinc"),
    2310107: (3, 2, "Zinc"),
    2310122: (0, 2, "Zinc"),
    2310170: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309500,
            2309513,
            2309531,
            2309538,
            2309542,
            2309547,
            2309555,
            2309557,
            2309642,
            2309653,
            2310084,
            2310095,
            2310097,
            2310100,
            2310101,
            2310104,
            2310105,
            2310106,
            2310110,
            2310113,
            2310117,
            2310118,
            2310119,
            2310124,
            2310125,
            2310129,
            2310130,
            2310133,
            2310137,
            2310138,
            2310142,
            2310163,
        ),
        aligned=True,
    ),
    2309511: Design(
        c.BRICK,
        1,
        18,
        5,
        2,
        "Membrane",
        "Sash",
        raise_eave=1.671,
        workshop=True,
        extra={36: (0, None), 29: (3, None), 30: (3, None)},
    ),
    2309516: house(2, "Whitewash", align=2, fold="hip", extra={0: (2, None)}),
    2309519: Design(
        c.BRICK, 2, 5, 9, 4, "Tar", "Sash", ribbon=True, extra={6: (7, 3), 0: (7, None)}
    ),
    2309525: house(2, MIST, align=3, stories=1),
    2309541: house(0, c.BRICK, align=0, stories=1),
    2309549: house(7, CREAM, align=7, fold="hip", bays=5),
    2309554: house(8, "Whitewash", align=8, fold="hip", extra={10: (1, None)}),
    2309559: house(9, MIST, align=0),
    2309562: house(4, CREAM, align=2, bays=2, stories=1, extra={3: (1, None)}),
    2309579: house(
        13, "Whitewash", align=13, fold="hip", extra={21: (2, None), 8: (2, None)}
    ),
    2309625: house(0, CREAM, align=0, fold="hip", gable=5.187, extra={2: (2, None)}),
    2309637: house(0, "Whitewash", align=7, stories=1),
    2309652: house(3, MIST, align=3, stories=1),
    2309665: house(9, CREAM, align=0, extra={7: (2, None)}),
    2309675: house(11, "Whitewash", align=6, bays=2),
    2310092: house(7, CREAM, align=7, bays=7, stories=1),
    2310094: Design("Limewash", 1, 11, 3, None, c.SLATE, align=11),
    2310102: house(1, "Whitewash", align=1, bays=5, fold="hip"),
    2310103: Design("Whitewash", 1, 13, 9, None, "Zinc", align=13, pitch=0.284, fold=2),
    2310108: house(1, c.BRICK, align=1, bays=5, stories=1),
    2310112: house(0, "Whitewash", align=0, bays=5, fold="hip", gable=5.08),
    2310115: house(1, CREAM, align=0, bays=2),
    2310120: house(8, BUFF, c.LIB + "tan", align=8, fold="hip", stories=1),
    2310121: house(
        3, "Whitewash", align=3, fold="hip", extra={1: (3, None), 6: (4, None)}
    ),
    2310123: house(1, CREAM, align=0),
    2310126: house(4, MIST, align=4, fold="hip", extra={0: (3, None)}),
    2310128: house(4, c.BRICK, align=4, bays=5, stories=1),
    2310134: house(6, "Whitewash", align=6, extra={8: (2, None)}),
    2310147: house(7, CREAM, align=10, bays=1, extra={6: (2, None), 9: (2, None)}),
    2310153: house(4, MIST, align=4, stories=1),
    2310173: house(13, "Whitewash", align=13, fold="hip", bays=5, door=1),
}


class Stafford(District):
    def church(self, key):
        from math import cos, sin, tau

        site = self.site(2309511)
        front = wing(key, list(range(4, 37)), PLANS[2309511])
        rear = wing(
            key,
            [*range(5), 36, 37, 38, 39],
            Design(
                c.BRICK,
                2,
                39,
                10,
                None,
                c.LIB + "pale",
                align=39,
                pitch=0.473,
                extra={4: (0, None), 1: (3, None)},
            ),
        )
        mesh, panels = self.sections(site, [front, rear])
        q = walls(rear[0])[rear[1].front]
        dormer_row(mesh, rear[0], rear[1], self.grade(q, q.w / 2) + 6.82, 3, 0.806)
        p = walls(site)[18]
        x = p.w / 2
        level = self.grade(p, x)
        z = level + 5.141
        cornice(mesh, front[0], front[1], level, levels=False)
        canopy(mesh, p, level + 3.613, "PortWine", 3.149, x - 4.868, x + 4.868)
        j = h.Timber(mesh, p)
        for a in (x - 4.606, x + 4.606):
            j.box(
                c.BRICK,
                a - 0.208,
                a + 0.208,
                self.grade(p, a, 2.82) - 0.28,
                level + 3.73,
                3.02,
                2.626,
            )

        # The low perimeter roof stays inside the surveyed outline. Its
        # polygonal center rises to a glazed lantern with a separate cap.
        def ring(radius, height):
            return [
                c.xyz(
                    1669.97 + radius * cos(tau * k / 8 + 0.192),
                    12.8 + radius * sin(tau * k / 8 + 0.192),
                    z + height,
                )
                for k in range(8)
            ]

        def band(a, b, paint):
            for k in range(8):
                c.add(mesh, paint, a[k - 1], a[k], b[k], b[k - 1])

        band(ring(11.943, -0.168), ring(11.943, 3.017), c.BRICK)
        band(ring(12.511, 2.929), ring(12.511, 3.245), "Ivory")
        band(ring(12.511, 2.929), ring(11.81, 2.929), "Whitewash")
        band(ring(12.511, 3.245), ring(3.637, 5.953), c.LIB + "pale")
        band(ring(3.637, 5.953), ring(3.637, 6.148), "Ivory")
        band(ring(3.637, 6.148), ring(3.637, 7.58), "RetailGlass")
        for a in ring(3.637, 6.134):
            h.Timber(mesh, c.east(*c.street(a))).box(
                "Ivory", -0.111, 0.111, -0.053, 1.48, 0.111, -0.111
            )
        band(ring(3.926, 7.54), ring(3.926, 7.764), "Ivory")
        band(ring(3.926, 7.764), ring(0.209, 8.571), c.LIB + "pale")
        top = h.Timber(mesh, c.east(1669.97, 12.8, z + 8.527))
        top.box("Sash", -0.131, 0.131, -0.078, 2.369, 0.131, -0.131)
        top.box("Sash", -0.827, 0.827, 1.489, 1.718, 0.112, -0.112)

        # Freestanding bell stage over the plaza. Spacing is estimated.
        u, v = 1654.9, -6.99
        fg = self.ground.surface(c.xyz(u, v, 0)[:2])[0]
        j = h.Timber(mesh, c.east(u, v, fg))
        for a in (-0.964, 0.964):
            for b in (-0.964, 0.964):
                j.box("Sash", a - 0.134, a + 0.134, -0.415, 8.104, b + 0.134, b - 0.134)
        for top in (5.961, 8.108):
            j.box("Sash", -1.188, 1.188, top - 0.203, top, 1.188, -1.188)
        j.box("Flashing", -0.252, 0.252, 6.564, 7.914, 0.252, -0.252)
        j.box("Flashing", -0.543, 0.543, 6.437, 6.673, 0.486, -0.486)
        return mesh, panels

    def build(self, key):
        if key == "VGIN:2309511":
            return self.church(key)
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309519:
            cornice(mesh, self.site(i), d, z - 6.82, "Stone")
            for wall in (p, walls(self.site(i))[6]):
                x = wall.w / 2
                canopy(
                    mesh,
                    wall,
                    self.grade(wall, x) + 2.765,
                    "Sash",
                    2.164,
                    x - 3.535,
                    x + 3.535,
                )
            mechanical(mesh, [(1623, -4, 1.42), (1626.6, -4, 1.42)], z)

        return mesh, panels


group = Stafford(
    "FV",
    fvpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2309516,
        2309541,
        2309549,
        2309559,
        2309637,
        2309652,
        2310102,
        2310112,
        2310123,
        2310134,
    ),
)
POOL = (2310111, 2310114, 2310116)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
