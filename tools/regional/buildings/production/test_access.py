"""Synthetic sidewalk corners, grade breaks and confirmed front steps."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic.test_generator import street
from production import fit
from rehearsal import contacts
from rehearsal.test_export import layers, patch_surface

np = contacts.np


def join(slab, earth):
    pad = dict(toe=[0.58, 1.99], first=0.17, door="entry")
    _, report = contacts.apron(dict(walk=[-1, 0]), pad, (0, 0, 1.16, 2),
                               slab, np.concatenate([slab, earth]))
    return report


class Access(unittest.TestCase):
    def test_sharp_ridge_at_joint(self):
        def fit_ramp(height):
            ramp = patch_surface(-1, 0, 2, 0.06, 0)
            ramp[:, :, 2] = height * ramp[:, :, 1] / 0.06
            earth = np.concatenate([ramp, patch_surface(-1, 0.06, 2, 2, height)])
            return join(patch_surface(-1, -2, 2, 0, 0), earth)

        report = fit_ramp(0.017)
        self.assertEqual(report["first_station_m"], 0.06)
        self.assertEqual(report["probes"], 101 * 201)
        self.assertGreater(report["lift_mm"][0], 0)
        self.assertLess(report["lift_mm"][1], 35)
        with self.assertRaisesRegex(ValueError, "Unwalkable path slope"):
            fit_ramp(0.08)

    def test_slab_corner_outside_and_inside_capsule_lanes(self):
        def corner(x):
            a, b, c = (-1, -2, 0), (2, -2, 0), (2, 0, 0)
            d, e, f = (x + 0.01, 0, 0), (x, 0.5, 0), (-1, 0.5, 0)
            slab = np.array([(a, b, c), (a, c, d), (a, d, e), (a, e, f)])
            return join(slab, patch_surface(-1, -2, 2, 2, 0))

        report = corner(1.08)
        left, right = report["joint"]
        self.assertEqual(report["inset_each_side_mm"], 100)
        self.assertAlmostEqual((left[0] + right[0]) / 2, 0.58)
        self.assertAlmostEqual(right[0] - left[0], 0.96)
        self.assertLess(report["steepest_deg"], 44.765)
        with self.assertRaisesRegex(ValueError, "Unwalkable path slope"):
            corner(0.85)

    def test_only_observed_steps_can_retry_a_short_join_once(self):
        row = dict(id="synthetic", ref="unit", address="Test", auxiliary_ids=[])
        site = dict(street(walk=-1.18), address="Test", walk_material="SiteSlab", front_span=[0, 7.2])
        note = dict(source="Test", terms="test", date="2026-03-26", confidence="high",
                    cues=dict(entry="right", porch="none"), features=dict(steps="right"))
        toes = []

        def bake(original, record, owners, kit, *, assemble):
            self.assertIs(original, site)
            model = assemble(original, record)
            toes.append(model["design"]["landings"][0]["toe"])
            contacts.paving(model, layers(-1.18))
            raise ValueError("Later check still blocks export")

        with (patch.object(fit.residual, "evidence", return_value={}),
              patch.object(fit.wings, "ownership", return_value={"synthetic": "test"}),
              patch.object(fit.geometry, "bake", side_effect=bake) as export):
            held = fit.draft(row, site, dict(note, features={}), {}, {}, Path("unused"))
            self.assertIn("No clear join", held["hold"])
            self.assertEqual(len(toes), 1)
            toes.clear()
            retry = fit.draft(row, site, note, {}, {}, Path("unused"))
            self.assertEqual(retry["hold"], "Later check still blocks export")
            self.assertIn("No clear join", retry["report"]["initial_join_hold"])
            original, revised = toes
            self.assertEqual(original[0], revised[0])
            self.assertGreater(revised[1] - site["walk"][1], 0.1)
            export.reset_mock()
            export.side_effect = contacts.ShortJoin("Still short")
            retry = fit.draft(row, site, note, {}, {}, Path("unused"))
            self.assertEqual((export.call_count, retry["hold"]), (2, "Still short"))
        self.assertNotIn("min_walk_run", site)
