"""Block U planting. Local u,v coordinates are in metres."""

import json
from functools import cache
from pathlib import Path

from . import upublic
from .plants import Planting, low, np, sh, yard_limits

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())


@cache
def clear():
    beds = [sh.box(*DATA["lawns"][name]["boxes"][0]) for name in ("UWest", "UEast")]
    return yard_limits(upublic).difference(sh.union_all(beds))


class Formal(Planting):
    """Central parterre cut into the brick walk near Fauquier."""

    center = np.array([-169.15, 341.75])
    island = sh.Point(center).buffer(5.4, quad_segs=16)

    def lawns(self):
        for name, area, evidence, drifts in super().lawns():
            if name == "UIsland":
                area = self.island
            yield name, area, evidence, drifts

    def lawn(self, name, area, evidence, clusters):
        bed = super().lawn(name, area, evidence, clusters)
        if name == "UIsland":
            # Local u,v axes are right handed. Actor yaw turns clockwise.
            for i, angle in enumerate(range(0, 360, 15)):
                theta = np.radians(angle)
                pos = self.center + 4.3 * np.array([np.cos(theta), np.sin(theta)])
                bed.plant(
                    f"ring{i}", pos, low.HEDGE, (1.47, 0.76, 0.69), 90 - angle, 0.008
                )
        # The clipped sections taper near their ends. Overlap foliage
        # along both borders and bring the side rows into the corners.
        for j, (u, v, count, height, angle) in enumerate(
            self.data["lawns"][name].get("borders", [])
        ):
            for i in range(count):
                # Avoid bridging two sharp grade changes near Fauquier.
                shift = {
                    ("UWest", 3, 16): 0.12,
                    ("UWest", 3, 17): 0.26,
                    ("UWest", 3, 18): 0.41,
                    ("UEast", 2, 16): -0.41,
                    ("UEast", 2, 17): -0.27,
                    ("UEast", 2, 18): -0.13,
                }.get((name, j, i), 0)
                pos = (u, v + i + shift) if angle else (u + i * 1.18, v)
                bed.plant(
                    f"hedge{j}_{i}",
                    pos,
                    low.HEDGE,
                    (1.31 if angle else 1.44, 0.68, height),
                    angle,
                    0.008,
                )
        return bed


group = Formal(upublic, DATA, clear)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
