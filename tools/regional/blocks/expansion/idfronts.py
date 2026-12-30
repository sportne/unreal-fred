"""Block ID in the western and northern residential expansion."""

from . import idpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    wing,
)
from .fronts import BLUE, BUFF, CREAM, Design, c
from .westfronts import canopy, walls

PROTECTED = (2316513,)
PORCHES = {
    2316459: (0, 2, "Zinc"),
    2316514: (2, 2, "Zinc"),
    2316579: (0, 2, "Zinc"),
    2316604: (5, 2, "Zinc"),
}
PLANS = {
    **secondary((2316544, 2316624, 2316644), aligned=True),
    2316507: house(0, c.BRICK, align=1),
    2316592: None,
    2316613: Design(
        c.BRICK, 2, 14, 5, 2, "Tar", extra={18: (5, 2), 6: (3, 1)}, storefront=True
    ),
    2316662: Design(BUFF, 2, 5, 9, 4, "Membrane", extra={2: (9, 4)}, ribbon=True),
    2316663: house(2, CREAM, align=0, stories=1),
}


class Lafayette(District):
    def build(self, key):
        if key != "VGIN:2316592":
            return super().build(key)
        # The low black wedge at the end of the rounded building.
        tip = wing(key, [0, 1, 2, 18], Design(c.BRICK, 1, 18, 3, 1, "Tar"))
        bar = wing(
            key,
            list(range(2, 19)),
            Design(
                "Whitewash",
                2,
                13,
                5,
                2,
                "Tar",
                extra={16: (5, 2), 2: (15, 4)},
                ribbon=True,
            ),
        )
        shape, d = bar
        mesh, panels = self.sections(self.site(2316592), (tip, bar))
        edge = walls(shape)[d.front]
        z = self.grade(edge, edge.w / 2)
        cornice(mesh, shape, d, z)
        from .campusfronts import vents

        vents(mesh, shape, z + 6.82, 5)
        canopy(
            mesh, edge, z + 2.685, BLUE, 1.224, edge.w / 2 - 3.493, edge.w / 2 + 3.493
        )
        return mesh, panels


group = Lafayette("ID", idpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
