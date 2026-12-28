"""Route context and ownership checks for the isolated load case."""

import unittest

from trial_sites import E, X, load, np, select, sh, tree_hits


class TrialSites(unittest.TestCase):
    def test_trunks_not_just_centers(self):
        path = sh.LineString([(0, 0), (10, 0)]).buffer(0.55, cap_style="flat")
        pts = sh.points([[4, 0.70], [4, 0.70], [8, 0], [3, 1.2]])
        self.assertEqual(
            tree_hits(path, sh.STRtree(pts), pts, np.array([0.16, 0.10, 0.11, 0.50])), 2
        )

    @unittest.skipUnless(
        (E / "selected/inputs.json").exists(), "requires local R11E selection"
    )
    def test_selected_ownership(self):
        selected = E / "selected"
        block = load(E / "block.json") if (E / "block.json").exists() else []
        omit = load(E / "omit.json") if (E / "omit.json").exists() else []
        keep, context = select(block, omit)
        self.assertEqual(list(load(selected / "inputs.json")), list(keep))
        self.assertEqual(load(selected / "context.json"), context)
        self.assertEqual(set(keep), set(load(selected / "checks.json")))
        self.assertNotIn("VGIN:2312844", keep)
        self.assertNotIn("VGIN:2317412", keep)
        self.assertEqual(context["VGIN:2312844"]["trunks_on_approach"], 1)
        for key in keep:
            self.assertFalse(context[key]["fixed"])
            self.assertFalse(context[key]["other_trial"])
            self.assertFalse(
                context[key]["trunks_on_approach"] or context[key]["trunks_in_solids"]
            )
            self.assertEqual(keep[key]["inputs"]["plan"]["access"]["mode"], "road")
        if block:
            self.assertTrue(
                set(block) <= set(load(X / "D/inventory/eligible_ids.json"))
            )


if __name__ == "__main__":
    unittest.main()
