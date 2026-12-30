"""Block DC near Sunken Road."""

from . import dcpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2310962: (3, 4, "Zinc")}
PLANS = {
    **secondary(
        (
            2310946,
            2310947,
            2310948,
            2310949,
            2310950,
            2310951,
            2310953,
            2310954,
            2310958,
            2310959,
            2310960,
            2311610,
            2311652,
        )
    ),
    2310955: house(7, "Whitewash", "pale", stories=1, align=7, cross=True),
    2310961: house(11, BUFF, "Zinc", align=11, cross=True),
    2310966: house(9, CREAM, align=9, stories=1, cross=True),
    2310969: house(7, MIST, align=7, stories=1),
    2310976: house(7, "Whitewash", align=7, cross=True),
    2311642: house(3, BUFF, align=3, fold="hip", extra={5: (1, None), 2: (5, None)}),
    2311632: Design("InfillBrick", 1, 0, 1, None, "PortWine", align=0),
    2311661: Design(
        "Whitewash",
        1,
        8,
        3,
        1,
        "Membrane",
        "Sash",
        extra={9: (5, 2), 7: (3, None)},
        workshop=True,
        raise_eave=1.329,
    ),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311661:
            mechanical(
                mesh,
                [
                    (900.34, 305.74, 1.157),
                    (908.24, 305.17, 1.491),
                    (914.54, 306.32, 0.981),
                ],
                z,
            )
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), levels=False)
        if i in (2310955, 2310961, 2310966):
            s = self.site(i).centroid
            u, v, _ = c.street((*s.coords[0], 0))
            h.kit.stack(mesh, u, v, z - 0.132, z + 2.784, 0.827)

        return mesh, panels


group = Sunken(
    "DC",
    dcpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310955, 2310966, 2310969, 2310976, 2311642),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
