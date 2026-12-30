"""Block BF between Hawke and Pitt."""

from . import bfpublic
from .civic import pediment
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BLUE, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2313034, 2313064, 2313065, 2321395, 2321404)
PORCHES = {2313010: (0, 2, "Zinc"), 2321347: (2, 2, "Zinc"), 2321380: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2313027,
            2313030,
            2313031,
            2313038,
            2313047,
            2313050,
            2313055,
            2313066,
            2313069,
            2313076,
            2313081,
            2321353,
            2321360,
            2321367,
            2321368,
            2321373,
            2321387,
            2321389,
            2321392,
        )
    ),
    2313019: house(1, BLUE, align=1, pitch=0.592, bays=5, extra={0: (2, 0)}),
    2313036: house(1, CREAM, stories=1),
    2313037: house(1, "Whitewash", cross=True),
    2313051: house(0, c.BRICK, cross=True),
    2313068: house(0, "Whitewash", cross=True),
    2313075: house(2, BLUE, cross=True),
    2313080: house(0, "InfillBrick", cross=True),
    2313085: house(2, c.BRICK, fold="hip"),
    2321354: Design("Whitewash", 1, 0, 2, None, "Zinc", ribbon=True),
    2321358: house(0, CREAM, fold="hip"),
    2321362: house(0, "Whitewash", stories=1, door=None),
    2321366: house(6, MIST, align=6, cross=True),
    2321374: house(0, "Whitewash", bays=1, fold="hip"),
    2321378: house(4, CREAM, fold="hip", gable=3.904),
    2321385: house(4, "Whitewash", stories=1, door=None),
    2321388: house(7, MIST, bays=1, cross=True, align=7),
    2321401: house(6, CREAM, bays=1, cross=True),
    2321422: house(9, "Whitewash", door=None, align=9),
    2321427: house(4, "Whitewash", extra={7: (3, 1)}, cross=True, align=4, pitch=0.57),
}


class Pitt(District):
    def site(self, i):
        if i != 2321401:
            return super().site(i)
        # Keep the door and the two short returns away from the Pitt walk.
        pts = h.outline("VGIN:2321401")
        for k, offset in ((6, 1.213), (7, 1.213), (8, 0.967), (9, 0.967), (10, 0.465)):
            u, v, _ = c.street((*pts[k], 0))
            pts[k] = c.xyz(u, v + offset, 0)[:2]
        return h.sh.Polygon(pts)

    def build(self, key):
        if key == "VGIN:2321401":
            return self.piece(self.site(2321401), PLANS[2321401])
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2313019:
            dormer_row(mesh, self.site(i), d, z, 3)
        if i == 2313075:
            h.kit.stack(mesh, 325.588, -498.52, z + 0.828, z + 3.646, 0.966)
        if i == 2321427:
            q = walls(self.site(i))[7]
            pediment(mesh, q, z - 0.067, 5.782, 1.895, 3.905, c.SLATE, "Whitewash")

        return mesh, panels


group = Pitt(
    "BF",
    bfpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2313037, 2313051, 2321366),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
