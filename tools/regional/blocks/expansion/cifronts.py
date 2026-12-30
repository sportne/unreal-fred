"""Block CI near Littlepage."""

from . import cipublic
from .districtfronts import District, cornice, dormer_row, house, secondary
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {2312270: (2, 2, "Zinc"), 2312278: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2312203,
            2312221,
            2312223,
            2312228,
            2312234,
            2312240,
            2312251,
            2312252,
            2312262,
            2312269,
            2312271,
            2312277,
            2312279,
            2312281,
        )
    ),
    2312207: house(
        1,
        "Whitewash",
        align=1,
        fold="hip",
        extra={0: (3, None), 5: (2, None), 7: (3, None)},
    ),
    2312209: Design("Whitewash", 1, 0, 2, None, "Zinc", align=0, garage=True),
    2312213: house(3, c.BRICK, align=3, bays=5, pitch=0.555),
    2312217: house(0, c.BRICK, align=0, pitch=0.469),
    2312227: Design(CREAM, 1, 0, 2, None, "Zinc", align=0, garage=True),
    2312241: house(
        0, "Whitewash", align=0, fold="hip", extra={1: (3, None), 3: (3, None)}
    ),
    2312243: Design(
        c.BRICK,
        2,
        2,
        15,
        (2, 7, 12),
        "Tar",
        "Sash",
        extra={0: (15, None), 1: (5, 2), 3: (5, 2)},
    ),
    2312254: house(2, CREAM, align=2, door=None, stories=1),
    2312255: house(0, c.BRICK, align=0, pitch=0.467, extra={7: (3, None)}),
    2312261: house(2, "Whitewash", align=2),
    2312275: house(2, c.BRICK, align=2, bays=4, door=1),
    2312288: house(2, MIST, align=2, fold="hip", extra={3: (3, None)}),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2312213, 2312217, 2312255):
            dormer_row(mesh, self.site(i), d, z, 3 if i == 2312213 else 2, 1.104)
        if i == 2312243:
            cornice(mesh, self.site(i), d, z - 6.82, "Ivory", False)

        return mesh, panels


group = Littlepage(
    "CI",
    cipublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312207, 2312241, 2312261, 2312288),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
