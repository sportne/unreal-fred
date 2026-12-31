"""Paired GTX canopy, category and shadow tests. Uses the stock launcher schedule."""

import argparse
import csv
import json
import math
import re
from collections import defaultdict
from statistics import mean

import distance
import measure as m
import renderer
import rhi

PROFILE, EFFECT = "minimal80", "both"
CANOPY = ("control", "sham", "sprite", "directional", "groves", "batched", "cut", "off")
SQUARE = [f"MS0{i}" for i in range(1, 7)] + ["Skyline", "RiverBend", "JQGrove"]
INTERVAL = "r.Shadow.CSMShadowDepthReuse.Interval"
VELOCITY = "r.Velocity.EnableVertexDeformation"
NO_VELOCITY = ("controlNoVel", "shamNoVel", "spriteNoVel", "directionalNoVel")
DEPTH_QUERIES = ("r.VelocityOutputPass", "r.EarlyZPass")
GROVES = ("groves", "batched")
PIXEL = ("control", "roads+terrain", "control60", "roads+terrain60")
PROBES = ("fixed", "moving", "pixel", "glide")


def distance_mode(mode):
    # Explicit long-distance diagnostics can share a bracket with the 250 m control.
    if mode in ("trees1", "trees500", "trees1000"):
        return "trees", int(mode[5:])
    if mode in PIXEL:
        return mode.removesuffix("60"), 250
    return mode, 250


def plans(suite, modes):
    day = rhi.launcher_plans(PROFILE, EFFECT, woodland=False)
    city = day["citya"]
    if suite == "approach":
        return {"approach": {f"run{i:02}": adjust(city["Lafayette"].copy(), mode, inspect=True)
                             for i, mode in enumerate(modes)}}
    if suite in PROBES:
        probes = {}
        for i, mode in enumerate(modes):
            if suite == "glide":
                if mode not in ("control", "trees", "roads+terrain"):
                    raise ValueError("Unexpected Glide probe")
                p = day["first"]["Glide"].copy()
                p["commands"] += f",60:Fred.Distance {mode} 250,116:Fred.Distance.Status,497:Fred.Distance.Status"
                probes[f"run{i:02}"] = p
                continue
            p = dict(city["Square"], **distance.schedule(city, *distance_mode(mode), suite == "moving"))
            if suite == "pixel":
                if mode not in PIXEL:
                    raise ValueError("Use only the Lafayette road and terrain controls")
                # Exact first hold. Keep the status readbacks and reset. Omit the next jump.
                cmds = [s for s in p["commands"].split(",") if int(s.split(":")[0]) < 364]
                if mode.endswith("60"):
                    cmds += ["60:r.ScreenPercentage 60", "69:r.ScreenPercentage"]
                p.update(commands=",".join(cmds), frames=364, score=p["score"][:1])
            elif mode in PIXEL and mode.endswith("60"):
                raise ValueError("Only the pixel diagnostic changes internal resolution")
            probes[f"run{i:02}"] = p
        return {"probe": probes}
    if suite == "day":
        mode, = modes
        for batch in day.values():
            for plan in batch.values():
                adjust(plan, mode)
        return day
    p = city["Square"]
    p["commands"] += f",1304:BugItGo {renderer.RIVER},1624:BugItGo {m.holds.VIEWS['JQGrove']}"
    p["score"] += [[1484, 1604], [1804, 1924]]
    p["frames"] = 1940
    short = {"Lafayette": city["Lafayette"], "Square": p, "WilliamWalk": day["walka"]["WilliamWalk"]}
    mode, = modes
    return {"screen": {name: adjust(plan, mode, inspect=suite == "inspect") for name, plan in short.items()}}


def adjust(plan, mode, *, inspect=False):
    if inspect or mode in NO_VELOCITY:
        plan["commands"] += "".join(f",{tick}:{key}" for tick, key in enumerate(DEPTH_QUERIES, 40))
    if mode in NO_VELOCITY:
        plan["commands"] += f",38:{VELOCITY} 0,69:{VELOCITY}"
        mode = mode.removesuffix("NoVel")
    if mode in CANOPY:
        plan["commands"] += f",60:Fred.Canopy {mode},{plan['frames']-5}:Fred.Canopy.Status"
    elif mode in ("reuse3", "reuse4"):
        plan["commands"] += f",60:{INTERVAL} {mode[-1]},69:{INTERVAL}"
    elif mode != "original":
        raise ValueError(mode)
    return plan


