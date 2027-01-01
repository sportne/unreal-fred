import csv
import tempfile
import unittest
from pathlib import Path

import walk


class PacedWalk(unittest.TestCase):
    def test_launcher(self):
        base = walk.rhi.launcher_plans(walk.PROFILE, walk.EFFECTS)["walka"]
        walks = walk.plans()
        self.assertEqual(list(walks), ["WilliamWalk", "TerraceWalk"])
        for name, plan in walks.items():
            self.assertIn(name, walk.rhi.bench_text())
            self.assertTrue(plan["paced"])
            self.assertIn("t.MaxFPS 30", plan["startup"])
            self.assertEqual(plan["commands"], base[name]["commands"])
        reader = walk.rhi.reader_for("D3D11", "SM5", walk.PROFILE, paced=True)
        with self.assertRaisesRegex(ValueError, "fixed-step"):
            reader.check_log("-usefixedtimestep", "tag", "id")

    def test_travel(self):
        plan = walk.plans()["WilliamWalk"]
        rows = [[0, 0, 64] for _ in range(plan["frames"])]
        times = [{"ms": 32} for _ in rows]
        for i in range(234, 474):
            rows[i][0] = 5 * (i-233)
        times[234]["ms"] = 500
        times[474]["ms"] = 120
        times[475]["ms"] = 500
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "walk.csv"
            with path.open("w", newline="") as stream:
                header = ["View/Pos" + axis for axis in "XYZ"]
                csv.writer(stream).writerows([header, *rows, header, ["footer"]])
            out = walk.timing(path, plan, times)
            self.assertEqual(out["horizontalM"], 12)
            self.assertEqual(out["seconds"], 7.768)
            self.assertAlmostEqual(out["horizontalMPS"], 12 / 7.768)
            self.assertEqual(out["p95MS"], 32)
            self.assertEqual(out["worstMS"], 120)
            self.assertEqual(out["over30HzBudget"], 1)
            self.assertEqual(out["over100MS"], 1)


if __name__ == "__main__":
    unittest.main()
