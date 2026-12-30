"""Liberty and Barton. Two-part commercial shells share the C2 publication."""

from . import aipublic
from .districtfronts import District, house
from .fronts import BLUE, BUFF, CREAM, MIST, Design, h
from .southfronts import parts
from .westfronts import mechanical, walls

PROTECTED = (2312475,)
PORCHES = {2312473: (2, 2, "Zinc")}
PLANS = {
    2312449: house(1, CREAM, stories=1, bays=5, shutters=False),
    2312456: house(2, "Ivory", stories=1, bays=2, cross=True, shutters=False),
    2312463: house(0, "Whitewash", cross=True),
    2312471: house(0, BLUE, "Tar", stories=3, shutters=False),
    2312476: Design(MIST, 1, 2, 5, 2, "Tar", extra={3: (3, 1)}),
    2312484: Design("Whitewash", 1, 2, 2, None, "Tar"),
}
WINGS = {
    2312483: (
        Design(BLUE, 3, 0, 5, 2, "Tar"),
        Design(MIST, 2, 6, 8, 3, "Tar", extra={0: (3, 1), 11: (7, 5)}),
    ),
    2312489: (
        Design("Whitewash", 2, 4, 7, 3, "Zinc", extra={3: (3, 1)}),
        Design(BUFF, 1, 13, 6, 2, "Tar", extra={0: (6, 2), 3: (3, 1)}),
    ),
}


class Liberty(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2312483":
            for i, points in enumerate(
                (
                    [(493.46, 47.41, 1.04), (498.17, 45.29, 1.11)],
                    [
                        (480.39, 49.19, 0.873),
                        (490.04, 36.44, 1.04),
                        (473.22, 60.08, 1.277),
                    ],
                )
            ):
                shape = parts(2312483)[i]
                d = WINGS[2312483][i]
                ws = walls(shape)
                p = ws[d.front]
                z = self.grade(p, p.w / 2) + 3.35 * d.floors + 0.12
                mechanical(mesh, points, z + 0.012)
                for wall in ws:
                    j = h.Timber(mesh, wall)
                    j.box("Ivory", 0, wall.w, z - 0.096, z + 0.191, 0.101, -0.117)
        return mesh, panels


group = Liberty(
    "AI", aipublic, PLANS, wings=WINGS, porches=PORCHES, protected=PROTECTED
)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
