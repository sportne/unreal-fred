"""Opt-in dual-target Development screen. Never writes renderer configuration."""

import argparse
import json
import math
import re
import runpy
from collections import defaultdict
from pathlib import Path

import renderer as screen
import measure as m
from runtime.results import CVARS


TARGETS = {"dx11": ("D3D11", "SM5"), "dx12sm5": ("D3D12", "SM5"),
           "dx12sm6": ("D3D12", "SM6")}


def bench_text():
    """Retain the existing transfer checks, fixed game and noninteractive launch flags."""
    text = m.BENCH.read_text(encoding="ascii")
    old = "'-d3d11','-windowed'"
    param = "[switch] $Reference4090)"
    if text.count(old) != 1 or text.count("    $flags=@(") != 1 or text.count(param) != 1:
        raise ValueError("Review changed Hanover runner")
    text = text.replace(param, "[switch] $Reference4090,[switch] $NativeDay)")
    switch = """    $driver = '-d3d11'
    $feature = '-sm5'
    if ($plan.startup) {
        $exec = "t.IdleWhenNotForeground 0,r.VSync 0,r.GPUCsvStatsEnabled 1,CsvCategory LevelStreamingDetail enable," + $plan.startup + ",csvprofile STARTFILE=$tag,csvprofile FRAMES=$count"
    }
    if ($NativeDay) {
        if ($plan.driver -or $plan.startup -or $plan.paced) {throw 'Unexpected native day profile'}
    } else {
      switch ($plan.driver) {
        'dx11' {}
        'dx12sm5' {$driver='-d3d12'}
        'dx12sm6' {$driver='-d3d12'; $feature='-sm6'}
        default {throw 'Unrecognized explicit renderer'}
      }
    }
"""
    guard = "    if ($plan.diag)"
    if text.count(guard) != 1:
        raise ValueError("Review updated benchmark flags")
    paced = """    if ($NativeDay) {
        $flags = @($flags | Where-Object {$_ -ne '-sm5'})
    }
    if ($plan.paced) {
        if ($name -notin @('Fast','WilliamWalk','TerraceWalk') -or $plan.driver -ne 'dx11' -or $plan.startup -notmatch '(^|,)t\\.MaxFPS 30(,|$)') {
            throw 'Unexpected paced route or rate'
        }
        $flags = @($flags | Where-Object {$_ -notin @('-usefixedtimestep','-fps=30')})
    }
"""
    return text.replace("    $flags=@(", switch + "    $flags=@(").replace(
        old, "$driver,$feature,'-windowed'").replace(guard, paced + guard)


def prepare(root, helper=None):
    if helper:
        runpy.run_path(str(helper))["prepare"](root)
    else:
        m.routes.prepare()
    (root / "bench.ps1").write_text(bench_text(), encoding="ascii")


def reader_for(rhi, feature, startup_profile=None, paced=False, *, reference_4090=False):
    """Load a private scorer with explicit command line and CSV metadata requirements."""
    reader = m.capture_reader(reference_4090)
    reader.SETTINGS = dict(reader.SETTINGS, rhiname=rhi, rhifeaturelevel=feature,
                           shaderplatform="PCD3D_" + feature)
    settings = CVARS.copy()
    if startup_profile:
        settings["r.ScreenPercentage"] = screen.settings(startup_profile)["r.ScreenPercentage"]
    if paced:
        settings["t.MaxFPS"] = 30

    def check_log(text, tag, capture_id):
        if paced and any(flag in text.lower() for flag in ("-usefixedtimestep", "-fps=", "-deterministic")):
            raise ValueError("Unexpected fixed-step flag in real-time diagnostic")
        timing = "" if paced else "-usefixedtimestep -fps=30 "
        for event in (
            "Load map complete /Game/World/Regional/L_RegionalStream",
            f"{timing}-{rhi.lower()} -{feature.lower()} -windowed -RenderOffscreen",
            "CsvCategory LevelStreamingDetail enable",
            f"csvprofile STARTFILE={tag},",
            f"Capture started. CSV ID: {capture_id}",
            *(f'{key} = "{value}"' for key, value in settings.items()),
        ):
            if event not in text:
                raise ValueError(f"Missing log entry {event}")
        if re.search(r"Error:|Fatal error|Ensure condition failed|Failed to load package|"
                     r"Missing package|Failed to find package|Failed to compile Material", text, re.I):
            raise ValueError(f"Unreal error in {tag}")
    reader.check_log = check_log
    return reader


