"""Block FB near College."""

from . import fbpublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import canopy, walls

PROTECTED = (2310146,)
PORCHES = {2310141: (1, 4, "Zinc"), 2310180: (1, 0, "Zinc"), 2310181: (1, 0, "Zinc")}
PLANS = {
    **secondary(
        (
            2310131,
            2310132,
            2310139,
            2310148,
            2310151,
            2310157,
            2310164,
            2310165,
            2310174,
            2310175,
            2310183,
            2310184,
        )
    ),
    2310136: house(5, "Whitewash", align=5, fold="hip", extra={1: (2, None)}),
    2310143: house(8, MIST, align=13, bays=1, stories=1, extra={12: (2, None)}),
    2310150: house(4, CREAM, align=5, fold="hip", extra={0: (2, None)}),
    2310154: house(4, "Whitewash", align=4, pitch=0.566, stories=1),
    2310162: house(2, BUFF, align=2),
    2310167: Design(
        c.BRICK,
        2,
        2,
        3,
        1,
        "Membrane",
        "Sash",
        extra={1: (4, 1), 3: (4, 2), 5: (5, None), 11: (5, None)},
    ),
    2310169: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3),
    2310172: house(2, CREAM, align=2, stories=1),
    2310176: house(4, "Whitewash", align=5, stories=1),
    2310179: house(
        11, CREAM, align=8, bays=1, fold="hip", extra={13: (1, None), 15: (1, None)}
    ),
    2310182: house(2, c.BRICK, align=2, stories=1),
    2310186: house(15, MIST, align=0, bays=1, fold="hip"),
    2310189: house(6, "Whitewash", align=6, fold="hip"),
    2310194: house(4, BUFF, align=4, pitch=0.541),
}


class College(District):
    def build(self, key):
        if key == "VGIN:2310194":
            # A narrow north bay has its own ridge, perpendicular to the two
            # dormers. One broad slope left the bay ending at a vertical cut.
            from .districtfronts import wing

            main = wing(key, [0, 1, 2, 3, 4, 5, 6, 9, 10, 11], PLANS[2310194])
            bay = wing(
                key,
                [6, 7, 8, 9],
                Design(BUFF, 2, 7, 1, None, c.SLATE, align=6, pitch=0.448),
            )
            mesh, panels = self.sections(self.site(2310194), [main, bay])
            p = walls(main[0])[main[1].front]
            dormer_row(mesh, main[0], main[1], self.grade(p, p.w / 2) + 6.82, 2, 0.877)
            return mesh, panels
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2310154:
            dormer_row(mesh, self.site(i), d, z, 2, 0.877)
        if i == 2310167:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
            canopy(mesh, p, z - 3.945, "Zinc", 1.807)

        return mesh, panels


group = College(
    "FB",
    fbpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310150, 2310154, 2310172, 2310189),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
