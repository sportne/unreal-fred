"""Run or rescore a verified native-TSR package on the GTX or approved reference host."""

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REGIONAL = Path(__file__).resolve().parents[2]
BENCH = REGIONAL / "blocks/hanover/gtx/bench.ps1"
sys.path.insert(0, str(REGIONAL / "blocks/expansion/gtx"))
import holds
import routes
import score
import night

SCRATCH = REGIONAL.parents[1] / "Saved/R15/gtx"
REFERENCE_GPU = "NVIDIA GeForce RTX 4090"
FOCUS = {
    "flight": ["Fast"],
    "citya": ["Square", "Lafayette"],
    "cityb": ["Lafayette"],
    "walka": ["TerraceWalk"],
    "walkb": ["TerraceWalk"],
    "repeat": ["Lafayette"],
    "outa": ["Outside"],
    "outb": ["Outside"],
}
TOURS = {"outa": list(holds.VIEWS), "outb": list(reversed(holds.VIEWS))}
CASCADE = "r.Shadow.LODDistanceFactor.CascadeScale"
STREAM = "wp.Runtime.MaxLoadingStreamingCells"
TRUNK = "wp.Runtime.OverrideRuntimeLoadingRange -grid=TrunkGrid -range=24000"
TSR_PROBE = {
    "r.TSR.Resurrection": 0,
    "r.TSR.ReprojectionField": 0,
    "r.TSR.RejectionAntiAliasingQuality": 1,
}


def schedules(focus, cascade=None, probe=False, repeat_flight=False, stream=None, r16=None,
              trunk=False):
    plans = routes.batches()
    for batch, views in TOURS.items():
        plans[batch] = {"Outside": holds.tour(views)}
    if cascade is not None:
        # Several batches share the same plan objects. Add the warm-up commands once.
        extra = (f"8:{CASCADE} 1.0," if cascade else "") + f"25:{CASCADE},"
        if r16:
            extra += f"26:{STREAM},"
        if probe:
            for i, (key, value) in enumerate(TSR_PROBE.items()):
                extra += f"{29+i}:{key} {value},{35+i}:{key},"
        for batch in plans.values():
            for plan in batch.values():
                if CASCADE not in plan["commands"]:
                    plan["commands"] = extra + plan["commands"]
    if repeat_flight:
        extra = (f"10:{STREAM} {stream}," if stream else "") + f"26:{STREAM},"
        if trunk:
            extra = f"9:{TRUNK}," + extra
        plans["flight"]["Fast"]["commands"] = extra + plans["flight"]["Fast"]["commands"]
        return {"flight": plans["flight"]}
    if r16 in ("on", "off"):
        return night.routes(plans, r16)
    if focus:
        return {b: {k: plans[b][k] for k in names} for b, names in FOCUS.items()}
    return plans


def verify(root):
    manifest = (root / "package_files.json").read_bytes()
    inputs = json.loads((root / "inputs.json").read_bytes())
    files = json.loads(manifest)
    content = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    if inputs["package"] != hashlib.sha256(content).hexdigest():
        raise ValueError("Manifest and playtest receipt disagree")
    return hashlib.sha256(manifest).hexdigest().upper(), inputs


def capture_reader(reference_4090):
    """Keep CSV metadata requirements local to this scorer, including offline comparisons."""
    spec = importlib.util.spec_from_file_location("capture_score", score.__file__)
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    if reference_4090:
        reader.SETTINGS = dict(reader.SETTINGS, gpu=REFERENCE_GPU)
    return reader


