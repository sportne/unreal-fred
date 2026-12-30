"""Block JR in the western and northern residential expansion."""

from . import jrpublic
from .districtfronts import (
    District,
    secondary,
)
from .fronts import Design

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322208: Design("Sash", 1, 0, 0, None),
}

from .jqfronts import pavilion


class Shelter(District):
    def build(self, key):
        return pavilion(self.site(2322208), jrpublic)


group = Shelter("JR", jrpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
