"""O. Princess Anne to Caroline south of Hanover."""

from . import opublic
from .fronts import CREAM, MIST, TEAL, Design, c, h
from .southfronts import Charlotte

# isort: split
# The block's public module sets the regional import path for standalone previews.
from r17.civic import court, hall

HIDE = ()

PLANS = {
    2317162: Design("InfillBrick", 1, 5, 1, None, "Tar"),
    2317167: Design("Limewash", 1, 7, 1, None, "Zinc"),
    2317169: Design(c.BRICK, 1, 1, 2, 1, "Membrane"),
    # The custom court shell owns both facade levels, the mansard and cupola.
    2317173: Design(c.BRICK, 4, 10, 5, 2, "Membrane"),
    2317195: Design("InfillBrick", 1, 3, 2, None, "Tar"),
    2317207: Design(
        c.BRICK,
        3,
        4,
        5,
        2,
        "pale",
        "Mahogany",
        fold="hip",
        extra={9: (4, 1), 11: (5, 2), 16: (6, 2)},
        raise_eave=1.13,
    ),
    2317219: Design(
        c.BRICK,
        3,
        8,
        5,
        2,
        "Membrane",
        "Sash",
        shop="STORIES",
        extra={9: (10, 3), 0: (4, 1)},
        raise_eave=1.405,
    ),
}
WINGS = {
    2317194: (
        Design(
            c.BRICK,
            3,
            4,
            3,
            1,
            c.SLATE,
            "Sash",
            shop="ARTS",
            sections=(
                (CREAM, "navy", "TEA"),
                (c.BRICK, "PortWine", "ARTS"),
                (MIST, "Sash", "PRINTS"),
                ("Whitewash", "DeepPine", "VINYL"),
            ),
        ),
        Design("InfillBrick", 1, 9, 6, 2, "Tar", raise_eave=0.58),
    ),
    2317211: (
        Design(CREAM, 1, 4, 3, 1, "Tar", "DeepPine", shop="OLIVE"),
        Design(c.BRICK, 2, 2, 3, 2, c.SLATE, "Sash", shop="POETRY"),
        Design(TEAL, 2, 4, 3, 0, c.SLATE, "navy", shop="TEA"),
        Design(c.BRICK, 2, 4, 3, 1, c.SLATE, "PortWine", shop="VINYL", raise_eave=0.47),
        Design("InfillBrick", 1, 1, 5, 2, "Membrane"),
        Design("InfillBrick", 1, 0, 1, None, "Tar"),
    ),
}


class PrincessAnne(Charlotte):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        if recipe is PLANS[2317207] and i in (0, 4, 8):
            return hall.facade(mesh, self, wall, panels, i, base, cap)
        return super().facade(mesh, panels, wall, i, recipe, base, level, cap)

    def build(self, key):
        if key == "VGIN:2317173":
            return court.build(self, key)
        mesh, panels = super().build(key)
        if key == "VGIN:2317211":
            for v in (278.5, 286.2, 294.15):
                h.kit.stack(mesh, 16.15, v, 18.23, 22.17)
        return mesh, panels


group = PrincessAnne("O", opublic, PLANS, WINGS)
REGIONAL = group.ids
BLOCKS = {"O": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
