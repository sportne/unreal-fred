"""Check estimated finishes independently of any local scenery or render stage."""

import unittest

import finish
from fit import np


class Finishes(unittest.TestCase):
    def test_edge_partition_preserves_a_sloped_panel(self):
        a, b = [0., 0., 0., 0., 0.], [0., 1., .1, 0., 1.]
        c, d = [.5, 1., .15, .5, 1.], [.5, 0., .05, .5, 0.]
        source = [["concrete", *a, *d, *c], ["joint", *a, *c, *b]]
        area = {}
        for face in source:
            for part in finish.bordered(face):
                p, q, r = xyzuv = np.asarray(part[1:]).reshape(3, 5)
                n = np.cross(q[:3] - p[:3], r[:3] - p[:3])
                self.assertGreater(n[2], 0)
                area[part[0]] = area.get(part[0], 0) + n[2] / 2
                self.assertTrue(np.allclose(xyzuv[:, :2], xyzuv[:, 3:]))
                self.assertTrue(np.allclose(xyzuv[:, 2], xyzuv[:, :2].sum(axis=1) * .1))
        self.assertAlmostEqual(sum(area.values()), .5)
        self.assertAlmostEqual(area["brick"], .1)
        self.assertGreater(area["joint"], 0)

    def test_crosswise_brick_changes_uv_only(self):
        face = ["brick", *range(15)]
        row = dict(material="brick", steps=0, tri=[face.copy()])
        finish.finish(row, "brick across")
        for offset in (1, 6, 11):
            self.assertEqual(row["tri"][0][offset:offset+3], face[offset:offset+3])
            self.assertEqual(row["tri"][0][offset+3:offset+5], [face[offset+4], -face[offset+3]])

    def test_no_split_on_bends_or_risers(self):
        for kind, steps in (("turn", 0), ("straight", 1), ("spur", 0)):
            row = dict(material="concrete", kind=kind, steps=steps)
            finish.finish(row, "brick edges")
            self.assertEqual(row["pattern"], "slab")

    def test_choice_is_stable_and_matches_brick_sidewalk(self):
        site = {"plan": {"id": "test", "style": "cottage"}}
        rows = [dict(id="test/landing", mesh="molding", solid=True,
                     loc=[0, 0, 0], scale=[1, 1, .15], yaw=0)]
        args = (site, rows, {"road": "test street"}, {"run_m": 4, "sidewalk_material": "brick"})
        first = finish.profile(*args)
        self.assertEqual(first, finish.profile(*args))
        self.assertEqual(first["pattern"], "brick along")
        self.assertLessEqual(first["width_m"], 1)


if __name__ == "__main__":
    unittest.main()
