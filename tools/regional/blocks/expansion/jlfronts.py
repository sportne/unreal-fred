"""Block JL in the western and northern residential expansion."""

from . import jlpublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2307348: (0, 2, "Zinc"),
    2307357: (0, 2, "Zinc"),
    2307369: (1, 2, "Zinc"),
    2307382: (2, 2, "Zinc"),
    2307395: (1, 2, "Zinc"),
    2307401: (3, 2, "Zinc"),
    2307421: (0, 0, "Zinc"),
}
PLANS = {
    **secondary((2307367, 2307427), aligned=True),
    2307366: house(3, CREAM, c.SLATE, 3, 2, align=7, gable=4.143, cover=True),
    2307378: house(1, CREAM, c.SLATE, 3, 2, align=0, fold="hip"),
    2307399: house(1, "Whitewash", c.SLATE, 3, 2, align=8, gable=4.699),
    2307412: house(3, CREAM, c.SLATE, 3, 1, align=3, pitch=0.475, fold="hip"),
    2307428: house(2, "Whitewash", c.SLATE, 5, 2, align=2, fold="hip"),
}


class Keeneland(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2307378":
            # Estimate the garage gable on the projecting wing. Its slate
            # slopes die into the hip before the entrance wall steps back.
            d = PLANS[2307378]
            faces = walls(self.site(2307378))
            front = faces[d.front]
            eave = self.grade(front, front.w / 2) + d.floors * 3.35 + 0.12
            pediment(mesh, faces[3], eave - 0.106, 5.95, 1.3, 3.43, d.roof, d.wall)
        return mesh, panels


group = Keeneland("JL", jlpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
