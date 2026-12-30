"""Block JN in the western and northern residential expansion."""

from . import jnpublic
from .districtfronts import (
    District,
    house,
    secondary,
    wing,
)
from .fronts import MIST, Design, c

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322088: house(8, MIST, c.SLATE, 5, 2, align=8, fold="hip", cover=True),
}


class Stafford(District):
    def build(self, key):
        i = int(key[5:])
        d = PLANS[i]
        mesh, panels = self.sections(
            self.site(i),
            (
                wing(key, [0, 1, 7, 8, 9, 10, 11], d),
                wing(key, [1, 2, 3, 4, 5, 6, 7], Design(MIST, 1, 3, 3, None, "Tar")),
            ),
        )

        return mesh, panels


group = Stafford("JN", jnpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
