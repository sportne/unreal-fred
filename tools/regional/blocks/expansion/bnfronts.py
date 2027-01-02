"""Block BN near Frederick and Lafayette."""

from . import bnpublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, sh
from .nfronts import porch
from .westfronts import walls

PROTECTED = (
    2311706,
    2311721,
    2311729,
    2311736,
    2311746,
    2311747,
    2311760,
    2311766,
    2311775,
    2311783,
    2311786,
    2311789,
    2316654,
    2316675,
    2316688,
    2316701,
)
PORCHES = {
    2316634: (1, 2, "Zinc"),
    2311651: (0, 2, "Zinc"),
    2311676: (0, 2, "Zinc"),
    2311689: (0, 2, "Zinc"),
    2311708: (0, 2, "Zinc"),
    2311717: (2, 2, "Zinc"),
    2311778: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311662,
            2311688,
            2311699,
            2311709,
            2311728,
            2311735,
            2311738,
            2311752,
            2311761,
            2311768,
            2311769,
            2311776,
            2311793,
            2311795,
            2311802,
            2311809,
        )
    ),
    2311654: house(2, c.BRICK, fold="hip", align=2, extra={5: (1, 0)}),
    2311659: house(3, "Whitewash", stories=1, align=3, door=2),
    2311685: house(0, MIST, cross=True, align=0),
    2311697: house(0, BUFF, bays=1, cross=True, align=0),
    2311716: house(0, "Whitewash", cross=True, align=0),
    2311754: Design(
        CREAM,
        1,
        3,
        7,
        (1, 5),
        c.SLATE,
        align=3,
        pitch=0.461,
        extra={0: (7, 3)},
        raise_eave=1.113,
    ),
    2311780: house(8, BUFF, stories=1, align=8, door=None),
    2311782: house(2, MIST, stories=1, align=2),
    2311787: house(6, "Whitewash", align=6),
    2311807: Design(
        "Whitewash",
        1,
        5,
        3,
        1,
        "Membrane",
        extra={0: (7, 3), 2: (3, 1)},
        raise_eave=0.781,
    ),
    2316672: house(5, CREAM, align=5, bays=1),
    2316691: house(2, "Whitewash", stories=1, door=None, align=2),
    2316723: Design(
        "Whitewash", 1, 2, 5, 2, c.SLATE, align=2, pitch=0.671, extra={1: (3, 1)}
    ),
}


class Frederick(District):
    def build(self, key):
        if key == "VGIN:2311676":
            # 703 Lee has a straight wall. The independent porch outline steps
            # 25 cm clear of it halfway across the door. Continue along that
            # return to seat the roof about 5 cm into the wall. Leave both
            # ends, the front edge, posts and survey polygons as published.
            roof = self.site(2311676)
            points = list(roof.exterior.coords)[:-1]
            assert len(points) == 6
            corner = (points.index(min(points)) + 4) % len(points)
            points[corner] = tuple(
                a + 0.60 * (b - a) for a, b in zip(points[corner], points[corner - 1])
            )
            return self.piece(sh.Polygon(points), None, self.porches[2311676])
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316723:
            dormer_row(mesh, self.site(i), d, z, 4, 0.912)
        if i == 2311716:
            porch(mesh, p, 1.421, z - 3.86, 4, "Zinc", ground=bnpublic)

        return mesh, panels


group = Frederick("BN", bnpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
