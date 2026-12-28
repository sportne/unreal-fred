"""Regression checks for the visible differences between trial variants."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import trial


class Trial(unittest.TestCase):
    def test_unreadable_reference_falls_back_to_unassisted(self):
        rows = [{"ref": "X"}]
        reading = {"confidence": "low", "cues": {"walls": "brick", "bays": 3}}
        self.assertEqual(trial.accepted(rows, {"X": reading})["X"]["cues"], {})
        with self.assertRaisesRegex(ValueError, "One observation"):
            trial.accepted(rows, {})
        reading.update(confidence="high", cues={"floors": True})
        with self.assertRaisesRegex(ValueError, "Invalid cue"):
            trial.accepted(rows, {"X": reading})

    @patch.object(trial.context, "_faces", side_effect=lambda site, key: [key])
    @patch.object(trial.context, "_mesh", side_effect=lambda key: "old-" + key)
    def test_street_piece_and_approach_follow_the_right_version(self, mesh, faces):
        # A windowed front remains visible unless replaced by its own host.
        site = {
            "id": "house", "frame": "fixed", "neighbors": [],
            "auxiliary": [
                {"id": "porch", "has_owner": True, "footprint": [(0, -1), (1, -1), (1, 0)]},
                {"id": "steps", "has_owner": False, "footprint": [(2, -1), (3, -1), (3, 0)]},
                {"id": "shed", "has_owner": True, "footprint": [(0, 7), (1, 7), (1, 8)]},
            ],
        }

        def model(path, porch):
            return {
                "site": dict(site, surround={"paving": [path]}),
                "economy": [], "definitions": {}, "design": {},
                "decisions": {"porch_id": porch},
            }

        data = trial.comparison(site, model("left", "porch"), model("right", None))
        self.assertEqual([p["id"] for p in data["site"]["neighbors"]], ["shed"])
        self.assertEqual(data["site"]["walks_by_model"],
                         {"previous": [], "economy": ["left"], "unassisted": ["right"]})
        self.assertEqual([r["mesh"] for r in data["previous"]], ["old-house", "old-porch"])
        self.assertEqual([r["mesh"] for r in data["unassisted"]], ["old-porch"])
        self.assertEqual(data["economy"], [])
        self.assertEqual(faces.call_count, 2)

    def test_minimum_shell_preserves_hole_and_rejects_missing_link(self):
        def ring(points):
            return [
                [[*a, 0], [*b, 0], [*b, 3]]
                for a, b in zip(points, points[1:] + points[:1])
            ]

        outside = ring([(0, 0), (8, 0), (8, 6), (0, 6)])
        yard = ring([(2, 2), (2, 4), (4, 4), (4, 2)])
        recovered = trial.survey._outline({"seed_triangles": outside + yard})
        self.assertEqual((recovered.area, len(recovered.interiors)), (44, 1))
        with self.assertRaisesRegex(ValueError, "Broken seed"):
            trial.survey._outline({"seed_triangles": outside[:-1] + yard})
