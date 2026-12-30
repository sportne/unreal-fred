"""Block AZ by Jackson and Lafayette."""

from . import azpublic
from .civic import lantern, pediment
from .districtfronts import District, dormer_row, house, secondary, wing
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .southfronts import parts
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = ()
PORCHES = {2316951: (3, 2, "Zinc"), 2316831: (1, 5, "Zinc")}
PLANS = {
    **secondary(
        (2316817, 2316830, 2316875, 2316909, 2316924, 2316934, 2316940, 2316949)
    ),
    2316774: house(1, "Whitewash", "tan", stories=1, bays=1),
    2316809: house(0, "Whitewash", cross=True),
    2316816: house(0, "InfillBrick", "redroof", cross=True),
    2316905: Design("Whitewash", 1, 0, 3, 1, "Zinc"),
    2316927: Design("Whitewash", 1, 1, 2, None, "Zinc"),
    2316931: house(2, BLUE, align=2, pitch=0.473),
    2316933: Design(CREAM, 1, 1, 3, None, "Zinc"),
    2316942: Design(
        BUFF,
        1,
        0,
        5,
        2,
        "sage",
        "Mahogany",
        align=0,
        cross=True,
        pitch=0.519,
        chapel=True,
        portal=True,
        raise_eave=3.664,
        extra={13: (9, 2), 12: (3, None)},
    ),
    2316947: house(7, CREAM, "Zinc", align=7, pitch=0.261),
    2316957: house(3, "Whitewash", "Zinc", align=3, pitch=0.274),
}


WINGS = {
    2316893: (
        Design("Whitewash", 1, 7, 9, (2, 6), "Tar", garage=True, raise_eave=0.752),
        Design("Whitewash", 1, 0, 3, 1, "Tar", ribbon=True, raise_eave=1.052),
    ),
    2316913: (
        house(12, CREAM, bays=9, door=(1, 4, 7), align=12, pitch=0.624),
        house(2, BLUE, bays=3, cross=True),
        house(6, "Whitewash", "tan", extra={3: (9, (2, 6))}, align=3, pitch=0.482),
        house(0, "Whitewash", "Zinc", door=None, stories=1),
    ),
    2316964: (
        house(2, MIST, "Zinc", align=2, pitch=0.244),
        house(4, c.BRICK, align=4, pitch=0.308),
        house(2, CREAM, "Zinc", align=2, pitch=0.273),
    ),
    2316977: (
        house(9, OLIVE, "Zinc", align=9, pitch=0.212),
        house(9, CREAM, "Zinc", align=9, pitch=0.284, bays=5, closed=(2, 4)),
    ),
}


class Jackson(District):
    def build(self, key):
        if key != "VGIN:2316942":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316913:
            for j, n in ((0, 6), (2, 3)):
                shape, d = parts(i)[j], WINGS[i][j]
                p = walls(shape)[d.front]
                z = self.grade(p, p.w / 2) + 6.82
                dormer_row(mesh, shape, d, z, n)
                if j == 0:
                    for a in (1.441, p.w - 1.441):
                        u, v, _ = c.street(p.pt(a, 0, -4.711))
                        h.kit.stack(mesh, u, v, z + 0.935, z + 4.593, 0.978)
        if i == 2316931:
            dormer_row(mesh, self.site(i), d, z, 2)
            h.kit.stack(mesh, 16.39, 527.569, z + 1.061, z + 4.491, 0.866)
        if i == 2316942:
            q = walls(self.site(i))[7]
            b = Design(
                BUFF,
                1,
                7,
                5,
                None,
                "sage",
                "Mahogany",
                align=7,
                cross=True,
                pitch=0.437,
                chapel=True,
                raise_eave=max(3.14, z - 3.47 - self.grade(q, q.w / 2)),
                extra={6: (5, 2), 8: (5, None)},
            )
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, [0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13], d),
                    wing(key, [6, 7, 8, 9], b),
                ),
            )
            # Join the smaller perpendicular ridge into the wide northern roof.
            pediment(mesh, q, z - 0.098, 15.668, 3.489, 21.758, "sage", BUFF)
            for door in panels:
                if door.mat != "HouseDoor":
                    continue
                j = c.Joinery(mesh, door)
                j.box("Ivory", -1.436, 1.436, 3.186, 3.389, 1.216)
                j.box("sage", -1.488, 1.488, 3.389, 3.53, 1.302)
            lantern(
                mesh, 77.792, 501.269, z + 3.521, 1.821, 2.725, 1.424, n=4, roof="sage"
            )

        return mesh, panels


group = Jackson(
    "AZ", azpublic, PLANS, wings=WINGS, porches=PORCHES, protected=PROTECTED
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
