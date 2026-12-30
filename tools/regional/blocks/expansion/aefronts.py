"""Block AE. Street-facing edges and smaller building parts."""

import math
from collections import defaultdict

from . import aepublic
from .districtfronts import District, house, secondary
from .fronts import BLUE, CREAM, MIST, TEAL, Design, c, h
from .rfronts import YELLOW
from .westfronts import canopy, walls

PROTECTED = (2312760, 2312768, 2312772, 2312890)
PORCHES = {
    2312782: (1, 2, "Zinc"),
    2312780: (0, 2, "Zinc"),
    2312804: (0, 2, "Zinc"),
    2312823: (2, 2, "Zinc"),
    2312848: (3, 2, "Zinc"),
}
PLANS = {
    2312769: Design("Whitewash", 1, 1, 2, None, c.SLATE, garage=True),
    2312796: house(1, CREAM, stories=1, door=None),
    2312781: Design("Ivory", 1, 1, 0, None, c.SLATE),
    2312784: Design("Ivory", 1, 1, 0, None, "Zinc"),
    **secondary(
        (
            2312761,
            2312767,
            2312774,
            2312778,
            2312786,
            2312789,
            2312790,
            2312792,
            2312793,
            2312795,
            2312799,
            2312802,
            2312806,
            2312808,
            2312812,
            2312814,
            2312818,
            2312825,
            2312827,
            2312834,
            2312838,
            2312841,
            2312856,
            2312863,
        )
    ),
    2312766: house(0, TEAL, fold="hip", bays=5),
    2312785: house(0, MIST, cross=True),
    2312794: house(0, BLUE, fold="hip"),
    2312800: house(
        2, c.BRICK, "Membrane", stories=3, bays=5, shutters=False, extra={1: (7, 2)}
    ),
    2312813: house(0, CREAM, bays=1, fold="hip"),
    2312821: house(4, CREAM, "pale", fold="hip"),
    2312828: house(0, YELLOW, fold="hip"),
    2312845: house(7, BLUE, bays=5),
    2312852: house(16, c.BRICK, fold="hip", pitch=0.392, faces={3: TEAL}),
    2312865: house(7, "Whitewash", fold="hip"),
}


class Fauquier(District):
    def build(self, key):
        if key in ("VGIN:2312781", "VGIN:2312784"):
            center = c.xyz(367, -292.5, 0)
            z = aepublic.surface(center[:2])[0] + 3.111
            mesh = defaultdict(list)
            pts = [
                c.xyz(
                    367 + 3.146 * math.cos(i * math.pi / 4),
                    -292.5 + 3.146 * math.sin(i * math.pi / 4),
                    z,
                )
                for i in range(8)
            ]
            for i, pt in enumerate(pts):
                edge = h.plane(pts[i - 1][:2], pt[:2])
                j = h.Timber(mesh, edge)
                if key == "VGIN:2312781":
                    h.column(
                        j,
                        0,
                        0,
                        aepublic.surface(pts[i - 1][:2])[0] - 0.145,
                        z - 0.213,
                        0.127,
                    )
                    j.box("Ivory", 0, edge.w, z - 0.213, z, 0.179, -0.179)
                else:
                    peak = (*center[:2], z + 1.878)
                    c.add(mesh, c.SLATE, pts[i - 1], pt, peak)
                    c.add(
                        mesh,
                        "Whitewash",
                        *((u, v, t - 0.06) for u, v, t in (peak, pt, pts[i - 1])),
                    )
            return mesh, []
        mesh, panels = super().build(key)
        if key == "VGIN:2312800":
            p = walls(self.site(2312800))[2]
            canopy(
                mesh,
                p,
                self.grade(p, p.w / 2) + 2.831,
                "Ivory",
                2.126,
                p.w * 0.5 - 3.26,
                p.w * 0.5 + 3.26,
            )
        return mesh, panels


group = Fauquier("AE", aepublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {"AE": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
