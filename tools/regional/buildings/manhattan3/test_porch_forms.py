"""Porch transfer on the preceding controlled houses, with real R9 triangles."""

import json
import sys
import unittest
from contextlib import contextmanager
from copy import deepcopy
from functools import cache
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan2")]
import house_study

# isort: split
import houses
import narrow
import porch_forms as forms
import shape_porch
import shop_examples
from compare import first
from inspect_fit import OPENINGS, inspect_fit
from range_study import geometry


@cache
def _pilot(width, side, bays, design):
    """Capture the unchanged Pilot 2 house immediately before its detail pass."""
    example = list(house_study.EXAMPLES[design])
    example[5] = (width, 12.0)
    example[7] = side
    with patch.object(houses, "apply", return_value=([], {})) as capture:
        house_study.house(*example, nbays=bays)
    record, raw, cues = capture.call_args.args
    _, seed, _ = first.front_rows(record, raw, {}, "house")
    obs = {
        "id": record["plan"]["id"],
        "identified": True,
        "confidence": "high",
        "front_type": "house",
        "porch": True,
        "front_visible": "yes",
    }
    return record, seed, cues, obs


def fixture(width=6.5, side=0.28, bays=3, design=0):
    return deepcopy(_pilot(width, side, bays, design))


@contextmanager
def terrain(record, grade=shop_examples.flat):
    near = houses.exp.shape(record["neighbors"])
    with (
        patch.object(houses.exp, "grade", grade),
        patch.object(shape_porch, "grade", grade),
        patch.object(shape_porch, "local_site", return_value=(grade, near)),
    ):
        yield near


