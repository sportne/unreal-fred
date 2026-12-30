"""Block AM along Fauquier and Hawke."""

from . import ampublic
from .districtfronts import District, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, c, h
from .rfronts import YELLOW
from .westfronts import dormers, walls

PROTECTED = (2312897, 2312956, 2312964, 2312996, 2313020)
PORCHES = {2312854: (1, 4, "redroof"), 2312921: (0, 2, "sage"), 2312970: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2312868,
            2312888,
            2312901,
            2312935,
            2312952,
            2312972,
            2312982,
            2312986,
            2312989,
            2312994,
            2313001,
            2313009,
            2313011,
        )
    ),
    2312881: house(7, CREAM, "redroof", cross=True, extra={4: (3, 1)}),
    2312885: house(1, "Whitewash", "tan", cross=True),
    2312915: house(5, BUFF, "redroof", cross=True),
    2312930: house(0, CREAM, "sage", stories=1, fold="hip"),
    2312943: house(1, CREAM, stories=1, bays=2, door=None),
    2312949: house(
        5, "Whitewash", "Zinc", fold="hip", extra={10: (3, 1)}, raise_eave=0.654
    ),
    2312950: house(1, "Whitewash", stories=1, door=None, fold="hip"),
    2312963: house(1, MIST, stories=1, door=None, fold="hip"),
    2312971: house(1, BUFF, stories=1, door=None, fold="hip"),
    2312973: house(0, YELLOW, cross=True),
    2312984: house(4, BLUE, cross=True),
    2312987: house(0, "Whitewash", cross=True, extra={5: (5, 2)}),
    2312998: house(5, CREAM, cross=True),
    2313013: house(13, BUFF, bays=1, cross=True),
    2313028: house(8, "Whitewash", extra={13: (3, 1)}, fold="hip"),
}


class Hawke(District):
    def site(self, i):
        if i == 2312987:
            # Pull back the Hawke face to keep a continuous pedestrian strip.
            uv = [c.street((*pt, 0))[:2] for pt in h.outline("VGIN:2312987")]
            return h.sh.Polygon([c.xyz(u, max(v, -467.089), 0)[:2] for u, v in uv])
        return super().site(i)

    def build(self, key):
        if key == "VGIN:2312987":
            return self.piece(self.site(2312987), PLANS[2312987])
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312949:
            dormers(
                mesh,
                (326.74, 331.472),
                -377.142,
                z + 0.911,
                1,
                0.701,
                0.965,
                0.338,
                6.92,
            )
            for u, v in ((333.96, -381.164), (323.745, -384.738)):
                h.kit.stack(mesh, u, v, z - 0.26, z + 4.216)
        if i == 2312984:
            h.kit.stack(mesh, 326.548, -424.11, z - 7.1, z + 3.356, 1.179)
        if i == 2312973:
            h.kit.stack(mesh, 403.9, -456.411, z - 0.956, z + 3.731)

        return mesh, panels


group = Hawke(
    "AM", ampublic, PLANS, porches=PORCHES, protected=PROTECTED, porch_ids=(2312949,)
)
POOL = (2312962, 2312965, 2312966, 2312968, 2313021, 2313024)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
