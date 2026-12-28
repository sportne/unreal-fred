"""Read-only storefront replay, section checks and original sample regressions."""

import json
import sys
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan"), str(HERE.parent / "r11")]

import pilot
import shop_examples as refs
import shops
import storefronts as st
from facade_parts import wall_uv
from inspect_fit import inspect_fit
from sites import OUT, ROLLOUT, load, local_tiles, np
from test_shops import continuous, triangles

KIT = ROLLOUT / "R9/kit/transfer.json"
SHOP = {
    "identified": True,
    "confidence": "high",
    "front_visible": "yes",
    "front_type": "shop",
}


def fixture(key):
    ex = st.examples()[key]
    host = ex["host"].copy()
    host.pop("bays", None)
    site, result, _ = refs._host(key, **host)
    return site, result, {"family": key, "awning": "projection" in ex["style"]}


def section(rows):
    return np.concatenate([triangles(p) for p in rows if "/wall/0/" in p["id"]])


class Evidence(unittest.TestCase):
    def test_library(self):
        source = st.examples()
        self.assertGreaterEqual(len(source), 14)
        self.assertEqual(
            {v["layout"] for v in source.values()},
            {"case", "single", "blind", "spaced", "row", "split"},
        )
        for family in source.values():
            self.assertTrue(family["sources"] and family["basis"])
        source["hood"]["style"]["base"] = 9.9
        self.assertEqual(st.examples()["hood"]["style"]["base"], 1.04)

    def test_ambiguous_cover_and_weighted_choice(self):
        info = st._evidence(
            dict(
                SHOP, entry_cover="blue fascia or awning", bay_estimate="3–5, uncertain"
            ),
            {},
            "host",
        )
        self.assertFalse(info["awning"])
        self.assertEqual(info["estimate"], (3, 5))
        info = st._evidence(dict(SHOP, entry_cover="burgundy awning"), {}, "host")
        self.assertTrue(info["awning"])
        self.assertFalse(
            st._evidence(dict(SHOP, entry_cover="no awning"), {}, "host")["awning"]
        )
        self.assertFalse(
            st._evidence(dict(SHOP, entry_cover="possible awning"), {}, "host")[
                "awning"
            ]
        )
        blind = st._evidence(
            dict(SHOP, note="Blind bay on the left, right display"), {}, "host"
        )
        self.assertEqual(list(st._order("host", 0, 8, 0.5, 2, {}, blind)), ["arcade"])
        with self.assertRaisesRegex(ValueError, "blind bay position"):
            st._evidence(dict(SHOP, note="Blind bay on the right"), {}, "host")
        cases = Counter()
        for i in range(256):
            order = st._order("host", i, 8, 0.5, 2, {}, info)
            self.assertEqual(order, st._order("host", i, 8, 0.5, 2, {}, info))
            cases[next(iter(order))] += 1
        self.assertEqual(set(cases), {"hood", "sidelights", "transom"})
        self.assertGreater(cases["hood"], cases["transom"])

    def test_negative_or_weak_evidence_has_priority(self):
        for change in (
            {"identified": False},
            {"confidence": "low"},
            {"id": "other"},
            {"front_type": "workshop"},
            {"front_type": "house"},
            {"front_visible": "no"},
            {"front_type": None},
            {"display": False},
            {"porch": True},
            {"note": "No clear shop display."},
        ):
            sample = {"placements": [{"site": "host"}]}
            rows, info = st.apply(
                {"plan": {"id": "host"}},
                sample,
                {"family": "gallery", "awning": True},
                dict(SHOP, **change),
            )
            self.assertFalse(info["applied"])
            self.assertEqual(rows, sample["placements"])
            rows[0]["site"] = "changed"
            self.assertEqual(sample["placements"][0]["site"], "host")


