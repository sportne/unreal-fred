"""Offline storey controls and regressions on the fixed Manhattan sample."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan"), str(HERE.parent / "r11")]

import storeys
from facade_parts import SIZE, TILE, _local, wall_uv
from inspect_fit import stock
from sites import OUT, ROLLOUT, X, load, local_tiles

EXAMPLES = storeys.LIBRARY["examples"]
R9 = ROLLOUT / "R9"
KIT = R9 / "kit/transfer.json"


def _front(rows):
    (door,) = (p for p in rows if p["mesh"] == "fitted_door")
    root = door["id"].split("/opening/")[0]
    return [p for p in rows if p["id"].startswith(root + "/opening/")]


def _read(stories, front_type="house", roof="flat", height=6.2, width=10, **extra):
    cue = dict(stories=stories, front_type=front_type, roof=roof, **extra)
    return storeys._choose(cue, {"deck": 12}, {"eave": 12 + height, "peak": 15 + height}, width)


class Rules(unittest.TestCase):
    def test_traceability(self):
        linked = set()
        for recipe in storeys.FAMILIES.values():
            self.assertTrue(recipe["sources"])
            linked.update(recipe["sources"])
        self.assertEqual(linked, set(EXAMPLES))
        for key, example in EXAMPLES.items():
            self.assertIn(example["study"], storeys.LIBRARY["provenance"])
            if example["study"] == "R11":
                self.assertIn(key, load(HERE.parent / "r11" / example["evidence"]))

    def test_neighbor_does_not_donate_an_attic_or_high_windows(self):
        self.assertEqual(
            _read(1, "shop", note="Adjacent building has dormers."), (1, "Single-storey shop", False)
        )
        self.assertEqual(
            _read(1, height=3.3, note="Neighbor has small horizontal windows."),
            (1, "Single-storey house", False),
        )

    def test_low_eave_alone_cannot_remove_a_supported_upper_floor(self):
        self.assertEqual(_read(2, roof="gable with dormer", height=4.2), (2, "Two-storey house", True))
        self.assertEqual(
            _read(2, roof="gable with dormer", height=4.2, uncertain=["story count versus attic"]),
            (1, "House with attic", True),
        )
        self.assertEqual(
            _read(2, height=4.76, front_type="possible shop"), (2, "Shop with upper windows", False)
        )

    def test_dimensions_allow_a_short_upper_floor_and_reserve_headroom(self):
        recipe = storeys.FAMILIES["Shop with upper windows"]
        low, high = storeys._heights(5.40, 2, recipe)
        self.assertAlmostEqual(low, 2.85)
        self.assertAlmostEqual(high, 2.55)
        with self.assertRaises(ValueError):
            storeys._heights(4.76, 2, recipe)
        with self.assertRaises(ValueError):
            _read(True)


@unittest.skipUnless((R9 / "sites/sites.json").is_file(), "needs the R9 estimates")
class Stock(unittest.TestCase):
    def test_replay_stock_sources(self):
        sys.path.insert(0, str(HERE.parent / "r9"))
        try:
            from assemble import assemble
        finally:
            sys.path.pop(0)
        sites = {v["id"]: v for v in load(R9 / "sites/sites.json")}
        for key, ex in EXAMPLES.items():
            if ex["study"] != "R9":
                continue
            with self.subTest(key=key):
                source = sites[key]
                rows, info = assemble(source)
                self.assertEqual(info["levels"], ex["levels"])
                self.assertAlmostEqual(source["w"], ex["width"], places=2)
                height = source["top"] - source["loc"][2] - source["rise"] - info["deck"]
                self.assertAlmostEqual(height, ex["height"], places=2)
                self.assertEqual(sum(p["mesh"] == "fitted_door" for p in rows), 1)


@unittest.skipUnless(
    KIT.is_file()
    and all(
        (X / e["model"] / "inputs.json").is_file() for e in EXAMPLES.values() if e["study"] == "R11"
    ),
    "needs R11, R9 and original 3L design inputs",
)
class Development(unittest.TestCase):
    def test_example_fit_or_explicit_hold(self):
        controls = storeys.development()
        self.assertEqual(
            {x["id"] for x in controls}, {k for k, e in EXAMPLES.items() if e["study"] != "R9"}
        )
        for item in controls:
            key, info = item["id"], item["info"]
            ex = EXAMPLES[key]
            with self.subTest(key=key):
                if ex["study"] == "R11":
                    source = load(X / ex["model"] / "results.json")[key]["entry"]
                    self.assertEqual(source["levels"], ex["levels"])
                    self.assertAlmostEqual(ex["height"], source["storey"] * source["levels"], 3)
                if key == "VGIN:2317429":
                    self.assertIn("roof support", info["declined"]["floors"])
                    self.assertEqual(item["new"], item["old"])
                    continue
                self.assertTrue(info["applied"], info)
                self.assertEqual(info["levels"], ex["levels"])
                self.assertEqual(info["attic"], ex.get("attic", False))
                for level in range(1, ex["levels"]):
                    upper = [p for p in _front(item["new"]) if p["id"].endswith(f"_l{level}")]
                    self.assertEqual(len(upper), ex["upper_bays"])


@unittest.skipUnless(
    KIT.is_file() and (OUT / "fits.json").is_file() and (OUT / "observations.json").is_file(),
    "needs the first pilot",
)
class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observations = load(OUT / "observations.json")
        cls.raw = load(OUT / "fits.json")
        cls.records = {k: cls.raw[k]["record"] for k in cls.observations}
        cls.fits = {}
        with local_tiles(cls.records):
            for key, record in cls.records.items():
                args = record, cls.raw[key]["result"], cls.observations[key]
                before = deepcopy(args)
                cls.fits[key] = storeys.apply(*args)
                if before != args:
                    raise AssertionError("Modified input " + key)

    def test_independent_sources_and_stable_entrances(self):
        self.assertEqual(len(self.records), 12)
        self.assertFalse(set(self.records).intersection(EXAMPLES))
        for key, (result, info) in self.fits.items():
            with self.subTest(key=key):
                self.assertTrue(info["applied"], info)
                self.assertFalse(info["declined"])
                self.assertLessEqual(set(info["sources"]), EXAMPLES.keys())
                self.assertFalse(result["checks"]["issues"])
                self.assertFalse(result["checks"]["warnings"])
                self.assertEqual(result["checks"]["doors"], 1)
                self.assertEqual(result["checks"]["unroofed_m2"], 0)
                raw = self.raw[key]["result"]
                for p in raw["placements"]:
                    if p["mesh"] == "fitted_door":
                        (door,) = (v for v in result["placements"] if v["mesh"] == "fitted_door")
                        self.assertEqual(dict(door, overrides=p["overrides"]), p)
                        self.assertLessEqual(set(door["overrides"]), {"door", "terra"})
                    elif "/base/" in p["id"] or "/steps/" in p["id"] or p["id"].endswith("/landing"):
                        self.assertIn(p, result["placements"])
                self.assertEqual(result["entry"]["threshold"], raw["entry"]["threshold"])
                self.assertEqual(result["mass"]["outline"], raw["mass"]["outline"])
                self.assertAlmostEqual(
                    sum(result["entry"]["storey_heights_m"]),
                    result["mass"]["eave"] - result["entry"]["deck"],
                )
                json.dumps((result, info), allow_nan=False)

    def test_wall_strips_fill_exactly_the_area_outside_openings(self):
        for result, _ in self.fits.values():
            rows = result["placements"]
            for wall in rows:
                if not wall["id"].endswith("/panel/0/0"):
                    continue
                root = wall["id"].split("/panel/")[0]
                with self.subTest(wall=root):
                    panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
                    holes = [p for p in rows if p["id"].startswith(root + "/opening/")]
                    full = wall["scale"][0] * max(_local(wall, p)[2] + p["scale"][2] for p in panels)
                    area = sum(p["scale"][0] * p["scale"][2] for p in panels)
                    for p in holes:
                        w, h = SIZE["r9_sash" if p["mesh"] == "fitted_window" else p["mesh"]]
                        area += w * h * p["scale"][0] * p["scale"][2]
                    # D kit transform rounds coordinates to a micrometre.
                    self.assertAlmostEqual(full, area, delta=wall["scale"][0] * 1e-6)
                    for p in panels:
                        tile = TILE[p["overrides"]["cream"].removeprefix("d_")]
                        self.assertEqual(
                            list(p["wall_uv"]), list(wall_uv(p["loc"], p["yaw"], p["scale"], tile))
                        )

    def test_observed_levels_and_rhythm(self):
        for key in ("VGIN:2310556", "VGIN:2321282", "VGIN:2316760"):
            result, info = self.fits[key]
            self.assertEqual((info["levels"], info["attic"]), (1, True))
            self.assertFalse(any(p["id"].endswith("_l1") for p in result["placements"]))
        self.assertFalse(self.fits["VGIN:2317320"][1]["attic"])
        for key, count in (
            ("VGIN:2309337", 2),
            ("VGIN:2309359", 3),
            ("VGIN:2316643", 3),
            ("VGIN:2317264", 5),
        ):
            result, info = self.fits[key]
            upper = [p for p in _front(result["placements"]) if p["id"].endswith("_l1")]
            self.assertEqual(len(upper), count)
            self.assertGreater(info["heights_m"][0], info["heights_m"][1])

    def test_narrow_front_aligns_outer_lights_and_preserves_stock_return_depth(self):
        result, _ = self.fits["VGIN:2309359"]
        front = _front(result["placements"])
        lower = [p["loc"][:2] for p in front if p["id"].endswith("_l0")]
        upper = [p for p in front if p["id"].endswith("_l1")]
        for center in lower:
            self.assertIn(center, [p["loc"][:2] for p in upper])
        self.assertTrue(all(p["mesh"] == "fitted_window" for p in upper))
        for name in ("fitted_window", "r9_sash"):
            triangles = stock()[name]
            at_wall = triangles[triangles[..., 1] == 0]
            self.assertAlmostEqual(float(at_wall[:, 0].max()) * 2, 1.12)
            self.assertAlmostEqual(float(at_wall[:, 2].max()), 1.65)
            self.assertGreaterEqual(float(triangles[..., 1].max()), 0.16)

    def test_upper_casing_has_room_below_cornice(self):
        for key, low, high in (("VGIN:2316643", 0.30, 0.44), ("VGIN:2316626", 0.34, 0.71)):
            result, _ = self.fits[key]
            for p in _front(result["placements"]):
                if p["id"].endswith("_l1"):
                    top = p["loc"][2] + p["scale"][2] * stock()[p["mesh"]][..., 2].max()
                    gap = result["mass"]["eave"] - 0.17 - top
                    self.assertGreaterEqual(gap, low)
                    self.assertLessEqual(gap, high)

    def test_rear_wing_needs_distributed_support(self):
        split = {k for k, (r, _) in self.fits.items() if r["entry"].get("wing")}
        self.assertEqual(split, {"VGIN:2309337", "VGIN:2316626"})
        for key in split:
            result, _ = self.fits[key]
            wing = result["entry"]["wing"]
            self.assertGreaterEqual(wing["support_area_fraction"], 0.22)
            self.assertEqual(wing["levels"], 1)
            self.assertLess(
                result["audit"]["roof"]["median_m"],
                self.raw[key]["result"]["audit"]["roof"]["median_m"],
            )
            single = dict(self.records[key], xyz=self.records[key]["xyz"][:1] * 20)
            self.assertIsNone(storeys._rear(single, self.raw[key]["result"]))

    @unittest.skipUnless((OUT / "test").is_dir(), "needs the comparison drafts")
    def test_integrated_frontage_keeps_upper_apertures_and_observed_covers(self):
        import compare

        with local_tiles(self.records):
            for key, record in self.records.items():
                with self.subTest(key=key):
                    first = compare.control(key)
                    obs = self.observations[key]
                    item = compare.compare(record, self.raw[key]["result"], first, obs)
                    self.assertFalse(item["audit"]["checks"]["issues"])
                    self.assertFalse(item["audit"]["new_contacts"])
                    front = _front(self.fits[key][0]["placements"])
                    for p in front:
                        if p["mesh"] in ("r9_sash", "fitted_window") and not p["id"].endswith("_l0"):
                            self.assertIn(p, item["new"])
                    if obs.get("porch"):
                        for mesh in ("r9_post", "r9_porch_roof", "r9_hood"):
                            if any(p["mesh"] == mesh for p in first["new"]):
                                self.assertTrue(any(p["mesh"] == mesh for p in item["new"]), mesh)
                    if "dormer" in obs["roof"]:
                        self.assertTrue(item["audit"]["roof"]["dormers"])

    def test_hold_preserves_original(self):
        key = next(iter(self.records))
        raw = self.raw[key]["result"]
        for edits in ({"identified": False}, {"id": "other"}, {"confidence": "low"}):
            revised, info = storeys.apply(self.records[key], raw, dict(self.observations[key], **edits))
            self.assertFalse(info["applied"])
            self.assertEqual(revised, raw)
            self.assertIsNot(revised["placements"], raw["placements"])


if __name__ == "__main__":
    unittest.main()
