"""Block IS in the western and northern residential expansion."""

from . import ispublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, MIST, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
from .beatson import Rows

RUNS = (
    ((0, 1), (2308912, 2308917, 2308923, 2308929, 2308938, 2308946, 2308956)),
    ((0, 1), (2308968, 2308973, 2308977, 2308982, 2308989, 2308991, 2308998)),
)
town = Rows("IS", ispublic, RUNS, uphill=True, smooth_paint=True)
PLANS = {
    **secondary((2308885, 2308962), aligned=True),
    2308921: house(7, "Whitewash", "Tar", 6, 1, storefront=True, shutters=False),
    2308922: house(
        12,
        MIST,
        "redroof",
        5,
        1,
        align=12,
        pitch=0.236,
        storefront=True,
        shutters=False,
    ),
    2308949: house(
        5,
        BUFF,
        "Tar",
        13,
        1,
        door=3,
        extra={4: (4, None)},
        workshop=True,
        shutters=False,
    ),
    2308985: house(2, c.BRICK, "Tar", 4, 1, door=2, shutters=False, cover=True),
    2309032: house(
        17,
        "Limewash",
        "Tar",
        8,
        1,
        door=(1, 5),
        extra={13: (5, 2), 8: (4, 1)},
        raise_eave=1.48,
        storefront=True,
        shutters=False,
    ),
    2309101: house(
        5, BUFF, "Oxide", 5, 1, align=5, pitch=0.327, storefront=True, shutters=False
    ),
    **town.units,
}


class Stafford(District):
    def build(self, key):
        if key in town.targets:
            return town.build(key)
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )

            if i == 2308921:
                canopy(mesh, walls(self.site(i))[5], z - 0.525, "redroof", 1.314)
            if i == 2308922:
                canopy(mesh, p, z - 0.55, "Sash", 1.593)
            if i == 2308985:
                mechanical(mesh, [(1529, 840, 1.266), (1523, 843, 1.307)], z)
                canopy(mesh, walls(self.site(i))[1], z - 0.273, "Zinc", 1.278)
            if i == 2309032:
                from .districtfronts import inset_hip

                inset_hip(mesh, p, z, 0.2, 11.81, 8.784, c.SLATE)
            if i == 2308949:
                points = h.outline(key)
                mid = (
                    h.sh.LineString([points[0], points[5]])
                    .interpolate(0.44, normalized=True)
                    .coords[0]
                )
                left = h.sh.Polygon([points[0], points[1], points[2], mid])
                right = h.sh.Polygon([mid, points[2], points[3], points[4], points[5]])
                mesh, panels = self.sections(
                    self.site(i),
                    (
                        (
                            left,
                            house(3, BUFF, "Tar", 6, 1, workshop=True, shutters=False),
                        ),
                        (
                            right,
                            house(
                                4,
                                "Whitewash",
                                "Zinc",
                                7,
                                1,
                                align=4,
                                pitch=0.22,
                                workshop=True,
                                shutters=False,
                                raise_eave=0.418,
                            ),
                        ),
                    ),
                )
                front = walls(right)[4]
                top = self.grade(front, front.w / 2) + 3.108
                canopy(mesh, front, top, "DeepPine", 1.861)
                projected = h.plane(
                    front.pt(0, 0, 1.89)[:2], front.pt(front.w, 0, 1.89)[:2]
                )
                pediment(mesh, projected, top + 0.193, 3.383, 0.881, 2.38, "DeepPine")
                for slot in range(8):
                    x = front.w * slot / 7
                    h.Timber(mesh, front).box(
                        "Ivory",
                        x - 0.093,
                        x + 0.093,
                        self.grade(front, x, 1.68) - 0.13,
                        top,
                        1.779,
                        1.591,
                    )

        return mesh, panels


group = Stafford("IS", ispublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances

STRIPS = (
    2308914,
    2308919,
    2308925,
    2308935,
    2308942,
    2308953,
    2308958,
    2308969,
    2308975,
    2308980,
    2308986,
    2308990,
    2308994,
    2309000,
)
REGIONAL = group.ids + STRIPS
