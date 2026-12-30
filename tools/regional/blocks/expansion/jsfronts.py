"""Block JS in the western and northern residential expansion."""

from . import jspublic
from .civic import steps
from .districtfronts import (
    District,
    house,
    secondary,
    wing,
)
from .fronts import MIST, Design

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322280: house(4, MIST, "DeepPine", 3, 2, align=5, fold=2, landing=0.49),
}


class Stafford(District):
    def build(self, key):
        i = int(key[5:])
        d = PLANS[i]
        center = wing(key, [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15], d)
        mesh, panels = self.sections(
            self.site(i),
            (
                center,
                wing(key, [0, 1, 15, 16], Design(MIST, 1, 16, 2, None, "Tar")),
                wing(key, [6, 7, 8, 9], Design(MIST, 1, 7, 2, None, "Tar")),
            ),
        )
        q = next(p for p in panels if p.mat == "HouseDoor")
        ground = min(self.grade(q, x, q.depth + 1.474) for x in (-0.811, 0, 0.811))
        steps(
            mesh,
            q,
            0.722,
            1.931,
            3,
            tread=0.384,
            rise=max(0.102, (q.origin[2] - ground - 0.049) / 3),
        )

        return mesh, panels


group = Stafford("JS", jspublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
