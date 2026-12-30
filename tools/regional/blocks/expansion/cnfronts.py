"""Block CN near Weedon."""

from . import cnpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2309296: (1, 2, "Zinc"),
    2309322: (1, 4, "Zinc"),
    2311350: (3, 4, "Zinc"),
    2311359: (3, 4, "Zinc"),
    2311368: (3, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309327,
            2309340,
            2309351,
            2311282,
            2311284,
            2311285,
            2311289,
            2311291,
            2311310,
            2311316,
            2311318,
            2311319,
            2311325,
            2311329,
            2311337,
            2311339,
            2311340,
            2311346,
        )
    ),
    2309306: house(3, "Whitewash", align=3, cross=True),
    2309311: house(1, CREAM, stories=1, align=1, cross=True),
    2309323: Design(
        BUFF,
        1,
        1,
        5,
        2,
        "Zinc",
        "Sash",
        align=1,
        garage=True,
        pitch=0.263,
        raise_eave=0.929,
    ),
    2309324: Design(
        c.BRICK,
        1,
        16,
        5,
        1,
        "Sash",
        "Sash",
        align=16,
        garage=True,
        pitch=0.291,
        raise_eave=1.227,
        extra={2: (0, None)},
    ),
    2309341: house(1, "Whitewash", align=1, cross=True),
    2309345: Design("Whitewash", 1, 3, 2, None, "Zinc", garage=True, align=3),
    2309360: Design(
        c.BRICK,
        1,
        13,
        6,
        2,
        "Membrane",
        "Sash",
        extra={12: (5, 3), 16: (4, None), 11: (3, None), 18: (0, None)},
        raise_eave=1.538,
        workshop=True,
    ),
    2311300: Design("Whitewash", 1, 5, 2, None, "Zinc", garage=True, align=5),
    2311302: house(9, "Whitewash", align=9, fold="hip"),
    2311308: house(5, c.BRICK, align=5, fold="hip"),
    2311315: Design(
        BUFF, 1, 2, 4, None, "Sash", "Sash", align=2, pitch=0.297, garage=True
    ),
    2311323: house(9, MIST, align=9, fold="hip"),
    2311331: house(11, "Whitewash", "redroof", align=11, fold="hip"),
    2311342: house(11, CREAM, align=11, fold="hip"),
    2311343: house(7, "Whitewash", align=7, door=None, stories=1, bays=1),
    2311345: house(3, "Whitewash", align=3, fold="hip", stories=1),
    2311355: house(5, MIST, align=5, fold="hip"),
    2311366: house(5, c.BRICK, align=5, fold="hip"),
    2311371: house(5, "Whitewash", align=5, fold="hip"),
    2311379: house(9, "Whitewash", align=9, fold="hip", extra={8: (1, 0)}),
    2315838: house(3, CREAM, align=3, cross=True, extra={4: (3, 1)}),
}


class Weedon(District):
    def build(self, key):
        if key not in ("VGIN:2309324", "VGIN:2309360"):
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309324:
            back = Design(
                BUFF,
                1,
                9,
                3,
                1,
                "Zinc",
                "Sash",
                align=10,
                pitch=0.234,
                extra={10: (5, None), 15: (0, None)},
            )
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, [0, 1, 2, 15, 16, 17], d),
                    wing(key, list(range(2, 16)), back),
                ),
            )
        if i == 2309360:
            parts = [wing(key, list(range(11, 19)), d)]
            for indices, edge, roof, bays, closed in (
                ([*range(7), 20, 21], 1, "redroof", 4, (6,)),
                ([6, 7, 8, 19, 20], 7, "Zinc", 3, (8, 20)),
                ([8, 9, 10, 11, 18, 19], 8, "Sash", 6, (11, 19)),
            ):
                main = Design(
                    BUFF,
                    1,
                    edge,
                    bays,
                    1,
                    roof,
                    "Sash",
                    align=edge,
                    pitch=0.242,
                    raise_eave=1.219,
                    garage=True,
                    extra={f: (0, None) for f in closed},
                )
                parts.append(wing(key, indices, main))
            mesh, panels = self.sections(self.site(i), parts)
            shape, plan = parts[0]
            cornice(mesh, shape, plan, z - 3.47 - d.raise_eave, "Ivory")
            mechanical(mesh, [(789.78, 706.47, 1.201)], z)

        return mesh, panels


group = Weedon(
    "CN",
    cnpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2309311,
        2311302,
        2311308,
        2311323,
        2311331,
        2311342,
        2311371,
        2311379,
        2315838,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
