"""Editable primary lots and secondary envelopes for block AB."""

from collections import defaultdict

from . import abpublic
from .districtfronts import District, house, secondary
from .fronts import MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = (
    2312523,
    2312547,
    2312551,
    2312564,
    2312602,
    2312613,
    2317280,
    2317290,
    2317292,
)
PORCHES = {
    i: (edge, n, "Zinc")
    for i, (edge, n) in {
        2317263: (1, 2),
        2317304: (5, 2),
        2317248: (3, 2),
        2317251: (3, 2),
        2317253: (3, 2),
        2312504: (2, 2),
        2312511: (2, 2),
        2312518: (2, 2),
        2312527: (2, 2),
        2312536: (2, 2),
        2312558: (2, 2),
        2312566: (2, 2),
        2312574: (2, 2),
        2312577: (2, 2),
        2312585: (2, 2),
        2312532: (3, 2),
        2312537: (3, 2),
        2312546: (3, 2),
        2312579: (1, 2),
        2312583: (1, 2),
        2312589: (1, 2),
        2312593: (1, 2),
        2312595: (1, 2),
    }.items()
}
PLANS = {
    **secondary(
        (
            2312496,
            2312650,
            2317285,
            2317301,
            2317309,
            2312502,
            2317262,
            2317267,
        )
    ),
    **{
        k: Design(c.BRICK, 1, edge, 1, None, "Tar", raise_eave=-0.213)
        for k, edge in (
            (2312509, 0),
            (2312526, 0),
            (2312542, 0),
            (2312565, 0),
            (2312601, 3),
            (2312617, 3),
        )
    },
    2312494: Design(c.BRICK, 1, 1, 5, 2, "Tar", "Sash", shop="PRINTS"),
    2312498: Design(
        c.BRICK, 2, 7, 7, 3, "Membrane", "Sash", extra={6: (5, 2)}, raise_eave=1.516
    ),
    **{
        k: house(
            0,
            c.BRICK if k % 3 else "InfillBrick",
            "Membrane",
            stories=4,
            shutters=False,
            raise_eave=0.399,
        )
        for k in (2312508, 2312515, 2312535, 2312556, 2312573, 2312584)
    },
    **{
        k: house(5, "InfillBrick", "Membrane", stories=3, bays=3, shutters=False)
        for k in (2312530, 2312533, 2312540)
    },
    **{
        k: house(1, c.BRICK, "Membrane", stories=3, shutters=False, shop=shop)
        for k, shop in ((2312499, "ARTS"), (2317259, "TEA"), (2317265, "VINYL"))
    },
    **{
        k: house(i, c.BRICK, "Membrane", stories=4, bays=3, shutters=False)
        for k, i in ((2312599, 5), (2312621, 5), (2312633, 7))
    },
    2317276: Design(
        "InfillBrick", 1, 3, 3, 1, "Tar", "DeepPine", shop="TEA", extra={1: (3, 1)}
    ),
    2317286: house(2, c.BRICK),
    2317297: house(9, MIST, bays=1),
    2317316: house(10, "Whitewash", bays=5, fold="hip"),
    2317324: house(7, MIST, fold="hip", extra={10: (3, 1)}),
}
WINGS = {
    2317281: (
        Design(c.BRICK, 2, 3, 6, 2, "Tar", "Sash", extra={4: (3, 1)}),
        Design("InfillBrick", 1, 2, 5, 2, "Membrane"),
    )
}

DECK_BASE = 6.823
DECK_THICKNESS = 0.116


class Winchester(District):
    def balcony_opening(self, recipe, i, k, f, bays, level):
        # Only the third storey has a balcony, even on the taller houses.
        # Keep the head aligned with the neighbouring sash.
        if i == recipe.front and f == 2 and k == bays // 2:
            sill = level + DECK_BASE + DECK_THICKNESS + 0.05
            return sill, level + 3.35 * f + 0.98 + 1.59
        return super().balcony_opening(recipe, i, k, f, bays, level)

    def build(self, key):
        owner = int(key[5:])
        if owner in BEDS:
            mesh = defaultdict(list)
            wall = walls(self.site(owner))[1]
            j = h.Timber(mesh, wall)
            z = self.grade(wall, wall.w * 0.5, -0.59)
            j.box(c.BRICK, 0.23, wall.w - 0.23, z - 0.734, z + 0.527, -0.149, -1.15)
            j.box("Stone", 0.174, wall.w - 0.174, z + 0.527, z + 0.623, -0.108, -1.207)
            j.box(
                "DeepPine", 0.323, wall.w - 0.323, z + 0.623, z + 0.961, -0.232, -1.091
            )
            return mesh, []
        mesh, lights = super().build(key)
        if owner == 2312494:
            front = walls(self.site(owner))[1]
            canopy(mesh, front, self.grade(front, front.w * 0.5) + 2.611, "Sash", 1.082)
        if owner in PLANS and PLANS[owner].floors >= 3:
            design = PLANS[owner]
            wall = walls(self.site(owner))[design.front]
            j = c.Joinery(mesh, wall)
            level = self.grade(wall, wall.w * 0.5)
            top = (
                level
                + 3.35 * design.floors
                + design.raise_eave
                + (0.44 if design.shop else 0.12)
            )
            for k in range(1, design.floors):
                z = level + 3.35 * k
                j.box("Stone", 0, wall.w, z - 0.071, z + 0.053, 0.117)
            j.box("Ivory", -0.087, wall.w + 0.087, top - 0.149, top + 0.103, 0.164)
            z = level + DECK_BASE
            x = wall.w * 0.5
            deck = z + DECK_THICKNESS
            j.box("Zinc", x - 1.204, x + 1.204, z, deck, 0.811)
            for i in range(12):
                d = x + (i - 5.5) * 0.19
                j.box("Sash", d - 0.022, d + 0.022, deck, z + 1.043, 0.76, 0.712)
            j.box("Sash", x - 1.206, x + 1.206, z + 1.043, z + 1.119, 0.779, 0.697)
            # Return both ends, leaving clearance for the projecting sills
            # on the narrowest three-bay front.
            for end in (x - 1.164, x + 1.164):
                for d in (0.136, 0.336, 0.536, 0.736):
                    j.box(
                        "Sash", end - 0.022, end + 0.022,
                        deck, z + 1.043, d + 0.024, d - 0.024,
                    )
                j.box(
                    "Sash", end - 0.041, end + 0.041,
                    z + 1.043, z + 1.119, 0.697, 0.086,
                )
            if owner == 2312508:
                # The inset panel rack sits inside the flat roof outline.
                rack = h.Timber(mesh, c.east(409, -50.395, top))
                for i in range(6):
                    a = (i - 3) * 1.038
                    for k in (-1, 0):
                        d = k * 1.79
                        rack.box("Zinc", a, a + 1.012, 0.012, 0.089, d + 1.75, d)
                        rack.box(
                            "Sash",
                            a + 0.046,
                            a + 0.966,
                            0.089,
                            0.132,
                            d + 1.711,
                            d + 0.043,
                        )
        return mesh, lights


# The neighboring rear walls are on preserved owners. Stop the colonnade
# at the last unit that has a courtyard entrance.
BEDS = (2312550, 2312557, 2312562)
group = Winchester(
    "AB", abpublic, PLANS, WINGS, PORCHES | dict.fromkeys(BEDS), protected=PROTECTED
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"AB": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
