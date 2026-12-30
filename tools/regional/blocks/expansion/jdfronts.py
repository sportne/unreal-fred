"""Block JD in the western and northern residential expansion."""

from . import jdpublic
from .districtfronts import (
    house,
    secondary,
)
from .fronts import BUFF, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2308624: (0, 2, "Zinc"), 2308625: (3, 2, "Zinc")}
from .greenbrier import Courts, flats

PLANS = {
    **secondary((2306272,), aligned=True),
    2306288: flats(1, 3, 6),
    2308621: flats(1, 3, 2),
    2308623: flats(1, 3, 2),
    2308631: flats(1, 7, 1, openings={5: (3, None)}),
    2308639: flats(1, 3, 2),
    2308627: house(
        1, "Limewash", "Tar", 6, 1, workshop=True, shutters=False, raise_eave=1.42
    ),
    2308628: house(2, "Whitewash", "Zinc", 5, 1, align=2, pitch=0.222, shutters=False),
    2308633: house(
        1, BUFF, "Membrane", 5, 1, workshop=True, shutters=False, raise_eave=1.343
    ),
    2308635: house(2, "Limewash", "Zinc", 5, 1, align=2, pitch=0.209, shutters=False),
    2308638: house(3, "Whitewash", "Zinc", 4, 1, align=4, pitch=0.227, shutters=False),
    2308642: house(
        1,
        "Whitewash",
        "Membrane",
        12,
        1,
        door=(1, 8),
        workshop=True,
        shutters=False,
        raise_eave=3.989,
        service_bays=((1, 2), (1, 3), (1, 4)),
        service_finish="Sash",
    ),
}


class Stafford(Courts):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )

            if i == 2308642:
                from .decks import service_apron

                service_apron(mesh, panels, self.grade)
                j = h.Timber(mesh, p)
                for t in (13.4, 28.3, 43.2):
                    for x in (9.75, 19.75, 29.75, 39.75, 49.75):
                        j.box(
                            "Zinc",
                            x - 2.39,
                            x + 2.39,
                            z - 0.051,
                            z + 0.344,
                            -t + 1.271,
                            -t - 1.271,
                        )
                        j.box(
                            "RetailGlass",
                            x - 2.245,
                            x + 2.245,
                            z + 0.31,
                            z + 0.383,
                            -t + 1.084,
                            -t - 1.084,
                        )
                canopy(mesh, p, z - 3.553, "Zinc", 1.395, 9.2, 27.02)

        return mesh, panels


group = Stafford("JD", jdpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
