"""Block AO along Fauquier and Hawke."""

from . import aopublic
from .districtfronts import District, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c
from .westfronts import canopy, mechanical, walls

PROTECTED = (2313083, 2317538, 2321370)
PORCHES = {
    2313049: (0, 2, "Zinc"),
    2317532: (1, 2, "Zinc"),
    2317540: (3, 2, "Zinc"),
    2317541: (1, 2, "Zinc"),
    2321364: (0, 2, "Zinc"),
}
PLANS = {
    **secondary((2317548, 2317553, 2317554, 2317555, 2321379, 2321383, 2324385)),
    2313046: house(0, "Whitewash", cross=True),
    2313060: house(0, BLUE, cross=True),
    2313074: house(0, MIST, bays=5),
    2317535: house(0, CREAM, fold="hip", extra={1: (1, None), 2: (1, None)}),
    2317539: house(1, "Whitewash", bays=1, extra={2: (2, None)}, cross=True),
    2317542: house(1, "Ivory", bays=1, cross=True),
    2317546: house(3, "Whitewash", bays=1, cross=True),
    2317565: house(6, BUFF, bays=7, extra={3: (3, 1)}, pitch=0.566, gable=5.527),
    2321372: house(0, "Whitewash", "redroof", cross=True),
    2324390: Design(
        "Whitewash",
        1,
        4,
        4,
        0,
        "Membrane",
        "Sash",
        garage=True,
        extra={2: (4, 1)},
        raise_eave=1.417,
        faces={1: "InfillBrick"},
    ),
    2324396: house(3, MIST, stories=1),
}


class Hawke(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2317535:
            c.dormer(mesh, 189.584, -377.8, z + 0.457, 0.678, 0.905, 0.301, 3.941)
        if i == 2324390:
            mechanical(mesh, [(134.551, -445, 1.05), (140.93, -434.72, 0.93)], z + 0.01)
            canopy(mesh, p, z - 1.421, "Sash", 0.864)

        return mesh, panels


group = Hawke("AO", aopublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