def check_travel(plans, native_day=False):
    """Only verified real-time 30 Hz routes may move continuously. Offline scoring is separate."""
    import rhi

    launcher = rhi.launcher_plans("minimal80", "both")
    square = launcher["citya"]["Square"]
    native = schedules(False, 0, r16="day")["citya"]["Square"]
    setup = {item.split(":", 1)[1] for base in (square, native)
             for item in base["commands"].split(",") if ":BugItGo " not in item}
    paced = rhi.paced_plan("minimal80", "both")["paced"]
    for name in ("WilliamWalk", "TerraceWalk"):
        walk = launcher["walka"][name]
        paced[name] = dict(walk, paced=True, startup=walk["startup"].replace("t.MaxFPS 0", "t.MaxFPS 30"))
    moving = False
    for recipes in plans.values():
        for name, plan in recipes.items():
            if plan.get("paced"):
                # Check the limiter independently in case the launcher profile changes.
                if native_day or plan != paced.get(name):
                    raise ValueError(f"Unverified paced travel on {name}")
                caps = [c for c in plan.get("startup", "").split(",") if "t.maxfps" in c.lower()]
                later = [plan["commands"], plan.get("timeline", ""), *plan.get("macros", {}).values()]
                if caps != ["t.MaxFPS 30"] or any(
                    "t.maxfps" in c.lower() and not re.fullmatch(r"\d+:t\.MaxFPS", c)
                    for text in later for c in text.split(",")
                ):
                    raise ValueError(f"Require one 30 Hz startup cap and no later assignments on {name}")
                if name == "Fast":
                    previous, tick = None, -1
                    for event in plan["timeline"].split(","):
                        frame, pose = event.split(":BugItGo ")
                        xyz = tuple(map(float, pose.split()[:3]))
                        if int(frame) <= tick or len(xyz) != 3 or not all(map(math.isfinite, xyz)):
                            raise ValueError("Invalid expanded Fast timeline")
                        if previous is not None and math.dist(previous, xyz) > 300:
                            raise ValueError(f"Fast step exceeds 300 cm at frame {frame}")
                        previous, tick = xyz, int(frame)
                moving = True
                continue
            if (set(plan) - square.keys() or plan.get("startup") not in (None, square["startup"])
                    or plan.get("driver", "dx11") != "dx11" or type(plan.get("frames")) is not int):
                raise ValueError(f"Unverified stationary setup on {name}")
            cuts = []
            for item in plan["commands"].split(","):
                tick, _, command = item.partition(":")
                if tick.isdecimal() and command in setup:
                    continue
                if name == "Ambient" and tick.isdecimal() and command in {
                    "Fred.Dev noon", "Fred.Dev clear", "Fred.Dev status", "Fred.Lighting.Status",
                    "Fred.Ambient 0", "Fred.Ambient 1", "Fred.Ambient 2",
                    "Fred.Grade 0", "Fred.Grade 1", "Fred.Grade 2",
                    "Fred.Shade 0", "Fred.Shade 1", "Fred.Shade 2", "Fred.Shade 3",
                    "Fred.Dev clouds", "Fred.Air 0", "Fred.Air 1", "Fred.Air 2",
                    "Fred.Air 3", "Fred.Air 4", "Fred.Air 5",
                    "Fred.Dev night", "Fred.Night 0", "Fred.Night 1", "Fred.Night 2",
                    "Fred.Dev overcast", "Fred.Dev storm", "Fred.Rain dry", "Fred.Rain soaked",
                    "Fred.Lighting.Reach 0", "Fred.Lighting.Reach 1",
                }:
                    if any(a <= int(tick) < b for a, b in plan["score"]):
                        raise ValueError("Lighting command during a scored interval")
                    continue
                if not tick.isdecimal() or not re.fullmatch(r"BugItGo(?: -?\d+(?:\.\d+)?){6}", command):
                    raise ValueError(f"Unverified stationary command on {name}")
                cuts.append(int(tick))
            holds = list(zip(cuts, cuts[1:] + [plan["frames"]]))
            if not holds or any(b - a < 60 for a, b in holds):
                raise ValueError(f"Uncapped travel blocked on {name}. Use isolated holds or verified 30 Hz travel.")
            # Each half-open interval must fit in one hold after the cut and its next tick.
            for a, b in plan.get("score", []):
                if type(a) is not int or type(b) is not int or not any(
                    cut + 2 <= a < b <= end for cut, end in holds
                ):
                    raise ValueError(f"Stationary scoring includes a transition on {name}")
    return rhi.bench_text() if moving else None


