"""Validate the R18.5 schedule, per-frame camera, actual renderer and GPU passes."""

import argparse
import json
import math
import re
from statistics import median
from PIL import Image

import dx12
import features
import metrics
from still import m, rhi


def summarize(rows):
    ms = sorted(r["ms"] for r in rows)
    n = len(rows)
    vram = [r["vram"] for r in rows if r.get("budget", 0) > 0 and r.get("vram", 0) > 0]
    budget = [r["budget"] for r in rows if r.get("budget", 0) > 0]
    scene = [r["scene"] for r in rows if "scene" in r]
    return dict(frames=n, fps=1000*n/math.fsum(ms), mean=math.fsum(ms)/n,
                scene=sum(scene)/n if len(scene) == n else None,
                p95=ms[math.ceil(.95*n)-1], p99=ms[math.ceil(.99*n)-1], worst=max(ms),
                late=sum(t > 1000/60 for t in ms), adds=sum(r["adds"] for r in rows if "adds" in r),
                missing_adds=sum("adds" not in r for r in rows),
                vram=max(vram, default=None), missing=n-len(vram),
                budget_min=min(budget, default=None), budget_max=max(budget, default=None),
                **{key: median(row[key] for row in rows) for key in ("gt", "rt", "gpu")})


def check_run(case, plan, tag, text, capture_id):
    for event in (
        "Load map complete /Game/World/Regional/L_RegionalStream",
        "-usefixedtimestep -fps=30 -windowed -RenderOffscreen",
        " ".join(case.flags), plan["startup"], f"csvprofile STARTFILE={tag},",
        f"Capture started. CSV ID: {capture_id}",
        *(f'{key} = "{value}"' for key, value in rhi.CVARS.items()),
    ):
        if event not in text:
            raise ValueError(f"{tag}: missing {event}")
    error = re.search(r"Error:|Fatal error|Ensure condition failed|Failed to load package|"
                      r"Missing package|Failed to find package|Failed to compile Material|"
                      r"Default Material will be used in game|Could not find package|"
                      r"Can.t find file for package|dependency on package .* which does not exist", text, re.I)
    if error:
        raise ValueError(f"Unreal error in {tag}: {error[0]}")
    status = re.findall(r"LogFredDev: Display: action=status .*", text)
    if len(status) != 2 or any("day=40.00 playing=0 weather=130.00 playing=0 trees=1 hidden=0 shadows=1"
                               not in line for line in status):
        raise ValueError(f"Unconfirmed noon lighting and scene state on {tag}: {status}")


