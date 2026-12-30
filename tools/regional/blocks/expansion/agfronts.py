"""Block AG. Street-facing edges and smaller building parts."""

from . import agpublic
from .districtfronts import District, house, secondary
from .fronts import CREAM, MIST, TEAL, Design, c
from .jfronts import rooflights
from .rfronts import YELLOW
from .westfronts import canopy, walls

PROTECTED = (
    2312594,
    2312625,
    2312627,
    2312639,
    2312660,
    2312665,
    2312673,
    2312685,
    2312686,
    2312692,
    2312694,
    2312695,
    2312707,
    2312708,
    2312713,
)
PORCHES = {2312561: (1, 2, "Zinc"), 2312679: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2312582,
            2312603,
            2312611,
            2312612,
            2312638,
            2312640,
            2312647,
            2312649,
            2312677,
            2312680,
            2312700,
            2312703,
            2312706,
            2312710,
            2312716,
        )
    ),
    2312575: Design("Whitewash", 1, 1, 2, None, "Tar", ribbon=True),
    2312587: Design("Whitewash", 1, 1, 2, None, "Tar", ribbon=True),
    2312581: Design(
        "Whitewash",
        1,
        0,
        5,
        2,
        "Membrane",
        "DeepPine",
        storefront=True,
        extra={1: (3, 1), 2: (5, None)},
        ribbon=True,
        raise_eave=0.411,
    ),
    2312598: house(5, MIST, bays=1, cross=True, extra={3: (1, None)}),
    2312655: house(0, CREAM, stories=1),
    2312678: house(2, c.BRICK, cross=True),
    2312720: house(13, "Whitewash"),
    2312727: house(7, YELLOW),
    2312733: house(7, TEAL, fold="hip"),
}


class Douglas(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2312581":
            p = walls(self.site(2312581))[0]
            z = self.grade(p, p.w * 0.5)
            for i in (0, 1):
                left = 0.176 if i == 0 else p.w * 0.6 + 0.176
                canopy(
                    mesh,
                    p,
                    z + 2.616,
                    "DeepPine",
                    0.851,
                    left,
                    left + p.w * 0.4 - 0.344,
                )
        if key == "VGIN:2312678":
            rooflights(mesh, key, self, 4, 1)
        return mesh, panels


group = Douglas("AG", agpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {"AG": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
