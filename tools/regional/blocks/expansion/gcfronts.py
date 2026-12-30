"""Block GC in the western and northern residential expansion."""

from . import gcpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2310903, 2319922, 2319929)
PORCHES = {
    2310833: (3, 4, "Zinc"),
    2310854: (1, 3, "Zinc"),
    2310861: (1, 2, "Zinc"),
    2310878: (3, 2, "Zinc"),
    2310908: (4, 2, "Zinc"),
    2310910: (1, 2, "Zinc"),
    2319897: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310840,
            2310843,
            2310848,
            2310851,
            2310860,
            2310863,
            2310886,
            2310893,
            2310894,
            2310905,
            2319879,
            2319882,
            2319889,
            2319892,
            2319906,
            2319915,
            2319918,
            2319926,
            2319932,
        ),
        aligned=True,
    ),
    2310834: house(0, c.BRICK, align=0, fold="hip", extra={9: (3, None)}),
    2310842: house(0, MIST, align=0, stories=1, pitch=0.537),
    2310858: house(4, CREAM, align=4, fold="hip", extra={3: (4, None)}),
    2310865: house(0, "Whitewash", align=1, stories=1),
    2310875: house(4, c.BRICK, align=6, stories=1, extra={6: (3, None)}),
    2310876: Design("Whitewash", 1, 2, 2, None, "Zinc", align=1, garage=True),
    2310884: house(2, CREAM, align=2, stories=1),
    2310897: house(0, c.BRICK, align=0, stories=1, bays=5),
    2310900: Design("Whitewash", 1, 4, 1, None, "Zinc", garage=True, align=3),
    2310911: house(2, "Whitewash", align=7, bays=1, extra={0: (1, None), 6: (1, None)}),
    2319878: house(10, MIST, align=11),
    2319880: house(0, c.BRICK, align=0, stories=1),
    2319883: Design("Whitewash", 1, 6, 2, None, "Zinc", align=7),
    2319886: house(2, "Whitewash", align=2, pitch=0.612, stories=1),
    2319895: house(0, CREAM, align=0, fold="hip", bays=5),
    2319903: house(8, MIST, align=9),
    2319909: house(0, "Whitewash", align=0, pitch=0.563, stories=1),
    2319911: Design("Whitewash", 1, 4, 3, None, "Zinc", align=4),
    2319914: house(6, CREAM, align=7),
    2319920: house(0, c.BRICK, align=0, fold="hip", bays=5),
    2319923: house(2, MIST, align=1),
    2319934: house(10, "Whitewash", align=10),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2310842, 2319886, 2319909):
            dormer_row(mesh, self.site(i), d, z, 2, 0.834)
        if i == 2310897:
            h.kit.stack(mesh, 1061.5, -880.84, z - 0.317, z + 3.58, 0.866)

        return mesh, panels


group = Stafford(
    "GC",
    gcpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310842, 2310865, 2310884, 2319878, 2319886, 2319909, 2319914, 2319934),
)
POOL = (2310866, 2310869)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
