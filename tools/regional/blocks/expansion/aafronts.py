"""Editable primary lots and secondary envelopes for block AA."""

from . import aapublic
from .districtfronts import District, house, secondary
from .fronts import CREAM, Design, c, h
from .westfronts import canopy, dormers, mechanical, walls

PROTECTED = (2317184,)
PORCHES = {i: (edge, n, "Zinc") for i, (edge, n) in {2312458: (1, 4)}.items()}
PLANS = {
    **secondary((2312468, 2317188, 2317208, 2317212)),
    2312466: house(1, CREAM),
    2312480: house(0, "Whitewash", fold="hip"),
    2312486: house(0, CREAM),
    2317198: Design(
        CREAM, 1, 1, 5, 2, c.SLATE, "Sash", fold="hip", shop="TEA", raise_eave=0.834
    ),
    2317231: Design(
        "Limewash",
        2,
        15,
        7,
        3,
        "Tar",
        "Sash",
        extra={0: (10, 4), 14: (12, 5)},
        raise_eave=0.861,
    ),
    2317236: Design(
        c.BRICK,
        2,
        5,
        5,
        2,
        c.SLATE,
        "Sash",
        extra={4: (5, 2)},
        raise_eave=0.632,
        pitch=0.671,
    ),
}
WINGS = {}


class Park(District):
    def build(self, key):
        owner = int(key[5:])
        if owner == 2317236:
            sites = h.outline(key)
            main = h.sh.Polygon(sites[:3] + sites[5:])
            rear = h.sh.Polygon(sites[2:6])
            mesh, lights = self.sections(
                self.site(owner),
                (
                    (main, PLANS[owner]),
                    (rear, Design(c.BRICK, 1, 1, 4, None, "Tar")),
                ),
            )
            wall = walls(main)[PLANS[owner].front]
            level = self.grade(wall, wall.w / 2)
            dormers(
                mesh,
                (357.81, 361.16, 364.41, 367.67),
                17.242,
                level + 8.683,
                -1,
                0.818,
                1.273,
                0.465,
                3.146,
            )
            return mesh, lights
        mesh, lights = super().build(key)
        if owner in (2317198, 2317231):
            wall = walls(self.site(owner))[PLANS[owner].front]
            level = self.grade(wall, wall.w / 2)
            canopy(mesh, wall, level + 2.625, "Sash", 1.272, 0.25, wall.w - 0.25)
            if owner == 2317231:
                mechanical(
                    mesh,
                    [(405, 24, 0.966), (409, 32, 1.31), (400, 36, 1.278)],
                    level + 7.681,
                )
        return mesh, lights


group = Park("AA", aapublic, PLANS, WINGS, PORCHES, protected=PROTECTED)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"AA": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