class Porches(unittest.TestCase):
    def checked(self, record, seed, cues, obs):
        before = deepcopy((record, seed, cues, obs))
        with terrain(record) as near:
            rows, notes = forms.apply(record, seed, cues, obs)
            report = inspect_fit(rows, near, shop_examples.flat)
        self.assertEqual((record, seed, cues, obs), before)
        self.assertEqual(
            notes["porch_form"]["status"], "applied", notes.get("porch_form")
        )
        self.assertFalse(report["issues"] + report["warnings"])
        self.assertEqual(report, notes["checks"])
        self.assertEqual(report["doors"], 1)
        self.assertGreater(report["landing_above_grade_m"][0], 0.02)
        self.assertLess(report["toe_above_grade_m"][1], 0.22)
        first.stats(rows, record["plan"]["id"])
        json.dumps((rows, notes), allow_nan=False)
        self.assertEqual(
            [p for p in rows if p["mesh"] in OPENINGS],
            [p for p in seed["placements"] if p["mesh"] in OPENINGS],
        )
        return rows, notes

    def test_narrow_end_posts_and_piers_clear_whole_casings_and_stair(self):
        for design in (0, 1):
            for side in (0.28, 0.50, 0.72):
                with self.subTest(design=design, side=side):
                    record, seed, cues, obs = fixture(side=side, design=design)
                    with terrain(record):
                        _, old = houses.apply(record, seed, cues)
                    self.assertEqual(old["declined"]["porch"], "porch post clearance")
                    rows, notes = self.checked(record, seed, cues, obs)
                    self.assertNotIn("porch", notes["declined"])
                    self.assertNotIn("porch trim", notes["declined"])
                    self.assertEqual(len(notes["entry"]["posts"]), 4)
                    root, _, door = houses._front(rows)
                    half = notes["entry"]["stair_width"] / 2
                    forbidden = [(-half, half)]
                    for p in rows:
                        if p["id"].startswith(root + "/opening/") and p["id"].endswith(
                            "_l0"
                        ):
                            lo, hi = houses._bounds(door, p)
                            forbidden.append((lo[0], hi[0]))
                    header = next(p for p in rows if p["id"].endswith("/porch/header"))
                    floor = next(p for p in rows if p["id"].endswith("/landing"))
                    pl, ph = houses._bounds(door, floor)
                    for p in rows:
                        if p["mesh"] == "r9_post" or "/porch/cap/" in p["id"]:
                            lo, hi = houses._bounds(door, p)
                            self.assertGreaterEqual(lo[0], pl[0] + 0.009)
                            self.assertLessEqual(hi[0], ph[0] - 0.009)
                            self.assertGreater(lo[1], pl[1])
                            for a, b in forbidden:
                                self.assertTrue(
                                    lo[0] >= b + 0.014 or hi[0] <= a - 0.014
                                )
                            if p["mesh"] == "r9_post":
                                self.assertAlmostEqual(lo[2], ph[2], places=5)
                                self.assertAlmostEqual(
                                    hi[2], houses._bounds(door, header)[0][2], places=5
                                )

    def test_one_and_two_bays_follow_both_offset_doors(self):
        for side in (0.28, 0.72):
            record, seed, _, obs = fixture(side=side)
            lengths = []
            for n in (1, 2):
                cues = {
                    "porch": True,
                    "span": "partial",
                    "porch_bays": n,
                    "porch_roof": "hip",
                    "railing": True,
                    "posts": n + 1,
                }
                rows, notes = self.checked(record, seed, cues, obs)
                e = notes["entry"]
                self.assertEqual(len(e["posts"]), n + 1)
                self.assertEqual(side < 0.5, e["left"] + e["right"] < 6.5)
                lengths.append(e["right"] - e["left"])
                self.assertTrue(any("/porch/rail/" in p["id"] for p in rows))
                self.assertTrue(any(p["id"].endswith("/porch/hip") for p in rows))
            self.assertGreater(lengths[1] - lengths[0], 1.9)

    def test_roof_and_shaft_variants_are_real_geometry(self):
        record, seed, _, obs = fixture(5.2, 0.28, 2)
        base = {"porch": True, "span": "full", "railing": True, "posts": 3}
        for field, options in (
            ("porch_roof", forms.LIBRARY["roofs"]),
            ("post_style", forms.LIBRARY["posts"]),
        ):
            shapes = set()
            for option in options:
                with self.subTest(field=field, option=option):
                    rows, _ = self.checked(
                        record, seed, dict(base, **{field: option}), obs
                    )
                    shapes.add(geometry(rows))
            self.assertEqual(len(shapes), len(options))

    def test_exposed_stoop_and_bracketed_hood(self):
        record, seed, _, obs = fixture(side=0.50)
        cues = {
            "porch": True,
            "span": "hood",
            "porch_roof": "gable",
            "posts": 0,
            "brackets": True,
        }
        rows, notes = self.checked(record, seed, cues, obs)
        self.assertFalse(notes["entry"]["porch"])
        self.assertEqual(sum(p["mesh"] == "r9_shed" for p in rows), 2)
        self.assertEqual(sum("/porch/brace/" in p["id"] for p in rows), 2)
        self.assertEqual(notes["entry"]["toe_y"], seed["entry"]["toe_y"])
        with terrain(record):
            for bad in ({"porch": False}, {"front_visible": "no"}):
                rows, _ = forms.apply(record, seed, cues, dict(obs, **bad))
                self.assertFalse(
                    any("/porch/" in p["id"] or p["mesh"] == "r9_hood" for p in rows)
                )

    def test_only_borrowed_gables_yield_to_a_crowded_eave(self):
        record, seed, _, obs = fixture(side=0.50)
        cues = {"porch": True, "span": "hood", "porch_roof": "gable", "brackets": True}
        _, _, door = houses._front(seed["placements"])
        # The first beam forces a 35% reduction, the second clears a full
        # ridge by just 16 mm and the last leaves room for either design.
        with terrain(record):
            for z, rise, keep in (
                (3.03, 0.308, True),
                (3.18, 0.474, True),
                (3.30, 0.474, False),
            ):
                trim = houses._detail(
                    door, "trim", "molding", (-1.2, -0.09, z), (2.4, 0.1, 0.08)
                )
                trim["id"] = door["site"] + "/fixture/trim"
                case = dict(seed, placements=[*seed["placements"], trim])
                baseline, _ = houses.apply(record, case, cues)
                self.assertTrue(any(p["mesh"] == "r9_hood" for p in baseline))
                observed, log = forms.apply(record, case, cues, obs)
                self.assertEqual(log["porch_form"]["rise_m"], rise)
                borrowed, log = forms.apply(
                    record, case, dict(cues, porch_roof_inferred=True), obs
                )
                self.assertEqual(borrowed, baseline if keep else observed)
                self.assertEqual(
                    log["porch_form"]["status"], "held" if keep else "applied"
                )

    def test_gable_sits_on_its_bed_and_meets_the_ridge(self):
        record, seed, _, obs = fixture(side=0.50)
        cues = {"porch": True, "span": "full", "porch_roof": "gable"}
        rows, _ = self.checked(record, seed, cues, obs)
        items = {p["id"]: p for p in rows}
        site = record["plan"]["id"]
        header = items[site + "/porch/header"]
        ridge = items[site + "/porch/ridge"]
        for i in (0, 1):
            roof = items[f"{site}/porch/slope/{i}"]
            lo, hi = houses._bounds(header, roof)
            self.assertAlmostEqual(lo[2], header["scale"][2], places=5)
            self.assertGreater(hi[2], houses._bounds(header, ridge)[0][2])
            self.assertLess(hi[2], houses._bounds(header, ridge)[1][2])
        # A roof with a second full rise still clears the openings.
        # Its triangles must also touch both the bed and ridge trim.
        items[site + "/porch/slope/0"]["loc"][2] += 0.40
        with self.assertRaisesRegex(ValueError, "detached"):
            forms._bearing_check(items, site, "gable")

    def test_local_details_and_estimated_depth(self):
        record, seed, _, obs = fixture(6.0, 0.72, 2)
        cues = {
            "porch": True,
            "span": "full",
            "porch_depth_m": 1.6,
            "piers": True,
            "pier_finish": "brick",
            "brackets": True,
            "dentils": True,
        }
        rows, notes = self.checked(record, seed, cues, obs)
        self.assertEqual(notes["porch_form"]["depth_m"], 1.6)
        self.assertEqual(sum("/porch/bracket/" in p["id"] for p in rows), 4)
        self.assertTrue(any("/porch/dentils/" in p["id"] for p in rows))
        faces = [p for p in rows if "/porch/brick/" in p["id"]]
        self.assertEqual(len(faces), 12)
        self.assertTrue(
            all("wall_uv" in p and p["overrides"]["cream"] == "d_brick" for p in faces)
        )

    def test_explicit_exposed_entry_only_removes_the_inferred_hood(self):
        record, seed, _, obs = fixture(width=8.0, design=2)
        self.assertTrue(any(p["mesh"] == "r9_hood" for p in seed["placements"]))
        with terrain(record):
            rows, info = forms.apply(
                record, seed, {"porch": False}, dict(obs, porch=False)
            )
            self.assertIn("exposed stoop", info["applied"])
            self.assertFalse(any(p["mesh"] == "r9_hood" for p in rows))
            for p in seed["placements"]:
                if p["mesh"] == "r9_hood":
                    p["solid"] = True
            rows, _ = forms.apply(
                record, seed, {"porch": False}, dict(obs, porch=False)
            )
            self.assertTrue(any(p["mesh"] == "r9_hood" for p in rows))

    def test_tall_beam_admits_a_recessed_transom(self):
        record, seed, _, obs = fixture(7.8, 0.28, 2)
        cues = {
            "porch": True,
            "span": "full",
            "porch_roof": "hip",
            "post_style": "tuscan",
            "railing": True,
            "dentils": True,
            "transom": True,
        }
        rows, _ = self.checked(record, seed, cues, obs)
        with terrain(record):
            rows, info = narrow.details(record, rows, cues)
        self.assertIn("transom", info["applied"])
        light = next(p for p in rows if p["id"].endswith("/transom"))
        header = next(p for p in rows if p["id"].endswith("/porch/header"))
        self.assertLess(houses._bounds(header, light)[1][2], -0.04)

    def test_neighbor_and_relocated_route_are_still_screened(self):
        record, seed, _, obs = fixture()
        cues = {"porch": True, "span": "full"}
        record["neighbors"] = forms.sh.geometry.mapping(
            forms.sh.box(0.1, -1.2, 0.3, -0.5)
        )
        with terrain(record):
            baseline = houses.apply(record, seed, cues)[0]
            rows, info = forms.apply(record, seed, cues, obs)
        self.assertEqual(rows, baseline)
        self.assertIn("no clear graded porch", info["porch_form"]["reason"])
        record, seed, _, obs = fixture()
        seed["entry"]["entrance"] = "side cue, estimated station"

        def incomplete(points):
            if any(y < -4 for x, y in points):
                raise ValueError("missing grade near road")
            return shop_examples.flat(points)

        with terrain(record, incomplete):
            rows, info = forms.apply(record, seed, cues, obs)
        self.assertIn("missing grade near road", info["porch_form"]["reason"])

    def test_partial_estimates_cannot_move_a_door_or_skip_the_grade(self):
        record, seed, _, obs = fixture()
        cues = {"porch": True, "span": "partial", "porch_side": "right"}
        with terrain(record):
            base = houses.apply(record, seed, cues)[0]
            rows, info = forms.apply(record, seed, cues, obs)
        self.assertEqual(base, rows)
        self.assertIn("conflicts with door", info["porch_form"]["reason"])

        def steep(points):
            return [max(0, -y - 2.2) for _, y in points]

        cues = {"porch": True, "span": "full"}
        with terrain(record, steep):
            base = houses.apply(record, seed, cues)[0]
            rows, info = forms.apply(record, seed, cues, obs)
        self.assertEqual(base, rows)
        self.assertIn("steep", info["porch_form"]["reason"])

    def test_unknown_or_impossible_request_retains_baseline(self):
        record, seed, _, obs = fixture()
        with terrain(record):
            for change in (
                {"posts": 1},
                {"posts": 8},
                {"porch_roof": "unknown"},
                {"porch_depth_m": 10},
                {"porch_bays": 0},
            ):
                cues = dict(porch=True, span="partial", **change)
                baseline = houses.apply(record, seed, cues)[0]
                rows, info = forms.apply(record, seed, cues, obs)
                self.assertEqual(rows, baseline)
                self.assertEqual(info["porch_form"]["status"], "held")
            for change in (
                {"front_type": "shop"},
                {"identified": False},
                {"id": "another"},
            ):
                rows, info = forms.apply(record, seed, cues, dict(obs, **change))
                self.assertEqual(rows, seed["placements"])
                self.assertFalse(info["applied"])
            base = houses.apply(record, seed, {})[0]
            rows, _ = forms.apply(record, seed, {}, dict(obs, porch=None))
            self.assertEqual(base, rows)


if __name__ == "__main__":
    unittest.main()