@unittest.skipUnless(KIT.exists(), "requires R9 stock triangle export")
class FamilyReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {}
        for key in st.examples():
            rec, fitted, cues = fixture(key)
            before = deepcopy((rec, fitted, cues))
            rows, info = st.apply(rec, fitted, cues, SHOP)
            if not info["applied"] or before != (rec, fitted, cues):
                raise AssertionError((key, info))
            cls.runs[key] = rec, fitted, cues, rows, info

    def test_kit_materials_stable_ids_and_unedited_upper_storeys(self):
        for key, (site, fitted, cues, rows, info) in self.runs.items():
            with self.subTest(key=key):
                ex = st.examples()[key]
                self.assertEqual(info["family_id"], key)
                self.assertEqual(info["sources"], ex["sources"])
                self.assertFalse(info["checks"]["issues"] or info["checks"]["warnings"])
                self.assertLessEqual(
                    info["checks"]["max_post_base_above_grade_m"], 0.005
                )
                self.assertEqual(
                    pilot.stats(rows, key)["triangles"], info["checks"]["triangles"]
                )
                json.dumps([rows, info], allow_nan=False)
                for p in rows:
                    if p["mesh"] == "wall_unit":
                        tile = shops.TILE[p["overrides"]["cream"].removeprefix("d_")]
                        self.assertEqual(
                            p["wall_uv"], wall_uv(p["loc"], p["yaw"], p["scale"], tile)
                        )
                for p in fitted["placements"]:
                    if "/wall/0/" not in p["id"] or (
                        "/opening/" in p["id"] and not p["id"].endswith("_l0")
                    ):
                        self.assertIn(p, rows)
                (door,) = (p for p in rows if p["mesh"] == "fitted_door")
                self.assertAlmostEqual(door["loc"][0], fitted["entry"]["door_u"])
                self.assertAlmostEqual(door["loc"][1], ex["style"]["depth"])
                self.assertAlmostEqual(ex["style"]["base"], info["design"]["base"])
                self.assertTrue(
                    all(-0.005 <= v <= 0.22 for v in info["checks"]["rises_m"])
                )
                self.assertEqual(info["design"]["awning"], cues["awning"])

    def test_source_widths(self):
        # Each full-length 3L host matches its own modeled envelope. Partial
        # ranges and mixed-source designs use the spans specified in the book.
        for key in (
            "arcade",
            "boutique",
            "transom",
            "stepped",
            "island",
            "lowcase",
            "portal",
        ):
            family = st.examples()[key]
            e = refs._front(family["sources"][0])
            self.assertAlmostEqual(family["host"]["width"], e.L, places=3)
        self.assertAlmostEqual(
            refs._front("Caroline_03").L / 2,
            st.examples()["hood"]["host"]["width"],
            places=3,
        )
        self.assertAlmostEqual(
            refs._front("Caroline_05").L * 0.45,
            st.examples()["music"]["host"]["width"],
            places=3,
        )

    def test_oblique_glass_joints_and_heads(self):
        for key, (_, _, _, rows, info) in self.runs.items():
            spec = info["design"]
            tris = section(rows)
            for slope in (-1.3, -0.78, -0.48, 0, 0.48, 0.78, 1.3):
                for z in (0.34, 0.721, 1.556, 2.292, 2.571, 2.987):
                    with self.subTest(key=key, slope=slope, z=z):
                        self.assertTrue(
                            continuous(tris, z, spec["left"], spec["right"], slope)
                        )

    def test_missing_stile_can_pass_a_straight_view(self):
        _, _, _, rows, info = self.runs["sidelights"]
        span = [info["design"][k] for k in ("left", "right")]
        tris = section([p for p in rows if not p["id"].endswith("/shop/back/right")])
        self.assertTrue(continuous(tris, 1.556, *span, 0))
        self.assertFalse(continuous(tris, 1.556, *span, 0.48))

    def test_awning_bracket_envelope_and_collision(self):
        site, _, _, rows, info = self.runs["hood"]
        h = info["design"]["head"] + site["plan"]["ground"] + 0.15
        parts = [p for p in rows if p["mesh"] == "r9_awning"]
        self.assertGreater(len(parts), 1)
        for p in parts:
            self.assertGreater(triangles(p)[..., 2].min(), h)
            self.assertLess(
                triangles(p)[..., 2].max(), info["design"]["band_top"] + 0.15
            )
        # Prove the inspector catches an old-style bracket crossing the display.
        bad = deepcopy(rows)
        for p in bad:
            if p["mesh"] == "r9_awning":
                p["loc"][2] -= 0.64
        report = inspect_fit(bad, shops.exp.shape(site["neighbors"]), refs.flat)
        self.assertIn("blocked opening", report["issues"])
        self.assertTrue(any("/shop/bay/" in k for k in report["obstructions"]))

    def test_blind_and_split(self):
        for key in ("arcade", "music"):
            _, _, _, rows, info = self.runs[key]
            self.assertTrue(any("/shop/blank/" in p["id"] for p in rows))
            self.assertEqual(info["displays"], 1)
            self.assertGreater(
                info["design"]["lights"][0][0], info["design"]["door"][1]
            )
        for key in ("paired", "range"):
            _, fitted, _, rows, info = self.runs[key]
            self.assertGreaterEqual(info["displays"], 4)
            self.assertLess(len(rows) - len(fitted["placements"]), 42)
            self.assertEqual("division" in info["design"], key == "paired")

    def test_multiple_fits_on_one_host_repeat_exactly(self):
        site, result, _ = refs._host("shared", 8.0, 8.3, 2, 0.50, "brick")
        seen = set()
        for seed in range(16):
            rows, info = st.apply(site, result, {}, SHOP, seed)
            self.assertTrue(info["applied"], info)
            seen.add((info["design"]["entry"], info["design"]["depth"]))
            if seed in (0, 5):
                self.assertEqual((rows, info), st.apply(site, result, {}, SHOP, seed))
        self.assertGreaterEqual(len(seen), 4)
        for family in ("arcade", "hood", "transom", "stepped", "gallery"):
            cues = {"family": family, "awning": family == "hood"}
            self.assertEqual(
                st.apply(site, result, cues, SHOP, seed=0)[0],
                st.apply(site, result, cues, SHOP, seed=91)[0],
            )

    def test_all_source_designs_on_the_exact_same_wall(self):
        import range_study

        site, fitted, _, obs = range_study.fixture(width=12.0, station=0.40)
        seen = set()
        for name in st.examples():
            cues = {"family": name, "awning": name in ("hood", "music")}
            rows, info = st.apply(site, fitted, cues, obs)
            self.assertEqual(info.get("family_id"), name, info)
            self.assertFalse(info["declined"])
            seen.add(range_study.geometry(rows))
        self.assertEqual(len(seen), len(st.examples()))

    def test_combined_layouts_fit_real_returns_on_both_sides(self):
        variations = (
            ("hood", 9.0, 0, {"note": "Display glazing", "entry_cover": "blue awning"}),
            ("colonnade", 13.4, 0, {"note": "Spaced openings"}),
            (
                "transom",
                8.7,
                8,
                {"note": "Broad glazing", "front_type": "possible shop"},
            ),
        )
        for name, width, seed, features in variations:
            with self.subTest(name=name):
                site, fitted, _ = refs._host("study", width, 8.3, 2, 0.5, "brick")
                rows, info = st.apply(
                    site, fitted, {}, dict(SHOP, **features), seed=seed
                )
                ex = st.examples()[name]
                self.assertEqual(info["family"], ex["variation"]["label"])
                self.assertEqual(
                    info["sources"], ex["sources"] + ex["variation"]["sources"]
                )
                self.assertFalse(info["declined"])
                design = info["design"]
                if name == "transom":
                    self.assertEqual(design["entry"], "stepped")
                    self.assertAlmostEqual(design["band_top"], 3.06)
                    self.assertEqual(design["leaf"], "teal")
                elif name == "colonnade":
                    self.assertEqual(design["entry"], "splayed")
                    self.assertGreater(design["depth"], 1.0)
                    returns = [p for p in rows if p["id"].endswith("/glass")]
                    self.assertEqual(len(returns), 2)
                    self.assertTrue(all(p["yaw"] % 90 > 0.1 for p in returns))
                else:
                    self.assertTrue(design["awning"])
                    self.assertLess(design["base"], 0.61)
                    self.assertTrue(all(b - a > 2.4 for a, b in design["lights"]))
                tris = section(rows)
                for z in (0.34, 0.721, 1.556, 2.292, 2.571, 2.987):
                    for slope in (-1.3, -0.78, -0.48, 0, 0.48, 0.78, 1.3):
                        self.assertTrue(
                            continuous(tris, z, design["left"], design["right"], slope)
                        )

    def test_conflicts_restore_draft(self):
        rec, result, cue, prior, _ = self.runs["hood"]
        for site, fitted, cues in (
            (rec, dict(result, issues=["held input"]), cue),
            (rec, dict(result, placements=prior), cue),
            (rec, dict(result, entry=dict(result["entry"], porch=True)), cue),
            (rec, result, dict(cue, trim="glass")),
            (rec, result, dict(cue, family="unknown")),
            (rec, result, dict(cue, projection=2.5)),
            (dict(rec, plan=dict(rec["plan"], suppress=[0])), result, cue),
            (
                dict(
                    rec,
                    neighbors=st.exp.sh.geometry.mapping(st.exp.sh.box(3, -3, 5, -1)),
                ),
                result,
                cue,
            ),
        ):
            rows, info = st.apply(site, fitted, cues, SHOP)
            self.assertFalse(info["applied"])
            self.assertEqual(rows, fitted["placements"])

        # A shallow patch directly under a projecting pilaster can be missed
        # by probes on the base. The post toe needs its own corner test.
        def low(points):
            return [-0.45 if y < -0.165 and x < 0.4 else 0 for x, y in points]

        with patch.object(st.exp, "grade", low):
            rows, info = st.apply(dict(rec, flat_fixture=False), result, cue, SHOP)
        self.assertFalse(info["applied"])
        self.assertIn("unsupported post", info["reason"])


