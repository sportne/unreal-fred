"""Block BX by Princess Elizabeth."""

from . import bxpublic
from .districtfronts import District, cornice, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = (2316378, 2316391, 2316395, 2316470)
PORCHES = {
    2316352: (3, 2, "Zinc"),
    2316355: (3, 2, "Zinc"),
    2316358: (3, 2, "Zinc"),
    2316373: (0, 2, "Zinc"),
    2316400: (0, 2, "Zinc"),
    2316474: (0, 2, "Zinc"),
    2316530: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316379,
            2316390,
            2316403,
            2316407,
            2316420,
            2316423,
            2316435,
            2316436,
            2316439,
            2316440,
            2316455,
            2316468,
            2316478,
            2316487,
            2316491,
            2316506,
        )
    ),
    2316342: house(5, MIST, align=5, cross=True, bays=2, extra={0: (5, 2)}),
    2316345: house(1, "Whitewash", align=1, cross=True),
    2316356: house(1, CREAM, "Zinc", align=1),
    2316370: house(1, YELLOW, align=1, bays=2, stories=1),
    2316382: house(0, CREAM, bays=2, cross=True, align=0),
    2316411: house(0, MIST, cross=True, align=0),
    2316424: house(5, CREAM, align=5, fold="hip"),
    2316437: house(0, "Whitewash", align=0, cross=True),
    2316444: house(8, MIST, "Zinc", align=8, cross=True),
    2316456: house(0, YELLOW, bays=2, align=0, cross=True),
    2316469: house(6, CREAM, bays=2, align=6, cross=True),
    2316489: house(0, CREAM, bays=2, align=0, cross=True, stories=1),
    2316497: house(4, "Whitewash", align=4, cross=True),
    2316527: house(3, BUFF, "redroof", align=3, cross=True, bays=2),
    2316551: Design(
        "Sash",
        2,
        5,
        9,
        4,
        "pale",
        "Mahogany",
        align=5,
        pitch=0.163,
        extra={3: (3, None), 4: (3, 1), 2: (9, 4)},
        ribbon=True,
        raise_eave=0.977,
    ),
}


class Frederick(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316411, 2316456, 2316444, 2316424, 2316497):
            u, v, _ = c.street(p.pt(1.373, 0, -4.44))
            h.kit.stack(mesh, u, v, z - 0.063, z + 3.114)
        if i == 2316551:
            cornice(mesh, self.site(i), d, z - 7.797, "Ivory", False)

        return mesh, panels


group = Frederick(
    "BX",
    bxpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2316424, 2316437, 2316444, 2316456, 2316469, 2316497),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
