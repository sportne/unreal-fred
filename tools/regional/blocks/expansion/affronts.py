"""Block AF. Street-facing edges and smaller building parts."""

from . import afpublic
from .decks import garage
from .districtfronts import District, secondary
from .fronts import Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2312490: (1, 6, "Zinc"),
    2312492: (1, 2, "Zinc"),
    2312538: (3, 2, "Zinc"),
    2312545: (3, 2, "Zinc"),
    2312555: (3, 2, "Zinc"),
}
PLANS = {
    **secondary((2312493,)),
    **{k: Design("InfillBrick", 1, 3, 1, None, "Tar") for k in (2312529, 2312559)},
    2312497: Design(
        c.BRICK,
        3,
        1,
        9,
        4,
        "Membrane",
        "Sash",
        shop="STORIES",
        ribbon=True,
        extra={5: (3, 1), 8: (4, 1), 12: (2, None)},
        raise_eave=1.033,
    ),
    2312524: Design(c.BRICK, 4, 4, 8, None, "Tar"),
    2312567: Design(
        "InfillBrick",
        5,
        15,
        3,
        1,
        "Membrane",
        "Sash",
        extra={0: (5, 2), 11: (3, 1), 2: (3, 1), 5: (3, 1), 21: (3, None)},
        balconies=(5, 11, 15, 21),
    ),
}


class Shops(District):
    def build(self, key):
        if key == "VGIN:2312524":
            shape = self.site(2312524)
            mesh, panels = garage(shape, afpublic, 33.42, 4, openings=(3,))
            for u, v in ((485.11, -59.189), (436.27, -79.31)):
                j = h.Timber(mesh, c.east(u, v, 33.421))
                j.box(c.BRICK, -2.61, 2.61, -0.04, 2.764, 1.49, -1.49)
                j.box("pale", -2.71, 2.71, 2.764, 2.922, 1.57, -1.57)
            divider = h.Timber(mesh, c.east(460.7, -70.125, 33.42))
            divider.box("Zinc", -0.078, 0.078, -0.04, 0.157, 20.6, -20.6)
            return mesh, panels
        mesh, panels = super().build(key)
        if key == "VGIN:2312497":
            p = walls(self.site(2312497))[1]
            mechanical(
                mesh,
                [
                    (447.31, -24, 1.59),
                    (454.32, -26, 1.04),
                    (466.4, -29, 1.86),
                    (477.24, -28, 1.35),
                ],
                self.grade(p, p.w * 0.5) + 11.523,
            )
        if key == "VGIN:2312567":
            edges = walls(self.site(2312567))
            level = self.grade(edges[15], edges[15].w * 0.5)
            for i in (5, 11, 15, 21):
                p = edges[i]
                j = c.Joinery(mesh, p)
                x = p.w / 2
                for k in range(1, 5):
                    z = level + 3.35 * k
                    j.box("Stone", x - 2.32, x + 2.32, z, z + 0.182, 1.303)
                    for a in range(16):
                        t = x + (a - 7.5) * 0.281
                        j.box(
                            "Sash",
                            t - 0.025,
                            t + 0.025,
                            z + 0.182,
                            z + 1.079,
                            1.226,
                            1.172,
                        )
                    j.box(
                        "Sash", x - 2.26, x + 2.26, z + 1.079, z + 1.157, 1.245, 1.139
                    )
        return mesh, panels


group = Shops("AF", afpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {"AF": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