@unittest.skipUnless(
    (OUT / "fits.json").exists() and KIT.exists(),
    "requires local first-pilot drafts, observations and grade",
)
class EarlierSample(unittest.TestCase):
    @unittest.skipUnless(
        (OUT / "selection/selection.json").exists(), "requires the screening order"
    )
    def test_other_commercial_shells_with_synthetic_cues(self):
        # Pure fit stress test on the other screened shapes. No observations
        # exist for these cases and nothing is identified, adopted or written.
        commercial = load(OUT / "selection/selection.json")["order"]["commercial"]
        unknown = set(commercial) - load(OUT / "observations.json").keys()
        fits = {k: d for k, d in load(OUT / "fits.json").items() if k in unknown}
        self.assertEqual(len(fits), 17)
        regimes = (
            {"note": "Wide transom displays", "entry_cover": "blue fascia or awning"},
            {"note": "Spaced commercial openings"},
            {"note": "Awnings over ground displays", "entry_cover": "burgundy awning"},
        )
        totals, forms = Counter(), set()
        with local_tiles({k: d["record"] for k, d in fits.items()}):
            for v in fits.values():
                for i, mock in enumerate(regimes):
                    rows, info = st.apply(
                        v["record"], v["result"], {}, dict(SHOP, **mock)
                    )
                    if not info["applied"]:
                        self.assertEqual(rows, v["result"]["placements"])
                        self.assertIn(
                            info["reason"],
                            ("blind ground front", "insufficient shop height"),
                        )
                        continue
                    totals[i] += 1
                    forms.add(info["family_id"])
                    self.assertFalse(info["checks"]["issues"])
                    self.assertEqual(info["design"]["awning"], i == 2)
                    pilot.stats(rows, v["record"]["plan"]["id"])
        self.assertGreaterEqual(len(forms), 8)
        self.assertGreaterEqual(min(totals.values()), 13)

    def test_original_commercial_leads(self):
        cues = load(OUT / "cues.json")["sites"]
        obs = load(OUT / "observations.json")
        fits = {
            k: d
            for k, d in load(OUT / "fits.json").items()
            if k in cues and cues[k]["kind"] != "house"
        }
        self.assertEqual(len(fits), 6)
        forms, entrances = set(), set()
        with local_tiles({k: d["record"] for k, d in fits.items()}):
            for k, v in fits.items():
                data, site = cues[k], v["record"]
                cue = data["cues"]
                _, seed, _ = pilot.front_rows(site, v["result"], cue, data["kind"])
                rows, note = st.apply(site, seed, cue, obs[k])
                if data["kind"] == "unknown":
                    self.assertFalse(note["applied"])
                    self.assertEqual(seed["placements"], rows)
                    continue
                self.assertTrue(note["applied"], (k, note))
                self.assertFalse(note["checks"]["issues"])
                self.assertEqual(note["design"]["awning"], bool(cue.get("awning")))
                if cue.get("fascia"):
                    self.assertTrue(
                        all(
                            p["overrides"]["trim"] == cue["fascia"]
                            for p in rows
                            if p["id"].endswith(("/band", "/band/left", "/band/right"))
                        )
                    )
                if obs[k].get("bay_estimate"):
                    self.assertIn(note["displays"], (3, 4, 5))
                forms.add(note["family_id"])
                entrances.add(note["design"]["entry"])
        self.assertGreaterEqual(len(forms), 4)
        self.assertEqual(entrances, {"square", "stepped", "splayed", "flush"})


if __name__ == "__main__":
    unittest.main()