def launch(root, prefix, host, previous, plans, reuse, *, prepare=None, bench=BENCH,
           reference_4090=False, native_day=False):
    """Only use the established location. Leave results in place until review."""
    import playtest

    if bench.name != "bench.ps1" or (reuse and (prepare or bench != BENCH)):
        raise ValueError("Unexpected runner or profile")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
        raise ValueError("Use the approved test host SSH alias")
    if root.exists():
        raise FileExistsError(f"Choose a new run label, {root} already exists")
    required_runner = check_travel(plans, native_day)
    runner = SCRATCH / previous / "bench.ps1" if reuse else None
    if required_runner:
        if reuse and (not runner.is_file() or runner.read_text(encoding="ascii") != required_runner):
            raise ValueError("Paced travel requires the verified 30 Hz runner")
        if not reuse and (prepare is None or bench != root / "bench.ps1"):
            raise ValueError("Paced travel requires the RHI installer")
    ssh = ["ssh", "-o", "BatchMode=yes", host]
    remote = host + ":FredPlaytest/"
    scp = ["scp", "-q", "-o", "BatchMode=yes", "-r"]
    identity = subprocess.check_output([*ssh, "hostname"], text=True).strip()
    if identity.upper() != ("JACK-PC-02-2024" if reference_4090 else "JACK-PC-10-2022"):
        raise ValueError("Wrong test host")
    expected = verify(SCRATCH / previous)[0] if previous else "empty"
    tags = ",".join(prefix + batch for batch in plans)
    preflight = Path(__file__).with_name("preflight.ps1").read_text(encoding="ascii")
    machine = " -Reference4090" if reference_4090 else ""
    preflight = preflight.replace("BATCHES", tags).replace("EXPECTED", expected).rstrip() + machine
    if native_day and (not runner or b"$NativeDay" not in runner.read_bytes()):
        raise ValueError("Native day reuse requires a previous launcher run with the combined runner")
    if reuse and (reference_4090 or runner.is_file()):
        preflight += " -RunnerHash " + hashlib.sha256(runner.read_bytes()).hexdigest()
    # PowerShell -Command - reads stdin statement by statement. A single block
    # makes any failure terminal, and a success marker guards truncated input.
    response = subprocess.check_output(
        [*ssh, "powershell -NoProfile -NonInteractive -Command -"],
        input=preflight + "\n\n", text=True,
    )
    if response.strip() != "Ready":
        raise ValueError("Benchmark preflight did not complete")
    root.mkdir(parents=True)
    if reuse:
        # Paired trial on the installed package, even if the local cook has advanced.
        for name in ("inputs.json", "package_files.json"):
            shutil.copyfile(SCRATCH / previous / name, root / name)
        if runner.is_file():
            shutil.copyfile(runner, root / runner.name)
    else:
        routes.OUT = root
        if prepare is None:
            routes.prepare()
        else:
            prepare(root)
        if required_runner and bench.read_text(encoding="ascii") != required_runner:
            raise ValueError("Unexpected paced runner before transfer")
    manifest, inputs = verify(root)
    for batch, recipes in plans.items():
        (root / f"{prefix}{batch}.json").write_text(json.dumps(recipes), encoding="ascii")
    files = [root / f"{prefix}{batch}.json" for batch in plans]
    if reuse:
        subprocess.run([*scp, *files, remote], check=True)
    else:
        with playtest.exclusive():
            if playtest.fingerprint() != inputs["package"]:
                raise ValueError("Playtest changed before transfer")
            package = playtest.stage.LOCAL_PLAYTEST / "Windows"
            subprocess.run([*scp, package, bench, root / "package_files.json", *files, remote], check=True)
    print("Transfer complete", inputs["package"], flush=True)
    for batch in plans:
        tag = prefix + batch
        command = (
            "powershell -NoProfile -NonInteractive -File FredPlaytest/bench.ps1 "
            f"-Batch {tag} -ManifestHash {manifest}{machine}"
        )
        if native_day:
            command += " -NativeDay"
        subprocess.run([*ssh, command], check=True)
        subprocess.run([*scp, remote + tag, root], check=True)


def summarize(rows):
    return dict(score.pool(rows), primitives=statistics.median(r["prim"] for r in rows))


def check_cascade(log, expected, probe=False, cells=None, detect_cells=False):
    text = log.read_text(encoding="utf-8-sig")
    settings = {CASCADE: expected}
    if probe:
        settings.update(TSR_PROBE)
    if cells or detect_cells:
        settings[STREAM] = cells
    for key, value in settings.items():
        queries = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', text)
        if len(queries) != 1 or (value is not None and float(queries[0]) != value):
            raise ValueError(f"Unexpected {key} in {log}: {queries}")
        if key == STREAM:
            return int(queries[0])


