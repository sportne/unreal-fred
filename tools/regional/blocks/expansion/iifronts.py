"""Block II in the western and northern residential expansion."""

from . import iipublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2317186,)
PORCHES = {
    2317055: (0, 2, "Zinc"),
    2317074: (2, 2, "Zinc"),
    2317099: (2, 2, "Zinc"),
    2317114: (0, 2, "Zinc"),
    2317123: (4, 2, "Zinc"),
    2317678: (2, 4, "Zinc"),
}
PLANS = {
    **secondary((2317140, 2317145, 2317193, 2317679), aligned=True),
    2317060: house(0, CREAM, align=1),
    2317076: house(0, "Whitewash", align=0, fold="hip"),
    2317101: house(0, c.BRICK, align=0, stories=1),
    2317121: house(0, MIST, align=1),
    2317675: Design(BUFF, 1, 0, 1, 0, "Tar"),
    2317676: Design(
        "Whitewash", 1, 1, 3, 1, "Membrane", extra={3: (5, None)}, ribbon=True
    ),
}


from .southfronts import parts


def arcade(wall, bays, door=None, closed=()):
    return Design(
        "Whitewash",
        1,
        wall,
        bays,
        door,
        "Membrane",
        "Sash",
        closed=closed,
        raise_eave=2.241,
        tall_lights=(wall,),
        round_heads=(wall,),
    )


CLUB = {
    2317680: (
        Design(
            "Whitewash",
            1,
            6,
            7,
            3,
            "Membrane",
            "Sash",
            extra={2: (7, 3)},
            closed=(1,),
            raise_eave=2.485,
            tall_lights=(2, 6),
            round_heads=(2, 6),
        ),
        arcade(0, 3, 1, (1, 3)),
        arcade(0, 3, None, (1, 3, 5)),
        arcade(0, 1, None, (5,)),
    )
}


class Waterside(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2317680":
            for shape, d in zip(parts(2317680), CLUB[2317680]):
                p = walls(shape)[d.front]
                g = self.grade(p, p.w / 2)
                cornice(mesh, shape, d, g)
            xy = c.xyz(-134.812, 567.8, 0)[:2]
            z = self.ground.surface(xy)[0]
            h.kit.stack(mesh, -134.812, 567.8, z + 3.76, z + 16.386, 1.449)
        return mesh, panels


group = Waterside(
    "II", iipublic, PLANS, porches=PORCHES, protected=PROTECTED, wings=CLUB
)
# The old club shell is drawn from the shared C2 batch only.
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
