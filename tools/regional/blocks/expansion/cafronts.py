"""Block CA by Princess Elizabeth."""

from . import capublic
from .districtfronts import District, dormer_row, house, secondary, wing
from .fronts import BUFF, CREAM, Design, c, h
from .nfronts import porch
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = (2316682, 2317643, 2317669)
PORCHES = {
    2317663: (1, 2, "Zinc"),
    2317636: (2, 2, "Zinc"),
    2317637: (0, 0, "Zinc"),
    2317650: (6, 6, "Zinc"),
    2317662: (5, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2317630,
            2317638,
            2317642,
            2317649,
            2317655,
            2317657,
            2317658,
            2317659,
            2317664,
            2317665,
            2317667,
        )
    ),
    2316667: house(
        0,
        "Whitewash",
        "Zinc",
        bays=5,
        align=0,
        paint="PortWine",
        pitch=0.47,
        extra={10: (3, 1)},
    ),
    2317627: house(0, CREAM, align=0, fold="hip", paint="PortWine"),
    2317629: house(3, "Whitewash", "Zinc", align=3, stories=1, door=None),
    2317635: house(
        0,
        "Whitewash",
        "Zinc",
        align=0,
        paint="PortWine",
        pitch=0.416,
        extra={4: (2, None)},
    ),
    2317640: house(0, "Whitewash", align=0, bays=5, paint="PortWine", fold="hip"),
    2317641: house(8, CREAM, align=8, cross=True, stories=1, extra={10: (1, None)}),
    2317645: house(4, "Whitewash", "Zinc", align=4, cross=True, stories=1),
    2317646: house(
        2,
        "Whitewash",
        bays=1,
        align=2,
        fold="hip",
        paint="PortWine",
        extra={0: (2, None), 4: (2, None), 6: (2, None), 16: (1, 0)},
    ),
    2317651: house(
        0, "Whitewash", align=0, bays=5, fold="hip", paint="PortWine", raise_eave=0.652
    ),
    2317652: Design(CREAM, 1, 2, 3, None, "Zinc", align=2),
    2317653: house(0, CREAM, "Zinc", align=0, paint="PortWine", pitch=0.427),
    2317654: house(0, "Whitewash", align=0, cross=True),
    2317656: house(0, "Whitewash", "Zinc", bays=2, align=0, cross=True),
    2317661: house(6, CREAM, align=6, cross=True, bays=2),
    2317666: Design("InfillBrick", 1, 0, 5, None, "tan", align=0),
    2317668: Design("Whitewash", 1, 7, 3, 1, OLIVE, align=7, cross=True),
}


WINGS = {
    2317670: (
        Design(
            "InfillBrick",
            1,
            4,
            9,
            (2, 6),
            "tan",
            align=4,
            extra={5: (3, 1)},
            raise_eave=0.749,
        ),
        Design(
            BUFF,
            1,
            2,
            7,
            (1, 5),
            "redroof",
            align=2,
            extra={1: (3, 1)},
            raise_eave=0.576,
        ),
    )
}


def stack(mesh, u, v, z, rise):
    j = h.Timber(mesh, c.east(u, v, z))
    j.box("Whitewash", -0.455, 0.455, -0.527, rise, 0.432, -0.432)
    j.box("Ivory", -0.517, 0.517, rise - 0.209, rise + 0.053, 0.49, -0.49)
    j.box("Zinc", -0.522, 0.522, rise + 0.053, rise + 0.119, 0.494, -0.494)
    for x in (-0.203, 0.203):
        j.box("Oxide", x - 0.114, x + 0.114, rise + 0.119, rise + 0.376, 0.115, -0.115)


class Frederick(District):
    def build(self, key):
        if key != "VGIN:2317651":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316667, 2317635, 2317653):
            dormer_row(mesh, self.site(i), d, z, 3 if i == 2316667 else 2, 1.08)
            for x in (0.946, p.w - 0.946):
                u, v, _ = c.street(p.pt(x, 0, -6.516))
                stack(mesh, u, v, z, 4.368)
        if i == 2317637:
            # Place the pair between the flanking windows and door rather
            # than at the eave corners of the separately surveyed canopy.
            front = walls(self.site(2317640))[0]
            edge = walls(self.site(i))[0]
            head = self.grade(edge, edge.w * 0.5) + 3.06
            j = h.Timber(mesh, front)
            for x in (0.4 * front.w, 0.6 * front.w):
                h.column(j, x, 0.911, self.grade(front, x, 0.911) - 0.137, head, 0.139)
            for q in walls(self.site(i)):
                band = h.Timber(mesh, q)
                band.box(
                    "Ivory",
                    -0.036,
                    q.w + 0.036,
                    head - 0.087,
                    head + 0.194,
                    0.077,
                    -0.099,
                )
                band.box(
                    c.SLATE,
                    -0.137,
                    q.w + 0.137,
                    head + 0.194,
                    head + 0.387,
                    0.166,
                    -0.261,
                )
            j.box(
                c.SLATE,
                front.w * 0.267,
                front.w * 0.733,
                head + 0.19,
                head + 0.383,
                1.192,
            )
        if i == 2316667:
            porch(mesh, p, 1.921, z - 3.842, 6, "Zinc", ground=capublic)
        if i == 2317651:
            garden = house(
                14,
                "Whitewash",
                align=14,
                bays=7,
                door=2,
                fold="hip",
                paint="PortWine",
                raise_eave=0.652,
                extra={12: (2, None)},
            )
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, [*range(8), 23], d),
                    wing(key, list(range(7, 24)), garden),
                ),
            )
            for u, v in (
                (-24.52, 822.51),
                (-24.52, 830.94),
                (-46.42, 813.16),
                (-46.42, 828.43),
            ):
                stack(mesh, u, v, z, 4.279)
            porch(mesh, p, 2.242, z - 4.183, 6, "Zinc", ground=capublic)

        return mesh, panels


group = Frederick(
    "CA",
    capublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    north_setbacks={2317668: (732, 1.296)},
    porch_ids=(2317627, 2317635, 2317653, 2317654),
    wings=WINGS,
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