def transfer(label, batches, host, previous, reuse):
    root = m.SCRATCH / label
    options = {} if reuse else dict(prepare=rhi.prepare, bench=root / "bench.ps1")
    m.launch(root, label, host, previous, batches, reuse, **options)


# Mean over all scored samples. Shadow-depth reuse alternates high and low costs,
# so a median alone is unstable. CSV scopes can overlap and need not sum to GPUTime.
EXTRA = ("MotionBlur", "Postprocessing", "ShadowProjection", "RenderDeferredLighting",
         "ReflectionEnvironment", "TranslucentLighting", "SubmitBufferUploads",
         "BuildRenderingCommandsDeferred", "GTAO_HorizonSearchIntegrate", "GTAO_SpatialFilter",
         "GTAO_TemporalFilter", "GTAO_Upsample", "RenderVelocities")


def metrics(rows):
    result = renderer.metrics(rows)
    result["means"] = {}
    for key in ("ms", "gpu", "base", "depth", "shadow", "tsr", *EXTRA):
        values = [r[key] for r in rows if key in r]
        result["means"][key] = dict(samples=len(values), ms=mean(values) if values else None)
    result["zeroShadow"] = sum(r["shadow"] == 0 for r in rows)
    draws = [r["velocityCalls"] for r in rows if "velocityCalls" in r]
    result["velocityCalls"] = dict(samples=len(draws), average=mean(draws) if draws else None,
                                   peak=max(draws, default=None))
    return result


def grove_counts(text, mode, hidden):
    lines = re.findall(r"LogFredCanopy: Display: groves ([^\r\n]+)", text)
    if len(lines) != int(mode in GROVES):
        raise ValueError(f"Unexpected grouping diagnostics: {lines}")
    if not lines:
        return None
    fields = dict(x.split("=", 1) for x in lines[0].split())
    counts = {k: int(fields[k]) for k in ("meters", "overlap_cm", "interior", "pairs", "singles",
                                         "far", "hidden", "created", "batched", "proxy_batches")}
    pairs, proxies = counts["pairs"], counts["proxy_batches"]
    offset, area = float(fields["max_offset_cm"]), float(fields["pair_area_ratio"])
    if (counts["meters"] != 450 or counts["overlap_cm"] != 1200
            or not 0 <= offset <= counts["overlap_cm"] - 100 or not 0 < area < math.inf
            or not 0 < 2*pairs <= counts["interior"] <= 337813
            or 2*pairs + counts["singles"] != 337813 or counts["far"] != 337813 - pairs
            or counts["hidden"] != hidden or counts["batched"] != int(mode == "batched")
            or not 0 < proxies <= hidden or (mode == "groves" and proxies != hidden)
            or not hidden + proxies <= counts["created"] <= 2*hidden + proxies):
        raise ValueError(f"Unexpected grove coverage: {fields}")
    return dict(counts, max_offset_cm=offset, pair_area_ratio=area)


def canopy_evidence(text, mode, frames, *, status_tail=5):
    events = re.findall(r'CSVEvent "CsvExecCommand : (Fred\.Canopy[^"]*)" \[Frame (\d+)\]', text)
    expected = [(f"Fred.Canopy {mode}", "60"), ("Fred.Canopy.Status", str(frames-status_tail))] if mode else []
    checks = re.findall(r"LogFredCanopy: Display: (applied|status) ([^\r\n]+)", text)
    if events != expected or [phase for phase, _ in checks] != (["applied", "status"] if mode else []):
        raise ValueError(f"Missing or unexpected canopy events: {events} {checks}")
    if not mode:
        grove_counts(text, mode, 0)
        return None
    if checks[0][1] != checks[1][1]:
        raise ValueError("Canopy changed during capture")
    fields = dict(x.split("=", 1) for x in checks[0][1].split())
    count, hidden = int(fields["components"]), int(fields["hidden"])
    grouped = mode in GROVES
    setup = float(fields["setupMS"])
    if (fields["mode"] != mode or int(fields["instances"]) != 337813 or count <= 0
            or int(fields["capped"]) != (count if mode == "cut" else 0)
            or (grouped and not 0 < hidden <= count)
            or (not grouped and hidden != (count if mode == "off" else 0))
            or not math.isfinite(setup) or setup < 0):
        raise ValueError(f"Canopy coverage mismatch: {fields}")
    return dict(fields, grove=grove_counts(text, mode, hidden))


