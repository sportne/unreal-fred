"""Exercise the packaged flight analyzer with small, synthetic UE CSVs."""

import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import resident, results
else:
    import resident
    import results


HEADER = [
    "EVENTS", "FrameTime", "GPUTime", "RHI/DrawCalls", "RHI/PrimitivesDrawn",
    "PhysicalUsedMB", "GameThreadTime", "RenderThreadTime", "GPUMem/LocalUsedMB",
    "LevelStreamingDetail/AddToWorldLevelCompleteCount",
]
PATHS = [[f"{i * 10} {y} 12 0 90 0" for i in range(240)] for y in range(5)]


def frames(path, ms=12):
    rows = [["", ms, 9, 600, 50000, 2100, 4, 7, 1150, 0] for _ in range(489)]
    rows[27][0] = "CsvExecCommand : FOV 78##1.0"
    rows[32][0] = "CsvExecCommand : Ghost##2.0"
    for frame, pose in [(44, path[0]), *enumerate(path, 234)]:
        rows[frame - 1][0] = f"CsvExecCommand : BugItGo {pose}##1.0;Other##2.0"
    return rows


def batch(root, label, ms, paths=PATHS):
    folder = root / (label + "_gtx")
    folder.mkdir()
    routes = results.ROUTES[: len(paths)]
    if label == "reference":
        routes = ("odd", "even", "stream")
        paths = (paths[0], paths[1], paths[4])
    elif label == "empty":
        routes = ("pad", "sweep")
        paths = paths[2:4]
    spans = [dict(key=k, first=244, end=464) for k in routes]
    (folder / "intervals.json").write_text(json.dumps(spans))
    for route, path in zip(routes, paths, strict=True):
        for i in range(1, 4):
            name = f"{route}{i}"
            tag = f"{label}_{name}"
            log = [
                "Load map complete /Game/World/Regional/L_RegionalStream",
                "-usefixedtimestep -fps=30 -d3d11 -windowed -RenderOffscreen",
                f"CsvCategory LevelStreamingDetail enable,csvprofile STARTFILE={tag},",
                f"Capture started. CSV ID: {tag}",
                *(f'{k} = "{v}"' for k, v in results.CVARS.items()),
            ]
            (folder / (name + ".log")).write_text("\n".join(log))
            meta = dict(results.SETTINGS, csvid=tag, engineversion="5.9", gpudriver="test")
            with (folder / (name + ".csv")).open("w", newline="") as out:
                writer = csv.writer(out)
                writer.writerow(HEADER[:-1])
                writer.writerows(frames(path, ms + (i - 2) / 10))
                writer.writerow(HEADER)
                writer.writerow(["[HasHeaderRowAtEnd]", "1", *(
                    item for k, v in meta.items() for item in (f"[{k}]", v)
                )])
    return folder


