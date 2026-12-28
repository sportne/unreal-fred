"""Independent sections and geometry checks. No geographic cache required."""

import math
import sys
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest import TestCase

sys.path.append(str(Path(__file__).resolve().parents[1]))
from automatic import roofs
from residential.roof_planes import SEAT
from storefronts import form


def surface(kind, axis, box, plate, spec=None, tier="economy"):
    f = form.Assembly({"id": "host", "width": box[2] - box[0]}, {}, tier)
    cfg = {"kind": kind, "axis": axis, "rise": 2.5, **(spec or {})}
    saved = deepcopy(cfg)
    build = roofs.add_hip if kind == "hip" else roofs.add_gambrel
    build(f, "roof", box, plate, cfg)
    assert cfg == saved
    skin = f.items["host/roof/skin"]
    assert skin["solid"] and not f.items["host/roof/fascia"]["solid"]
    return f, f.parts[skin["mesh"]]


def area(poly):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in form.edges(poly)) / 2


class KitRoofs(TestCase):
    def test_hip_pitch_and_full_coverage_including_flush_edges(self):
        # A square ends at a point, a rectangle at a line. Each face must run
        # from its own pair of fascia corners up to that point or line.
        sides = ("front", "right", "rear", "left")
        for w, d in ((5.3, 12.2), (9, 9), (13.5, 7.25)):
            for bits in product((False, True), repeat=4):
                flush = [s for s, active in zip(sides, bits) if active]
                with self.subTest(width=w, depth=d, flush=flush):
                    box = [-2, 3, w - 2, d + 3]
                    f, skin = surface(
                        "hip", "x", box, 5.9, {"overhang": 0.3, "flush": flush}
                    )
                    y, r, b, x = [
                        pos if cut else pos + delta
                        for pos, cut, delta in zip(
                            [3, w - 2, d + 3, -2], bits, [-0.3, 0.3, 0.3, -0.3]
                        )
                    ]
                    run = min(r - x, b - y) / 2
                    self.assertEqual(len(skin), 4)
                    self.assertEqual(len(f.items), 2)  # No gable walls left behind.
                    self.assertAlmostEqual(
                        sum(area(p) for _, p, _ in skin), (r - x) * (b - y)
                    )
                    for _, poly, uv in skin:
                        self.assertGreater(area(poly), 0)
                        self.assertGreater(abs(area(uv)), 0)
                        self.assertEqual(
                            sum(abs(h - 5.9 - SEAT) < 1e-6 for _, _, h in poly), 2
                        )
                        self.assertAlmostEqual(max(p[2] for p in poly), 8.4)
                        for u, v, h in poly:
                            t = min(u - x, r - u, v - y, b - v) / run
                            self.assertAlmostEqual(h, 5.9 + SEAT + t * (2.5 - SEAT))

    def test_broken_pitch_both_orientations_and_finishes(self):
        box = [-1, 2, 8, 13]
        for axis in ("x", "y"):
            spec = {
                "break_run": 1.35,
                "break_rise": 1.76,
                "finishes": {"roof": "slate"},
            }
            models = [
                surface("gambrel", axis, box, 3, spec, tier)
                for tier in ("economy", "detailed")
            ]
            f, skin = models[0]
            self.assertEqual(models[1][1], skin)
            self.assertEqual(models[1][0].design, f.design)
            self.assertEqual(f.items["host/roof/skin"]["overrides"]["iron"], "slate")
            self.assertNotEqual(f.mat["roof"], "slate")
            self.assertTrue(any("/slope" in key for key in f.items))
            self.assertAlmostEqual(sum(area(p) for _, p, _ in skin), 9.46 * 11.46)
            self.assertEqual(len(skin), 4)
            for _, poly, uv in skin:
                self.assertGreater(area(poly), 0)
                self.assertGreater(abs(area(uv)), 0)
                for u, v, h in poly:
                    t = (
                        min(u + 1.23, 8.23 - u)
                        if axis == "y"
                        else min(v - 1.77, 13.23 - v)
                    )
                    run = 4.73 if axis == "y" else 5.73
                    expected = min(
                        SEAT + t * (1.76 - SEAT) / 1.35,
                        2.5 - (run - t) * (2.5 - 1.76) / (run - 1.35),
                    )
                    self.assertAlmostEqual(h, 3 + expected)

    def test_reject_unsupported_or_broken_profiles(self):
        box = [0, 0, 8, 10]
        for change in (
            {"rise": 0},
            {"flush": ["north"]},
            {"loft": [{}]},
            {"axis": "z"},
        ):
            with self.assertRaises(ValueError):
                surface("hip", "x", box, 3, change)
        with self.assertRaises(ValueError):
            surface("gambrel", "x", box, 3, {"break_rise": 3.5})


