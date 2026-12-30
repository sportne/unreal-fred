"""Block AQ along Fauquier and Hawke."""

from . import aqpublic
from .civic import steps
from .districtfronts import District, house, secondary, wing
from .fronts import BLUE, BUFF, CREAM, MIST, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2324393,)
PORCHES = {
    2324448: (1, 2, "Zinc"),
    2324453: (0, 2, "Zinc"),
    2324464: (2, 2, "Zinc"),
    2324495: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2324387,
            2324391,
            2324398,
            2324400,
            2324405,
            2324414,
            2324417,
            2324422,
            2324428,
            2324429,
            2324434,
            2324436,
            2324452,
            2324458,
            2324459,
            2324468,
            2324470,
            2324471,
            2324476,
            2324478,
            2324483,
        )
    ),
    2324403: house(3, "Whitewash", "redroof", bays=1),
    2324407: house(1, CREAM, door=2),
    2324412: house(0, BLUE, "redroof", bays=1, cross=True),
    2324419: house(1, CREAM, stories=1, door=None),
    2324420: house(0, "Whitewash", cross=True, pitch=0.507),
    2324423: house(5, CREAM, stories=1, bays=5, extra={6: (2, 1)}),
    2324425: house(0, BLUE, fold="hip"),
    2324435: house(2, CREAM, cross=True),
    2324446: house(0, BLUE, "tan", cross=True),
    2324451: house(6, MIST, cross=True, door=0),
    2324462: house(6, "Whitewash", fold="hip"),
    2324463: house(2, BUFF, "redroof", cross=True, extra={0: (2, None)}),
    2324475: house(0, "Whitewash", "redroof", bays=7, extra={17: (3, 1)}),
    2324479: house(
        4, MIST, fold="hip", stories=1, bays=5, landing=0.404, raise_eave=0.584
    ),
    2324489: house(4, CREAM, "sage", cross=True),
    2324494: house(2, "Whitewash", "redroof", cross=True),
}


class Hawke(District):
    def build(self, key):
        if key == "VGIN:2324420":
            # The southern leg falls beyond the Caroline ridge. Give it its
            # own roof at the exact two re-entrant corners.
            mesh, panels = self.sections(
                self.site(2324420),
                (
                    wing(key, [0, 1, 2, 5, 6, 7], PLANS[2324420]),
                    wing(
                        key,
                        [2, 3, 4, 5],
                        house(
                            3, "Whitewash", door=None, fold="hip", align=3, pitch=0.422
                        ),
                    ),
                ),
            )
        else:
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2324425:
            for v in (-406.566, -412.231):
                h.kit.stack(mesh, -20.073, v, z - 0.463, z + 3.341)
        if i == 2324479:
            entry = next(q for q in panels if q.mat == "HouseDoor")
            steps(mesh, entry, 0.94, 2.635, 4, tread=0.293, rise=0.134)
            porch(mesh, p, 1.49, z - 0.284, 6, "Zinc", ground=aqpublic)

        return mesh, panels


group = Hawke("AQ", aqpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2324472, 2324474)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