class ResultsTest(unittest.TestCase):
    def test_m6_boundaries_and_deadlines(self):
        rows = frames(PATHS[0])
        for i in (242, 463):
            rows[i][1] = 99
        rows[243][1], rows[244][1] = 16.669, 16.67
        rows[461][1], rows[462][1] = 33.3, 33.31
        rows[462][5], rows[462][9] = 2150, 2
        s = results.score(rows, HEADER)
        self.assertEqual(s["frames"], 220)
        self.assertEqual(s["median_ms"], 12)
        self.assertEqual(s["maximum_ms"], 33.31)
        self.assertEqual(s["over_60_budget"], 4)
        self.assertEqual(s["over_30_budget"], 0)
        self.assertEqual(s["over_16_67_ms"], 2)
        self.assertEqual(s["over_33_3_ms"], 1)
        self.assertEqual(s["peak_physical_mb"], 2150)
        self.assertEqual(s["level_adds"], 2)
        self.assertEqual((s["game_ms"], s["render_ms"]), (4, 7))
        for index in range(220):
            rows[243 + index][1] = index + 1
        self.assertAlmostEqual(results.score(rows, HEADER)["p95_ms"], 209.05)
        self.assertAlmostEqual(results.score(rows, HEADER)["p99_ms"], 217.81)

    def test_unavailable_counters_do_not_look_like_zero_activity(self):
        rows = frames(PATHS[0])
        rows[243] = rows[243][:-1]
        rows[244][8] = 0
        s = results.score(rows, HEADER)
        self.assertIsNone(s["level_adds"])
        self.assertEqual(s["level_add_samples"], 219)
        self.assertEqual(s["gpu_memory_samples"], 219)
        s = results.score(rows, HEADER[:6])
        for key in ("game_ms", "render_ms", "peak_gpu_mb", "level_adds"):
            self.assertIsNone(s[key])
        for invalid in (0, -1, "inf", "NaN", ""):
            rows[243][1] = invalid
            with self.assertRaisesRegex(ValueError, "FrameTime"):
                results.score(rows, HEADER)

    def test_camera_track_looks_one_row_ahead_and_checks_discarded_moves(self):
        path = PATHS[0]
        rows = frames(path)
        self.assertEqual(results.check_path(rows, HEADER, path), 0)
        columns = [f"View/{k}{a}" for k in ("Pos", "Forward", "Up") for a in "XYZ"]
        for index in range(240):
            rows[234 + index].extend([index * 10, 0, 76, 0, 1, 0, 0, 0, 1])
        self.assertEqual(results.check_path(rows, HEADER + columns, path), 240)
        rows[234][-1] = 0
        with self.assertRaisesRegex(ValueError, "view mismatch"):
            results.check_path(rows, HEADER + columns, path)
        rows[135][0] = "CsvExecCommand : GetAll StaticMeshComponent StaticMesh##0"
        with self.assertRaisesRegex(ValueError, "command mismatch at frame 136"):
            results.check_path(rows, HEADER, path)
        rows[135][0] = ""
        rows[473 - 1][0] = ""
        with self.assertRaisesRegex(ValueError, "command mismatch"):
            results.check_path(rows, HEADER, path)

    def test_log_changes_separate_warmup_scored_and_unverified(self):
        change = "Streaming performance changed: Good -> Slow"
        log = "\n".join(
            f"[Frame {i}]\n" + (change if i in (243, 244, 463, 464) else "")
            for i in range(234, 474)
        )
        self.assertEqual(
            results.streaming(log),
            {"log_streaming_changes": 4, "scored_streaming_changes": 2},
        )
        missing = log.replace("[Frame 400]", "")
        self.assertIsNone(results.streaming(missing)["scored_streaming_changes"])

    def test_four_route_pilot_uses_same_slices(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = PATHS[:4]
            (root / "views.json").write_text(json.dumps({"paths": paths}))
            batch(root, "light", 12, paths)
            report = results.analyze(root, ["light"])
            self.assertEqual(tuple(report["light"]), ("odd", "even", "pad", "sweep"))

    def test_cli_compares_with_light_repeat_and_isolates_both_palette_variants(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "views.json").write_text(json.dumps({"paths": PATHS}))
            labels = dict(reference=12, light=12, palette=11.95, pairs=11, lod=13, repeat=12.3, empty=10)
            for label, ms in labels.items():
                batch(root, label, ms)
            with patch.object(sys, "argv", ["results.py", *labels, "--root", temp]):
                with contextlib.redirect_stdout(io.StringIO()) as printed:
                    results.main()
            self.assertEqual(printed.getvalue().count("light+repeat"), 5)
            self.assertEqual(printed.getvalue().count("reference"), 3)
            report = json.loads((root / "results.json").read_bytes())
        self.assertEqual(list(report), list(labels))
        self.assertEqual(tuple(report["reference"]), ("odd", "even", "stream"))
        self.assertEqual(tuple(report["empty"]), ("pad", "sweep"))
        for flight in report["empty"].values():
            self.assertEqual(flight["summary"]["frames"], 660)
        for route in results.ROUTES:
            s = report["light"][route]["summary"]
            self.assertEqual((s["frames"], s["level_add_samples"]), (660, 660))
            self.assertEqual(s["mean_range"], [11.9, 12.1])
            self.assertAlmostEqual(s["fps"], 1000 / 12)
            control = report["palette"][route]["summary"]["comparison"]
            self.assertAlmostEqual(control["delta_ms"], -0.2)
            self.assertFalse(control["beyond_spread"])
            for variant, delta in (("pairs", -0.95), ("lod", 1.05)):
                comparison = report[variant][route]["summary"]["comparison"]
                self.assertEqual(comparison["reference"], "palette")
                self.assertTrue(comparison["beyond_spread"])
                self.assertAlmostEqual(comparison["delta_ms"], delta)

    def test_empty_control_requires_street_houses_and_only_ground_on_pad(self):
        street = [f"SM_{n}_hash" for n in (317, 319, 320, 324)]
        manifest = {
            "profile": "empty", "field": {"count": 0, "items": []},
            "sites": {m: {"mesh": f"/Game/Wolfe6/{m}.{m}"} for m in street},
        }
        with patch.object(Path, "read_bytes", return_value=json.dumps(manifest).encode()), \
                patch.object(resident, "read_snapshots") as snapshots:
            snapshots.return_value = [street, ["SM_Grid_hash"]]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(resident.check("empty"), {"Odd": (4, 0), "Field": (0, 0)})
            for invalid in ([street, []], [[], ["SM_Grid_hash"]],
                            [street, ["SM_Grid_hash", "M7_001_" + street[0]]]):
                snapshots.return_value = invalid
                with self.assertRaises(AssertionError):
                    resident.check("empty")

    def test_bad_intervals_logs_and_reused_runs_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "views.json").write_text(json.dumps({"paths": PATHS}))
            folder = batch(root, "light", 12)
            src = folder / "odd1.log"
            log = src.read_text()
            src.write_text(log.replace('r.ScreenPercentage = "100"', 'r.ScreenPercentage = "80"'))
            with self.assertRaisesRegex(ValueError, "r.ScreenPercentage"):
                results.analyze(root, ["light"])
            src.write_text(log)
            (folder / "odd2.csv").write_bytes((folder / "odd1.csv").read_bytes())
            (folder / "odd2.log").write_text(log.replace("odd1,", "odd2,"))
            with self.assertRaisesRegex(ValueError, "reused capture"):
                results.analyze(root, ["light"])
            (folder / "intervals.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "intervals"):
                results.analyze(root, ["light"])


if __name__ == "__main__":
    unittest.main()
