"""Validate matched M7 packaged flights and score the middle 220 commands as in M6."""

import argparse
import csv
import json
import math
import re
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "Saved/regional-rollout/M7"
ROUTES = ("odd", "even", "pad", "sweep", "stream")
FIRST, END = 244, 464  # One-based Unreal commands, exclusive end.
SETTINGS = {
    "platform": "Windows",
    "gpu": "NVIDIA GeForce GTX 1650 SUPER",
    "rhiname": "D3D11",
    "config": "Development",
    "systemresolution.resx": "1920",
    "systemresolution.resy": "1080",
    "vsyncenabled": "0",
}
CVARS = {
    "r.TSR.History.ScreenPercentage": 100,
    "r.ScreenPercentage": 100,
    "r.Shadow.CSM.MaxCascades": 2,
    "r.Shadow.MaxCSMResolution": 1024,
    "r.ShadowQuality": 5,
    "r.AntiAliasingMethod": 4,
    "r.DynamicRes.OperationMode": 0,
    "r.GPUCsvStatsEnabled": 1,
    "r.VSync": 0,
    "t.IdleWhenNotForeground": 0,
    "t.MaxFPS": 0,
    **{
        f"sg.{group}Quality": 3
        for group in (
            "ViewDistance", "AntiAliasing", "Shadow", "GlobalIllumination", "Reflection",
            "PostProcess", "Texture", "Effects", "Foliage", "Shading", "Landscape",
        )
    },
}
TOTALS = {
    "frames",
    "verified_poses",
    "level_adds",
    "log_streaming_changes",
    "scored_streaming_changes",
}


