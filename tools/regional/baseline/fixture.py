"""Visibility and capsule checks for the transferred downtown fixtures."""
from functools import cache
import math

import downtown
from wolfe.ue_probe import HALF, RADIUS


@cache
def placements():
    return downtown.read(downtown.OUT / "inputs.json")["placements"]


# Phase 4A upright pedestrian proxies, cm. The clear shaft tapers inside
# the envelope used by a walker at the wide foot or concrete anchor plate.
POSTS = {"lamp": 11, "signal": 22, "pole": 16.5, "sign": 3.1, "bin": 28.5}


def fixture(trace, row):
    x, y, z = row["center"]
    dx, dy = row["direction"]

    def point(distance, h, side=0):
        return x + dx * distance - dy * side, y + dy * distance + dx * side, z + h

    def hit(side, h, expected, tolerance, capsule=False):
        result = trace(point(-85, h, side), point(40, h, side), capsule)
        if not result or (result["actor"], result["tag"]) != (row["owner"], "DT_Street"):
            raise ValueError(f"Expected {row['owner']}/DT_Street, hit {result}")
        if abs(result["distance"] - expected) > tolerance:
            raise ValueError(f"Expected {expected:.3f} ± {tolerance} cm at offset {side}, hit {result}")
        return result["distance"]

    item = placements().get("Street_" + row["name"]) if "name" in row else None
    if item and item["role"] in POSTS:
        # The radial centerline coincides with an edge between two facets.
        # A submillimetre roundoff at that edge can hit the rear vertex or
        # miss both faces. Require both adjacent front facets at mid-width.
        if (item["owner"] != row["owner"] or math.dist(item["xyz_cm"][:2], (x, y)) > .01
                or item["scale"] != [1, 1, 1]):
            raise ValueError(f"Fixture transfer does not match {row}")
        radius = POSTS[item["role"]]
        angle = math.tau / 16
        lateral = .5 * radius * math.sin(angle)
        front = 85 - .5 * radius * (1 + math.cos(angle))
        faces = [hit(side, row["height"], front, .1) for side in (-lateral, lateral)]
        # Keep the actual pawn sweep centered on the apex of the casting.
        stop = hit(0, HALF + 20, 85 - radius - RADIUS, .1, True)
        return dict(face=min(faces), stop=stop, offset=lateral, facets=faces)

    # Existing independent trunk, fence and wave-rack checks.
    face = hit(0, row["height"], 70, 19)
    stop = hit(0, HALF + 20, face - RADIUS, 9, True)
    return dict(face=face, stop=stop)
