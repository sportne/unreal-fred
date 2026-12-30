"""Block BJ between Hawke and Pitt."""

from dataclasses import replace

from . import bjpublic
from .districtfronts import District, house, secondary
from .fronts import CREAM, MIST, Design, c, h
from .rfronts import YELLOW
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = (2324498, 2324525, 2324532, 2324553, 2324573)
PORCHES = {2324485: (0, 2, "Zinc"), 2324493: (0, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2324499,
            2324502,
            2324503,
            2324526,
            2324533,
            2324542,
            2324550,
            2324554,
            2324557,
            2324558,
            2324570,
        )
    ),
    2324490: house(0, YELLOW, cross=True, extra={1: (5, 2)}),
    2324496: house(0, CREAM, "redroof", cross=True),
    2324501: house(1, OLIVE, fold="hip"),
    2324504: house(3, MIST, cross=True, bays=1),
    2324529: Design(
        CREAM, 3, 1, 2, None, c.SLATE, extra={0: (1, None)}, upper_only=(1,)
    ),
    2324541: Design(CREAM, 2, 4, 2, 0, c.SLATE, extra={0: (2, None), 11: (3, 1)}),
    2324543: Design(CREAM, 2, 1, 3, 1, c.SLATE),
    2324537: Design(CREAM, 2, 0, 0, None, c.SLATE),
    2324545: Design("Whitewash", 1, 2, 3, 1, "Zinc", align=2),
    2324549: house(0, MIST, cross=True),
    2324560: house(0, "Whitewash", fold="hip", extra={9: (3, 1)}),
}


class Pitt(District):
    def build(self, key):
        i = int(key[5:])
        if i in (2324529, 2324541, 2324543, 2324537):
            # Carry one ridge across the attached parts using a shared
            # elevation. The west projection has an extra high window pair.
            station = walls(self.site(2324541))[4]
            peak = self.grade(station, station.w / 2) + 11.844
            d = replace(PLANS[i], joint_ridge=(1, -514.761, peak, 0.514))
            return self.piece(self.site(i), d)
        mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2324549:
            h.kit.stack(mesh, -22.019, -545.378, z - 0.427, z + 3.72, 0.892)

        return mesh, panels


group = Pitt(
    "BJ",
    bjpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2324549, 2324560),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
