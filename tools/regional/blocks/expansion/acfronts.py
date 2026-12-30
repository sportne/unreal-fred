"""Editable primary lots and secondary envelopes for block AC."""

from . import acpublic
from .civic import pediment
from .districtfronts import District, house, secondary
from .fronts import BUFF, CREAM, MIST, c
from .nfronts import porch
from .westfronts import dormers, walls

PROTECTED = (
    2311926,
    2311927,
    2317042,
    2317053,
    2317079,
    2317102,
    2317133,
    2317182,
    2317190,
    2317192,
    2317199,
    2317201,
)
PORCHES = {
    i: (edge, n, "Zinc")
    for i, (edge, n) in {
        2311946: (1, 2),
        2317014: (1, 2),
        2317069: (1, 2),
        2317175: (2, 2),
    }.items()
}
PLANS = {
    **secondary(
        (
            2311950,
            2311956,
            2311922,
            2311929,
            2311935,
            2311938,
            2317017,
            2317023,
            2317024,
            2317037,
            2317043,
            2317051,
            2317066,
            2317081,
            2317091,
            2317095,
            2317098,
            2317103,
            2317108,
            2317111,
            2317118,
            2317130,
            2317150,
            2317154,
            2317163,
            2317176,
            2317179,
            2317189,
            2317196,
        )
    ),
    2311937: house(0, CREAM, "Tar", bays=2, stories=1),
    2311951: house(1, "Whitewash", "Tar", bays=2, stories=1),
    2311955: house(1, BUFF, bays=2),
    2311962: house(5, MIST),
    2311967: house(7, c.BRICK),
    2317011: house(1, CREAM, bays=5),
    2317025: house(1, "Whitewash"),
    2317065: house(3, "InfillBrick", bays=1),
    2317073: house(11, c.BRICK),
    2317075: house(1, "Whitewash", "sage", bays=5, cover=True),
    2317088: house(5, "Whitewash", bays=2),
    2317090: house(3, BUFF, bays=1),
    2317096: house(1, MIST, cover=True),
    2317109: house(7, c.BRICK, stories=1),
    2317122: house(5, c.BRICK, fold="hip"),
    2317131: house(7, CREAM),
    2317138: house(
        13,
        CREAM,
        cross=True,
        pitch=0.698,
        upper_only=(17,),
        raise_eave=0.837,
        extra={17: (3, None), 23: (1, None)},
    ),
    2317148: house(5, CREAM, stories=1),
    2317159: house(9, "Whitewash", fold="hip"),
    2317180: house(6, c.BRICK, fold="hip", bays=5),
}
WINGS = {}


class Wedge(District):
    def build(self, key):
        mesh, lights = super().build(key)
        if key == "VGIN:2317138":
            front = walls(self.site(2317138))[13]
            porch(
                mesh,
                front,
                2.492,
                self.grade(front, front.w * 0.5) + 3.018,
                4,
                c.SLATE,
                0.684,
                ground=acpublic,
            )
        if key == "VGIN:2317175":
            p = walls(self.site(2317175))[2]
            z = self.grade(p, p.w * 0.5) + 3.207
            pediment(mesh, p, z, p.w + 0.062, 0.769, 1.897)
        if key == "VGIN:2317109":
            front = walls(self.site(2317109))[7]
            eave = self.grade(front, front.w * 0.5) + 3.47
            for u, v in ((458.791, 161.76), (461.016, 162.652), (463.033, 163.343)):
                dormers(
                    mesh,
                    (u,),
                    v,
                    eave + (v - 160.213) * 0.388,
                    -1,
                    0.596,
                    0.837,
                    0.277,
                    3.17,
                )
        return mesh, lights


group = Wedge(
    "AC",
    acpublic,
    PLANS,
    WINGS,
    PORCHES,
    protected=PROTECTED,
    stacks={
        2317075: ((433.493, 211.07, 24.832, 27.441), (440.629, 211.07, 24.832, 27.441))
    },
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"AC": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
