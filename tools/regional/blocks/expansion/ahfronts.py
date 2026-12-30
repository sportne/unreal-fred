"""Memorial island. Open curved pavilion in the existing survey position."""

import math
from collections import defaultdict

from . import ahpublic
from .fronts import Block, c, h


class Memorial(Block):
    def build(self, key):
        mesh = defaultdict(list)

        def pt(i, r=9.4, z=0):
            a = math.radians(118 + 124 * i / 28)
            return c.xyz(484 - r * math.cos(a), 138 - r * math.sin(a), z)

        z = ahpublic.surface(pt(14)[:2])[0] + 3.654
        for i in range(0, 29, 4):
            foot = ahpublic.surface(pt(i)[:2])[0] - 0.127
            panel = h.plane(pt(i)[:2], pt(i + 1)[:2])
            j = h.Timber(mesh, panel)
            h.column(j, 0, 0, foot, z - 0.31, 0.221)
            j.box("Stone", -0.378, 0.378, foot, foot + 0.466, 0.378, -0.378)
            j.box("Whitewash", -0.41, 0.41, foot + 0.466, foot + 0.553, 0.41, -0.41)
        # Four shallow roof panels per bay along a continuous curved cornice.
        for i in range(28):
            for r, R, l, u, finish in (
                (8.91, 9.89, z - 0.31, z - 0.043, "Whitewash"),
                (8.51, 10.29, z - 0.043, z + 0.091, "Ivory"),
                (8.18, 10.62, z + 0.091, z + 0.237, "Zinc"),
            ):
                a, b, d, e = pt(i, r, l), pt(i, R, l), pt(i + 1, R, l), pt(i + 1, r, l)
                A, B, D, E = pt(i, r, u), pt(i, R, u), pt(i + 1, R, u), pt(i + 1, r, u)
                c.add(mesh, finish, a, e, d, b)
                c.add(mesh, finish, b, d, D, B)
                c.add(mesh, finish, e, a, A, E)
                if i == 0:
                    c.add(mesh, finish, a, b, B, A)
                if i == 27:
                    c.add(mesh, finish, d, e, E, D)
                if finish == "Zinc":
                    ridge = pt(i, 9.4, z + 0.63)
                    next_ridge = pt(i + 1, 9.4, z + 0.63)
                    c.add(mesh, c.SLATE, A, ridge, next_ridge, E)
                    c.add(mesh, c.SLATE, ridge, B, D, next_ridge)
                    if i == 0:
                        c.add(mesh, "Ivory", A, B, ridge)
                    if i == 27:
                        c.add(mesh, "Ivory", D, E, next_ridge)
        return mesh, []


group = Memorial("AH", ahpublic, {2311975: None})
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
