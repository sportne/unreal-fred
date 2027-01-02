"""Synthetic UE CSV/log pairs. No cook, network, game or editor needed."""

import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

import renderer_score as rs
from test_features import profile


class RendererScoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def capture(self, name="base"):
        case = rs.features.CASES[name]
        poses = [f"{2.5 * i} 0 0 0 0 0" for i in range(4)]
        ms01 = rs.dx12_score.dx12.cameras()["MS01"]
        events = [
            "28:FOV 78",
            "33:Ghost",
            *(f"{44 + i}:BugItGo {p}" for i, p in enumerate(poses)),
            f"50:BugItGo {ms01}",
            "52:Fred.Dev status",
            "55:ProfileGPU",
        ]
        macros = {int(event.split(":")[0]): f"{i:02}" for i, event in enumerate(events)}
        self.plan = {
            "case": name,
            "flags": case.flags,
            "width": 2560,
            "height": 1440,
            "manifest": "A",
            "frames": 60,
            "score": [[46, 49]],
            "commands": ",".join(events),
            "compact": ",".join(f"{tick}:exec {key}" for tick, key in macros.items()),
            "scripts": {key: [event.split(":", 1)[1]] for key, event in zip(macros.values(), events, strict=True)},
            "startup": f"t.MaxFPS 60,csvprofile STARTFILE={self.folder.name},csvprofile FRAMES=60",
            "windows": [{"name": "Walk", "clock": "dusk", "weather": "clear", "poses": poses[1:]}],
        }
        (self.folder / "verified.txt").write_text("Verified A")
        self.log = "\n".join(
            [
                "Load map complete /Game/World/Regional/L_RegionalStream",
                "-windowed -RenderOffscreen",
                " ".join(case.flags),
                self.plan["startup"],
                "Capture started. CSV ID: ABCD",
                'LogCsvProfiler: Display: CSVEvent "Cmd: FOV 78" [Frame 28]',
                'LogCsvProfiler: Display: CSVEvent "Cmd: Ghost" [Frame 33]',
                *(f'{key} = "{value}"' for key, value in (rs.rhi.CVARS | {"t.MaxFPS": 60}).items()),
                't.MaxFPS = "60" LastSetBy: Console',
                f'{rs.m.CASCADE} = "0" LastSetBy: Console',
                f'{rs.m.STREAM} = "8" LastSetBy: Console',
                "LogFredDev: Display: action=status day=40.00 playing=0 weather=130.00 playing=0 trees=1 hidden=0 shadows=1",
                "LogLoad: (Engine Initialization) Total time: 2.33 seconds",
                "LogLoad: Took 1.2 seconds to LoadMap(/Game/World/Regional/L_RegionalStream)",
                "LogRenderer: Warning: Non-Nanite Virtual Shadow Map marking queue overflow",
                profile(case),
            ]
        )
        meta = dict(
            rs.m.score.SETTINGS,
            gpu=rs.m.REFERENCE_GPU,
            cpu="i9-14900KF",
            csvid="ABCD",
            engineversion="5.9.0",
            gpudriver="621.47",
            rhiname="D3D" + case.rhi[-2:],
            rhifeaturelevel=case.sm.upper(),
            shaderplatform="PCD3D_" + case.sm.upper(),
            **{"systemresolution.resx": "2560", "systemresolution.resy": "1440"},
        )
        self.footer = ["[HasHeaderRowAtEnd]", "1", *[v for k, x in meta.items() for v in (f"[{k}]", x)]]
        header = [
            "EVENTS",
            "FrameTime",
            "GPUTime",
            "GameThreadTime",
            "RenderThreadTime",
            "PhysicalUsedMB",
            "GPUMem/LocalUsedMB",
            "GPUMem/LocalBudgetMB",
            rs.m.score.COLUMNS["adds"],
        ]
        self.header = header + ["View/" + kind + axis for kind in ("Pos", "Forward", "Up") for axis in "XYZ"]
        self.rows = []
        for i in range(self.plan["frames"]):
            event = "FlushAsyncLoading##1.2;" if i == 45 else ""
            if i + 1 in macros:
                event += f"CsvExecCommand : exec {macros[i + 1]}##1.3"
            ms = {45: 1000, 46: 80, 47: 5, 48: 20, 49: 500}.get(i, 10)
            x, y, z, _, yaw, _ = map(float, (ms01 if i >= 50 else poses[min(3, max(i - 44, 0))]).split())
            angle = math.radians(yaw)
            self.rows.append(
                [
                    event,
                    ms,
                    3,
                    2,
                    1,
                    5000,
                    4800,
                    0 if i == 46 else 23000,
                    2 if i == 47 else 0,
                    x,
                    y,
                    z + 64,
                    math.cos(angle),
                    math.sin(angle),
                    0,
                    0,
                    0,
                    1,
                ]
            )

    def score(self):
        (self.folder / "city.log").write_text(self.log)
        with (self.folder / "city.csv").open("w", newline="") as stream:
            csv.writer(stream).writerows([self.header, *self.rows, self.header, self.footer])
        return rs.score(self.folder, self.plan)

    def test_active_paths_and_elapsed_alignment(self):
        for name in ("dx11q", "base", "vsm"):
            with self.subTest(case=name):
                self.capture(name)
                report = self.score()
                json.dumps(report, allow_nan=False)
                raw = report["results"]["All"]
                self.assertEqual(raw["frames"], 3)
                self.assertEqual(report["raw_ms"]["Walk"], [80, 5, 20])
                self.assertAlmostEqual(raw["fps"], 3000 / 105)
                self.assertEqual((raw["late"], raw["p95"], raw["adds"], raw["missing"]), (2, 80, 2, 1))
                self.assertEqual(raw["over20"], 1)
                self.assertEqual(report["results"]["Walk"]["over20"], 1)
                self.assertEqual(report["without_loading"]["Walk"]["over20"], 0)
                self.assertEqual(report["flushes"], {46: 80})
                self.assertEqual(report["without_loading"]["All"]["late"], 1)
                self.assertEqual(report["without_loading"]["Walk"]["frames"], 1)
                self.assertEqual(report["camera"]["Walk"]["simulatedMPS"], 1.5)
                self.assertAlmostEqual(report["camera"]["Walk"]["elapsedMPS"], 0.075 / 0.105)
                self.assertEqual(report["camera"]["Walk"]["elapsedSeconds"], 0.105)
                self.assertEqual(len(report["vsm_warnings"]), 1)

    def test_pacing_required(self):
        for flag in ("-UseFixedTimeStep", "-FPS=60", "-deterministic"):
            with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "fixed-step"):
                self.capture()
                self.log += "\n" + flag
                self.score()
        self.capture()
        self.log = self.log.replace('t.MaxFPS = "60" LastSetBy: Console', "")
        with self.assertRaisesRegex(ValueError, "limiter readback"):
            self.score()
        self.capture()
        self.log = self.log.replace('t.MaxFPS = "60"', 't.MaxFPS = "0"')
        with self.assertRaisesRegex(ValueError, "limiter readback"):
            self.score()
        self.capture()
        self.plan["startup"] = self.plan["startup"].replace("t.MaxFPS 60", "t.MaxFPS 0")
        with self.assertRaisesRegex(ValueError, "startup"):
            self.score()
        self.capture()
        self.plan["photos"] = {"MS01": 50}
        with self.assertRaisesRegex(ValueError, "screenshots"):
            self.score()

    def test_dropped_william_step(self):
        self.capture()
        self.rows[46][self.header.index("View/PosX")] = 2.5
        with self.assertRaisesRegex(ValueError, "camera mismatch at row 46"):
            self.score()

    def test_exec_evidence(self):
        self.capture()
        copy = rs.camera_rows(self.rows, self.plan, self.log)
        self.assertIn("FOV 78##", copy[27][0])
        self.assertIn("Ghost##", copy[32][0])
        self.assertIn("exec 00##", self.rows[27][0])
        self.assertIn("exec 01##", self.rows[32][0])
        self.rows[27][0] = "CsvExecCommand : exec 01##1.3"
        with self.assertRaisesRegex(ValueError, "tick 28"):
            rs.camera_rows(self.rows, self.plan, self.log)
        self.capture()
        with self.assertRaisesRegex(ValueError, "expansion in log"):
            rs.camera_rows(self.rows, self.plan, self.log.replace("Frame 33", "Frame 32"))
        self.plan["scripts"]["01"] = ["Fly"]
        with self.assertRaisesRegex(ValueError, "expansion differs"):
            rs.camera_rows(self.rows, self.plan, self.log)
        self.plan["commands"] = self.plan["commands"].replace("Ghost", "Fly")
        with self.assertRaisesRegex(ValueError, "Ghost"):
            rs.camera_rows(self.rows, self.plan, self.log)

    def test_wrong_evidence(self):
        for key in [
            "day=40",
            "-windowed",
            "VirtualShadowMapProjection",
            "wp.Runtime.MaxLoadingStreamingCells",
            "sg.ShadowQuality",
            "CSV ID: ABCD",
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.capture("vsm")
                self.log = self.log.replace(key, "missing")
                self.score()
        self.capture()
        self.plan["manifest"] = "B"
        with self.assertRaisesRegex(ValueError, "package"):
            self.score()
        self.capture()
        self.footer[self.footer.index("i9-14900KF")] = "Other"
        with self.assertRaisesRegex(ValueError, "CPU"):
            self.score()


if __name__ == "__main__":
    unittest.main()
