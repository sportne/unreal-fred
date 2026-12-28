"""Check matched UE CSV flight commands, then report frame time and run-to-run variation."""

import argparse
import csv
import json
import statistics as st
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def measure(folder, route, captures):
    root = folder / route
    log = root.with_suffix(".log").read_text(errors="replace")
    with root.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as stream:
        table = list(csv.DictReader(stream))
    for event in (
        'r.TSR.History.ScreenPercentage = "100"',
        'r.ScreenPercentage = "100"',
        'r.Shadow.CSM.MaxCascades = "2"',
        'r.Shadow.MaxCSMResolution = "1024"',
        'r.AntiAliasingMethod = "4"',
        'r.VSync = "0"',
        't.MaxFPS = "0"',
        'systemresolution.resx="1920"',
        'systemresolution.resy="1080"',
        "NVIDIA GeForce GTX 1650 SUPER",
        "L_RegionalStream",
    ):
        assert event in log, (root, event)
    assert "Fatal error:" not in log and "Error:" not in log, root
    assert len(table) == 491, (
        root
    )  # 489 frames followed by the repeated header and metadata
    key = route[:-1]
    path = captures["paths"][["odd", "even"].index(key)]
    (span,) = [x for x in load(folder / "intervals.json") if x["key"] == key]
    # The CSV stream indexes data rows from zero. Unreal's commands start at frame one.
    start = span["first"] - 1
    end = span["end"] - 1
    for frame, expected in zip(table[start - 10 : end + 10], path, strict=True):
        assert ("CsvExecCommand : BugItGo " + expected + "##") in frame["EVENTS"], (
            root,
            expected,
        )
    chunk = table[start:end]
    assert len(chunk) == 220

    def series(field):
        values = [float(record[field]) for record in chunk]
        assert all(v > 0 for v in values), (field, root)
        return values

    ft = series("FrameTime")
    return {
        "run": route,
        "frames": len(ft),
        "mean_ms": st.mean(ft),
        "median_ms": st.median(ft),
        "p95_ms": st.quantiles(ft, n=100, method="inclusive")[94],
        "maximum_ms": max(ft),
        "over_60_budget": sum(v > 1000 / 60 for v in ft),
        "fps": 1000 / st.mean(ft),
        "gpu_ms": st.mean(series("GPUTime")),
        "draw_calls": st.mean(series("RHI/DrawCalls")),
        "primitives": st.mean(series("RHI/PrimitivesDrawn")),
        "physical_mb": st.mean(series("PhysicalUsedMB")),
    }


def benchmark(root, batch):
    folders = [root / (name + "_gtx") for name in batch.split("+")]
    captures = load(root / "views.json")
    result = {}
    for row in ("odd", "even"):
        runs = [
            measure(d, row + str(i), captures) for d in folders for i in range(1, 4)
        ]
        summary = {k: st.median(t[k] for t in runs) for k in runs[0] if k != "run"}
        summary["mean_range"] = [fn(t["mean_ms"] for t in runs) for fn in (min, max)]
        summary["over_60_budget"] = sum(t["over_60_budget"] for t in runs)
        summary["frames"] = sum(t["frames"] for t in runs)
        summary["maximum_ms"] = max(t["maximum_ms"] for t in runs)
        summary["fps"] = 1000 / summary["mean_ms"]
        print(
            batch,
            row,
            *(
                round(summary[k], 3)
                for k in (
                    "fps",
                    "mean_ms",
                    "p95_ms",
                    "gpu_ms",
                    "draw_calls",
                    "over_60_budget",
                    "maximum_ms",
                )
            ),
            [round(x, 3) for x in summary["mean_range"]],
        )
        result[row] = {"runs": runs, "summary": summary}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batches", nargs="+")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[4] / "Saved/regional-rollout/Wolfe6",
    )
    args = parser.parse_args()
    report = {k: benchmark(args.root, k) for k in args.batches}
    (args.root / "timing.json").write_text(json.dumps(report, indent=2) + "\n")
