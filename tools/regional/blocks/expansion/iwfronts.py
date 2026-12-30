"""Block IW in the western and northern residential expansion."""

from . import iwpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, Design, h

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2308936, 2308981, 2315698), aligned=True),
    2308855: Design("Limewash", 1, 0, 5, None, "Zinc", align=0, pitch=0.25),
    2308856: house(1, "Whitewash", "Zinc", 3, 1, align=1, shutters=False),
    2308957: Design(BUFF, 1, 0, 2, None, "Tar", raise_eave=-0.527),
    2315699: Design("Whitewash", 1, 2, 3, None, "Zinc", align=2, pitch=0.29),
    2315700: Design(
        "Whitewash",
        1,
        1,
        7,
        3,
        "Zinc",
        align=1,
        pitch=0.26,
        service_bays=((1, 0), (1, 1), (1, 5), (1, 6)),
        raise_eave=3.925,
        service_finish="Sash",
        extra={3: (8, None)},
        closed=(0, 2),
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i == 2315700:
            from .decks import service_apron

            service_apron(mesh, panels, self.grade)
            for q in panels:
                if q.indices[0] != 1 or q.h < 2.6:
                    continue
                j = h.Timber(mesh, q)
                for x in (-1.704, 1.704):
                    j.box("Sash", x - 0.09, x + 0.09, 0, 3.022, 0.18, 0.04)
                j.box("Zinc", -1.82, 1.82, 2.77, 3.1, 0.27, 0.036)

        return mesh, panels


group = Stafford("IW", iwpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