PASSES = {"base", "depth", "tsr", "shadow"}


def reference_idle(sample):
    """DX11 reference flushes show zero or 2–6 draws with paired primitives."""
    draws, prim = sample.get("calls"), sample.get("prim")
    return ((draws, prim) == (0, 0) or
            (draws in range(2, 7) and prim in range(4, 21, 2) and 2 * draws <= prim <= 4 * draws))


def validate_reference_event(previous, index, log, events, after_move=False):
    # Fast uses deferred commands. With a direct camera schedule the flush
    # follows this move and the CSV event ends with the next move instead.
    command = (r"CsvExecCommand : (BugItGo [^;#]+)##\d+\.\d+;Cmd: \2"
               if after_move else r"Cmd: (BugItGo [^;#]+)")
    event = re.search(r"(?:^|;)FlushAsyncLoading##(\d+\.\d+);" + command
                      + r"##(\d+\.\d+)(?:;|$)", events)
    frame = index if after_move else index - 1
    if not (event and previous.get("gt", 0) > score.LIMIT
            and (float(event[3]) - float(event[1])) * 1000 > score.LIMIT
            and f'CSVEvent "Cmd: {event[2]}" [Frame {frame}]\n' in log):
        raise ValueError(f"Unconfirmed reference flush at row {index}")
    return event[2] if after_move else None


def validate_stall(row, previous, index, log, *, reference_events=None, after_move=False):
    """Require idle draws, zero passes and a synchronous WP flush."""
    next_move = None
    if reference_events is not None:
        next_move = validate_reference_event(previous, index, log, reference_events, after_move)
        idle = (reference_idle(previous) and reference_idle(row)
                and previous["calls"] + row["calls"] > 0)
    else:
        idle = tuple((r.get("calls"), r.get("prim")) for r in (previous, row)) in (
            ((3, 10), (3, 10)), ((0, 0), (6, 20)), ((6, 20), (3, 10)),
            ((3, 10), (0, 0)), ((0, 0), (3, 10)))
    if not (idle and all(row.get(k) == 0 for k in PASSES) and row["ms"] > score.LIMIT):
        raise ValueError(f"Invalid pass counters at row {index}")
    validate_flush(index, log, deferred=reference_events is not None, next_move=next_move)


def validate_resumed(row, previous, index, log, events, *, reference=False):
    """A streaming flush can finish before draws are counted on the long frame."""
    if reference:
        validate_reference_event(previous, index, log, events)
        idle = reference_idle(previous)
    else:
        idle = (previous.get("calls"), previous.get("prim")) in ((0, 0), (3, 10), (6, 20))
    if not (
        row["ms"] > score.LIMIT and previous["gt"] > score.LIMIT
        and re.search(r"(?:^|;)FlushAsyncLoading##[0-9]+\.[0-9]+(?:;|$)", events)
        and idle
        and all(row.get(k, 0) > 0 for k in PASSES | {"calls", "prim"})
    ):
        raise ValueError(f"Invalid resumed counters at row {index}")
    validate_flush(index, log, deferred=reference)


