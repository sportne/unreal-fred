"""Block DO near Littlepage."""

from . import dopublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, c

PROTECTED = (2309279,)
PORCHES = {
    2309303: (0, 4, "Zinc"),
    2309338: (0, 4, "Zinc"),
    2309346: (0, 4, "Zinc"),
    2309357: (2, 4, "Zinc"),
    2311286: (0, 4, "Zinc"),
    2311290: (2, 4, "Zinc"),
    2311306: (2, 4, "Zinc"),
    2311321: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309241,
            2309259,
            2309262,
            2309264,
            2309266,
            2309267,
            2309269,
            2309271,
            2309273,
            2309276,
            2309277,
            2309278,
            2309280,
            2309282,
            2309287,
            2309292,
            2309307,
            2309309,
            2309314,
            2309319,
            2309329,
            2309334,
            2309335,
            2309339,
            2309352,
            2309355,
            2311283,
            2311292,
            2311297,
            2311298,
            2311299,
            2311301,
            2311305,
            2311307,
            2311328,
            2311330,
            2311335,
            2311347,
            2311348,
            2311349,
            2311351,
            2311354,
            2311358,
            2311363,
            2311369,
            2311370,
            2311377,
            2311388,
            2311395,
            2311402,
        )
    ),
    2309238: house(1, c.BRICK, bays=7, align=1, fold="hip", extra={0: (7, 3)}),
    2309249: house(3, CREAM, align=3, cross=True),
    2309257: house(1, "Whitewash", align=1, bays=5, fold="hip", extra={2: (5, None)}),
    2309270: house(0, "Whitewash", align=0, cross=True),
    2309290: house(4, CREAM, align=4, cross=True),
    2309294: house(0, BUFF, align=0),
    2309299: house(6, MIST, align=6, cross=True),
    2309304: house(0, CREAM, align=0, fold="hip", shield="DeepPine"),
    2309308: house(0, MIST, align=0, cross=True),
    2309315: house(
        0, "Whitewash", align=0, cross=True, shutters=False, paint="Mahogany"
    ),
    2309330: house(0, BUFF, align=0, fold="hip"),
    2309336: house(6, "Whitewash", align=6),
    2309337: house(0, CREAM, align=0, cross=True, shutters=False),
    2309347: house(0, MIST, align=0, cross=True),
    2309354: house(2, CREAM, align=2, cross=True),
    2309356: house(0, "Whitewash", align=0, cross=True),
    2309359: house(0, CREAM, align=0),
    2311287: house(2, "Whitewash", align=2, fold="hip"),
    2311296: house(0, "Whitewash", align=0, cross=True),
    2311304: house(2, CREAM, align=2),
    2311317: house(2, MIST, align=2, bays=1, cross=True),
    2311320: house(0, BUFF, align=0, cross=True),
    2311327: house(4, "Whitewash", align=4, cross=True),
    2311341: house(0, CREAM, align=0),
    2311344: house(6, BUFF, align=6, bays=2, cross=True),
    2311353: house(6, "Whitewash", align=6, cross=True),
    2311365: house(2, CREAM, align=2),
    2311372: house(0, "Whitewash", align=0, fold="hip"),
    2311373: house(2, MIST, align=2, cross=True),
    2311385: house(2, CREAM, align=2, cross=True),
    2311386: house(0, CREAM, align=0),
    2311393: house(0, BLUE, "pale", align=0, fold="hip", extra={5: (4, None)}),
}


class Willis(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2309330":
            from dataclasses import replace

            from .nfronts import porch
            from .westfronts import walls

            p = walls(self.site(2309330))[0]
            z = self.grade(p, p.w / 2)
            q = replace(p, origin=p.pt(p.w / 2 - 1.74, 0, 0), w=3.48)
            porch(mesh, q, 1.235, z + 2.83, 2, "Sash", 0.617, ground=dopublic)
        return mesh, panels


group = Willis(
    "DO",
    dopublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2309249,
        2309270,
        2309290,
        2309294,
        2309299,
        2309304,
        2309315,
        2309336,
        2309337,
        2309359,
        2311320,
        2311327,
        2311341,
        2311344,
        2311353,
        2311365,
        2311372,
        2311373,
        2311385,
        2311386,
        2311393,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
