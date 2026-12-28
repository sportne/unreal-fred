"""Run with the local R9 kit, R11 example records and first pilot caches."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan"), str(HERE.parent / "r11")]

import roof_forms as roofs
import sites


class Cues(unittest.TestCase):
    def test_common_phrasing(self):
        for label, family, axis, count in (
            ("A grey Street-facing GABLED roof with two dormers", "gable", "y", 2),
            ("Dark side-gabled main roof with flat rear extension", "range", "x", 0),
            ("Hipped main roof, small front dormer", "hip", None, 1),
            ("low mono-pitch", "shed", None, 0),
            ("Steep intersecting gables, three small dormers", "cross", None, 3),
            ("gable ridge parallel to road without dormers", "gable", "x", 0),
            ("Broad light FLAT roof", "flat", None, 0),
        ):
            with self.subTest(label=label):
                cue = roofs._cue({"roof": label})
                self.assertEqual(
                    (cue["kind"], cue["axis"], cue["dormers"]), (family, axis, count)
                )

    def test_controls_are_explicit_and_bounded(self):
        cue = {"kind": "gable", "axis": "x", "dormers": 2, "lights": 2}
        self.assertEqual(
            roofs._cue({"roof_cue": cue}), dict(cue, steep=False, small=False)
        )
        for invalid in (
            {"axis": "north"},
            {"kind": "mansard"},
            {"dormers": 12},
            {"lights": -1},
            {"steep": 1},
            {"kind": "flat"},
            {"unknown": True},
        ):
            with self.assertRaises(ValueError):
                roofs._cue({"roof_cue": dict(cue, **invalid)})

    def test_unsupported_forms_are_not_generic_gables(self):
        for label in (
            "clipped gable",
            "unknown",
            "neighbor has a gable",
            "obscured",
            "gambrel",
        ):
            with self.assertRaises(ValueError):
                roofs._cue({"roof": label})

    def test_both_shed_directions(self):
        xy = roofs.np.array([[x, y] for x in range(1, 6) for y in range(1, 10)])
        for high, u in (("rear", xy[:, 1] / 10), ("front", 1 - xy[:, 1] / 10)):
            z = 8 + 1.1 * (0.12 + 0.72 * u) / 0.84
            spec = roofs._shed([0, 0, 6, 10], (xy, z), 8)
            self.assertEqual(spec["high_edge"], high)
            self.assertAlmostEqual(spec["peak"], 9.1, delta=0.03)

    def test_finish_is_about_the_pinned_roof(self):
        evidence = roofs._finish_evidence(
            {
                "roof": "flat",
                "pin_check": "Pin on black roof beside white roof.",
                "note": "Adjacent building has a bright metal roof.",
            }
        )
        self.assertIn("black roof", evidence)
        self.assertNotIn("white roof", evidence)
        self.assertNotIn("metal roof", evidence)


class Development(unittest.TestCase):
    def test_real_examples_outside_the_twelve(self):
        examples = roofs.development()
        self.assertGreaterEqual(len(examples), 6)
        self.assertFalse(
            {e["id"] for e in examples}
            & set(sites.load(sites.OUT / "observations.json"))
        )
        self.assertGreaterEqual(len({e["info"]["family"] for e in examples}), 6)
        for e in examples:
            with self.subTest(site=e["name"]):
                self.assertTrue(e["info"]["applied"])
                self.assertIn(e["id"], e["info"]["sources"])
                self.assertNotEqual(e["old"], e["new"])
                self.assertEqual({p["site"] for p in e["new"]}, {e["id"]})
                json.dumps(e, allow_nan=False)

    def test_controls_change_geometry_on_one_unseen_host(self):
        key = "VGIN:2317125"
        record = sites.load(sites.X / "eight/assisted/inputs.json")[key]
        with sites.local_tiles({key: record}):
            original = sites.batch_fit.fit(record)

            def trial(n, lights=1):
                data = {"kind": "gable", "axis": "y", "dormers": n, "lights": lights}
                revised, report = roofs.apply(
                    record, original, {"identified": True, "roof_cue": data}
                )
                self.assertEqual(len(report["dormers"]), n)
                sashes = [
                    p
                    for p in revised["placements"]
                    if p["mesh"] == "r9_sash" and "/dormer/" in p["id"]
                ]
                self.assertEqual(len(sashes), n * lights)
                self.assertFalse(revised["checks"]["obstructions"])
                return report["dormers"][0]["width_m"]

            width = trial(1)
            self.assertGreater(trial(1, 3), width)
            self.assertEqual(trial(2), width)
            with patch.dict(roofs.PARAMS["dormer"], width_m=1.62):
                self.assertGreater(trial(1), width)


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import storeys

        cls.obs = sites.load(sites.OUT / "observations.json")
        fits = sites.load(sites.OUT / "fits.json")
        cls.cases = {}
        records = {key: fits[key]["record"] for key in cls.obs}
        with sites.local_tiles(records):
            for key, record in records.items():
                obs = cls.obs[key]
                original, _ = storeys.apply(record, fits[key]["result"], obs)
                before = deepcopy((record, original, obs))
                revised, info = roofs.apply(record, original, obs)
                if before != (record, original, obs):
                    raise AssertionError("Changed input " + key)
                cls.cases[key] = record, original, revised, info

    def test_full_sample_and_existing_walls(self):
        self.assertEqual(len(self.cases), 12)
        self.assertEqual(
            sum(data[3]["shape_changed"] for data in self.cases.values()), 8
        )
        self.assertEqual(sum(data[3]["finish_only"] for data in self.cases.values()), 1)
        for key, (_, original, revised, info) in self.cases.items():
            with self.subTest(key=key):
                self.assertNotIn("reason", info)
                self.assertTrue(info["sources"])
                self.assertEqual(
                    revised["mass"]["outline"], original["mass"]["outline"]
                )
                self.assertEqual(revised["mass"]["eave"], original["mass"]["eave"])
                self.assertEqual(
                    revised["entry"]["levels"], original["entry"]["levels"]
                )
                bare = lambda result: [
                    p
                    for p in result["placements"]
                    if "/roof/" not in p["id"] and "/cornice" not in p["id"]
                ]
                self.assertEqual(bare(original), bare(revised))
                self.assertFalse(
                    revised["checks"]["issues"] + revised["checks"]["warnings"]
                )
                self.assertEqual(revised["checks"]["unroofed_m2"], 0)
                self.assertGreater(info["fit"]["samples"], 0)
                self.assertLessEqual(
                    info["fit"]["median_m"], info["fit"]["prior_median_m"] + 0.02
                )
                json.dumps([revised, info], allow_nan=False)

    def test_mixed_profiles_and_dormers(self):
        for uid, axis in (("VGIN:2317264", "x"), ("VGIN:2321916", "y")):
            mass = self.cases[uid][2]["mass"]
            self.assertEqual(mass["roofs"][0]["axis"], axis)
            self.assertEqual(
                {spec["kind"] for spec in mass["roofs"]}, {"flat", "gable"}
            )
            self.assertLess(mass["boxes"][0][3], 0.8 * max(b[3] for b in mass["boxes"]))
        college = self.cases["VGIN:2310556"][2]["mass"]["roofs"]
        self.assertEqual(
            {s["axis"] for s in college if s["kind"] == "gable"}, {"x", "y"}
        )
        self.assertGreater(college[0]["peak"] - college[0]["eave"], 3.6)
        self.assertEqual(len(self.cases["VGIN:2310556"][3]["dormers"]), 2)
        self.assertLess(self.cases["VGIN:2321282"][3]["dormers"][0]["center_m"], 3.8)
        self.assertEqual(
            [d["face"] for d in self.cases["VGIN:2316760"][3]["dormers"]], ["left"] * 3
        )
        self.assertFalse(self.cases["VGIN:2317320"][3]["dormers"])

    def test_gables_reach_exterior_and_keep_long_flat_wing(self):
        for uid in ("VGIN:2317264", "VGIN:2321916"):
            _, original, revised, _ = self.cases[uid]
            main = revised["mass"]["boxes"][0]
            self.assertEqual(main[:2], original["mass"]["boxes"][0][:2])
            self.assertTrue(any("/rake/" in p["id"] for p in revised["placements"]))
            self.assertTrue(
                any("/cornice/return/" in p["id"] for p in revised["placements"])
            )
            self.assertTrue(
                all(
                    p["overrides"]["trim"] == "trim"
                    for p in revised["placements"]
                    if p["id"].endswith("/cap")
                )
            )
            self.assertGreater(original["mass"]["boxes"][0][3] - main[3], 4)

    def test_positive_flat_roof_finish_only(self):
        _, original, revised, info = self.cases["VGIN:2311636"]
        self.assertTrue(info["finish_only"])
        self.assertFalse(info["shape_changed"])
        for before, after in zip(
            original["placements"], revised["placements"], strict=True
        ):
            if before != after:
                self.assertTrue(after["id"].endswith("/cap"))
                self.assertEqual(dict(before, overrides={"trim": "trim"}), after)
        self.assertFalse(self.cases["VGIN:2317320"][3]["finish_only"])

    def test_low_dormer_respects_clearance_under_ridge(self):
        _, _, revised, info = self.cases["VGIN:2321282"]
        dormer = info["dormers"][0]
        self.assertGreater(dormer["setback_m"], 1)
        self.assertLess(dormer["peak_m"], revised["mass"]["peak"] - 0.25)
        self.assertLess(dormer["width_m"], 1.2)

    def test_shed_siding_reaches_the_framed_frieze_after_facade(self):
        import houses
        import pilot

        key = "VGIN:2316626"
        rec, _, revised, _ = self.cases[key]
        cue = sites.load(sites.OUT / "cues.json")["sites"][key]["cues"]
        with sites.local_tiles({key: rec}):
            _, seed, _ = pilot.front_rows(rec, revised, cue, "house")
            rows, _ = houses.apply(rec, seed, cue)
        side = next(p for p in rows if p["mesh"] == "r9_shed")
        front = next(p for p in rows if p["id"].endswith("/high/fill"))
        self.assertEqual(front["mesh"], "wall_unit")
        self.assertEqual(front["overrides"]["cream"], "d_" + cue["wall"])
        self.assertEqual(side["overrides"]["iron"], "zinc")
        self.assertLess(front["scale"][2], 1.4)
        self.assertTrue(any(p["id"].endswith("/high/frieze") for p in rows))
        self.assertAlmostEqual(
            front["loc"][2] + front["scale"][2],
            side["loc"][2] + 0.60 * side["scale"][2],
            places=5,
        )

    def test_unmatched_and_incomplete_evidence_keeps_independent_copy(self):
        key = "VGIN:2310556"
        record, original, _, _ = self.cases[key]
        for rec, obs in (
            (record, dict(self.obs[key], identified=False)),
            (record, dict(self.obs[key], id="another site")),
            (record, dict(self.obs[key], roof="unknown")),
            (dict(record, xyz=[]), self.obs[key]),
        ):
            revised, info = roofs.apply(rec, original, obs)
            self.assertFalse(info["applied"])
            self.assertEqual(revised, original)
            self.assertIsNot(revised["placements"], original["placements"])


if __name__ == "__main__":
    unittest.main()
