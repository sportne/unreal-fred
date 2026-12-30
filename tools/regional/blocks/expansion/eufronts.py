"""Block EU near Germania."""

from . import eupublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, Design, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2321987: (1, 4, "Zinc"), 2321996: (1, 2, "Zinc")}
PLANS = {
    **secondary((2321990, 2321991)),
    2320389: Design(
        "Limewash",
        1,
        5,
        9,
        4,
        "Zinc",
        align=5,
        pitch=0.343,
        workshop=True,
        extra={3: (5, 1), 0: (3, None)},
        raise_eave=1.728,
    ),
    2321986: house(0, CREAM, align=0, fold="hip"),
    2321988: house(1, "Whitewash", align=0, stories=1),
    2321992: house(4, MIST, align=11, bays=2, stories=1),
    2321994: Design("Whitewash", 1, 2, 2, None, "Zinc", align=2, garage=True),
    2321998: house(2, BUFF, align=1, stories=1),
    2322012: Design(
        "Whitewash",
        1,
        6,
        6,
        1,
        "Tar",
        garage=True,
        service_finish="Zinc",
        raise_eave=1.326,
        extra={1: (7, 3), 8: (9, 4)},
    ),
}


class Germania(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2320389:
            dormer_row(mesh, self.site(i), d, z, 3, 1.012)
            for x in (7.01, 22.39):
                canopy(mesh, p, z - 2.113, "redroof", 2.82, x - 2.814, x + 2.814)
        if i == 2322012:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), "Sash")
            h.Timber(mesh, p).box(BLUE, 0, p.w, z - 1.399, z - 0.324, 0.347, -0.043)
            q = walls(self.site(i))[1]
            canopy(mesh, q, z - 1.548, BLUE, 1.93)

        return mesh, panels


group = Germania(
    "EU",
    eupublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321986, 2321992),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
