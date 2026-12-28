"""Offline approach fits on a synthetic ridge between the sidewalk and stair."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rehearsal import contacts
from rehearsal.test_export import patch_surface

np = contacts.np


def fit(height, first=0.17, extra=()):
    slab = patch_surface(-1, -2, 2, 0, 0.0)
    a, b, c, d = (0, 0, 0), (1, 0, 0), (1, 2, 0), (0, 2, 0)
    ridge = (0.5, 0.75, height)
    earth = np.array([(a, b, ridge), (b, c, ridge), (c, d, ridge), (d, a, ridge)])
    pad = dict(toe=[0.5, 1.99], first=first, door="entry")
    ground = np.concatenate([slab, earth, *extra])
    return contacts.apron(dict(walk=[-1, 0]), pad, (0, 0, 1, 2), slab, ground)


class Apron(unittest.TestCase):
    def test_flat_walk_keeps_original_strip(self):
        pieces, report = fit(0)
        self.assertNotIn("refined_spacing_m", report)
        self.assertFalse(report["extra_station"])
        self.assertEqual(report["probes"], 101 ** 2)
        self.assertEqual(len(pieces[0][1]), 10)

    def test_refine_across_and_along_the_walk(self):
        pieces, report = fit(0.025)
        self.assertEqual(report["refined_spacing_m"], 0.25)
        self.assertEqual(report["probes"], 101 * 201)
        self.assertEqual(report["joint"], [[0, 0, 0], [0.5, 0, 0], [1, 0, 0]])
        self.assertEqual(report["overlap_mm"], 8)
        self.assertGreater(report["min_embed_mm"], 0)
        self.assertGreater(report["lift_mm"][0], 0)
        self.assertLess(report["lift_mm"][1], 35)
        top = pieces[0][1]
        self.assertAlmostEqual(contacts.survey._heights(top, [(0.5, 0.75)])[0], 0.025 + 0.014)
        _, skirt, uv = pieces[1]
        np.testing.assert_array_equal(uv[:4], skirt[:4, :, [0, 2]])

    def test_refinement_still_rejects_clipping_and_excessive_risers(self):
        with self.assertRaisesRegex(ValueError, "Check path against grade"):
            fit(0.06)
        with self.assertRaisesRegex(ValueError, "Check step above path"):
            fit(0.025, first=0.25)

    def test_refined_walk_checks_between_original_stations(self):
        # The old 2 cm intervals skip this short raised patch beyond 0.50 m.
        bump = patch_surface(0.4, 0.505, 0.6, 0.515, 0.04)
        with self.assertRaisesRegex(ValueError, "Check path against grade"):
            fit(0.025, extra=[bump])


if __name__ == "__main__":
    unittest.main()
