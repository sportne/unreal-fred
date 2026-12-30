"""Block FI south of Lafayette."""

from . import fipublic
from .districtfronts import (
    District,
    cornice,
    secondary,
    wing,
)
from .fronts import Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
    2315762: Design(
        c.BRICK,
        2,
        32,
        7,
        3,
        "Tar",
        "Sash",
        ribbon=True,
        raise_eave=0.674,
        extra={5: (0, None), 26: (0, None), 3: (6, None), 0: (5, None)},
    ),
}


class Academy(District):
    def build(self, key):
        west = PLANS[2315762]
        hall = Design(
            c.BRICK,
            3,
            5,
            11,
            5,
            "Tar",
            "Sash",
            ribbon=True,
            workshop=True,
            raise_eave=1.554,
            extra={7: (0, None), 26: (0, None), 21: (4, None)},
        )
        east = Design(
            c.BRICK,
            2,
            12,
            9,
            4,
            "Tar",
            "Sash",
            workshop=True,
            raise_eave=1.704,
            extra={21: (0, None), 18: (5, 2), 19: (7, None), 11: (5, None)},
        )
        pieces = [
            wing(key, [*range(6), *range(26, 36)], west),
            wing(key, [5, 6, 7, *range(21, 27)], hall),
            wing(key, list(range(7, 22)), east),
        ]
        mesh, panels = self.sections(self.site(2315762), pieces)
        for (shape, d), runs in zip(
            pieces,
            (
                [(431.8, 1016, 4), (434.9, 1037, 4)],
                [(407, 995, 5), (411, 1003, 5)],
                [(391, 981, 4), (381, 1005, 6)],
            ),
        ):
            p = walls(shape)[d.front]
            level = self.grade(p, p.w / 2)
            top = level + d.floors * 3.35 + 0.12 + d.raise_eave
            cornice(mesh, shape, d, level, levels=False)
            for u, v, n in runs:
                units = [(u, v + 3.23 * k, 1.127 if k % 3 else 1.305) for k in range(n)]
                if not all(
                    shape.covers(h.sh.Point(c.xyz(x, y, 0)[:2]).buffer(r * 1.42))
                    for x, y, r in units
                ):
                    raise ValueError(("Mechanical out of bounds", u, v))
                mechanical(mesh, units, top)
        edges = walls(self.site(2315762))
        for idx, span, depth in (
            (32, 4.53, 3.177),
            (5, 11.605, 3.808),
            (12, 5.66, 2.711),
            (18, 3.922, 2.35),
        ):
            p = edges[idx]
            x = p.w / 2
            z = self.grade(p, x) + 3.066
            canopy(mesh, p, z, "Ivory", depth, x - span, x + span)
            j = h.Timber(mesh, p)
            for a in (x - span + 0.162, x + span - 0.162):
                j.box(
                    c.BRICK,
                    a - 0.209,
                    a + 0.209,
                    self.grade(p, a, depth - 0.31) - 0.264,
                    z + 0.05,
                    depth - 0.103,
                    depth - 0.521,
                )
        return mesh, panels


group = Academy("FI", fipublic, PLANS)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
