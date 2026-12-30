"""Block EB near Grove."""

from . import ebpublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, c
from .westfronts import walls

PROTECTED = (2310746,)
PORCHES = {
    2310654: (0, 2, "Zinc"),
    2310737: (0, 2, "Zinc"),
    2310749: (0, 2, "Zinc"),
    2310830: (0, 2, "Zinc"),
    2310832: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310663,
            2310670,
            2310683,
            2310687,
            2310688,
            2310690,
            2310692,
            2310695,
            2310698,
            2310701,
            2310704,
            2310707,
            2310708,
            2310710,
            2310711,
            2310715,
            2310717,
            2310723,
            2310724,
            2310727,
            2310728,
            2310729,
            2310734,
            2310741,
            2310744,
            2310747,
            2310752,
            2310761,
            2310762,
            2310767,
            2310771,
            2310777,
            2310779,
            2310782,
            2310786,
            2310792,
            2310794,
            2310797,
            2310801,
            2310804,
            2310807,
            2310810,
            2310811,
            2310818,
            2310820,
            2310822,
            2310823,
            2310827,
            2310829,
            2310835,
            2310844,
            2310856,
            2312374,
        )
    ),
    2310656: house(5, CREAM, align=5, cross=True),
    2310660: house(1, MIST, align=1, cross=True, stories=1),
    2310666: house(0, BUFF, align=1, stories=1),
    2310673: house(1, "Whitewash", align=1, fold="hip"),
    2310675: house(3, CREAM, align=3, cross=True),
    2310694: house(0, "Whitewash", align=0, stories=1, fold="hip"),
    2310706: house(0, MIST, align=0, cross=True, stories=1),
    2310719: house(2, CREAM, align=1, stories=1),
    2310720: house(0, "Whitewash", align=3, stories=1),
    2310730: house(6, "Whitewash", align=5, stories=1, bays=1),
    2310731: house(0, MIST, "tan", align=3, stories=1),
    2310745: house(0, CREAM, align=1, stories=1),
    2310755: house(4, BUFF, align=1, stories=1),
    2310760: house(2, "Whitewash", align=7, stories=1),
    2310768: house(4, MIST, align=4, stories=1, fold="hip"),
    2310770: house(0, c.BRICK, align=0, stories=1, fold="hip"),
    2310781: house(0, "Whitewash", align=1, stories=1),
    2310793: house(0, CREAM, align=3, stories=1, bays=2),
    2310796: house(
        6, BUFF, "tan", bays=9, align=6, fold="hip", extra={5: (5, None), 7: (5, None)}
    ),
    2310805: house(6, "Whitewash", align=6, stories=1, cross=True),
    2310808: house(0, "Whitewash", align=3, stories=1),
    2310815: house(6, MIST, align=6, stories=1, fold="hip"),
    2310816: house(0, CREAM, align=0, stories=1, cross=True),
    2310824: house(4, "Whitewash", align=3, stories=1),
    2310826: house(0, BUFF, "tan", align=1, stories=1),
    2310831: house(2, "Whitewash", align=1, stories=1),
    2310836: house(0, "Whitewash", align=1, stories=1),
    2310857: house(7, c.BRICK, align=7, fold="hip", extra={0: (3, None), 5: (3, None)}),
    2310862: house(10, MIST, align=15, stories=1, fold="hip", extra={14: (1, None)}),
    2310880: house(4, CREAM, align=5, stories=1, extra={5: (4, None)}),
    2312369: house(1, "Whitewash", align=1, cross=True),
    2312373: house(1, BUFF, align=1, cross=True),
}


class Grove(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2310719, 2310720, 2310836):
            solar_bank(mesh, key, self.site(i), d, z, 7)

        return mesh, panels


group = Grove(
    "EB",
    ebpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2310656,
        2310660,
        2310673,
        2310675,
        2310706,
        2310719,
        2310768,
        2310781,
        2310805,
        2310815,
        2310824,
        2310880,
        2312369,
        2312373,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
