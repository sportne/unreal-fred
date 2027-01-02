"""Offline R20G timing checks for paced travel. The caller verifies weather samples."""

import itertools
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r185"))
import dx12_score
import features
import metrics
from still import m, rhi


def check_log(case, plan, text, capture_id):
    if any(flag in text.lower() for flag in ("-usefixedtimestep", "-fps=", "-deterministic")):
        raise ValueError("Unexpected fixed-step flag in paced run")
    if "t.MaxFPS 60" not in plan["startup"].split(","):
        raise ValueError("Expected t.MaxFPS 60 at startup")
    if re.findall(r'\bt\.MaxFPS = "([^"]+)"\s+LastSetBy:', text, re.IGNORECASE) != ["60"]:
        raise ValueError("Missing or conflicting 60 FPS limiter readback")
    for event in (
        "Load map complete /Game/World/Regional/L_RegionalStream",
        "-windowed -RenderOffscreen",
        " ".join(case.flags),
        plan["startup"],
        f"Capture started. CSV ID: {capture_id}",
    ):
        if event not in text:
            raise ValueError(f"Missing {event}")
    error = re.search(
        r"Error:|Fatal error|Ensure condition failed|Failed to load package|"
        r"Missing package|Failed to find package|Failed to compile Material|"
        r"Default Material will be used|Could not find package|missing usage flag|"
        r"Can.t find file for package|dependency on package .* which does not exist",
        text,
        re.IGNORECASE,
    )
    if error:
        raise ValueError(f"Unreal error in {case.name}: {error[0]}")
    for key, expected in (rhi.CVARS | {"t.MaxFPS": 60}).items():
        # Startup-only settings emit an assignment without LastSetBy.
        values = re.findall(r"\b" + re.escape(key) + r' = "([^"]+)"', text, re.IGNORECASE)
        if not values or any(float(v) != expected for v in values):
            raise ValueError(f"Expected {key}={expected}, saw {values}")
    status = re.findall(r"LogFredDev: Display: action=status [^\r\n]*", text.partition("GPU Profile for Frame ")[0])
    if not status or "day=40.00 playing=0 weather=130.00 playing=0 trees=1 hidden=0 shadows=1" not in status[-1]:
        raise ValueError("Expected held clear noon before ProfileGPU")


def windows(plan):
    if plan.get("photos") or re.search(r":shot\b", plan["commands"], re.IGNORECASE):
        raise ValueError("Unexpected screenshots in paced timing capture")
    spans = {}
    timeline = {int(t): cmd for t, cmd in (entry.split(":", 1) for entry in plan["commands"].split(","))}
    last = 0
    for window, (a, b) in zip(plan["windows"], plan["score"], strict=True):
        name = window["name"]
        if (
            name == "All"
            or name in spans
            or not 2 <= a < b <= plan["frames"]
            or a < last
            or len(window["poses"]) != b - a
        ):
            raise ValueError(f"Invalid motion window {name} at [{a}, {b})")
        for i, pose in enumerate(window["poses"], a - 1):
            if timeline.get(i) != "BugItGo " + pose:
                raise ValueError(f"Unexpected command at {i} in {name}")
        spans[name] = (a, b)
        last = b
    if not spans:
        raise ValueError("No motion windows")
    profiles = [i for i, cmd in timeline.items() if cmd == "ProfileGPU"]
    if len(profiles) != 1 or not last < profiles[0] < plan["frames"]:
        raise ValueError("Expected one ProfileGPU after motion")
    before = {i: cmd for i, cmd in timeline.items() if last <= i < profiles[0]}
    moves = [i for i, cmd in before.items() if cmd.startswith("BugItGo ")]
    if (
        not moves
        or before[max(moves)] != "BugItGo " + dx12_score.dx12.cameras()["MS01"]
        or not any(i > max(moves) and cmd == "Fred.Dev status" for i, cmd in before.items())
    ):
        raise ValueError("Expected MS01 and held status before ProfileGPU")
    return spans


def camera_rows(rows, plan, text):
    """Validate the short exec names before translating the two legacy checks."""
    # Each script is created once by renderer.ps1 from the hash-checked plan.
    scripts = plan["scripts"]
    macros = {}
    commands = []
    for entry in plan["compact"].split(","):
        match = re.fullmatch(r"(\d+):exec ([a-z0-9]{2})", entry)
        if not match or match[2] not in scripts or int(match[1]) in macros:
            raise ValueError(f"Invalid exec macro {entry}")
        tick, key = int(match[1]), match[2]
        macros[tick] = key
        commands.extend(f"{tick}:{line}" for line in scripts[key])
    if (
        len(macros) != len(scripts)
        or set(macros.values()) != set(scripts)
        or ",".join(commands) != plan["commands"]
    ):
        raise ValueError("Script expansion differs from the motion plan")
    for tick, key in macros.items():
        if not 1 <= tick <= len(rows) or f"CsvExecCommand : exec {key}##" not in rows[tick - 1][0]:
            raise ValueError(f"Missing exec {key} event at tick {tick}")
    # PlayerManagement logging is suppressed here. CsvProfiler echoes the
    # expanded commands using one-based frame numbers. Preserve the CSV itself.
    lens = re.findall(r'LogCsvProfiler: Display: CSVEvent "Cmd: (FOV [^"]+|Ghost)" \[Frame (\d+)\]', text)
    if lens != [("FOV 78", "28"), ("Ghost", "33")]:
        raise ValueError(f"Unexpected FOV/Ghost expansion in log: {lens}")
    translated = rows.copy()
    for tick, action in ((28, "FOV 78"), (33, "Ghost")):
        key = macros.get(tick)
        if scripts.get(key) != [action]:
            raise ValueError(f"Expected {action} at tick {tick}")
        row = translated[tick - 1] = rows[tick - 1].copy()
        row[0] = row[0].replace(f"CsvExecCommand : exec {key}##", f"CsvExecCommand : {action}##")
    return translated


