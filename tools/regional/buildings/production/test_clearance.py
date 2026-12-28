"""Offline opening probes with synthetic grade and landing triangles."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from production import clearance
from production.clearance import np


def slab(z, left=-1, front=-1, right=3, rear=1):
    a, b, c, d = (left, front, z), (right, front, z), (right, rear, z), (left, rear, z)
    return np.array([[a, b, c], [a, c, d]], dtype=float)


DOOR = dict(id="entry", loc=[0, 0, 0], width=1, depth=0.15, yaw=0)
SASH = dict(id="side", loc=[2, 0, 0.82], width=1, depth=0.12, yaw=90)
DESIGN = dict(doors=[DOOR], windows=[SASH, dict(SASH, id="upper", loc=[2, 0, 3.8])])


def check(ground, stairs=(), **layers):
    rows = clearance.measure(DESIGN, dict(ground=ground, **layers), stairs)
    return clearance.summary(list(rows), 1)


class Clearance(unittest.TestCase):
    def test_landing_and_light_contact(self):
        result = check(slab(-0.3), [slab(-0.012, right=1, rear=0)])
        door = result["door"]["lowest_clearance"]
        self.assertEqual((door["grade_m"], door["clearance_m"]), (0.3, 0.012))
        self.assertEqual(result["window"]["count"], 1)
        self.assertFalse(result["contact"] or result["buried"])
        result = check(slab(-0.3), [slab(0.02, right=1, rear=0)])
        self.assertEqual([c["id"] for c in result["contact"]], ["entry"])
        self.assertFalse(result["buried"])

    def test_only_recessed_side_jamb_buried(self):
        patch = slab(1.04, 1.87, 0.49, 1.89, 0.51)
        result = check(np.concatenate([slab(-0.3), patch]))
        hit, = result["buried"]
        self.assertEqual((hit["id"], hit["clearance_m"]), ("side", -0.22))

    def test_paving_between_center_and_jamb(self):
        patch = slab(0.08, 0.24, -0.06, 0.26, -0.04)
        result = check(slab(-0.3), [slab(-0.012)], SiteBrick=patch)
        hit, = result["buried"]
        self.assertEqual((hit["id"], hit["source"], hit["grade_m"]), ("entry", "paving", -0.08))

    def test_missing_terrain_under_landing(self):
        with self.assertRaisesRegex(ValueError, "Missing terrain at entry"):
            check(slab(-0.3, front=0), [slab(-0.012)])


if __name__ == "__main__":
    unittest.main()
