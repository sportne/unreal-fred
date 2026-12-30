"""Unnumbered estimates for the two recent rows between Willis and Orkney."""

from math import cos, radians, sin

from . import fnpublic
from .beatson import Rows
from .fronts import c, h


def xy(x, y):
    a = radians(15.98)
    return c.xyz(1248.4 - x * cos(a) + y * sin(a), 946.9 - x * sin(a) - y * cos(a), 0)[
        :2
    ]


ESTIMATES = {}
RUNS = []
for start, end, n in ((-52, -12, 8), (-81, -55.7, 5)):
    units = []
    for k in range(n):
        a = start + (end - start) * k / n
        b = start + (end - start) * (k + 1) / n
        key = f"Lot:FNWillis{len(ESTIMATES) + 1:02}"
        units.append(key)
        ESTIMATES[key] = h.sh.Polygon(
            [xy(-18.8, b), xy(-18.8, a), xy(-6.7, a), xy(-6.7, b)]
        )
    RUNS.append(((1, 0), units))


class Willis(Rows):
    def placements(self):
        for key in ESTIMATES:
            yield {
                "id": "Building_" + key[4:],
                "mesh": "BlockBuilding_" + key[4:],
                "xyz_cm": [0, 0, -1000],
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "role": "exterior",
                "evidence": "Willis Street townhouses observed March 20, 2026. Estimated footprint only.",
            }

    def geometry(self):
        return {"BlockBuilding_" + k[4:]: self.build(k)[0] for k in ESTIMATES}

    def entrances(self):
        for k in ESTIMATES:
            for p in self.panels(k):
                if p.mat == "HouseDoor":
                    yield k, p


group = Willis("FN", fnpublic, RUNS, estimates=ESTIMATES)
REGIONAL = ()
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