def plans(driver, profiles=("epic",), effects=None):
    if driver not in TARGETS:
        raise ValueError(driver)
    routes = screen.plans(profiles)
    if effects:
        screen.apply_effects(routes, effects)
    for plan in routes.values():
        plan["driver"] = driver
    # Untimed cache warm-up and pass evidence, deliberately excluded from scored CSV rows.
    warm = dict(screen.plans(["epic"])["run00Square"], driver=driver)
    warm["commands"] += (",41:r.RDG.Events 3,42:r.ProfileGPU.TableFormatting 0,"
                         "43:r.ProfileGPU.ShowUI 0,54:r.ProfileGPU.ShowUI,1260:ProfileGPU")
    warm["score"] = []
    return {"warm": warm, **routes}


def extra_commands(profile):
    original = m.schedules(False, 0, r16="day")["citya"]["Lafayette"]["commands"]
    return screen.plans([profile])["run00Lafayette"]["commands"].removeprefix(original)


def range_pair(driver, profile="epic", effects=None):
    flight = m.schedules(False, 0, r16="day")["flight"]["Fast"]
    added = extra_commands(profile)
    if effects:
        added += "," + ",".join(screen.effect_commands(effects))
    base = dict(flight, commands=flight["commands"] + added, driver=driver)
    wide = dict(base, commands=f"9:{m.TRUNK}," + base["commands"])
    return {"wide": {"Fast": wide}, "default": {"Fast": base}}


def launcher_plans(profile, effects, *, woodland=True):
    """Use actual GTX startup assignments. Query after initialization, before the first move."""
    import playtest

    flags = playtest.launch_args(city=True, gtx=True)
    expected = ["-d3d11", "-ResX=1920", "-ResY=1080", "-ForceRes", "-NoVSync", playtest.CITY]
    if any(item not in flags for item in expected):
        raise ValueError("Unexpected launcher flags")
    (exec_cmds,) = [s.removeprefix("-ExecCmds=") for s in flags if str(s).startswith("-ExecCmds=")]
    startup = [c for c in exec_cmds.split(",") if " " in c]
    renderer = screen.settings(profile)
    settings = {k: v for k, v in CVARS.items()
                if k not in ("r.ShadowQuality", "r.VSync", "t.IdleWhenNotForeground", "r.GPUCsvStatsEnabled")}
    settings.update({k: v for k, v in renderer.items() if k != "r.TSR.History.R11G11B10"
                     and (k != "r.TSR.Resurrection" or not v)})
    effect_values = screen.effect_settings(effects) if effects else {}
    settings.update(list(effect_values.items())[:4])
    settings["fred.Woodland"] = 1
    if len(startup) != len(settings) or set(startup) != {f"{k} {v}" for k, v in settings.items()}:
        raise ValueError(f"GTX launcher doesn't match requested {profile}/{effects}: {startup}")
    # Historical canopy and horizon experiments control the trees themselves.
    if not woodland:
        startup.remove("fred.Woodland 1")
    # The startup assignments already log all sg.* values, checked by the inherited reader.
    queries = list(dict.fromkeys([*(k for k in CVARS if not k.startswith("sg.")), *renderer,
                                  *effect_values, m.CASCADE, m.STREAM, screen.distance.OCCLUSION,
                                  "r.CullInstances", screen.distance.GPU_LOD]))
    if woodland:
        queries.append("Fred.Woodland.Status")
    ticks = [x for x in range(2, 44) if x not in (28, 33)]
    reads = [f"{t}:{k}" for t, k in zip(ticks, queries)]
    day = {}
    for batch, routes in m.schedules(False, 0, r16="day").items():
        day[batch] = {}
        for name, plan in routes.items():
            moves = [x for x in plan["commands"].split(",") if int(x.split(":")[0]) >= 28]
            p = dict(plan, driver="dx11", startup=",".join(startup), commands=",".join(reads + moves))
            # The legacy Join route almost fills UE's command line. EXEC is the existing
            # Fast route's temporary, verified text-file mechanism. No camera edits.
            if len(reads) != len(queries) or len(p["startup"]) + len(p["commands"]) > 15400:
                p["macros"] = {**p.get("macros", {}), "90_9999.txt": "\n".join(queries)}
                p["commands"] = ",".join(["35:exec Fast90/90_9999.txt", *moves])
            if len(p["startup"]) + len(p["commands"]) > 15500:
                raise ValueError("GTX launcher exceeds command line budget")
            day[batch][name] = p
    return day


