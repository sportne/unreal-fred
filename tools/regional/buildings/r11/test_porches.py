"""Synthetic corner houses and roof points. No external inputs."""

import json
import math
import sys
import unittest

from fit import ROLLOUT

sys.path.append(str(ROLLOUT / "R9/sites/lib"))
from assembly import assemble
from shapely import Polygon, box, union_all


def corner(mirror=False):
    ring = [[0, 0], [7, 0], [7, 1], [11, 1], [11, 11], [1, 11], [1, 7], [0, 7]]
    upper = [[1, 1, 11, 11], [0, 0, 7, 7]]
    low = [[x, 0.4, 13.7] for x in (0.2, 1.1, 2.2, 3.1, 4.0, 5.2, 6.1)]
    low.extend([0.4, y, 13.8] for y in (1.6, 2.3, 3.6, 4.9, 6.3))
    low.extend([x, 2.4, 14.1] for x in (2.2, 2.9, 3.6, 4.2))
    low.extend([1.5, y, 14.2] for y in (3.5, 4.5, 5.5, 6.5))
    high = [[i / 2, j / 2, 16.7] for i in range(3, 22) for j in range(3, 22) if i >= 10 or j >= 5]
    high.extend([[1.2, y, 16.7] for y in (7.5, 8, 8.5, 9, 9.5, 10, 10.5)])
    if mirror:
        ring = [[7 - x, y] for x, y in (ring[1::-1] + ring[:1:-1])]
        upper = [[7 - r, y, 7 - l, t] for l, y, r, t in upper]
        for pt in low + high:
            pt[0] = 7 - pt[0]
    plan = {"id": "corner", "footprint": ring, "front": 0, "ground": 10}
    mass = {
        "outline": ring,
        "boxes": upper,
        "eave": 16.5,
        "levels": 2,
        "roofs": [
            {"kind": "hip", "axis": "x", "peak": 18.5, "eave": 16.5},
            {"kind": "hip", "axis": "y", "peak": 18.2, "eave": 16.5, "fallback": True},
        ],
        "low_front": 10,
        "low_front_span": 6,
    }
    return plan, mass, low + high


def slope(points):
    return [10 + 0.05 * y for x, y in points]


class ReturnTests(unittest.TestCase):
    def test_mirrored_recess_keeps_deck_and_openings_clear(self):
        for mirror in (False, True):
            plan, mass, cloud = corner(mirror)
            before = json.dumps(mass)
            rows, entry = assemble(plan, mass, slope, Polygon(), cloud)
            self.assertEqual(before, json.dumps(mass))
            json.dumps(entry, allow_nan=False)
            self.assertEqual(entry["porch_return"]["side_depth"], 1.5)
            self.assertEqual(entry["door_y"], 2.4)
            self.assertEqual(entry["risers"], 3)
            self.assertGreater(min(entry["first_rise"]), 0.14)
            self.assertGreater(entry["deck"] - entry["landing_grade"][1], 0.04)
            self.assertEqual(entry["fitted_eave"], entry["roof_specs"][0]["eave"])

            # Enclosed walls and exposed deck partition the original plan.
            body = Polygon(entry["enclosed_outline"])
            deck = []
            for p in rows:
                if "/porch/deck/" in p["id"] or p["id"].endswith("/landing"):
                    x, y, _ = p["loc"]
                    w, d, _ = p["scale"]
                    deck.append(box(x, y, x + w, y + d))
            self.assertAlmostEqual(body.intersection(union_all(deck)).area, 0)
            self.assertAlmostEqual(
                Polygon(mass["outline"]).symmetric_difference(union_all([body, *deck])).area,
                0,
            )

            parts = {p["id"].split("/", 1)[1]: p for p in rows}
            hip = parts["porch/hip"]
            beam = parts["porch/beam/front"]
            self.assertAlmostEqual(
                hip["loc"][2] - 0.09 * hip["scale"][2],
                beam["loc"][2] + beam["scale"][2],
            )
            posts = [p for p in rows if p["mesh"] == "r9_post"]
            self.assertEqual(len(posts), 7)
            for p in posts:
                self.assertAlmostEqual(p["loc"][2] + 2.4 * p["scale"][2], beam["loc"][2])
                for q in rows:
                    if q["mesh"] not in {"fitted_door", "r9_sash"}:
                        continue
                    dx, dy = (p["loc"][i] - q["loc"][i] for i in range(2))
                    yaw = math.radians(q["yaw"])
                    out = dx * math.sin(yaw) - dy * math.cos(yaw)
                    if 0 < out < 3:
                        self.assertGreater(abs(dx * math.cos(yaw) + dy * math.sin(yaw)), 0.80)

    def test_front_only_if_flank_is_weak_or_corner_is_supported(self):
        plan, mass, cloud = corner()
        original = assemble(plan, mass, slope, Polygon())
        for weak in (
            [],
            [p for p in cloud if p[1] < 1 or p[0] >= 1],
            [p for p in cloud if p[2] < 15],
            [[x, y, 14.95 if x < 1 and y >= 1 else z] for x, y, z in cloud],
        ):
            self.assertEqual(original, assemble(plan, mass, slope, Polygon(), weak))
        mass["roofs"][1]["fallback"] = False
        self.assertEqual(original, assemble(plan, mass, slope, Polygon(), cloud))

    def test_side_grade_and_toe_width(self):
        plan, mass, cloud = corner()
        visited = []

        def check(points):
            visited.extend(points)
            return slope(points)

        _, entry = assemble(plan, mass, check, Polygon(), cloud)
        toe = [x for x, y in visited if y == entry["toe_y"]]
        self.assertAlmostEqual(max(toe) - min(toe), 1.10)
        with self.assertRaisesRegex(ValueError, "entrance"):
            assemble(plan, mass, lambda pts: [10 + 0.2 * y for x, y in pts], Polygon(), cloud)


if __name__ == "__main__":
    unittest.main()
