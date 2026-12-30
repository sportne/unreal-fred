"""Block IJ in the western and northern residential expansion."""

from . import ijpublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2317401: (4, 4, "Zinc"), 2317446: (0, 2, "Zinc")}
PLANS = {
    **secondary((2317279,), aligned=True),
    2317269: None,
    2317277: house(0, c.BRICK, "Membrane", stories=1),
    2317282: house(0, CREAM, align=0, pitch=0.594),
    2317340: house(0, MIST, align=1),
    2317346: Design(BUFF, 2, 0, 3, 1, "Tar", ribbon=True),
    2317356: Design(c.BRICK, 2, 0, 7, 3, "Tar", leaf_width=0.939, extra={2: (3, 1)}),
    2317361: house(0, MIST, align=0, bays=5, stories=1),
    2317398: house(
        0, BUFF, "tan", align=0, fold="hip", extra={2: (3, 1)}, balconies=(2,)
    ),
    2317443: Design(CREAM, 1, 0, 1, None, c.SLATE, align=1),
    2317453: house(
        0,
        BUFF,
        "tan",
        bays=5,
        door=1,
        align=0,
        fold="hip",
        extra={11: (5, 2)},
        balconies=(6,),
    ),
}


class Stafford(District):
    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        if d is not PLANS[2317356] or i != d.front:
            return super().facade(mesh, panels, wall, i, d, base, level, cap)

        from dataclasses import replace

        from .beatson import panel_band

        # At the uphill end the normal sill would be almost at paving
        # level. Raise just these two sills and keep the heads in line.
        pitch = wall.w / d.bays
        high = replace(wall, w=2 * pitch)
        centers = (0.5 * pitch, 1.5 * pitch)
        for x in centers:
            if not self.clear(high, x - 0.66, x + 0.66, 0.78):
                raise ValueError("Blocked uphill window at 2317356")
        belt = level + 3.35
        for floor, lower, upper, sill, height in (
            (0, base, belt, level + 1.62, 0.95),
            (1, belt, cap, belt + 0.98, 1.59),
        ):
            lights = [(x, 1.08, sill, height, "") for x in centers]
            panel_band(mesh, panels, high, i, floor, d.wall, lower, upper, lights)

        rest = replace(wall, origin=wall.pt(high.w, 0, 0), w=wall.w - high.w)
        row = replace(d, bays=d.bays - 2, door=d.door - 2)
        remaining = []
        super().facade(mesh, remaining, rest, i, row, base, level, cap)
        for p in remaining:
            _, bay, floor = p.indices
            panels.append(replace(p, indices=(i, bay + 2, floor)))

    def build(self, key):
        if key == "VGIN:2317269":
            rear = wing(
                key,
                [0, 1, 2, 8, 9],
                Design("Whitewash", 2, 0, 3, 1, "Membrane", extra={9: (9, 4)}),
            )
            hall = wing(
                key,
                [2, 3, 4, 5, 6, 7, 8],
                Design(
                    c.BRICK,
                    2,
                    2,
                    5,
                    2,
                    "redroof",
                    align=3,
                    pitch=0.419,
                    extra={3: (7, 3), 6: (5, 2)},
                ),
            )
            mesh, panels = self.sections(self.site(2317269), [hall, rear])
            shape, d = hall
            p = walls(shape)[d.front]
            level = self.grade(p, p.w / 2)
            cornice(mesh, shape, d, level)
            for x in (2.63, p.w - 2.481):
                u, v, _ = c.street(p.pt(x, 0, -2.411))
                top = level + 10.055
                j = h.Timber(mesh, c.east(u, v, 0))
                j.box("Whitewash", -1.524, 1.524, level + 6.712, top, 1.524, -1.524)
                j.box("Ivory", -1.682, 1.682, top - 0.16, top + 0.182, 1.682, -1.682)
                ring = [
                    c.xyz(u + x, v + y, top + 0.178)
                    for x, y in (
                        (-1.757, -1.757),
                        (1.757, -1.757),
                        (1.757, 1.757),
                        (-1.757, 1.757),
                    )
                ]
                for a, b in zip(ring, ring[1:] + ring[:1]):
                    c.add(mesh, "redroof", a, b, c.xyz(u, v, top + 1.645))
            canopy(
                mesh, p, level + 2.854, "Ivory", 1.58, p.w / 2 - 2.94, p.w / 2 + 2.94
            )
            return mesh, panels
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

            if i == 2317282:
                dormer_row(mesh, self.site(i), d, z, 3, 0.886)
            if i in (2317346, 2317356):
                from .campusfronts import vents

                cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
                vents(mesh, self.site(i), z, 4)
                if i == 2317356:
                    for x in (2.41, p.w - 2.41):
                        u, v, _ = c.street(p.pt(x, 0, -3.66))
                        h.kit.stack(mesh, u, v, z - 0.332, z + 2.174, 1.161)
            if i in (2317398, 2317453):
                from dataclasses import replace

                from .ajfronts import balcony

                for q in panels:
                    if q.mat == "BalconyDoor":
                        balcony(
                            h.Timber(mesh, replace(q, origin=q.pt(0, -0.263, q.depth))),
                            0,
                            0,
                            "Ivory",
                        )

        return mesh, panels


group = Stafford("IJ", ijpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
