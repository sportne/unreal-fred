"""Block AX by Jackson and Lafayette."""

from . import axpublic
from .civic import pediment
from .districtfronts import District, cornice, secondary
from .fronts import BUFF, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2316702: (1, 3, "Zinc"), 2316709: (1, 2, "Zinc"), 2316693: (1, 4, "Zinc")}
PLANS = {
    **secondary(
        (
            2316632,
            2316639,
            2316646,
            2316651,
            2316659,
            2316660,
            2316661,
            2316665,
            2316666,
            2316670,
            2316678,
            2316684,
            2316689,
            2316694,
        )
    ),
    2316664: Design("Whitewash", 1, 1, 3, 1, "Zinc", garage=True, align=1),
    2316671: Design(
        BUFF,
        1,
        1,
        15,
        (1, 7, 13),
        "Zinc",
        fold=2,
        align=1,
        pitch=0.359,
        extra={7: (13, (3, 9)), 4: (3, 1)},
        garage=True,
        raise_eave=1.179,
    ),
    2316673: Design(
        "Whitewash",
        1,
        2,
        3,
        1,
        "Zinc",
        fold=5,
        align=2,
        cross=True,
        pitch=0.319,
        extra={0: (3, 1), 4: (3, 1), 5: (7, None), 11: (7, None)},
        garage=True,
        raise_eave=1.024,
    ),
    2316676: Design(
        BUFF,
        1,
        0,
        1,
        0,
        "Zinc",
        fold=4,
        align=13,
        pitch=0.511,
        extra={2: (1, None), 4: (1, None), 6: (1, None)},
    ),
    2316677: Design(c.BRICK, 1, 0, 3, 1, "Tar", garage=True, raise_eave=1.549),
    2316680: Design("Whitewash", 1, 0, 2, None, "Tar"),
    2316681: Design("InfillBrick", 1, 0, 3, 1, "Tar"),
    2316700: Design(
        c.BRICK,
        1,
        4,
        5,
        2,
        "Tar",
        "PortWine",
        workshop=True,
        extra={3: (7, 3)},
        raise_eave=1.365,
    ),
    2316703: Design(
        "Whitewash",
        1,
        4,
        3,
        1,
        "Membrane",
        faces={5: c.BRICK},
        workshop=True,
        paint="PortWine",
        extra={0: (3, 1)},
        raise_eave=1.944,
    ),
    2316705: Design(
        "InfillBrick",
        1,
        2,
        3,
        1,
        "Tar",
        workshop=True,
        paint="PortWine",
        extra={0: (3, 1)},
        raise_eave=1.715,
    ),
    2316708: Design(
        "Whitewash", 1, 4, 3, 1, "Tar", garage=True, extra={0: (3, 1)}, raise_eave=1.486
    ),
    2316711: Design(
        c.BRICK, 1, 10, 3, 1, "Tar", garage=True, extra={0: (3, 1)}, raise_eave=1.665
    ),
    2316712: Design(
        "Whitewash",
        1,
        10,
        11,
        (2, 7),
        "Tar",
        workshop=True,
        paint="PortWine",
        extra={0: (7, 3), 5: (7, 1)},
        raise_eave=0.812,
    ),
}


class Jackson(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316700, 2316703, 2316705, 2316708, 2316711, 2316712):
            cornice(
                mesh,
                self.site(i),
                d,
                z - 3.47 - d.raise_eave,
                "Sash" if d.workshop else "Ivory",
            )
            u, v, _ = c.street((*self.site(i).representative_point().coords[0], 0))
            mechanical(mesh, [(u, v, 1.179)], z)
            if i == 2316712:
                side = walls(self.site(i))[0]
                canopy(mesh, side, z - 1.071, "Zinc", 1.317)
            else:
                j = h.Timber(mesh, p)
                j.box(d.wall, 0, p.w, z - 0.037, z + 0.627, 0.097, -0.171)
                j.box("Ivory", -0.062, p.w + 0.062, z + 0.627, z + 0.775, 0.221, -0.215)
        if i == 2316673:
            pediment(mesh, p, z - 0.053, 4.631, 1.571, 1.953, "Zinc", "Ivory")

        return mesh, panels


group = Jackson("AX", axpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