def read_capture(path):
    """UE appends columns during a run. Only the final header lists all counters."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        table = [row for row in csv.reader(stream) if row]
    if len(table) != 489 + 3 or table[-1][:2] != ["[HasHeaderRowAtEnd]", "1"]:
        raise ValueError("expected 489 data frames, two headers and UE metadata")
    first, *rows, header, footer = table
    if first[0] != "EVENTS" or first != header[: len(first)]:
        raise ValueError("inconsistent UE headers")
    if any(not len(first) <= len(row) <= len(header) for row in rows):
        raise ValueError("unexpected frame width")
    meta = {}
    for key, value in zip(footer[::2], footer[1::2]):
        if key == "[commandline]":  # May contain unescaped commas and quotes.
            break
        meta[key.strip("[]")] = value
    for key, expected in SETTINGS.items():
        if meta.get(key) != expected:
            raise ValueError(f"wrong {key} ({meta.get(key)})")
    if meta.get("csvmaxfilebytesreached", "0") != "0":
        raise ValueError("capture truncated")
    return rows, header, meta


def check_log(log, tag, capture_id):
    for event in (
        "Load map complete /Game/World/Regional/L_RegionalStream",
        "-usefixedtimestep -fps=30 -d3d11 -windowed -RenderOffscreen",
        "CsvCategory LevelStreamingDetail enable",
        f"csvprofile STARTFILE={tag},",
        f"Capture started. CSV ID: {capture_id}",
        *(f'{key} = "{value}"' for key, value in CVARS.items()),
    ):
        if event not in log:
            raise ValueError(f"missing log entry {event}")
    error = re.search(
        r"Error:|Fatal error|Ensure condition failed|Failed to load package|"
        r"Missing package|Failed to find package|Failed to compile Material",
        log,
        re.I,
    )
    if error:
        raise ValueError(f"Unreal reported {error.group()}")


def streaming(log):
    """Count world-partition state changes. Do not attribute warm-up to the flight."""
    markers, changes = set(), []
    frame = None
    for match in re.finditer(r"\[Frame (\d+)\]|Streaming performance changed:", log):
        if match[1]:
            frame = int(match[1])
            markers.add(frame)
        else:
            changes.append(frame)
    scored = set(range(FIRST, END))
    complete = scored <= markers and END in markers
    return {
        "log_streaming_changes": len(changes),
        "scored_streaming_changes": sum(f in scored for f in changes) if complete else None,
    }


def check_path(rows, header, path):
    """Check every move including the two discarded ends, plus view stats if present."""
    if len(path) != 240:
        raise ValueError("expected 240 camera poses")
    moves = {44: path[0]}
    moves.update(enumerate(path, FIRST - 10))
    setup = {28: "FOV 78", 33: "Ghost"}
    for frame, row in enumerate(rows, 1):
        commands = re.findall(r"CsvExecCommand : ([^#;]+)", row[0])
        if frame < 28:
            continue  # Earlier commands set and query the CVars verified in check_log.
        expected = setup.get(frame)
        if frame in moves:
            expected = f"BugItGo {moves[frame]}"
        if commands != ([expected] if expected else []):
            raise ValueError(f"camera command mismatch at frame {frame}")
    columns = [f"View/{v}{axis}" for v in ("Pos", "Forward", "Up") for axis in "XYZ"]
    if not any(key in header for key in columns):
        return 0
    indices = [header.index(key) for key in columns]
    for frame, pose in enumerate(path, FIRST - 10):
        x, y, z, pitch, yaw, roll = map(float, pose.split())
        p, a = math.radians(pitch), math.radians(yaw)
        forward = (math.cos(p) * math.cos(a), math.cos(p) * math.sin(a), math.sin(p))
        up = (-math.sin(p) * math.cos(a), -math.sin(p) * math.sin(a), math.cos(p))
        # As in R8i, the recorded view follows its command by one row. Eye is +64 cm.
        v = [float(rows[frame][j]) for j in indices]
        if not (
            math.dist(v[:3], (x, y, z + 64)) < 5
            and math.dist(v[3:6], forward) < 0.001
            and math.dist(v[6:], up) < 0.001
            and roll == 0
        ):
            raise ValueError(f"view mismatch after command {frame}")
    return len(path)


def score(rows, header):
    chunk = rows[FIRST - 1 : END - 1]

    def series(key, optional=False):
        if optional and key not in header:
            return []
        if header.count(key) != 1:
            raise ValueError(f"missing or ambiguous {key}")
        j = header.index(key)
        data = [float(row[j]) for row in chunk if j < len(row) and row[j] != ""]
        if not all(math.isfinite(x) and x >= 0 for x in data):
            raise ValueError(f"invalid {key}")
        if not optional and (len(data) != END - FIRST or min(data) <= 0):
            raise ValueError(f"incomplete {key}")
        return data

    def timing(key):
        values = series(key, optional=True)
        return st.mean(values) if len(values) == len(chunk) and min(values) > 0 else None

    ft = series("FrameTime")
    ram = series("PhysicalUsedMB")  # Windows process working set in MiB.
    vram = [x for x in series("GPUMem/LocalUsedMB", optional=True) if x > 0]
    adds = series("LevelStreamingDetail/AddToWorldLevelCompleteCount", optional=True)
    loading = series("LevelStreaming/NumLevelsLoading", optional=True)
    quantiles = st.quantiles(ft, n=100, method="inclusive")
    return {
        "frames": len(ft),
        "mean_ms": st.mean(ft),
        "median_ms": st.median(ft),
        "p95_ms": quantiles[94],
        "p99_ms": quantiles[98],
        "maximum_ms": max(ft),
        "fps": 1000 / st.mean(ft),
        "over_60_budget": sum(x > 1000 / 60 for x in ft),
        "over_30_budget": sum(x > 1000 / 30 for x in ft),
        "over_16_67_ms": sum(x > 16.67 for x in ft),
        "over_33_3_ms": sum(x > 33.3 for x in ft),
        "gpu_ms": st.mean(series("GPUTime")),
        "game_ms": timing("GameThreadTime"),
        "render_ms": timing("RenderThreadTime"),
        "rhi_ms": timing("RHIThreadTime"),
        "gpu_basepass_ms": timing("GPU/Basepass"),
        "gpu_prepass_ms": timing("GPU/Prepass"),
        "gpu_shadow_ms": timing("GPU/ShadowDepths"),
        "gpu_tsr_ms": timing("GPU/TemporalSuperResolution"),
        "draw_calls": st.mean(series("RHI/DrawCalls")),
        "primitives": st.mean(series("RHI/PrimitivesDrawn")),
        "physical_mb": st.mean(ram),
        "peak_physical_mb": max(ram),
        "peak_gpu_mb": max(vram, default=None),
        "gpu_memory_samples": len(vram),
        "level_adds": sum(adds) if len(adds) == len(chunk) else None,
        "level_add_samples": len(adds),
        "peak_levels_loading": max(loading) if len(loading) == len(chunk) else None,
    }


def summarize(runs):
    """M6 uses medians of run statistics, totals for counts and maxima for peaks."""
    summary = {}
    for key in runs[0]:
        if key in ("run", "capture_id"):
            continue
        values = [r[key] for r in runs]
        if None in values:
            summary[key] = None
        elif key.startswith("over_") or key.endswith("_samples") or key in TOTALS:
            summary[key] = sum(values)
        elif key.startswith("peak_") or key == "maximum_ms":
            summary[key] = max(values)
        else:
            summary[key] = st.median(values)
    summary["fps"] = 1000 / summary["mean_ms"]
    for key in ("mean_ms", "p95_ms", "gpu_ms", "physical_mb", "draw_calls", "primitives"):
        values = [r[key] for r in runs]
        summary[key.removesuffix("_ms") + "_range"] = [min(values), max(values)]
    return summary


def analyze(root, labels):
    paths = json.loads((root / "views.json").read_bytes())["paths"]
    if len(paths) not in (4, 5):
        raise ValueError("expected four camera paths and an optional streaming flight")
    flights = dict(zip(ROUTES[: len(paths)], paths, strict=True))
    report, ids, versions = {}, set(), set()
    for label in labels:
        # R8i has no synthetic pad. The empty control measures only that pad.
        if label == "reference":
            routes = ("odd", "even", "stream")
        elif label == "empty":
            routes = ("pad", "sweep")
        else:
            routes = tuple(flights)
        if "stream" in routes and "stream" not in flights:
            raise ValueError("the reference needs the fifth path for the streaming flight")
        folder = root / (label + "_gtx")
        spans = json.loads((folder / "intervals.json").read_bytes())
        if sorted((s["key"], s["first"], s["end"]) for s in spans) != sorted(
            (k, FIRST, END) for k in routes
        ):
            raise ValueError(f"{folder} scored intervals differ from bench.ps1")
        report[label] = {}
        for route in routes:
            runs = []
            for i in range(1, 4):
                src = folder / f"{route}{i}"
                try:
                    rows, header, meta = read_capture(src.with_suffix(".csv"))
                    log = src.with_suffix(".log").read_text(encoding="utf-8-sig")
                    cid = meta["csvid"]
                    check_log(log, f"{label}_{src.name}", cid)
                    if not cid or cid in ids:
                        raise ValueError("invalid or reused capture ID")
                    ids.add(cid)
                    versions.add((meta["gpudriver"], meta["engineversion"]))
                    if len(versions) != 1:
                        raise ValueError("driver or engine version changed")
                    runs.append(
                        {
                            "run": src.name,
                            "capture_id": cid,
                            "verified_poses": check_path(rows, header, flights[route]),
                            **streaming(log),
                            **score(rows, header),
                        }
                    )
                except (ValueError, IndexError, KeyError) as exc:
                    raise ValueError(f"{src}: {exc}") from exc
            report[label][route] = {"runs": runs, "summary": summarize(runs)}
    return report


def compare(report):
    """Bracket with both Light batches. Range separation is descriptive, not a test."""
    if not {"light", "repeat"} <= report.keys():
        return
    for route in report["light"]:
        light = report["light"][route]["runs"] + report["repeat"][route]["runs"]
        control = summarize(light)
        for label, parent in (
            ("palette", "light"), ("pairs", "palette"), ("lod", "palette")
        ):
            if parent not in report or label not in report:
                continue
            base = control if parent == "light" else report[parent][route]["summary"]
            candidate = report[label][route]["summary"]
            a, b = base["mean_range"], candidate["mean_range"]
            delta = candidate["mean_ms"] - base["mean_ms"]
            spread = max(hi - lo for lo, hi in (a, b, control["mean_range"]))
            candidate["comparison"] = {
                "reference": "light+repeat" if parent == "light" else parent,
                "delta_ms": delta,
                "max_run_spread_ms": spread,
                "beyond_spread": abs(delta) > spread and (a[1] < b[0] or b[1] < a[0]),
            }


def print_table(report):
    """Show each Light batch and their combined baseline beside comparable routes."""
    print(
        "route   label            FPS    mean     p95     p99     max     GPU   "
        "draws  RAM MiB  late  >33.3   frames   run means (ms)"
    )
    for route in ("pad", "sweep", "odd", "even", "stream"):
        blocks = {
            k: data[route]["summary"] for k, data in report.items() if route in data
        }
        if "light" in blocks and "repeat" in blocks:
            blocks["light+repeat"] = summarize(
                report["light"][route]["runs"] + report["repeat"][route]["runs"]
            )
        for label, s in blocks.items():
            low, high = s["mean_range"]
            print(
                f"{route:<7} {label:<12} {s['fps']:7.2f} {s['mean_ms']:7.2f} "
                f"{s['p95_ms']:7.2f} {s['p99_ms']:7.2f} {s['maximum_ms']:7.2f} "
                f"{s['gpu_ms']:7.2f} {s['draw_calls']:7.1f} {s['physical_mb']:8.1f} "
                f"{s['over_60_budget']:5} {s['over_33_3_ms']:6} {s['frames']:8}   "
                f"{low:.2f} - {high:.2f}"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("labels", nargs="+")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    report = analyze(args.root, args.labels)
    compare(report)
    target = args.root / "results.json"
    target.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print_table(report)


if __name__ == "__main__":
    main()