def startup_only(text, key, original, override):
    """Verify the extra diagnostic readback, then let the stock checker see the startup value."""
    matches = list(re.finditer(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', text))
    applied = f'CSVEvent "Cmd: {key} {override}" [Frame 60]'
    query = f'CSVEvent "Cmd: {key}" [Frame 69]'
    if ([m[1] for m in matches] != [original, override] or text.count(applied) != 1 or text.count(query) != 1
            or not matches[0].start() < text.index(applied) < text.index(query) < matches[1].start()):
        raise ValueError(f"Unconfirmed {key} diagnostic")
    return text[:matches[1].start()] + text[matches[1].end():]


def verify_mode(log, plan, mode, probe):
    m.check_cascade(log, 0, cells=8)
    text = log.read_text(encoding="utf-8-sig")
    if plan["startup"] not in text:
        raise ValueError("Missing GTX launcher profile")
    if mode in ("reuse3", "reuse4"):
        text = startup_only(text, INTERVAL, "2", mode[-1])
    if mode in PIXEL and mode.endswith("60"):
        text = startup_only(text, "r.ScreenPercentage", "80", "60")
    renderer.check(text, PROFILE, startup=True)
    renderer.check_effects(text, EFFECT)
    if mode in NO_VELOCITY:
        applied = f'CSVEvent "Cmd: {VELOCITY} 0" [Frame 38]'
        query = f'CSVEvent "Cmd: {VELOCITY}" [Frame 69]'
        reads = re.findall(re.escape(VELOCITY) + r' = "([^"]+)"\s+LastSetBy:', text)
        if text.count(applied) != 1 or text.count(query) != 1 or reads not in (["0"], ["false"]):
            raise ValueError(f"Unconfirmed velocity diagnostic: {reads}")
        mode = mode.removesuffix("NoVel")
    elif f'CSVEvent "Cmd: {VELOCITY} ' in text:
        raise ValueError("Unscheduled velocity change")
    result = canopy_evidence(text, mode if mode in CANOPY and not probe else None, plan["frames"])
    if result and DEPTH_QUERIES[0] in plan["commands"]:
        for tick, key in enumerate(DEPTH_QUERIES, 40):
            values = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', text)
            if len(values) != 1 or f'CSVEvent "Cmd: {key}" [Frame {tick}]' not in text:
                raise ValueError(f"Missing {key} query: {values}")
            result[key] = int(values[0])
    if probe:
        return distance.verify_status(text, plan, *distance_mode(mode))
    if "LogFredDistance: Display: probe started" in text:
        raise ValueError("Unexpected simultaneous distance probe")
    return result


def check_idle(row, previous, index, log, flush_ticks):
    # The second Sprite flight went completely idle across both draw samples.
    # Only extend the standard signatures with corroborating GT and CSV evidence.
    if (all(r.get(k) == 0 for r in (previous, row) for k in ("calls", "prim"))
            and all(row.get(k) == 0 for k in m.PASSES)
            and row["ms"] > m.score.LIMIT and previous["gt"] > m.score.LIMIT
            and index in flush_ticks):
        m.validate_flush(index, log)
    else:
        m.validate_stall(row, previous, index, log)


def read_flight(tag, plan, seen, reader):
    # Load a private copy like rhi.reader_for so this opt-in diagnostic never
    # changes the baseline scorer. Capture indices exclude the initial header.
    import importlib.util

    spec = importlib.util.spec_from_file_location("canopy_flight", m.__file__)
    flight = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(flight)
    with (reader.OUT / tag / "Fast.csv").open(encoding="utf-8-sig", newline="") as f:
        ticks = {i for i, row in enumerate(row for row in csv.reader(f) if row)
                 if re.search(r"(?:^|;)FlushAsyncLoading##[0-9]+\.[0-9]+(?:;|$)", row[0])}
    flight.validate_stall = lambda *args: check_idle(*args, ticks)
    return flight.read_flight(tag, plan, seen, reader, True)


def score(label, batches, suite, modes):
    root = m.SCRATCH / label
    manifest, inputs = m.verify(root)
    reader = rhi.reader_for("D3D11", "SM5", PROFILE)
    reader.OUT = root
    reader.COLUMNS.update(prim="RHI/PrimitivesDrawn", velocityCalls="DrawCall/RenderVelocities",
                          **{k: "GPU/" + k for k in EXTRA})
    reader.OPTIONAL |= {"shadow", "velocityCalls", *EXTRA}
    seen, versions, groups, runs = set(), set(), defaultdict(list), {}
    probe = suite in PROBES
    scopes = {}
    for batch, recipes in batches.items():
        tag = label + batch
        if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + manifest:
            raise ValueError("Wrong installed package")
        if json.loads((root / (tag + ".json")).read_bytes()) != recipes:
            raise ValueError("Schedule changed")
        for i, (name, plan) in enumerate(recipes.items()):
            mode = modes[i] if probe or suite == "approach" else modes[0]
            evidence = verify_mode(root / tag / (name + ".log"), plan, mode, probe)
            if evidence and not probe:
                scope = {k: v for k, v in evidence.items() if k != "setupMS"}
                if scopes.setdefault(mode, scope) != scope:
                    raise ValueError(f"Inconsistent canopy counts at {tag}/{name}: {scope} vs {scopes[mode]}")
            stalls = {}
            if name == "Fast":
                m.trunk_counts(root / tag / "Fast.log", override=False, trees=False)
                data, changes, version, stalls = read_flight(tag, plan, seen, reader)
            else:
                data, changes, version = reader.read(tag, name, plan, seen)
            versions.add(version)
            spans = [data[a:b] for a, b in plan["score"]]
            rows = sum(spans, [])
            if any("shadow" not in r or not (0 < r.get("vram", 0) < min(4096, r.get("budget", 0))) for r in rows):
                raise ValueError(f"Incomplete timing or video memory budget exceeded in {tag}/{name}")
            runs[f"{batch}/{name}"] = dict(metrics(rows), stateChanges=changes, stalls=stalls,
                                           mode=mode, evidence=evidence)
            if probe:
                labels = (["Lafayette", "Skyline", "William"] if suite == "fixed" else
                          ["Glide" if suite == "glide" else "Lafayette"])
                for j, (key, section) in enumerate(zip(labels, spans, strict=True)):
                    if suite in ("fixed", "pixel"):
                        distance.verify_hold(section, *evidence[2*j:2*j+2])
                        if mode == "ground":
                            applied = [evidence[2*j]["groups"][k] for k in ("roads", "terrain")]
                            print(key, "roads, terrain (changed, eligible, slots)",
                                  [(g["changed"], g["eligible"], g["slots"]) for g in applied])
                            if not any(g["changed"] and g["slots"] for g in applied):
                                raise ValueError(f"No ground material applied at {key}")
                    groups[f"{i:02}/{mode}/{key}"].extend(section)
                continue
            if suite == "approach":
                groups[f"{i:02}/{mode}/Lafayette"].extend(rows)
                continue
            groups[name].extend(rows)
            if batch not in m.TOURS:
                groups["Core" if suite == "day" else "Screen"].extend(rows)
            if name.endswith("Walk"):
                groups["Walks"].extend(rows)
            if name == "Square" or batch in m.TOURS:
                labels = m.TOURS.get(batch, SQUARE[:7] if suite == "day" else SQUARE)
                for key, section in zip(labels, spans, strict=True):
                    groups[key].extend(section)
                    if key.startswith("MS"):
                        groups["Square6"].extend(section)
    if len(versions) != 1:
        raise ValueError("Mixed engine or driver versions")
    if suite == "day" and (len(groups["Core"]) != 14116 or len(groups["Outside"]) != 2160 or len(seen) != 41):
        raise ValueError("Incomplete day")
    totals = {key: metrics(rows) for key, rows in groups.items()}
    for key, values in totals.items():
        print(key, *(round(values[k], 2) for k in
                     ("n", "fps", "p95", "late70", "gpu", "rt", "depth", "base", "tsr", "calls")))
    coverage = scopes if suite == "approach" else scopes.get(modes[0])
    report = dict(inputs=inputs, version=versions.pop(), suite=suite, modes=modes, captures=len(seen),
                  coverage=coverage, totals=totals, runs=runs)
    (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("suite", choices=("short", "inspect", "day", "approach", *PROBES))
    parser.add_argument("modes", nargs="+")
    parser.add_argument("--host", help="Transfer to the dedicated GTX SSH alias and run")
    parser.add_argument("--previous", help="Verified previous label for replacement or reuse")
    parser.add_argument("--reuse", action="store_true", help="Reuse the installed executable")
    args = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,4}", x) for x in (args.label, args.previous or "none")):
        parser.error("Use short lowercase alphanumeric labels (five characters maximum)")
    if (args.previous and not args.host) or (args.reuse and not args.previous):
        parser.error("Use --previous with --host, and --reuse only with --previous")
    if args.suite in ("day", "short", "inspect") and len(args.modes) != 1:
        parser.error("Use one mode per day or short screen")
    batches = plans(args.suite, args.modes)
    if args.host:
        transfer(args.label, batches, args.host, args.previous, args.reuse)
    score(args.label, batches, args.suite, args.modes)


if __name__ == "__main__":
    main()