def day_plans(driver, profile, wide, effects=None):
    added = extra_commands(profile)
    prefix = f"9:{m.TRUNK}," if wide else ""
    day = {}
    for batch, routes in m.schedules(False, 0, r16="day").items():
        day[batch] = {}
        for name, plan in routes.items():
            p = dict(plan, driver=driver, commands=prefix + plan["commands"] + added)
            if effects:
                commands = screen.effect_commands(effects)
                if len(p["commands"]) > 14600:
                    # The long legacy Join trajectory approaches the UE command-line limit.
                    # Move settings and queries to the same verified transient EXEC mechanism as Fast.
                    warm = [x.split(":", 1)[1] for x in commands[:4]]
                    queries = [x.split(":", 1)[1] for x in commands[4:]]
                    common = [x for x in added.split(",") if x and int(x.split(":")[0]) >= 34]
                    queries.extend(x.split(":", 1)[1] for x in common)
                    for cmd in common:
                        p["commands"] = p["commands"].replace("," + cmd, "")
                    p["macros"] = {"90_9998.txt": "\n".join(warm), "90_9999.txt": "\n".join(queries)}
                    p["commands"] += ",10:exec Fast90/90_9998.txt,50:exec Fast90/90_9999.txt"
                else:
                    p["commands"] += "," + ",".join(commands)
            day[batch][name] = p
    return day


def check_woodland(text):
    records = re.findall(r"LogFredWoodland: Display: status enabled=(\d+) ok=(\d+)\b", text)
    if records != [("1", "1")]:
        raise ValueError(f"Missing or unhealthy GTX woodland: {records}")


def paced_plan(profile, effects):
    base = launcher_plans(profile, effects)["flight"]["Fast"]
    startup = base["startup"].replace("t.MaxFPS 0", "t.MaxFPS 30")
    if startup == base["startup"]:
        raise ValueError("Unexpected frame limiter")
    return {"paced": {"Fast": dict(base, paced=True, startup=startup, score=base["sections"])}}


def lap_times(data, plan):
    """Report wall-clock speed on both straight legs and tail latency including turns."""
    if (plan["sections"] != [[93, 1721], [1721, 3349]] or plan["n"] != 800 or
            plan["poses"] != [[-960, -1200, 63], [-960, 1200, 63]]):
        raise ValueError("Review new Fast lap shape")
    laps = []
    for a, b in plan["sections"]:
        # Two 800-tick legs covering 2.4 km each, with stationary turns.
        legs = [math.fsum(r["ms"] for r in data[start:start+800]) for start in (a, a+814)]
        elapsed = sum(legs)
        times = screen.metrics(data[a:b])
        laps.append(dict(n=b-a, legMPS=[2400000 / ms for ms in legs],
                         movingMPS=4800000 / elapsed, movingSeconds=elapsed/1000,
                         includingTurnsSeconds=times["elapsedMS"]/1000,
                         p95=times["p95"], worst=times["worst"],
                         tails={k: times[k] for k in ("33ms", "50ms", "100ms")},
                         over50={i: data[i]["ms"] for i in range(a, b) if data[i]["ms"] > 50}))
    return laps