def score(tag, seen):
    if not re.fullmatch("fx[a-z0-9]+", tag):
        raise ValueError("Invalid test label")
    folder = dx12.OUT / tag
    manifest, inputs = m.verify(dx12.OUT)
    plan = json.loads((dx12.OUT / (tag + ".json")).read_bytes())
    case = features.CASES[plan["case"]]
    if (plan != dx12.schedule(case, tag, manifest) or
            (folder / "verified.txt").read_text().strip() != "Verified " + manifest):
        raise ValueError(f"Unexpected schedule or package on {tag}")
    reader = m.capture_reader(True)
    reader.OUT = dx12.OUT
    sm = case.sm.upper()
    reader.SETTINGS.update({"rhiname": "D3D" + case.rhi[-2:], "rhifeaturelevel": sm,
                            "shaderplatform": "PCD3D_" + sm, "systemresolution.resx": str(case.width),
                            "systemresolution.resy": str(case.height)})
    # Pass names vary across SM5/SM6 and VSM. Validate effects with the GPU tree
    # after the timings. Never exclude slow elapsed frames on account of a counter.
    reader.OPTIONAL = reader.OPTIONAL | m.PASSES | {"calls", "scene"}
    reader.COLUMNS["scene"] = "GPU/LumenSceneUpdate"
    reader.check_log = lambda text, _, uid: check_run(case, plan, tag, text, uid)
    rows, _, version = reader.read(tag, "city", plan, seen)
    log = folder / "city.log"
    m.check_cascade(log, 0, cells=8)
    text = log.read_text(encoding="utf-8-sig")
    proof = features.validate(case, text, gpu_log=text)
    hardware, flushes = metrics.evidence(folder / "city.csv", plan, set())
    if "14900KF" not in hardware["cpu"]:
        raise ValueError(f"Wrong reference CPU on {tag}")
    shots = {p.stem for p in folder.glob("*.png")}
    if shots != set(plan["photos"]):
        raise ValueError(f"Incomplete photographs in {tag}: {shots}")
    for key in shots:
        with Image.open(folder / (key + ".png")) as im:
            if im.size != (case.width, case.height):
                raise ValueError(f"Wrong resolution {im.size} on {tag}/{key}")
            im.verify()
    keys = list(dx12.cameras())
    linger = tag == "fx" + case.name + "hold"
    if linger:
        keys = [f"{a}-{b}" for a, b in zip(dx12.HOLD_EDGES, dx12.HOLD_EDGES[1:])]
    groups = {name: rows[a:b] for name, (a, b) in zip(keys, plan["score"], strict=True)}
    groups["All"] = [row for group in groups.values() for row in group]
    if linger:
        first = plan["score"][0][0] - dx12.HOLD_EDGES[0]
        groups["480-2400"] = rows[first+480:first+2400]
    else:
        groups["Square6"] = [row for key, group in groups.items() if key.startswith("MS") for row in group]
    results = {key: summarize(group) for key, group in groups.items()}
    # Keep the full frame report, including late frames. An unsettled camera
    # cannot be used for a steady-state delta, even on the faster system.
    unstable = [key for key, (a, b) in zip(keys, plan["score"], strict=True)
                if results[key]["adds"] or results[key]["missing_adds"] or any(a <= i < b for i in flushes)]
    return dict(case=case.name, tag=tag, version=version, hardware=hardware, package=inputs["package"],
                results=results, proof=proof, flushes=flushes, unstable=unstable, launch=metrics.launch_times(log))


def paired(run, control):
    keys = [key for key in dx12.cameras() if key not in run["unstable"] + control["unstable"]]
    if not keys:
        raise ValueError("No common settled cameras")
    left, right = (r["results"]["All"] for r in (run, control))
    if None in (left["budget_min"], right["budget_min"]):
        return dict(views=0, reason="missing GPU memory budget")
    if max(left["budget_min"], right["budget_min"]) > min(left["budget_max"], right["budget_max"]):
        return dict(views=0, reason="disjoint GPU memory budgets, check other workloads")
    def delta(field):
        return [run["results"][key][field] - control["results"][key][field] for key in keys]
    return dict(views=len(keys), elapsed=sum(delta("mean")) / len(keys),
                gpu=median(delta("gpu")), slower=sum(x > 0 for x in delta("gpu")))


def compare(tags):
    seen, runs = set(), {}
    for tag in tags:
        run = score(tag, seen)
        if runs and any(run[k] != next(iter(runs.values()))[k] for k in ("hardware", "version", "package")):
            raise ValueError(f"Different build, driver or machine in {tag}")
        case = run["case"]
        if tag == "fx" + case + "hold":
            case += "hold"
        if case == "base" and tag == "fxbaseend":
            case = "repeat"
        if case in runs:
            raise ValueError(f"Duplicate {case}")
        runs[case] = run
        s = run["results"]["All"]
        print(f"{tag} {s['fps']:.2f} FPS, p95 {s['p95']:.2f} ms, {s['late']}/{s['frames']} late, "
              f"unsettled {run['unstable']}", flush=True)
    for key, run in runs.items():
        if key.endswith("hold"):
            continue
        control = "base" if key == "repeat" else features.CASES[key].control
        if control in runs:
            run["control"] = control
            run["paired"] = paired(run, runs[control])
            if "reason" in run["paired"]:
                print(key, "excluded from paired deltas:", run["paired"]["reason"])
    if {"base", "dx11q"} <= set(runs):
        runs["base"]["vs_dx11q"] = paired(runs["base"], runs["dx11q"])
    return runs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tags", nargs="+", help="Local captures such as fxdx11 fxbase")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    runs = compare(args.tags)
    if args.save:
        (dx12.OUT / "results.json").write_text(json.dumps(runs, indent=2), encoding="utf-8")
