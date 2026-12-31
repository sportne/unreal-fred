"""Compare Development distance probes on warmed, matched Hanover views."""

import argparse
import json
import math
import re

import measure as m

GROUPS = ("buildings", "trees", "roads", "terrain", "fixtures")
STATIC = ("simple", "lowlod", "ground")
DEFAULT = ("control", *GROUPS, "all", "simple", "lowlod", "control")
STOPS = {"Lafayette": 353, "Square": 1124, "William": 353}
OCCLUSION = "r.InstanceCulling.OcclusionCull"
GPU_LOD = "r.InstancedStaticMeshes.GpuLod"


def schedule(city, mode, meters, travel):
    parts = mode.split("+")
    if mode not in ("all", "control", *STATIC) and (
        not set(parts) <= set(GROUPS) or len(parts) != len(set(parts))
    ):
        raise ValueError(f"Invalid probe {mode}")
    activate = f"Fred.Distance {mode} {meters}"
    if travel:
        if mode in STATIC:
            raise ValueError("Material and forced LOD probes require stationary views")
        p = city["Lafayette"].copy()
        p["commands"] += f",60:{activate},215:Fred.Distance.Status,475:Fred.Distance.Status"
        return p
    commands = [s for s in city["Square"]["commands"].split(",") if ":BugItGo " not in s]
    windows = []
    for i, (name, tick) in enumerate(STOPS.items()):
        moves = dict(s.split(":", 1) for s in city[name]["commands"].split(","))
        pose = moves[str(tick)]
        if not pose.startswith("BugItGo "):
            raise ValueError(f"Unexpected {name} pose")
        jump = 44 + 320 * i
        start = jump + 190
        commands.extend([
            f"{jump}:{pose}", f"{jump + 120}:{activate}",
            f"{start - 12}:Fred.Distance.Status", f"{start + 103}:Fred.Distance.Status",
            f"{start + 109}:Fred.Distance off",
        ])
        windows.append([start, start + 100])
    return dict(commands=",".join(commands), frames=1004, diag=False, score=windows)


def verify_status(log, plan, mode, meters):
    cmds = plan["commands"].split(",")
    expected = [s for s in cmds if ":Fred.Distance" in s]
    events = re.findall(
        r'LogCsvProfiler: Display: CSVEvent "CsvExecCommand : (Fred\.Distance[^"]*)" \[Frame (\d+)\]',
        log,
    )
    if [f"{tick}:{cmd}" for cmd, tick in events] != expected:
        raise ValueError(f"Missing or misplaced distance commands {events}")
    lines = re.findall(r"LogFredDistance: Display: ((?:probe mode=|group=)[^\r\n]+)", log)
    allowed = set(GROUPS) if mode == "all" else set(mode.split("+"))
    if mode in STATIC:
        allowed = {"roads", "terrain"} if mode == "ground" else {"buildings"}
    samples = []
    moves = [(int(s.split(":")[0]), list(map(float, s.split()[1:4])))
             for s in cmds if ":BugItGo " in s]
    for cmd in expected:
        if not cmd.endswith(".Status"):
            continue
        tick = int(cmd.split(":")[0])
        if not lines or not lines[0].startswith("probe "):
            raise ValueError("Missing probe header")
        header = dict(item.split("=") for item in lines.pop(0).split()[1:])
        pose = max((t, xyz) for t, xyz in moves if t < tick)[1]
        view = [float(header[a]) for a in "xyz"]
        if not (header["mode"] == mode and float(header["meters"]) == meters
                and header["edge"] == "1" and float(header["scale"]) == 1
                and header["drift"] == header["moved"] == "0" and int(header["levels"]) > 0
                and math.dist(view, [pose[0], pose[1], pose[2] + 64]) < 5):
            raise ValueError(f"Invalid probe at {tick}: {header}")
        groups = {}
        while lines and lines[0].startswith("group="):
            fields = dict(item.split("=") for item in lines.pop(0).split())
            name = fields.pop("group")
            counts = {k: int(v) for k, v in fields.items()}
            if name in groups or min(counts.values()) < 0 or not (
                counts["eligible"] + counts["limited"] <= counts["far"] <= counts["components"]
                and counts["changed"] <= counts["components"]
                and counts["eligibleInstances"] <= counts["instances"]
            ):
                raise ValueError(f"Bad population at {tick}: {name} {counts}")
            material_probe = mode in ("simple", "ground") and name in allowed
            if ((name not in allowed and counts["changed"]) or (not material_probe and counts["slots"])
                    or (material_probe and counts["slots"] < counts["changed"])):
                raise ValueError(f"Unexpected change in {name} at {tick}")
            groups[name] = counts
        if set(groups) != {*GROUPS, "other"}:
            raise ValueError("Incomplete probe populations")
        samples.append(dict(tick=tick, header=header, groups=groups))
    if lines or len(samples) != 2 * len(plan["score"]):
        raise ValueError("Unexpected number of samples")
    return samples


