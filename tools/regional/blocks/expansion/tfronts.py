"""T. Lewis and Fauquier east of Caroline."""

from dataclasses import replace

from . import tpublic
from .civic import pediment, steps, walls
from .fronts import BUFF, CREAM, Design, c, h, sh
from .southfronts import Charlotte

PLANS = {
    2317545: Design(
        c.BRICK,
        3,
        2,
        3,
        (0, 1, 2),
        "Zinc",
        "Sash",
        extra={0: (4, None), 4: (4, None), 5: (8, 3)},
        raise_eave=1.127,
        landing=0.728,
        fold="steep",
        portal=True,
    ),
    2324363: Design("Whitewash", 2, 0, 3, 1, c.SLATE, "DeepPine", shutters=True),
    2324371: Design("Whitewash", 1, 0, 2, None, "Zinc"),
    2324375: Design(BUFF, 2, 0, 3, 1, "Tar", "Mahogany", extra={3: (3, 1)}),
    2324383: Design("InfillBrick", 2, 13, 3, 1, c.SLATE, "Sash", extra={11: (3, 1)}),
    2324404: Design(
        c.BRICK,
        3,
        15,
        3,
        1,
        c.SLATE,
        "DeepPine",
        fold=(-343.663, -331.811),
        shutters=True,
        extra={
            8: (3, 1),
            10: (3, 1),
            12: (3, 1),
            13: (4, None),
            17: (4, None),
            7: (10, 4),
            0: (3, 1),
        },
    ),
}
WINGS = {
    2317557: (
        Design("InfillBrick", 1, 5, 4, None, "Tar"),
        Design(CREAM, 2, 0, 3, 1, "Membrane", "Sash", extra={1: (7, 4)}),
    )
}


class Library(Charlotte):
    def site(self, i):
        if i == 2324404:
            points = h.outline("VGIN:2324404")
            xy = [c.street((*p, 0))[:2] for p in points]
            ring = [c.xyz(u, v + 2.131 if v < -352 else v, 0)[:2] for u, v in xy]
            return sh.Polygon(ring)
        return super().site(i)

    def build(self, key):
        if key == "VGIN:2324404":
            mesh, panels = self.piece(self.site(2324404), PLANS[2324404])
            for p in panels:
                if p.indices[0] in (8, 9, 10, 11, 12, 13, 17):
                    if p.mat == "HousePane":
                        h.shutters(mesh, p)
                    else:
                        pediment(
                            mesh,
                            replace(p, origin=p.pt(-p.w / 2, 0, p.depth)),
                            2.657,
                            2.164,
                            0.392,
                            0.199,
                            "Ivory",
                        )
            return mesh, panels
        mesh, panels = super().build(key)
        if key == "VGIN:2317545":
            front = walls(h.footprint(key))
            level = self.grade(front[2], front[2].w * 0.5)
            central = next(
                p for p in panels if p.mat == "HouseDoor" and p.indices == (2, 1, 0)
            )
            steps(mesh, central, 1.566, 11.3, 5)
            pediment(
                mesh, front[2], level + 11.201, 12.173, 2.342, 7.19, "Zinc", c.BRICK
            )
            for i in (0, 2, 4, 5, 11):
                j = c.Joinery(mesh, front[i])
                for z in (6.136, 10.613):
                    j.box("Ivory", 0, front[i].w, z + level, z + level + 0.161, 0.146)
            for v in (-284.842, -260.749):
                h.kit.stack(mesh, -37.22, v, 24.131, 27.424, 1.803)
        return mesh, panels


group = Library("T", tpublic, PLANS, WINGS)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"T": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
