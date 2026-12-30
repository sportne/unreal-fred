"""L. North William, continuing to Amelia."""

from . import lpublic, westfronts
from .fronts import TEAL, Design, c, h, sh
from .westfronts import William, canopy, dormers, mechanical, tiers, walls

HIDE = westfronts.HIDE

PLANS = {
    2317293: Design(TEAL, 3, 1, 3, 1, "Membrane", "Sash", shop="VINYL"),
    2317311: Design("Limewash", 1, 9, 2, None, "redroof"),
    2317313: Design(TEAL, 1, 0, 3, 1, "redroof", "Sash", shutters=True),
    2317320: Design(
        "CoalBrick",
        1,
        1,
        5,
        2,
        "Tar",
        "Sash",
        shop="PRINTS",
        extra={5: (2, 0)},
        raise_eave=0.95,
    ),
    2317321: Design(
        TEAL,
        2,
        3,
        4,
        1,
        c.SLATE,
        "Sash",
        shutters=True,
        cover=True,
        upper_only=(0, 2),
        extra={0: (1, None), 2: (1, None)},
    ),
    2317325: Design("Limewash", 1, 4, 3, 1, "Zinc"),
    2317330: Design("Whitewash", 1, 2, 4, 1, "redroof", garage=True, raise_eave=0.49),
    2317341: Design(
        "InfillBrick",
        1,
        14,
        5,
        2,
        c.SLATE,
        "DeepPine",
        fold="hip",
        cover=True,
        extra={17: (4, 1)},
    ),
}
WINGS = {
    2317294: {
        23.4: Design("Whitewash", 1, 0, 2, None, "Tar", closed=(0,)),
        29.5: Design("Whitewash", 2, 1, 3, 1, c.SLATE, "navy", shop="TEA"),
    },
    2317299: {
        23.6: Design("Limewash", 1, 2, 3, None, "Tar"),
        30.4: Design("cream", 2, 1, 4, 1, "redroof", "PortWine", shop="POETRY"),
    },
    2317318: {
        24.5: Design("InfillBrick", 1, 4, 4, 2, "Tar", "Sash", shop="ARTS"),
        33.0: Design(
            c.BRICK,
            3,
            8,
            6,
            2,
            c.SLATE,
            "DeepPine",
            shop="OLIVE",
            fold="hip",
            extra={1: (2, None), 3: (1, 0), 5: (2, None)},
        ),
    },
}
PROTECTED = (2317329, 2317331, 2317332, 2317333, 2317334)

# The modern loft visible in the 2026 reference is missing from the installed
# inventory. Its footprint, elevations and balcony spacing are estimates.
LOFT = sh.Polygon(
    [
        c.xyz(u, v, 0)[:2]
        for u, v in ((291, -42), (291, -11.3), (272, -11.3), (272, -42))
    ]
)


class NorthWilliam(William):
    def loft(self):
        spec = Design(
            c.BRICK,
            4,
            1,
            5,
            2,
            "Membrane",
            TEAL,
            shop="ATELIER",
            extra={3: (5, 2), 0: (9, None)},
            closed=(2,),
        )
        mesh, openings = self.piece(LOFT, spec)
        west, front, _, rear = walls(LOFT)
        level = self.grade(front, front.w / 2)
        for wall in (front, west, rear):
            j = c.Joinery(mesh, wall)
            for z in (3.37, 13.68):
                j.box(
                    "Ivory", -0.055, wall.w + 0.055, level + z, level + z + 0.21, 0.21
                )
        j = c.Joinery(mesh, front)
        for x in (5.7, 13.3):
            for floor in (1, 2, 3):
                z = level + floor * 3.35 + 0.27
                j.box("Zinc", x - 1.78, x + 1.78, z - 0.16, z, 1.195)
                for side in (-1, 1):
                    a = x + side * 1.72
                    j.box(c.BRICK, a - 0.129, a + 0.129, z, z + 3.19, 1.163)
                j.box("Sash", x - 1.64, x + 1.64, z + 0.924, z + 1.0, 1.118, 1.03)
                for i in range(17):
                    a = x + (i - 8) * 0.183
                    j.box("Sash", a - 0.021, a + 0.021, z, z + 0.931, 1.096, 1.051)
        z = level + 13.844
        h.Timber(mesh, front).strip(
            "Whitewash", ((6.07, z), (12.93, z), (9.5, z + 2.48)), 0.61, -5.2
        )
        for x in (6.07, 12.93):
            j.bar("Zinc", x, z, 9.5, z + 2.48, 0.18, 0.746)
        mechanical(mesh, [(283, -32, 1.2), (278, -32, 1.2)], z)
        return mesh, openings

    def build(self, key):
        if key == "Lot:LLoft":
            return self.loft()
        mesh, panels = super().build(key)
        owner = int(key[5:])
        if owner in WINGS:
            z = max(WINGS[owner])
            plan = WINGS[owner][z]
            wall = walls(tiers(owner)[z])[plan.front]
            level = self.grade(wall, wall.w / 2)
            if owner == 2317318:
                canopy(mesh, wall, level + 2.643, "DeepPine", 1.24)
                dormers(
                    mesh,
                    (216, 222.67),
                    -12.28,
                    level + 10.67,
                    1,
                    0.82,
                    1.07,
                    0.411,
                    4.52,
                )
            else:
                centers, v = (
                    ((265.1, 268.75), -12.13)
                    if owner == 2317294
                    else ((246.63, 249.75, 252.86), -12.17)
                )
                dormers(mesh, centers, v, level + 7.397, 1, 0.722, 1.024, 0.41, 3.37)
        if owner == 2317321:
            for p in panels:
                if p.indices[0] in (0, 2):
                    h.shutters(mesh, p)
        if owner == 2317320:
            wall = walls(h.footprint(key))[1]
            mechanical(
                mesh,
                [(234, -38, 0.93), (238, -21, 0.79), (239, -41, 0.8), (233, -27, 1.04)],
                self.grade(wall, wall.w / 2) + 4.74,
            )
        return mesh, panels

    def geometry(self):
        return super().geometry() | {"BlockBuilding_LLoft": self.build("Lot:LLoft")[0]}

    def placements(self):
        yield from super().placements()
        yield {
            "id": "Building_LLoft",
            "mesh": "BlockBuilding_LLoft",
            "xyz_cm": [0, 0, -1000],
            "rotation": [0, 0, 0],
            "scale": [1, 1, 1],
            "role": "exterior",
            "evidence": "LLoft estimated 2026 infill on open site at William and Prince Edward",
        }

    def entrances(self):
        yield from super().entrances()
        for p in self.build("Lot:LLoft")[1]:
            if p.mat == "HouseDoor":
                yield "Lot:LLoft", p


group = NorthWilliam(
    "L", lpublic, PLANS, WINGS, [LOFT] + [h.footprint(f"VGIN:{i}") for i in PROTECTED]
)
REGIONAL = group.ids
BLOCKS = {"L": tuple(sorted((*REGIONAL, *WINGS)))}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