def validate_flush(index, log, *, deferred=False, next_move=None):
    # UE frame identifier wraps at 1000. Match the full CSV frame too.
    tick = rf"\[\s*{index % 1000}\]"
    start = (
        tick + r"LogWorldPartition: Streaming performance changed: Slow -> Critical\n"
        + r"[^\n]*" + tick + r"LogStreaming: Display: FlushAsyncLoading\(\d+(?:,\d+)*\): "
        + r"\d+ QueuedPackages, \d+ AsyncPackages\n"
    )
    recovery = r"LogWorldPartition: Streaming performance changed: Critical -> Good\n"
    camera = r'LogCsvProfiler: Display: CSVEvent "Cmd: BugItGo [^"\n]+" '
    first = r"[^\n]*" + tick + camera + rf"\[Frame {index - 1}\](?:\n|$)"
    following = rf"[^\n]*\[\s*{(index + 1) % 1000}\]"
    if next_move is not None:
        # Require the full, adjacent camera frames around this same-tick flush.
        sequence = (tick + camera + rf"\[Frame {index - 1}\]\n"
                    + r"[^\n]*" + tick + r"LogCheatManager: BugItGo to: [^\n]+\n"
                    + r"[^\n]*" + start + r"[^\n]*" + tick + recovery)
        for prefix in ("CsvExecCommand : ", "Cmd: "):
            sequence += (following + r'LogCsvProfiler: Display: CSVEvent "'
                         + re.escape(prefix + next_move) + rf'" \[Frame {index}\](?:\n|$)')
        if not re.search(sequence, log):
            raise ValueError(f"Missing post-move streaming flush at row {index}")
        return
    if re.search(start + r"[^\n]*" + tick + recovery + first, log):
        return
    # Recovery may follow the camera update by exactly one tick. Check both
    # full frame numbers and allow only same-tick command echoes in between.
    echo = (r"[^\n]*" + tick + r'(?:LogCheatManager: BugItGo to: [^\n]+|'
            + r'LogCsvProfiler: Display: CSVEvent "Cmd: (?:DEFER )*BugItGo [^"\n]+" '
            + rf"\[Frame {index - 1}\])\n")
    # Some deferred camera echoes cross the tick boundary before recovery.
    # They still belong to the original CSV frame, in the same command queue.
    tail = (r"(?:" + following + r'LogCsvProfiler: Display: CSVEvent "Cmd: (?:DEFER )+BugItGo [^"\n]+" '
            + rf"\[Frame {index - 1}\]\n" + r"){0,7}") if deferred else ""
    later = (start + first + "(?:" + echo + "){0,10}" + tail + following + recovery
             + following + camera + rf"\[Frame {index}\](?:\n|$)")
    if not re.search(later, log):
        raise ValueError(f"Missing matching streaming flush at row {index}")


def read_flight(tag, plan, seen, reader=score, reuse_shadow=False, *, name="Fast"):
    # Defer validation of pass and RHI counters until we can compare zeros
    # across the two adjacent samples against the matching Critical event.
    original = reader.OPTIONAL
    try:
        reader.OPTIONAL = original | PASSES | {"calls", "prim"}
        data, changes, version = reader.read(tag, name, plan, seen)
    finally:
        reader.OPTIONAL = original
    log = (reader.OUT / tag / f"{name}.log").read_text(encoding="utf-8-sig")
    events = {}
    reference = reader.SETTINGS.get("gpu") == REFERENCE_GPU
    if reuse_shadow or reference:
        with (reader.OUT / tag / f"{name}.csv").open(encoding="utf-8-sig", newline="") as f:
            for i, row in enumerate(row for row in csv.reader(f) if row):
                if "FlushAsyncLoading##" in row[0]:
                    events[i] = row[0]  # header at zero, spike follows the event row
    stalls = {}
    for a, b in plan["score"]:
        for i in range(a, b):
            required = PASSES - {"shadow"} if reuse_shadow else PASSES
            if "shadow" not in data[i] or any(data[i].get(k, 0) <= 0 for k in required):
                evidence = dict(reference_events=events.get(i, ""), after_move=name != "Fast") if reference else {}
                validate_stall(data[i], data[i - 1], i, log, **evidence)
                stalls[i] = data[i]["ms"]
            elif name == "Fast" and reuse_shadow and i in events and data[i]["ms"] > score.LIMIT:
                validate_resumed(data[i], data[i - 1], i, log, events[i], reference=reference)
                stalls[i] = data[i]["ms"]
        for i in range(a, b):
            if (i not in stalls and i + 1 not in stalls and
                    any(data[i].get(key, 0) <= 0 for key in ("calls", "prim"))):
                raise ValueError(f"Invalid RHI counters at row {i}")
    return data, changes, version, stalls


def trunk_counts(log, override=True, trees=True):
    event = f'LogCsvProfiler: Display: CSVEvent "CsvExecCommand : {TRUNK}" [Frame 9]'
    text = log.read_text(encoding="utf-8-sig")
    if any(text.count(item) != int(override) for item in (event, event.replace("CsvExecCommand :", "Cmd:"))):
        raise ValueError("Missing TrunkGrid override")
    with log.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as f:
        _, *rows, header, _ = [row for row in csv.reader(f) if row]
    counts = [[int(rows[i][header.index(key)]) for key in
               ("ActorCount/Actor", "LevelStreaming/NumLevelsLoading", "ActorCount/WorldSettings")]
              for i in (80, 90)]
    # Trees baseline at both samples was 1,024 actors, 189 WorldSettings, no pending loads.
    if (counts[0] != counts[1] or counts[0][1] or
            (trees and counts != [[1030, 0, 195], [1030, 0, 195]])):
        raise ValueError(f"Unconfirmed TrunkGrid population at 80 and 90: {counts}")
    return counts


