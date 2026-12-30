"""Block CK near Weedon."""

from . import ckpublic
from .districtfronts import District, cornice, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = ()
PORCHES = {2311696: (2, 4, "Zinc")}
PLANS = {
    **secondary(
        (
            2311577,
            2311590,
            2311604,
            2311605,
            2311618,
            2311623,
            2311630,
            2311633,
            2311634,
            2311638,
            2311639,
            2311646,
            2311648,
            2311657,
            2311686,
            2311702,
            2311703,
            2311730,
        )
    ),
    2311575: house(0, CREAM, align=0, fold="hip", extra={3: (2, 0)}),
    2311585: Design("Whitewash", 1, 3, 2, None, "Zinc", garage=True, align=3),
    2311592: house(0, MIST, align=0),
    2311600: house(3, "Whitewash", align=3, cross=True),
    2311609: house(0, c.BRICK, align=0),
    2311616: house(5, CREAM, stories=1, door=None, align=5),
    2311620: house(5, BUFF, bays=2, align=5, fold="hip", extra={7: (2, None)}),
    2311625: house(3, CREAM, align=3, fold="hip"),
    2311628: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2311631: house(0, "Whitewash", align=0),
    2311637: house(1, BLUE, align=1, extra={2: (4, 2)}),
    2311645: house(0, CREAM, align=0),
    2311655: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2311658: house(8, "Whitewash", align=8, fold="hip"),
    2311664: Design(
        BUFF,
        1,
        8,
        2,
        1,
        "Tar",
        extra={1: (3, 1), 9: (3, None)},
        workshop=True,
        raise_eave=0.64,
    ),
    2311668: house(3, "Whitewash", stories=1, align=3, door=None),
    2311669: Design("Whitewash", 1, 2, 2, None, "Zinc", garage=True, align=2),
    2311671: house(4, MIST, align=4),
    2311677: house(4, "Whitewash", align=4),
    2311682: house(3, "Whitewash", align=3, fold="hip", bays=5),
    2311695: house(8, OLIVE, align=8),
    2311707: house(6, "Whitewash", align=6),
    2311711: house(9, c.BRICK, align=9, extra={7: (3, None)}, fold="hip"),
    2311719: house(4, MIST, align=4),
    2311748: house(7, BUFF, align=7, fold="hip", extra={12: (3, 1)}),
}


class Weedon(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311664:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave, "Sash")

        return mesh, panels


group = Weedon(
    "CK",
    ckpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2311575,
        2311600,
        2311625,
        2311631,
        2311637,
        2311658,
        2311671,
        2311677,
        2311707,
        2311719,
        2311748,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