def cloud(height):
    return {
        "envelope": [[-1, 1], [7, 1], [7, 13], [-1, 13]],
        "roof_points": [
            [u, v, height(u, v)]
            for u in (i + 0.5 for i in range(-1, 7))
            for v in (i + 0.5 for i in range(1, 13))
        ],
    }


class FitRoofs(TestCase):
    def test_forms_and_heights(self):
        for shape, height in {
            "flat": lambda u, v: 6.1,
            "front_gable": lambda u, v: 8.1 - 0.44 * abs(u - 3),
            "side_gable": lambda u, v: 8.1 - 0.32 * abs(v - 7),
            "hip": lambda u, v: 8.1 - 0.44 * max(abs(u - 3), abs(v - 7) - 2),
        }.items():
            with self.subTest(shape=shape):
                site = cloud(height)
                saved = deepcopy(site)
                fit = roofs.fit_roof(site)
                self.assertEqual(site, saved)
                self.assertEqual(fit["roof_form"], shape)
                self.assertEqual(fit["floors"], 2)
                self.assertEqual(fit["ridge_m"], 6.1 if shape == "flat" else 8.1)
                self.assertEqual(fit["evidence"]["median_error_m"], 0)
                self.assertNotIn("ridge_at_m", fit)
                self.assertEqual(
                    fit, roofs.fit_roof(site, {"floors": None, "roof": "unknown"})
                )

    def test_sparse_return_estimates_and_observation_conflict(self):
        site = {"eave": 3.05, "height": 6.9, "floor_count": 1}
        fit = roofs.fit_roof(site, {"roof": "gambrel"}, [0, 0, 12, 9])
        self.assertEqual(
            (fit["floors"], fit["roof_form"], fit["ridge_m"]), (1, "gambrel", 6.9)
        )
        self.assertIn("sparse_returns", fit["evidence"]["flags"])
        self.assertIsNone(fit["evidence"]["median_error_m"])
        site = cloud(lambda u, v: 6.1)
        fit = roofs.fit_roof(site, {"roof": "hip", "floors": 1})
        self.assertEqual(fit["roof_form"], "hip")
        self.assertEqual(fit["floors"], 1)
        self.assertIn("roof_disagreement", fit["evidence"]["flags"])
        self.assertIn("floor_disagreement", fit["evidence"]["flags"])
        with self.assertRaises(ValueError):
            roofs.fit_roof(site, {"floors": True})
        with self.assertRaises(ValueError):
            roofs.fit_roof(site, box=[4, 0, 4, 8])

    def test_supported_offset_and_mixed_returns(self):
        # Displaced ridge, low rear wing, repeated tree returns on one spot.
        site = cloud(
            lambda u, v: 3.17 + 3.6 * min((u + 1.23) / 2.63, (7.23 - u) / 5.83)
        )
        site["roof_points"] += (
            [[0, 14, 2.8]] * 200 + [[3.2, 4, 17.1]] * 200 + [[0, 3, math.nan]]
        )
        fit = roofs.fit_roof(site)
        self.assertEqual(fit["roof_form"], "front_gable")
        self.assertEqual(fit["floors"], 1)
        self.assertEqual(fit["ridge_at_m"], 1.4)
        self.assertAlmostEqual(fit["eave_m"], 3.0, delta=0.05)
        self.assertAlmostEqual(fit["ridge_m"], 6.77, delta=0.05)
        site["roof_points"].reverse()
        self.assertEqual(fit, roofs.fit_roof(site))