def analyze(root, prefix, focus, cascade=None, probe=False, repeat_flight=False, allow_stalls=False,
            stream=None, r16=None, trunk=False, *, reference_4090=False):
    reader = capture_reader(reference_4090)
    reader.OUT = root
    reader.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    expected, inputs = verify(root)
    groups, runs = defaultdict(list), {}
    seen, versions = set(), set()
    core = []
    limits, lighting = set(), {}
    full = schedules(False, cascade, probe, r16=r16)
    for batch, recipes in schedules(focus, cascade, probe, repeat_flight, stream, r16, trunk).items():
        tag = prefix + batch
        receipt = (root / tag / "verified.txt").read_text(encoding="utf-16")
        if receipt.strip() != "Verified " + expected:
            raise ValueError(f"Wrong build in {tag}")
        stored = json.loads((root / f"{tag}.json").read_bytes())
        if stored != recipes and not (focus and stored == full[batch]):
            raise ValueError(f"Changed schedule in {tag}")
        for name, plan in recipes.items():
            stalls = {}
            if allow_stalls and (name == "Fast" or reference_4090):
                data, changes, version, stalls = read_flight(tag, plan, seen, reader, name=name)
                if stalls:
                    print(tag, name, "included streaming stalls (CSV row, elapsed ms)", stalls)
            elif r16 in ("on", "off"):
                data, changes, version, lighting[name] = night.read(reader, tag, name, plan, seen, r16)
            else:
                data, changes, version = reader.read(tag, name, plan, seen)
            log = root / tag / (name + ".log")
            if cascade is not None:
                limit = check_cascade(log, cascade, probe, stream, repeat_flight or bool(r16))
                if limit is not None:
                    limits.add(limit)
            versions.add(version)
            scored = [row for a, b in plan["score"] for row in data[a:b]]
            groups[name].extend(scored)
            runs[f"{batch}/{name}"] = dict(summarize(scored), stateChanges=changes, stalls=stalls)
            if trunk:
                runs[f"{batch}/{name}"]["trunk240"] = trunk_counts(log)
                if limit != 8:
                    raise ValueError("TrunkGrid diagnostic requires eight loading cells")
            if name in lighting:
                runs[f"{batch}/{name}"]["zeroShadowSamples"] = sum(r["shadow"] == 0 for r in scored)
            if batch not in TOURS:
                core.extend(data)
                groups["Core"].extend(scored)
            if name.endswith("Walk"):
                groups["Walks"].extend(scored)
            if name in full.get("first", {}):
                groups["Legacy"].extend(scored)
            if name == "Square" or batch in TOURS:
                labels = TOURS.get(batch, [f"MS0{i}" for i in range(1, 7)] + ["Skyline"])
                for key, (a, b) in zip(labels, plan["score"], strict=True):
                    groups[key].extend(data[a:b])
                    runs[f"{batch}/{key}"] = summarize(data[a:b])
                    if key.startswith("MS"):
                        groups["Square6"].extend(data[a:b])
    if len(versions) != 1:
        raise ValueError("Mixed engine or driver versions")
    if r16 == "on" and not any(s["active"] for visits in lighting.values() for s in visits):
        raise ValueError("No active pools sampled during night visits")
    if repeat_flight or r16:
        if len(limits) != 1:
            raise ValueError("Inconsistent streaming limit")
        print(STREAM, "verified", next(iter(limits)))
    memory = [r for r in core if min(r.get("budget", 0), r.get("vram", 0)) > 0]
    peaks = dict(
        ram=max(r["ram"] for r in core if "ram" in r),
        vram=max(r["vram"] for r in memory),
        budget=min(r["budget"] for r in memory),
        missing=len(core) - len(memory),
    )
    totals = {k: summarize(v) for k, v in groups.items()}
    result = dict(
        inputs=inputs, version=versions.pop(), captures=len(seen), focus=focus,
        cascadeScale=cascade, coreIncludingWarmup=peaks, totals=totals, runs=runs,
        tsrOverrides=TSR_PROBE if probe else {},
        repeatFlight=repeat_flight, allowStreamingStalls=allow_stalls, streamOverride=stream,
        streamingLimit=next(iter(limits), None), r16=r16, lighting=lighting,
    )
    print("route frames FPS p95 late GPU base depth shadow calls primitives")
    for key, row in totals.items():
        print(key, *(round(row[k], 2) for k in (
            "n", "fps", "p95", "late", "gpu", "base", "depth", "shadow", "calls", "primitives"
        )))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("label", help="Unique lowercase alphanumeric run label")
    parser.add_argument("--focus", action="store_true", help="Nine captures for screening")
    parser.add_argument("--host", help="Launch over SSH. Omit to score local captures.")
    parser.add_argument("--reference-4090", action="store_true", help="Owner-approved RTX 4090 comparison only")
    parser.add_argument("--reuse", action="store_true", help="Reuse a verified launcher install for --r16 day")
    parser.add_argument("--replace", help="Prior run label to verify before replacing its game")
    override = parser.add_mutually_exclusive_group()
    override.add_argument("--cascade", action="store_true", help="Reuse installed game with CascadeScale 1")
    override.add_argument("--probe-tsr", action="store_true", help="Diagnostic only. Reuse installed game with reduced TSR quality")
    override.add_argument("--repeat-flight", action="store_true", help="Repeat Fast alone on the installed game")
    override.add_argument("--r16", choices=("day", "on", "off"),
                          help="Day suite, or matched night visits with lamp pools on or off")
    parser.add_argument("--stream", type=int, choices=(4, 8, 12),
                        help="Set concurrent loading cells on the repeat flight only")
    parser.add_argument("--trunk-240", action="store_true", help="Check 240 m TrunkGrid range on Fast")
    parser.add_argument("--allow-streaming-stalls", action="store_true",
                        help="Include confirmed Critical streaming stalls on Fast or the matched RTX day suite")
    parser.add_argument("--original", action="store_true", help="Read unprefixed Hanover batches")
    args = parser.parse_args()
    labels = (args.label, args.replace or "empty")
    if not all(re.fullmatch(r"[a-z][a-z0-9]{0,15}", k) for k in labels):
        parser.error("Use short lowercase alphanumeric labels.")
    if (args.original and args.host) or (args.replace and not args.host):
        parser.error("--original is for rescoring. --replace requires --host.")
    if args.reuse and (args.r16 != "day" or not args.replace):
        parser.error("--reuse needs --r16 day and --replace with the prior launcher or paced label")
    if args.reference_4090 and (args.r16 != "day" or args.focus):
        parser.error("--reference-4090 is for the matched full --r16 day suite")
    reuse = args.reuse or args.cascade or args.probe_tsr or args.repeat_flight or args.r16 in ("on", "off")
    if (args.repeat_flight or args.r16 in ("on", "off")) and args.focus:
        parser.error("Flight and night schedules already select specific routes.")
    if args.stream and not args.repeat_flight:
        parser.error("--stream is limited to --repeat-flight")
    if args.trunk_240 and (not args.repeat_flight or args.stream):
        parser.error("--trunk-240 requires --repeat-flight without --stream")
    if (reuse and args.host and not args.replace) or ((reuse or args.r16) and args.original):
        parser.error("Overrides require a prefixed run and --replace when launching.")
    folder = SCRATCH / args.label
    prefix = "" if args.original else args.label
    condition = None if args.original else int(args.cascade)
    if args.host:
        plans = schedules(args.focus, condition, args.probe_tsr, args.repeat_flight, args.stream, args.r16,
                          args.trunk_240)
        launch(folder, prefix, args.host, args.replace, plans, reuse,
               reference_4090=args.reference_4090, native_day=args.reuse)
    report = analyze(folder, prefix, args.focus, condition, args.probe_tsr,
                     args.repeat_flight, args.allow_streaming_stalls, args.stream, args.r16, args.trunk_240,
                     reference_4090=args.reference_4090)
    name = "repeat.json" if args.repeat_flight else "focus.json" if args.focus else "report.json"
    (folder / name).write_text(json.dumps(report, indent=2, allow_nan=False))