def check_motion(rows, header, plan):
    # R18.5 walk convention: view on row i-1, elapsed time on row i.
    # The legacy 5 cm tolerance can hide a dropped step on William (2.5 cm).
    xyz = [header.index("View/Pos" + axis) for axis in "XYZ"]
    evidence = {}
    for window, (a, b) in zip(plan["windows"], plan["score"], strict=True):
        views = [[float(rows[i][j]) for j in xyz] for i in range(a - 2, b - 1)]
        errors = []
        for i, (pose, view) in enumerate(zip(window["poses"], views[1:], strict=True), a - 1):
            x, y, z, *_ = map(float, pose.split())
            errors.append(math.dist(view, [x, y, z + 64]))
            if not errors[-1] < 0.1:
                raise ValueError(f"{window['name']} camera mismatch at row {i}")
        distance = math.fsum(math.dist(p[:2], q[:2]) for p, q in itertools.pairwise(views)) / 100
        evidence[window["name"]] = {
            "clock": window["clock"],
            "weather": window["weather"],
            "startViewCm": views[0],
            "endViewCm": views[-1],
            "maxErrorCm": max(errors),
            "horizontalM": distance,
            "simulatedMPS": distance * 60 / (b - a),
        }
    return evidence


def summarize(rows):
    # Ordinary limiter jitter can cross the exact 60 Hz budget.
    return dx12_score.summarize(rows) | {"over20": sum(r["ms"] > 20 for r in rows)}


def score(folder: Path, plan: dict):
    """Score elapsed time for every requested frame, retaining all late samples."""
    spans = windows(plan)
    case = features.CASES[plan["case"]]
    if (
        case.name not in ("dx11q", "base", "vsm")
        or plan["flags"] != case.flags
        or (plan["width"], plan["height"]) != (case.width, case.height)
    ):
        raise ValueError("Unexpected renderer plan")
    if (folder / "verified.txt").read_text(encoding="utf-8-sig").strip() != "Verified " + plan["manifest"]:
        raise ValueError("Wrong package receipt")
    log = folder / "city.log"
    text = log.read_text(encoding="utf-8-sig")
    reader = m.capture_reader(True)
    reader.OUT = folder.parent
    reader.SETTINGS.update(
        rhiname="D3D" + case.rhi[-2:],
        rhifeaturelevel=case.sm.upper(),
        shaderplatform="PCD3D_" + case.sm.upper(),
        **{"systemresolution.resx": str(case.width), "systemresolution.resy": str(case.height)},
    )
    reader.OPTIONAL |= m.PASSES | {"calls"}
    reader.check_log = lambda text, _, uid: check_log(case, plan, text, uid)
    camera = {}

    def check_camera(rows, header, schedule):
        m.score.check_camera(camera_rows(rows, schedule, text), header, schedule)
        camera.update(check_motion(rows, header, schedule))

    reader.check_camera = check_camera
    seen = set()
    data, changes, version = reader.read(folder.name, "city", plan, seen)
    m.check_cascade(log, 0, cells=8)
    proof = features.validate(case, text, gpu_log=text)
    hardware, flushes = metrics.evidence(folder / "city.csv", plan, set())
    if "14900KF" not in hardware["cpu"]:
        raise ValueError(f"Wrong reference CPU: {hardware['cpu']}")
    warnings = [
        line
        for line in text.splitlines()
        if re.search(r"virtual\s*shadow|\bVSM\b|shadow.*(?:queue|page)", line, re.IGNORECASE)
        and re.search(r"warn|overflow|exhaust|out of|exceed", line, re.IGNORECASE)
    ]
    groups = {key: list(range(a, b)) for key, (a, b) in spans.items()}
    groups["All"] = [i for indices in groups.values() for i in indices]
    # R18.5 reads AddToWorld completions on the timing row and flushes one
    # row earlier. These are associations, not proof of a loading stall.
    loading = {
        i: {"ms": data[i]["ms"], "flush": i in flushes, "adds": data[i].get("adds")}
        for i in groups["All"]
        if i in flushes or data[i].get("adds", 0)
    }
    results, without_loading, raw_ms = {}, {}, {}
    for key, indices in groups.items():
        results[key] = summarize([data[i] for i in indices])
        clean = [data[i] for i in indices if i not in loading]
        without_loading[key] = summarize(clean) if clean else None
        if key in spans:
            raw_ms[key] = [data[i]["ms"] for i in indices]
            seconds = math.fsum(raw_ms[key]) / 1000
            camera[key]["elapsedSeconds"] = seconds
            camera[key]["elapsedMPS"] = camera[key]["horizontalM"] / seconds
    return {
        "case": case.name,
        "tag": folder.name,
        "manifest": plan["manifest"],
        "version": version,
        "hardware": hardware,
        "capture_id": seen.pop(),
        "proof": proof,
        "launch": metrics.launch_times(log),
        "results": results,
        "without_loading": without_loading,
        "raw_ms": raw_ms,
        "camera": camera,
        "loading": loading,
        "flushes": flushes,
        "streaming_changes": changes,
        "vsm_warnings": warnings,
    }
