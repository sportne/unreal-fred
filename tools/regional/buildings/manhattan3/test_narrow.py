"""Synthetic limits for the house fronts, plus an optional frozen-sample replay."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "manhattan2"),
    str(HERE.parent / "manhattan"),
]

import narrow
from sites import OUT, ROLLOUT, exp, load, local_tiles, sh

# isort: split
# Narrow has added the pinned R11 dependencies.
import assembly
import storeys
from facade_parts import SIZE, TILE, _local, wall_uv
from fit import transform
from inspect_fit import inspect_fit, stock

KIT = ROLLOUT / "R9/kit/transfer.json"


def flat(points):
    return [0.0] * len(points)


def fixture(width=6.5, bays=3, station=0.5, angle=0, rise=3.1, eave=6.15):
    """One rotated rectangular host. Its front is the third edge of the source."""

    def world(x, y):
        return transform((x, y, 0), (11, -8, 0), angle)[:2]

    outline = [[0.0, 0.0], [width, 0.0], [width, 12.0], [0.0, 12.0]]
    ring = [world(*p) for p in outline]
    access = {
        "mode": "road",
        "door": world(width * station, 0),
        "destination": world(width * station, -6),
    }
    plan = {
        "id": "study",
        "footprint": ring[2:] + ring[:2],
        "front": 2,
        "suppress": [],
        "ground": 0.0,
        "model": "gable",
        "siding": "mist",
        "access": access,
    }
    empty = {"type": "GeometryCollection", "geometries": []}
    rec = {"plan": plan, "neighbors": empty, "xyz": []}
    roof = {
        "kind": "gable",
        "axis": "y",
        "eave": eave,
        "peak": eave + rise,
        "ridge_fraction": 0.5,
    }
    mass = {
        "outline": outline,
        "boxes": [[0.0, 0.0, width, 12.0]],
        "eave": roof["eave"],
        "peak": roof["peak"],
        "levels": 2,
        "roofs": [roof],
    }
    near = exp.shape(empty)
    rows, entry = assembly.assemble(plan, mass, flat, near, front_bays=bays)
    checks = inspect_fit(rows, near, flat)
    raw = {
        "placements": rows,
        "entry": entry,
        "mass": mass,
        "checks": checks,
        "stage": "visual review",
        "issues": checks["issues"],
    }
    obs = {
        "id": "study",
        "identified": True,
        "confidence": "high",
        "front_type": "house",
        "stories": 2,
        "roof": "front gable",
        "porch": True,
        "front_visible": "yes",
    }
    return rec, raw, obs


def openings(rows):
    _, wall, _, holes = narrow._front(rows)
    return [
        [round(_local(wall, p)[0], 4) for p in narrow._level(wall, holes, q)]
        for q in (0, 1)
    ]


class Rules(unittest.TestCase):
    def test_minimum_bay_and_edge_constraints(self):
        for n in [True, 1, 6, 3.5]:
            with self.assertRaises(ValueError):
                narrow._axes(6.5, [1.5, 5], 1.5, n, "left")
        for count, side in [(4, "left"), (2, "center")]:
            with self.assertRaises(ValueError):
                narrow._axes(5.2, [1.3, 3.9], 1.3, count, side)

    def test_sources_are_dated_independently_of_the_test_sample(self):
        examples = load(HERE / "local_examples.json")["examples"]
        local = {x["id"] for x in examples}
        references = {
            k for item in narrow.LIBRARY["bays"].values() for k in item["sources"]
        }
        self.assertLessEqual(references, local | storeys.LIBRARY["examples"].keys())
        self.assertTrue(
            all(x["checked"] and x["source"] and x["basis"] for x in examples)
        )
        if (OUT / "observations.json").exists():
            self.assertTrue(local.isdisjoint(load(OUT / "observations.json")))


@unittest.skipUnless(KIT.is_file(), "needs the local stock mesh export")
class Fronts(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(exp, "grade", flat))

    def assert_wall(self, rows):
        root, wall, _, holes = narrow._front(rows)
        panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
        expected = wall["scale"][0] * max(
            _local(wall, p)[2] + p["scale"][2] for p in panels
        )
        area = 0
        for p in panels:
            tile = TILE[p["overrides"]["cream"].removeprefix("d_")]
            self.assertEqual(
                list(wall_uv(p["loc"], p["yaw"], p["scale"], tile)), list(p["wall_uv"])
            )
            area += p["scale"][0] * p["scale"][2]
        for p in holes:
            w, h = SIZE["r9_sash" if p["mesh"] == "fitted_window" else p["mesh"]]
            area += w * h * p["scale"][0] * p["scale"][2]
        self.assertAlmostEqual(area, expected, delta=0.00002)

    def test_checked_offset_and_stacked_bays_after_storeys(self):
        for w, n in [(4.3, 2), (6.5, 3), (8, 3), (11.5, 4), (11.5, 5)]:
            for side, fraction in [("left", 0.84), ("right", 0.16)]:
                with self.subTest(width=w, bays=n, side=side):
                    rec, raw, obs = fixture(w, n, fraction, angle=37.3)
                    before = deepcopy((rec, raw, obs))
                    cut, info = narrow.apply(
                        rec, raw, obs, {"bays": n, "entry_side": side}
                    )
                    self.assertTrue(info["moved"], info)
                    self.assertEqual(
                        info["route"]["destination"],
                        rec["plan"]["access"]["destination"],
                    )
                    self.assertGreater(info["route"]["samples"], 30)
                    self.assertEqual(cut["mass"], raw["mass"])
                    for k in ("deck", "footing", "threshold", "door_y"):
                        self.assertEqual(cut["entry"][k], raw["entry"][k])
                    for p in raw["placements"]:
                        if "/base/" in p["id"] or "/roof/" in p["id"]:
                            self.assertIn(p, cut["placements"])
                    floors, notes = storeys.apply(rec, cut, obs)
                    self.assertTrue(notes["applied"], notes)
                    aligned, info = narrow.align(rec, floors, info)
                    rows = aligned["placements"]
                    a, b = openings(rows)
                    self.assertEqual(a, b)
                    self.assertEqual(len(a), n)
                    self.assertAlmostEqual(
                        cut["entry"]["door_u"], a[0 if side == "left" else -1], 4
                    )
                    self.assertEqual(aligned["checks"]["doors"], 1)
                    self.assertFalse(
                        aligned["checks"]["issues"] + aligned["checks"]["warnings"]
                    )
                    self.assertFalse(info["declined"])
                    self.assert_wall(rows)
                    self.assertEqual(before, (rec, raw, obs))
                    json.dumps([aligned, info], allow_nan=False)

    def test_one_bay_seed_borrows_upper_sash_and_rechecks_grade(self):
        rec, raw, obs = fixture(4.078, 1, eave=7.0)
        self.assertEqual(openings(raw["placements"]), [[2.039], [2.039]])
        self.assertTrue(any(p["mesh"] == "r9_hood" for p in raw["placements"]))
        rec["neighbors"] = sh.geometry.mapping(sh.box(15.085, -8.96, 16, -8.35))
        cues = {"entry_side": "right", "bays": 2, "porch": False, "transom": True}
        # The stock hood cannot move across the party line without evidence.
        kept, report = narrow.apply(rec, raw, obs, cues)
        self.assertFalse(report["moved"])
        self.assertEqual(kept, raw)
        obs["porch"] = False
        for rise in (0.865, 2.45):

            def grade(points, z=rise):
                return [
                    z if x < 12.75 and -8.13 <= y <= -7.99 else 0.0 for x, y in points
                ]

            with patch.object(exp, "grade", grade):
                draft, info = narrow.apply(rec, raw, obs, cues)
                if rise > 1:
                    self.assertFalse(info["moved"])
                    self.assertEqual(draft, raw)
                    self.assertIn("local grade", info["declined"]["front"])
                    continue
                self.assertTrue(info["moved"], info)
                self.assertFalse(
                    any(p["mesh"] == "r9_hood" for p in draft["placements"])
                )
                self.assertEqual(openings(draft["placements"]), [[1.0195, 3.0585]] * 2)
                _, wall, _, holes = narrow._front(draft["placements"])
                lower = narrow._level(wall, holes, 0)[0]
                upper = narrow._level(wall, holes, 1)[0]
                self.assertEqual(lower["scale"], upper["scale"])
                self.assertAlmostEqual(lower["loc"][2], rise + 0.29)
                rows, details = narrow.details(rec, draft["placements"], cues)
                self.assertEqual(details["applied"], ["transom"])
                self.assert_wall(rows)

    def test_unknown_position_stays_on_the_inherited_stoop(self):
        rec, raw, obs = fixture(6.9, 2, 0.7)
        new, info = narrow.apply(rec, raw, obs, {"entry_side": "unknown"})
        self.assertFalse(info["moved"])
        self.assertTrue(info["notes"])
        self.assertEqual(openings(new["placements"]), [[1.725, 3.45, 5.175]] * 2)
        for row in raw["placements"]:
            if (
                row["mesh"] == "fitted_door"
                or row["solid"]
                and row["mesh"] == "molding"
            ):
                self.assertIn(row, new["placements"])

    def test_holds_return_separate_unchanged_drafts(self):
        rec, raw, obs = fixture()
        for override in [
            {"identified": False},
            {"confidence": "low"},
            {"front_visible": "no"},
            {"uncertain": ["door position"]},
            {"uncertain": "unknown entrance"},
            {"front_type": "shop"},
            {"id": "foreign"},
        ]:
            result, info = narrow.apply(
                rec, raw, dict(obs, **override), {"entry_side": "left"}
            )
            self.assertEqual(result, raw)
            self.assertIsNot(result["placements"], raw["placements"])
            self.assertTrue(info["declined"])
        for changes in [
            {"mode": "yard"},
            {"destination": [11, -27]},
            {"destination": None},
        ]:
            site = deepcopy(rec)
            site["plan"]["access"].update(changes)
            result, info = narrow.apply(site, raw, obs, {"entry_side": "left"})
            self.assertEqual(result, raw)
            self.assertTrue(info["declined"])
        for hints in [{"entry_count": 2}, {"passage": "right"}]:
            result, info = narrow.apply(rec, raw, obs, dict(hints, entry_side="right"))
            self.assertEqual(result, raw)
            self.assertTrue(info["declined"])
        rec["plan"]["suppress"] = [2]
        self.assertEqual(narrow.apply(rec, raw, obs, {"entry_side": "right"})[0], raw)

    def test_obstacle_path_and_grade_are_independent_holds(self):
        rec, raw, obs = fixture()
        cues = {"entry_side": "left", "bays": 3}
        # Obstruct the new slot only and then the diagonal route beyond 3 m.
        for block in [sh.box(11.8, -9, 12.3, -8.1), sh.box(13.0, -12.6, 13.7, -12.0)]:
            site = dict(rec, neighbors=sh.geometry.mapping(block))
            result, info = narrow.apply(site, raw, obs, cues)
            self.assertEqual(result, raw)
            self.assertFalse(info["moved"])
        for grade in [
            lambda pts: [0.25 if x < 13 else 0.0 for x, _ in pts],
            lambda pts: [0.5 if y < -12 else 0.0 for _, y in pts],
            lambda pts: [float("nan") if y < -11 else 0.0 for _, y in pts],
        ]:
            with patch.object(exp, "grade", grade):
                result, info = narrow.apply(rec, raw, obs, cues)
                self.assertEqual(result, raw)
                self.assertTrue(info["declined"])

    def test_paired_sashes_and_louvers_separate_from_glazed_attic(self):
        rec, raw, obs = fixture(6.0, 2, 0.25)
        cues = {
            "bays": 2,
            "upper_bays": 1,
            "paired_ground": True,
            "entry_side": "right",
            "shutters": True,
            "attic": "paired_louvers",
        }
        cut, info = narrow.apply(rec, raw, obs, cues)
        floor = storeys.apply(rec, cut, obs)[0]
        aligned, info = narrow.align(rec, floor, info)
        self.assertIn("paired windows", info["applied"])
        rows, details = narrow.details(rec, aligned["placements"], cues)
        self.assertEqual(openings(rows), [[0.975, 2.025, 4.5], [3.0]])
        self.assertEqual(details["applied"], ["shutters", "louvers"])
        self.assertEqual(sum(p["mesh"] == "r9_shutter" for p in rows), 4)
        self.assertEqual(sum("/louvers/" in p["id"] for p in rows), 2)
        self.assertEqual(narrow.details(rec, rows, cues)[0], rows)
        self.assert_wall(rows)

    def test_small_attic_and_shutters_fit_divided_insert(self):
        for width in (6.5, 8.0):
            rec, raw, obs = fixture(width)
            cues = {"bays": 3, "shutters": True, "attic_pair": True}
            cut, info = narrow.apply(rec, raw, obs, cues)
            floor = storeys.apply(rec, cut, obs)[0]
            aligned, _ = narrow.align(rec, floor, info)
            rows, details = narrow.details(rec, aligned["placements"], cues)
            self.assertEqual(details["applied"], ["shutters", "attic"])
            self.assertEqual(sum(p["mesh"] == "r9_shutter" for p in rows), 10)
            self.assertFalse(any(p["id"].endswith("/roof/0/end/0") for p in rows))
            pair = [p for p in rows if "/attic/front/opening/" in p["id"]]
            self.assertEqual(len(pair), 2)
            self.assertTrue(
                all(
                    stock()[p["mesh"]][..., 1].max() * p["scale"][1] > 0.16
                    for p in pair
                )
            )
            self.assertFalse(
                details["checks"]["issues"] + details["checks"]["warnings"]
            )
            self.assertEqual(narrow.details(rec, rows, cues)[0], rows)
        rec, raw, _ = fixture(rise=1.2)
        rows, info = narrow.details(rec, raw["placements"], {"attic_pair": True})
        self.assertEqual(rows, raw["placements"])
        self.assertIn("attic", info["declined"])

    def test_transom_recuts_above_the_only_door(self):
        rec, raw, _ = fixture(4.3, 2, angle=21.0)
        rows, info = narrow.details(rec, raw["placements"], {"transom": True})
        self.assertEqual(info["applied"], ["transom"])
        self.assert_wall(rows)
        _, wall, door, holes = narrow._front(rows)
        (transom,) = [p for p in holes if p["id"].endswith("/transom")]
        self.assertAlmostEqual(_local(wall, door)[0], _local(wall, transom)[0], 5)
        self.assertGreater(_local(door, transom)[2], 2.34)
        self.assertEqual(info["checks"]["doors"], 1)

    def test_compact_hip_rechecks_both_parent_slopes(self):
        import house_study
        import roof_forms

        original = roof_forms.apply

        def add(record, raw, obs):
            body, info = original(record, raw, obs)
            before = deepcopy((body, info))
            result, report = narrow.compact_hip(record, body, info, obs)
            self.assertEqual((body, info), before)
            if info["dormers"] or not report["dormers"]:
                self.assertEqual(result, body)
            else:
                host, cap = [p for p in result["placements"] if p["mesh"] == "r9_hip"]
                # Measure the rear overhang on the placed geometry, including
                # the lower side plane of the roof at each corner.
                back = 12 * cap["scale"][0]
                z = cap["loc"][2]
                for x in (0, 8 * cap["scale"][1]):
                    p = narrow._at(cap, back, x)
                    u, v, _ = _local(host, {"loc": p})
                    a = u / host["scale"][0]
                    b = v / host["scale"][1]
                    gain = min(a / 3.8, (12 - a) / 3.8, b / 4, (8 - b) / 4, 1)
                    self.assertGreater(
                        host["loc"][2] + 2.45 * host["scale"][2] * gain - z, 0.075
                    )
                self.assertFalse(
                    result["checks"]["issues"] + result["checks"]["warnings"]
                )
                self.assertEqual(info["fit"]["samples"], report["fit"]["samples"])
                self.assertEqual(
                    narrow.compact_hip(record, result, report, obs), (result, report)
                )
            return result, report

        with patch.object(roof_forms, "apply", add):
            for index in (0, 3):
                for width in (5.2, 6.5, 8.0):
                    study = list(house_study.EXAMPLES[index])
                    study[5] = (width, 12.0)
                    trial = house_study.house(*study, nbays=2 if width < 6 else 3)
                    roof = trial["info"]["roof"]
                    self.assertEqual(bool(roof["dormers"]), width >= 6)
                    self.assertEqual("compact" in roof["family"], width == 6.5)
                    if width == 6.5:
                        self.assertEqual(roof["dormers"][0]["lights"], 3)
                        self.assertEqual(roof["dormers"][0]["width_m"], 2.22)


@unittest.skipUnless(
    KIT.is_file()
    and (OUT / "fits.json").is_file()
    and (OUT / "observations.json").is_file()
    and (OUT / "cues.json").is_file(),
    "needs the original pilot intake",
)
class Sample(unittest.TestCase):
    def test_retest_cannot_infer_new_entrances(self):
        cues = load(OUT / "cues.json")["sites"]
        obs = load(OUT / "observations.json")
        fits = load(OUT / "fits.json")
        records = {
            k: fits[k]["record"] for k, ev in cues.items() if ev["kind"] == "house"
        }
        self.assertEqual(len(records), 6)
        with local_tiles(records):
            for key, rec in records.items():
                raw = fits[key]["result"]
                new, info = narrow.apply(rec, raw, obs[key], cues[key]["cues"])
                self.assertFalse(info["moved"])
                self.assertEqual(
                    narrow._front(new["placements"])[2],
                    narrow._front(raw["placements"])[2],
                )
                result, info = narrow.align(
                    rec, storeys.apply(rec, new, obs[key])[0], info
                )
                self.assertFalse(info["declined"])
                self.assertFalse(
                    result["checks"]["issues"] + result["checks"]["warnings"]
                )
                if info["applied"]:
                    a, b = openings(result["placements"])
                    self.assertEqual(a, b)
