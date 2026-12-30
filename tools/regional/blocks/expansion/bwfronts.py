"""Block BW north of Amelia."""

from . import bwpublic
from .districtfronts import District, house, secondary
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2324551, 2324556)
PORCHES = {
    2324540: (1, 2, "Zinc"),
    2321630: (0, 2, "Zinc"),
    2321637: (0, 2, "Zinc"),
    2321659: (0, 2, "Zinc"),
    2324572: (4, 2, "Zinc"),
    2324576: (2, 2, "Zinc"),
    2324591: (2, 2, "Zinc"),
    2324602: (2, 2, "Zinc"),
    2324584: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321599,
            2321611,
            2321628,
            2321643,
            2321652,
            2321670,
            2321674,
            2321680,
            2324559,
            2324561,
            2324564,
            2324567,
            2324568,
        )
    ),
    2321590: Design(
        "InfillBrick",
        1,
        0,
        3,
        1,
        "Tar",
        extra={1: (5, 2)},
        ribbon=True,
        raise_eave=0.603,
    ),
    2321604: house(1, MIST, door=0, align=1, cross=True),
    2321614: Design(
        CREAM, 1, 0, 5, 2, "Tar", extra={3: (3, None)}, ribbon=True, raise_eave=0.496
    ),
    2321621: Design(CREAM, 1, 5, 3, None, "Membrane", garage=True),
    2321626: house(0, CREAM, "redroof", align=0, cross=True),
    2321632: house(0, CREAM, bays=1, align=0, stories=1),
    2321644: house(0, "navy", align=0, cross=True),
    2321656: house(0, MIST, align=0, cross=True),
    2321662: house(0, "Whitewash", align=0, fold="hip"),
    2321666: house(0, "Whitewash", align=0, fold="hip"),
    2321673: house(
        5,
        CREAM,
        "tan",
        align=5,
        bays=9,
        door=(1, 4, 7),
        extra={0: (2, None)},
        pitch=0.477,
    ),
    2321682: house(5, "Whitewash", align=5, cross=True, stories=1),
    2324555: house(1, MIST, align=1, cross=True),
    2324565: house(8, CREAM, align=8, fold="hip", extra={1: (3, 1), 7: (2, None)}),
    2324566: Design(CREAM, 1, 1, 3, None, "Zinc", align=1),
    2324571: house(6, "Whitewash", align=6, cross=True, bays=2),
    2324574: house(3, MIST, align=3, stories=1, bays=5),
    2324579: house(6, "Whitewash", "redroof", align=6, cross=True),
    2324583: house(
        8,
        CREAM,
        "Zinc",
        bays=1,
        align=8,
        cross=True,
        fold="hip",
        extra={6: (1, None)},
        cover=True,
        raise_eave=0.572,
    ),
    2324589: house(
        10,
        "Whitewash",
        "Zinc",
        bays=1,
        align=10,
        cross=True,
        fold="hip",
        extra={8: (1, None)},
        raise_eave=0.649,
    ),
    2324600: house(
        8,
        CREAM,
        "Zinc",
        bays=1,
        align=8,
        cross=True,
        fold="hip",
        extra={6: (1, None)},
        raise_eave=0.636,
    ),
}


WINGS = {
    2324578: (
        house(2, "Whitewash", align=2, fold="hip", bays=5),
        house(0, "Whitewash", align=0, door=None, bays=5, stories=1),
    )
}


class Canal(District):
    def site(self, i):
        if i != 2321673:
            return super().site(i)
        # Recess the long Canal wall so the three door approaches fit the walk.
        pts = h.outline("VGIN:2321673")
        for k in (0, 5):
            u, _, _ = c.street((*pts[k], 0))
            pts[k] = c.xyz(u, -696.394, 0)[:2]
        return h.sh.Polygon(pts)

    def build(self, key):
        if key == "VGIN:2321673":
            return self.piece(self.site(2321673), PLANS[2321673])
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2324583, 2324589, 2324600):
            u, v, _ = c.street(p.pt(1.476, 0, -6.413))
            h.kit.stack(mesh, u, v, z - 0.446, z + 3.633, 0.942)

        return mesh, panels


group = Canal(
    "BW",
    bwpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321626, 2321656, 2321666, 2324555, 2324579),
    wings=WINGS,
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
