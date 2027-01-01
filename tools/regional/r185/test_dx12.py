"""Offline tests. These never connect to a test host."""
import unittest
from unittest.mock import patch

import dx12
import dx12_score as report
from features import CASES


class Stationary(unittest.TestCase):
    def test_matched_holds(self):
        reference = dx12.cameras()
        self.assertEqual(len(reference), 15)
        self.assertEqual(list(reference)[:6], [f"MS0{i}" for i in range(1, 7)])
        for key, case in CASES.items():
            with self.subTest(case=key):
                plan = dx12.schedule(case, "fx" + key, "test")
                events = {int(i): cmd for i, cmd in
                          (event.split(":", 1) for event in plan["commands"].split(","))}
                self.assertEqual(events[38], "Fred.Dev noon")
                self.assertEqual(events[40], "Fred.Dev clear")
                self.assertEqual(list(events.values()).count("Fred.Dev status"), 2)
                shots = [i for i, cmd in events.items() if cmd.startswith("shot ")]
                self.assertGreater(min(shots), plan["score"][-1][1])
                self.assertGreater(min(i for i, cmd in events.items() if cmd == "ProfileGPU"), max(shots))
                for (a, b), pose in zip(plan["score"], reference.values(), strict=True):
                    self.assertEqual(events[a-144], "BugItGo " + pose)
                    self.assertFalse(any(a <= i < b for i in events))
                    self.assertEqual(b-a, 96)

    def test_single_sustained_hold(self):
        trial = dx12.schedule(CASES["allsw"], "fxallswhold", "test")
        a = trial["score"][0][0] - 24
        self.assertEqual(trial["score"][-1][1] - a, 2400)
        self.assertEqual(trial["photos"], {})
        cuts = [s for s in trial["commands"].split(",")
                if ":BugItGo" in s and a <= int(s.split(":")[0]) < a + 2400]
        self.assertEqual(cuts, [f"{a}:BugItGo " + dx12.cameras()["Lafayette-300"]])

    def test_moving_or_injected_command_rejected(self):
        with patch.object(type(CASES["base"]), "queries", ["exec bogus"]):
            with self.assertRaises(ValueError):
                dx12.schedule(CASES["base"], "fxbase", "test")
        with patch.object(dx12, "cameras", return_value={"MS01": "0 0 0 0 0 0,45:BugItGo 1 2 3 0 0 0"}):
            with self.assertRaises(ValueError):
                dx12.schedule(CASES["base"], "fxbase", "test")

    def test_retain_stalls_and_missing_memory(self):
        rows = [dict(ms=x, gt=2, rt=3, gpu=4) for x in (10, 10, 70)]
        rows[0].update(vram=3, budget=10)
        result = report.summarize(rows)
        self.assertEqual((result["mean"], result["worst"], result["late"]), (30, 70, 1))
        self.assertEqual((result["missing"], result["vram"]), (2, 3))
        self.assertEqual(result["missing_adds"], 3)
        self.assertEqual((result["budget_min"], result["budget_max"]), (10, 10))

    def test_externally_constrained_repeat_is_visible_but_unpaired(self):
        def trial(budget):
            return dict(unstable=[], results={"All": dict(budget_min=budget, budget_max=budget)})
        self.assertIn("disjoint", report.paired(trial(4400), trial(23370))["reason"])
        self.assertEqual(report.paired(trial(None), trial(23370))["views"], 0)

    def test_missing_asset_or_default_material_invalidates_the_comparison(self):
        case = CASES["base"]
        plan = dx12.schedule(case, "fxbase", "test")
        good = "\n".join(["Load map complete /Game/World/Regional/L_RegionalStream",
                          "-usefixedtimestep -fps=30 -windowed -RenderOffscreen",
                          " ".join(case.flags), plan["startup"], "Capture started. CSV ID: 123",
                          *(["LogFredDev: Display: action=status day=40.00 playing=0 weather=130.00 "
                             "playing=0 trees=1 hidden=0 shadows=1"] * 2),
                          *(f'{k} = "{v}"' for k, v in dx12.rhi.CVARS.items())])
        report.check_run(case, plan, "fxbase", good, "123")
        with self.assertRaises(ValueError):
            report.check_run(case, plan, "fxbase", good.replace("playing=0", "playing=1", 1), "123")
        for issue in ("Default Material will be used in game.",
                      "has a dependency on package /Game/SomeAsset which does not exist"):
            with self.assertRaises(ValueError):
                report.check_run(case, plan, "fxbase", good + "\n" + issue, "123")

    def test_pairs_require_same_settled_sites(self):
        base = {key: dict(mean=5, gpu=3) for key in dx12.cameras()}
        trial = {key: dict(mean=6, gpu=5) for key in dx12.cameras()}
        base["All"] = trial["All"] = dict(budget_min=23000, budget_max=23400)
        trial["MS01"]["mean"] = 100
        base["Skyline"]["mean"] = 100
        pair = report.paired(dict(unstable=["MS01"], results=trial),
                             dict(unstable=["Skyline"], results=base))
        self.assertEqual(pair, dict(views=13, elapsed=1, gpu=2, slower=13))


if __name__ == "__main__":
    unittest.main()