def verify_hold(rows, before, after):
    # Streaming counters can be absent on frames without events.
    if any(row.get(k, 0) for row in rows for k in ("adds", "removes")):
        raise ValueError("Streaming during static hold")
    if (before["header"]["levels"] != after["header"]["levels"]
            or before["groups"] != after["groups"]):
        raise ValueError("Population changed during static hold")


def check_occlusion(log, expected, check_lod=False):
    settings = {OCCLUSION: expected, "r.CullInstances": 1}
    if check_lod:
        settings[GPU_LOD] = 1
    for key, value in settings.items():
        matches = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', log)
        if matches != [str(value)]:
            raise ValueError(f"Unexpected {key}: {matches}")


def analyze(root, tag, plans, modes, meters, travel, occlusion=None):
    expected, inputs = m.verify(root)
    if (root / tag / "verified.txt").read_text(encoding="utf-16").strip() != "Verified " + expected:
        raise ValueError("Wrong installed build")
    if json.loads((root / (tag + ".json")).read_bytes()) != plans:
        raise ValueError("Schedule changed")
    m.score.OUT = root
    m.score.COLUMNS["prim"] = "RHI/PrimitivesDrawn"
    seen, versions, runs = set(), set(), []
    labels = ["Approach"] if travel else ["Lafayette", "Skyline", "William"]
    for mode, (name, plan) in zip(modes, plans.items(), strict=True):
        log = root / tag / (name + ".log")
        m.check_cascade(log, 0, cells=8)
        text = log.read_text(encoding="utf-8-sig")
        if occlusion:
            check_occlusion(text, occlusion[len(runs)])
        elif GPU_LOD in plan["commands"]:
            check_occlusion(text, 0, check_lod=True)
        samples = verify_status(text, plan, mode, meters)
        data, changes, version = m.score.read(tag, name, plan, seen)
        versions.add(version)
        views = {}
        for i, (label, (a, b)) in enumerate(zip(labels, plan["score"], strict=True)):
            views[label] = row = m.summarize(data[a:b])
            pair = samples[2*i:2*i+2]
            if not travel:
                verify_hold(data[a:b], *pair)
            row["noChange"] = mode != "control" and not any(
                stats["changed"] for sample in pair for stats in sample["groups"].values())
            if row["noChange"]:
                print(f"WARNING no changed components for {name} {mode} {label}")
            print(name, mode, label, *(round(row[key], 3) for key in
                  ("fps", "gpu", "rt", "p95", "base", "depth", "shadow", "calls", "primitives")))
        runs.append(dict(mode=mode, views=views, samples=samples, stateChanges=changes))
    if len(versions) != 1:
        raise ValueError("Version changed")
    return dict(inputs=inputs, version=versions.pop(), meters=meters, travel=travel,
                runs=runs, occlusion=occlusion)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--host")
    parser.add_argument("--replace")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--travel", action="store_true")
    parser.add_argument("--meters", type=int, choices=(75, 125, 250), default=250)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--modes", nargs="+", default=DEFAULT)
    variants.add_argument("--occlusion", nargs="+", type=int, choices=(0, 1))
    parser.add_argument("--query-instances", action="store_true")
    args = parser.parse_args()
    if not all(re.fullmatch("[a-z][a-z0-9]{0,15}", x) for x in (args.label, args.replace or "empty")):
        parser.error("Choose short lowercase alphanumeric labels")
    if args.reuse and not args.replace or args.replace and not args.host:
        parser.error("Reuse requires a previous verified run and host")
    city = m.schedules(False, 0, r16="day")["citya"]
    if args.occlusion:
        args.modes = ["control"] * len(args.occlusion)
    plans = {f"run{i:02}": schedule(city, mode, args.meters, args.travel)
             for i, mode in enumerate(args.modes)}
    if args.occlusion:
        if args.query_instances:
            parser.error("Query the default settings separately from the occlusion test")
        for plan, value in zip(plans.values(), args.occlusion, strict=True):
            plan["commands"] += f",10:{OCCLUSION} {value},27:{OCCLUSION},29:r.CullInstances"
    elif args.query_instances:
        for plan in plans.values():
            plan["commands"] += f",27:{OCCLUSION},29:r.CullInstances,30:{GPU_LOD}"
    root = m.SCRATCH / args.label
    if args.host:
        m.launch(root, args.label, args.host, args.replace, {"probe": plans}, args.reuse)
    report = analyze(root, args.label + "probe", plans, args.modes, args.meters, args.travel,
                     args.occlusion)
    (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