def score_paced(root, label, batches, reader, profile, effects):
    expected, inputs = m.verify(root)
    reader.OUT = root
    reader.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    tag = label + "paced"
    if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
        raise ValueError("Wrong package")
    if json.loads((root / (tag + ".json")).read_bytes()) != batches["paced"]:
        raise ValueError("Schedule changed")
    plan = batches["paced"]["Fast"]
    log = root / tag / "Fast.log"
    text = log.read_text(encoding="utf-8-sig")
    if plan["startup"] not in text or re.findall(r't\.MaxFPS = "([^"]+)"\s+LastSetBy:', text) != ["30"]:
        raise ValueError("Missing launcher profile or limiter")
    screen.check(text, profile, startup=True)
    check_woodland(text)
    if effects:
        screen.check_effects(text, effects)
    m.check_cascade(log, 0, cells=8)
    counts = m.trunk_counts(log, override=False, trees=False)
    data, changes, version, stalls = m.read_flight(tag, plan, set(), reader,
                                                   effects in ("shadows", "both"))
    laps = lap_times(data, plan)
    for lap, (a, b) in zip(laps, plan["sections"], strict=True):
        if max(lap["legMPS"]) > 90:
            raise ValueError(f"Measured flight exceeded 90 m/s on a 2.4 km leg: {lap['legMPS']}")
        lap["stalls"] = {i: value for i, value in stalls.items() if a <= i < b}
        print(lap)
    return dict(inputs=inputs, version=version, profile=profile, effects=effects, paced=True,
                cap=30, populations=counts, changes=changes, laps=laps)


def score_day(root, label, batches, reader, rhi, feature, profile, wide, effects):
    expected, inputs = m.verify(root)
    reader.OUT = root
    reader.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    seen, versions, groups, runs = set(), set(), defaultdict(list), {}
    full = []
    for batch, routes in batches.items():
        tag = label + batch
        if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
            raise ValueError("Wrong package")
        if json.loads((root / (tag + ".json")).read_bytes()) != routes:
            raise ValueError("Schedule changed")
        for name, plan in routes.items():
            log = root / tag / (name + ".log")
            text = log.read_text(encoding="utf-8-sig")
            screen.check(text, profile, rhi, feature, startup="startup" in plan)
            if "startup" in plan and plan["startup"] not in text:
                raise ValueError("Missing launch profile")
            if "startup" in plan:
                check_woodland(text)
            if effects:
                screen.check_effects(text, effects)
            m.check_cascade(log, 0, cells=8)
            if text.count(f'CSVEvent "Cmd: {m.TRUNK}" [Frame 9]') != int(wide):
                raise ValueError(f"Unexpected TrunkGrid setting on {tag}/{name}")
            stalls, counts = {}, None
            if name == "Fast":
                counts = m.trunk_counts(log, override=wide, trees=False)
            if name == "Fast" or reader.SETTINGS.get("gpu") == m.REFERENCE_GPU:
                data, changes, version, stalls = m.read_flight(tag, plan, seen, reader,
                                                               effects in ("shadows", "both"), name=name)
            else:
                if effects in ("shadows", "both"):
                    reader.OPTIONAL = reader.OPTIONAL | {"shadow"}
                data, changes, version = reader.read(tag, name, plan, seen)
            versions.add(version)
            scored = [row for a, b in plan["score"] for row in data[a:b]]
            if any("shadow" not in row for row in scored):
                raise ValueError("Missing shadow sample")
            groups[name].extend(scored)
            runs[f"{batch}/{name}"] = dict(screen.metrics(scored), stateChanges=changes,
                                          populations=counts, stalls=stalls)
            if name == "Fast":
                runs[f"{batch}/{name}"]["laps"] = lap_times(data, plan)
            if batch not in m.TOURS:
                full.extend(data)
                groups["Core"].extend(scored)
            if name.endswith("Walk"):
                groups["Walks"].extend(scored)
            if name in batches["first"]:
                groups["Legacy"].extend(scored)
            if name == "Square" or batch in m.TOURS:
                names = m.TOURS.get(batch, [f"MS0{i}" for i in range(1, 7)] + ["Skyline"])
                for key, (a, b) in zip(names, plan["score"], strict=True):
                    groups[key].extend(data[a:b])
                    if key.startswith("MS"):
                        groups["Square6"].extend(data[a:b])
    if len(versions) != 1 or len(groups["Core"]) != 14116 or len(groups["Outside"]) != 2160:
        raise ValueError("Mixed versions or incomplete suite")
    memory = [row for row in full if row.get("budget", 0) > 0 and row.get("vram", 0) > 0]
    peaks = dict(ram=max(row["ram"] for row in full if "ram" in row),
                 vram=max(row["vram"] for row in memory), budget=min(row["budget"] for row in memory),
                 missing=len(full)-len(memory))
    totals = {name: screen.metrics(rows) for name, rows in groups.items()}
    for key, val in totals.items():
        print(key, *(round(val[k], 3) for k in ("n", "fps", "gt", "rt", "gpu", "p95", "late70")))
    return dict(inputs=inputs, rhi=rhi, feature=feature, version=versions.pop(), profile=profile,
                effects=effects, trunk240=wide, coreIncludingWarmup=peaks, totals=totals, runs=runs)


