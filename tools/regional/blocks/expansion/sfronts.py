"""S. Lewis and Fauquier, Princess Anne to Caroline."""

from . import spublic
from .civic import steps
from .fronts import BLUE, BUFF, Block, Design, c, h
from .nfronts import porch
from .westfronts import dormers

PLANS = {
    2317514: Design(c.BRICK, 1, 1, 3, 1, c.SLATE, "DeepPine", closed=(2,)),
    2317517: Design(
        BUFF,
        2,
        0,
        5,
        2,
        c.SLATE,
        "Mahogany",
        fold="hip",
        gable=4.383,
        shutters=True,
        extra={4: (3, None), 5: (3, 1), 2: (3, None)},
    ),
    2317521: Design(
        c.BRICK,
        2,
        4,
        3,
        1,
        c.SLATE,
        "Sash",
        landing=0.374,
        extra={3: (3, 1)},
        shutters=True,
    ),
    2317543: Design("Ivory", 1, 1, 1, None, "Tar"),
    2317544: Design("Whitewash", 1, 1, 2, None, c.SLATE),
    2317547: Design("Whitewash", 1, 2, 2, None, "Tar"),
    2317551: Design("Whitewash", 2, 4, 2, 1, "sage", "Sash", extra={3: (1, None)}),
    2317552: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317558: Design(c.BRICK, 1, 3, 2, 1, c.SLATE),
    2317560: Design(
        "InfillBrick",
        1,
        6,
        1,
        0,
        c.SLATE,
        fold="hip",
        raise_eave=0.861,
        paint="Sash",
        extra={4: (1, None), 8: (1, None)},
    ),
    2317564: Design(
        BLUE, 2, 4, 3, 1, c.SLATE, "Sash", cross=True, extra={5: (5, 2)}, shutters=True
    ),
}
PORCHES = {2317510: (0, 4, c.SLATE), 2317562: (3, 2, c.SLATE)}
PROTECTED = (2317556,)


class Park(Block):
    def site(self, i):
        if i == 2317517:
            # Glazed link in the recessed bay between wings.
            xy = h.outline("VGIN:2317517")
            return h.sh.Polygon(xy[:3] + xy[7:])
        if i == 2317564:
            coords = [c.street((*p, 0))[:2] for p in h.outline("VGIN:2317564")]
            return h.sh.Polygon(
                [c.xyz(u, v + 1.05 if v < -353 else v, 0)[:2] for u, v in coords]
            )
        return h.footprint(f"VGIN:{i}")

    def obstacles(self):
        return h.sh.STRtree([self.site(i) for i in self.plans] + list(self.retained))

    def build(self, key):
        if key in ("VGIN:2317564", "VGIN:2317517"):
            i = int(key[5:])
            mesh, panels = self.piece(self.site(i), PLANS[i])
        else:
            mesh, panels = super().build(key)
        if key == "VGIN:2317517":
            for v in (-281.322, -270.45):
                h.kit.stack(mesh, 77.099, v, 26.147, 29.89)
        if key == "VGIN:2317521":
            steps(
                mesh,
                next(p for p in panels if p.mat == "HouseDoor" and p.indices[0] == 4),
                0.711,
                2,
                3,
                "Ivory",
            )
        if key == "VGIN:2317551":
            pts = h.outline(key)
            edge = h.plane(pts[3], pts[5])
            porch(
                mesh,
                edge,
                1.251,
                self.grade(edge, edge.w / 2) + 2.95,
                4,
                "sage",
                ground=spublic,
            )
        if key == "VGIN:2317564":
            dormers(
                mesh, (11.351, 14.493), -352.239, 20.331, -1, 0.707, 1.137, 0.375, 4.422
            )
        return mesh, panels


group = Park("S", spublic, PLANS, PORCHES, retained=(h.footprint("VGIN:2317556"),))
HIDE = ()
BLOCKS = {"S": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
