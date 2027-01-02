"""Offline checks for the short R20H VSM diagnostic."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import queue_study as q
from test_features import profile


class QueueStudy(unittest.TestCase):
    def test_matched_photos_and_hold(self):
        old = q.features.CASES["vsm"]
        self.assertEqual(old.commands, q.CASES["vsm"].commands)
        self.assertNotIn("batch", q.features.CASES)
        for name, case in q.CASES.items():
            p = q.plan(name, f"fx{name}g", "audit")
            self.assertEqual(p, json.loads(json.dumps(p)))
            self.assertFalse(p["score"] or p["paced"] or p["scripts"])
            self.assertEqual(p["compact"], p["commands"])
            self.assertEqual((p["width"], p["height"]), (2560, 1440))
            self.assertEqual(case.settings, old.settings | q.SETTINGS[name])
            self.assertEqual(p["cameras"], q.CAMERAS)
            self.assertEqual(len(p["photos"]), 8)
            events = dict(item.split(":", 1) for item in p["commands"].split(","))
            self.assertEqual(len(events), len(p["commands"].split(",")))
            self.assertTrue(all(k in events.values() for k in case.queries))
            for key, frame in p["photos"].items():
                self.assertEqual(events[str(frame-183)], "BugItGo " + q.CAMERAS[key])
                self.assertEqual(events[str(frame-1)], "LogLoc")
                self.assertEqual(events[str(frame)], f"shot -nosuffix filename=@OUT@/{key}.png")
            self.assertLess(max(p["photos"].values()), p["rows"])
            self.assertIn(f'r.Shadow.Virtual.AccumulateStats {p["rows"]+1}', p["startup"])
            self.assertLess(p["rows"], int(next(t for t, cmd in events.items() if cmd == "ProfileGPU")))
        with self.assertRaises(ValueError):
            q.plan("vsm", "fxbadg,quit", "audit")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "fxbatchg"
        self.folder.mkdir()
        self.p = q.plan("batch", self.folder.name, "audit")
        (self.folder / "verified.txt").write_text("Verified audit")
        self.log = "\n".join([
            "Load map complete /Game/World/Regional/L_RegionalStream",
            "-usefixedtimestep -fps=60", " ".join(self.p["flags"]), self.p["startup"],
            f'Writing VSM accumulated stats ({self.p["rows"]} frames)',
            profile(q.CASES["batch"]),
        ])

    def capture(self, log, data):
        (self.folder / "city.log").write_text(log)
        (self.folder / "VSMStats.csv").write_text(
            "OVERFLOW_FLAGS,NON_NANITE_INSTANCES_DRAWN\n" + data)
        with patch.object(q.trial, "verify_views") as views:
            result = q.verify(self.folder, self.p)
            views.assert_called_once_with(self.folder, self.p)
            return result

    def test_latched_warning_and_repeated_overflows(self):
        n = self.p["rows"]
        warning = "\nLogRenderer: Warning: [VSM] Non-Nanite Marking Job Queue overflow."
        rows = "0,2\n" * n
        self.assertTrue(self.capture(self.log, rows)["clear"])
        self.assertFalse(self.capture(self.log + warning, rows)["clear"])
        hits = "1,3\n" + "0,2\n" * (n-2) + "1,9\n"
        self.assertEqual(self.capture(self.log + warning, hits),
                         dict(rows=n, first=1, last=n, marking=2, peakDrawn=9, warnings=1, clear=False))
        with self.assertRaisesRegex(ValueError, "Missing VSM marking"):
            self.capture(self.log, hits)

    def test_wrong_run_and_invalid_stats(self):
        n = self.p["rows"]
        for data in ["0,1\n" * (n-1), "0,0\n" * n, "4,1\n" * n, "9,1\n" * n,
                     "0,1\n" * (n-1) + "0\n"]:
            with self.assertRaises(ValueError):
                self.capture(self.log, data)
        with self.assertRaisesRegex(ValueError, "Unreal error"):
            self.capture(self.log + "\nLogRenderer: Warning: [VSM] Page Pool overflow", "0,1\n" * n)
        for failure in ["r.Shadow.Virtual.NonNanite.Batch", "VirtualShadowMapProjection",
                        "Writing VSM accumulated stats"]:
            with self.assertRaises(ValueError):
                self.capture(self.log.replace(failure, "missing"), "0,1\n" * n)


if __name__ == "__main__":
    unittest.main()