def score_pair(root, label, batches, reader, rhi, feature, profile, effects):
    expected, inputs = m.verify(root)
    reader.OUT = root
    reader.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    seen, versions, results = set(), set(), {}
    for batch, routes in batches.items():
        tag = label + batch
        if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
            raise ValueError("Wrong package")
        if json.loads((root / (tag + ".json")).read_bytes()) != routes:
            raise ValueError("Schedule changed")
        log = root / tag / "Fast.log"
        text = log.read_text(encoding="utf-8-sig")
        screen.check(text, profile, rhi, feature)
        if effects:
            screen.check_effects(text, effects)
        m.check_cascade(log, 0, cells=8)
        counts = m.trunk_counts(log, override=batch == "wide", trees=False)
        plan = routes["Fast"]
        data, changes, version, stalls = m.read_flight(tag, plan, seen, reader,
                                                       effects in ("shadows", "both"))
        versions.add(version)
        a, b = plan["score"][0]
        results[batch] = dict(screen.metrics(data[a:b]), populations=counts, stalls=stalls,
                              changes=changes, warmPeak=max(row.get("vram", 0) for row in data))
        print(batch, results[batch])
    if len(versions) != 1 or any(results["wide"]["populations"][0][i] <=
                                 results["default"]["populations"][0][i] for i in (0, 2)):
        raise ValueError("Unconfirmed version or population difference")
    return dict(inputs=inputs, version=versions.pop(), rhi=rhi, feature=feature, runs=results,
                profile=profile, effects=effects)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("label")
    parser.add_argument("driver", choices=TARGETS)
    parser.add_argument("--host")
    parser.add_argument("--reference-4090", action="store_true", help="Owner-approved RTX 4090 comparison only")
    parser.add_argument("--replace")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--profile-helper", type=Path, help="Trusted cook verifier exposing prepare(out)")
    parser.add_argument("--range-pair", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--launcher", action="store_true", help="Apply the checked city GTX startup profile")
    parser.add_argument("--paced", action="store_true", help="Separate 30 Hz real-time Fast diagnostic")
    parser.add_argument("--trunk-240", action="store_true")
    parser.add_argument("--profiles", nargs="+", choices=(*screen.PROFILES, *screen.SCALED),
                        default=["epic"])
    parser.add_argument("--effects", nargs="+", choices=screen.EFFECTS)
    args = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,15}", x) for x in (args.label, args.replace or "empty")):
        parser.error("Use short lowercase alphanumeric labels")
    if args.reuse and not args.replace or args.replace and not args.host:
        parser.error("Reuse requires a verified previous label and host")
    root = m.SCRATCH / args.label
    if args.profile_helper and (args.reuse or not args.host):
        parser.error("Use a profile verifier only to transfer a new package")
    if args.range_pair or args.full or args.paced:
        if len(args.profiles) != 1 or len(args.effects or []) > 1:
            parser.error("Choose one profile and at most one effects mode")
    effect = args.effects[0] if args.effects else None
    if args.trunk_240 and not args.full:
        parser.error("Use --trunk-240 only with --full")
    if args.paced and (args.full or args.range_pair or args.driver != "dx11"):
        parser.error("Use --paced with DX11 as a separate run")
    if args.launcher and (not args.full or args.driver != "dx11" or args.trunk_240):
        parser.error("Use --launcher with DX11, --full and the actual production streaming distance")
    if args.reference_4090 and not (args.launcher or args.paced):
        parser.error("--reference-4090 is for matched DX11 --full --launcher and --paced runs")
    if args.effects:
        if len(args.profiles) == 1:
            args.profiles *= len(args.effects)
        if len(args.profiles) != len(args.effects):
            parser.error("Specify one common profile or one per effects mode")
    if args.paced:
        batches = paced_plan(args.profiles[0], effect)
    elif args.full:
        if args.range_pair or len(args.profiles) != 1 or len(args.label) > 5:
            parser.error("Full runs require one profile, no range pair and at most five label characters")
        batches = (launcher_plans(args.profiles[0], effect) if args.launcher else
                   day_plans(args.driver, args.profiles[0], args.trunk_240, effect))
    else:
        batches = (range_pair(args.driver, args.profiles[0], effect) if args.range_pair else
                   {"rhi": plans(args.driver, args.profiles, args.effects)})
    if args.host:
        options = {} if args.reuse else dict(prepare=lambda p: prepare(p, args.profile_helper),
                                             bench=root / "bench.ps1")
        m.launch(root, args.label, args.host, args.replace, batches, args.reuse,
                 reference_4090=args.reference_4090, **options)
    rhi, feature = TARGETS[args.driver]
    tag = args.label + "rhi"
    reader = reader_for(rhi, feature, args.profiles[0] if args.launcher or args.paced else None,
                        args.paced, reference_4090=args.reference_4090)
    if args.paced:
        report = score_paced(root, args.label, batches, reader, args.profiles[0], effect)
        (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")
        return
    if args.range_pair or args.full:
        common = (root, args.label, batches, reader, rhi, feature)
        report = (score_pair(*common, args.profiles[0], effect) if args.range_pair else
                  score_day(*common, args.profiles[0], args.trunk_240, effect))
        report["launcher"] = args.launcher
        (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")
        return
    recipes = batches["rhi"]
    report = screen.analyze(root, tag, recipes, args.profiles, reader=reader, rhi=rhi, feature=feature)
    text = (root / tag / "warm.log").read_text(encoding="utf-8-sig")
    screen.check(text, "epic", rhi, feature)
    if not re.search(r'r\.ProfileGPU\.ShowUI = "(?:0|false)"\s+LastSetBy:', text, re.I):
        raise ValueError("Missing ShowUI confirmation")
    data, _, version = reader.read(tag, "warm", recipes["warm"], set())
    if version != report["version"]:
        raise ValueError("Mixed versions")
    report["warmVRAM"] = max(row.get("vram", 0) for row in data)
    report["evidence"] = [line for line in text.splitlines()
                          if re.search("TSR RejectShading|wave ops|native 16.bit", line, re.I)]
    (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    main()
