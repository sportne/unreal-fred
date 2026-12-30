"""Block DZ near Pelham."""

from . import dzpublic
from .civic import pediment
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, Design, c, h
from .nfronts import porch
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2321812: (0, 4, "Zinc"), 2321249: (0, 2, "Zinc"), 2321288: (0, 2, "Zinc")}
PLANS = {
    **secondary((2321816, 2321817, 2321820)),
    2321277: house(0, c.BRICK, align=0, stories=1),
    2321280: house(0, BUFF, "tan", align=1, stories=1, extra={1: (10, None)}),
    2321305: house(
        1,
        c.BRICK,
        bays=1,
        align=2,
        extra={0: (2, None), 2: (6, 3)},
        stories=1,
        raise_eave=1.134,
    ),
    2321814: house(0, c.BRICK, align=0, extra={1: (5, None)}),
    2321815: house(0, c.BRICK, align=1),
    2321819: house(2, c.BRICK, bays=1, align=2, extra={0: (2, None)}),
    2321823: Design("Whitewash", 1, 2, 2, None, "Zinc", align=2, garage=True),
    2321825: house(
        3,
        CREAM,
        align=3,
        bays=9,
        door=6,
        stories=1,
        fold="hip",
        pitch=0.393,
        raise_eave=0.625,
    ),
    2321829: Design(
        "Whitewash",
        1,
        16,
        5,
        2,
        "Membrane",
        "Sash",
        extra={14: (9, 4), 18: (5, 2), 23: (5, 2), 24: (5, 2), 25: (7, 3)},
        raise_eave=0.742,
    ),
    2321830: Design(
        BUFF,
        1,
        5,
        7,
        3,
        "tan",
        "Sash",
        align=1,
        pitch=0.265,
        extra={3: (3, None), 9: (5, None)},
        raise_eave=0.512,
    ),
}


class Pelham(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321280:
            solar_bank(mesh, key, self.site(i), d, z, 12, 2)
        if i == 2321814:
            porch(mesh, p, 1.826, z - 3.785, 4, "Zinc", ground=dzpublic)
        if i == 2321829:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
            for index in (18, 23):
                q = walls(self.site(i))[index]
                j = h.Timber(mesh, q)
                for end in (0, q.w):
                    j.bar("DeepPine", end, z - 0.015, q.w / 2, z + 0.476, 0.207, 0.324)
                canopy(mesh, q, z - 0.524, "DeepPine", 1.023, 0.214, q.w - 0.214)
            h.kit.stack(mesh, 196.927, -1117.133, z - 0.412, z + 6.726, 1.235)
        if i == 2321830:
            for x in (2.11, 6.882, 11.01, 15.357, 19.81):
                g = h.plane(p.pt(x - 1.796, 0, 0)[:2], p.pt(x + 1.796, 0, 0)[:2])
                pediment(mesh, g, z - 0.07, g.w, 0.721, 3.825, "tan", BUFF)

        return mesh, panels


group = Pelham("DZ", dzpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
