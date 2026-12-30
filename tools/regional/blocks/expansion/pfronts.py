"""P. Caroline to Sophia south of Hanover."""

from collections import defaultdict
from itertools import pairwise

from . import ppublic
from .fronts import BUFF, CREAM, TEAL, Design, c, h
from .southfronts import Charlotte
from .westfronts import walls

PLANS = {
    2317178: Design("Limewash", 1, 1, 1, None, "Tar"),
    2317187: Design(c.BRICK, 1, 3, 2, 1, "Tar"),
    2317203: Design("InfillBrick", 2, 2, 1, 0, "Tar"),
    2317213: Design("InfillBrick", 1, 2, 1, None, "Tar"),
    2317214: Design(CREAM, 2, 1, 7, 4, c.SLATE, "DeepPine", extra={2: (2, 1)}),
    2317233: Design(
        CREAM,
        3,
        2,
        12,
        None,
        c.SLATE,
        "Sash",
        extra={0: (13, None)},
        stilts=True,
        pitch=0.528,
        raise_eave=0.261,
        faces={1: BUFF, 3: BUFF, 5: BUFF, 7: BUFF},
    ),
}
PORCHES = {2317225: (2, 8, "pale"), 2317232: (2, 4, "pale")}
# Estimated access bays on the two separate runs. The middle bay faces a gap.
GALLERY_BAYS = {2: 2317225, 4: 2317225, 9: 2317232}
WINGS = {
    2317226: (
        Design(
            c.BRICK,
            3,
            0,
            3,
            1,
            c.SLATE,
            "Sash",
            shop="ARTS",
            extra={3: (3, 1)},
            sections=(
                (c.BRICK, "DeepPine", "OLIVE"),
                ("Whitewash", "Sash", "ARTS"),
                (BUFF, "PortWine", "TEA"),
            ),
        ),
        Design(CREAM, 3, 0, 3, 0, c.SLATE, "DeepPine", shop="STORIES"),
        Design(TEAL, 2, 0, 3, 2, c.SLATE, "navy", shop="VINYL"),
        Design(
            c.BRICK,
            2,
            0,
            3,
            1,
            c.SLATE,
            "Sash",
            shop="TEA",
            sections=(
                (c.BRICK, "Sash", "PRINTS"),
                (BUFF, "Mahogany", "STORIES"),
                ("Whitewash", "DeepPine", "POETRY"),
            ),
            raise_eave=0.45,
        ),
        Design(
            "InfillBrick",
            3,
            0,
            3,
            1,
            c.SLATE,
            "Sash",
            shop="TEA",
            sections=(
                (CREAM, "Sash", "TEA"),
                (c.BRICK, "PortWine", "VINYL"),
                (BUFF, "navy", "OLIVE"),
            ),
        ),
        Design(
            c.BRICK, 3, 0, 4, 2, c.SLATE, "DeepPine", shop="ARTS", extra={1: (3, 1)}
        ),
        Design("InfillBrick", 2, 17, 4, 2, "Membrane", extra={21: (4, 1)}),
        Design("InfillBrick", 1, 6, 2, 1, "Tar"),
        Design(c.BRICK, 2, 6, 1, None, "Membrane"),
        Design(c.BRICK, 2, 7, 2, 1, "Tar"),
        Design("InfillBrick", 2, 2, 4, 2, "Membrane"),
    )
}


class Sophia(Charlotte):
    def gallery_levels(self, owner):
        # Block.gallery seats the first slab on each porch's own columns.
        # The upper two decks align across the gap with the hotel floors.
        p = walls(self.site(owner))[2]
        main = walls(self.site(2317233))[2]
        first = self.grade(p, p.w / 2) + 3.06 + 0.19
        datum = self.grade(main, main.w / 2) + 3.193
        return first, datum + 3.35, datum + 6.7

    def balcony_opening(self, recipe, i, k, f, bays, level):
        if recipe.stilts and i == recipe.front and k in GALLERY_BAYS:
            sill = self.gallery_levels(GALLERY_BAYS[k])[f] + 0.05
            return sill, sill + 2.13
        return super().balcony_opening(recipe, i, k, f, bays, level)

    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2317226":
            for v in (269.1, 279.2, 296.1, 310.2, 324.28, 341.58):
                h.kit.stack(mesh, -15.66, v, 16.54, 21.42 if 294 < v < 316 else 23.05)
        if key == "VGIN:2317233":
            edges = walls(h.footprint(key))
            level = self.grade(edges[2], edges[2].w * 0.5)
            for p in (edges[0], edges[2]):
                j = h.Timber(mesh, p)
                for i in range(13):
                    s = 0.49 + (p.w - 0.98) * i / 12
                    j.box(
                        "Ivory",
                        s - 0.248,
                        s + 0.248,
                        level - 0.67,
                        level + 2.86,
                        -0.11,
                        -0.614,
                    )
                j.box("Ivory", 0, p.w, level + 2.856, level + 3.16, 0.124, -0.422)
            for i in (1, 3, 5, 7):
                wall = edges[i]
                j = c.Joinery(mesh, wall)
                j.box(BUFF, 0, wall.w, level + 12.602, level + 13.305, 0.138)
            unit = defaultdict(list)
            c.dormer(unit, 0, 0, 0, 0.88, 1.39, 0.56, 3.885)
            for k in range(9):
                x, y, z = c.xyz(-89.06, 257.7 + 5.025 * k, level + 14.066)
                for path, faces in unit.items():
                    for tri, uv, col in faces:
                        mesh[path].append(
                            (
                                tuple(
                                    (100 * x - a, -100 * y - b, 100 * z + d)
                                    for a, b, d in tri
                                ),
                                uv,
                                col,
                            )
                        )
        if key in ("VGIN:2317225", "VGIN:2317232"):
            p = walls(h.footprint(key))[2]
            levels = self.gallery_levels(int(key[5:]))
            j = h.Timber(mesh, p)
            # Close both ends of the shed and keep its soffit above the
            # upper window heads and projecting door casings.
            soffit = levels[-1] + 2.504
            corners = ((-0.153, 0.265), (p.w + 0.153, 0.265),
                       (p.w + 0.153, -2.17), (-0.153, -2.17))
            roof = [p.pt(s, soffit + 0.324 - d * 0.476, d) for s, d in corners]
            base = [p.pt(s, soffit, d) for s, d in corners]
            c.add(mesh, c.SLATE, *roof)
            c.add(mesh, "Ivory", *reversed(base))
            for a, b in pairwise((0, 1, 2, 3, 0)):
                c.add(mesh, "Ivory", base[a], base[b], roof[b], roof[a])
            for f, z in enumerate(levels):
                ceiling = levels[f + 1] - 0.168 if f < 2 else soffit
                for k in range(1 + round(p.w / 3.18)):
                    s = 0.178 + k * (p.w - 0.356) / round(p.w / 3.18)
                    j.box(
                        "Ivory",
                        s - 0.079,
                        s + 0.079,
                        z,
                        ceiling,
                        -0.053,
                        -0.211,
                    )
                if f < 2:
                    j.box("Ivory", 0, p.w, ceiling, levels[f + 1], 0.044, -2.045)
                for height in (0.306, 0.559, 0.924):
                    j.box(
                        "Ivory", 0, p.w, z + height, z + height + 0.071, -0.063, -0.21
                    )
        return mesh, panels


group = Sophia("P", ppublic, PLANS, WINGS, PORCHES)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"P": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
