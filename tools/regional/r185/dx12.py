"""R18.5 static renderer comparison. Only --host launches the approved 4090."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

import features
from still import NAMES, m, rhi, schedules

HERE = Path(__file__).resolve().parent
OUT = m.REGIONAL.parents[1] / "Saved/R185SM6/Measure"
RUNNER = HERE / "renderer.ps1"
WATER = {"RockRise": "-87800 -175600 -590 -11.2 -17.1 0",
         "PondCross": "-118900 -54460 810 -5.1 -26.3 0"}
HOLD_EDGES = [24, 144, 240, 480, 960, 1440, 1920, 2400]


def cameras():
    result = {}
    native = schedules(True)
    for key in ("citya", "static"):
        plan, = native[key].values()
        poses = [s.split(":BugItGo ")[1] for s in plan["commands"].split(",") if ":BugItGo " in s]
        result.update(zip(NAMES[key], poses, strict=True))
    return result | WATER


def schedule(case, tag, manifest):
    # Use the established fixed cameras and hold guard. No track or free-form commands.
    poses = cameras()
    prefix = schedules(True)["citya"]["Square"]["commands"].split(",44:BugItGo ")[0]
    timeline = prefix.split(",")
    # Allow the render thread and view-dependent caches to warm up before scoring.
    timeline.append("44:BugItGo " + poses["MS01"])
    tick, score = 300, []
    linger = tag == "fx" + case.name + "hold"
    if linger:
        # Revisit the expensive cut from Skyline and stay there for 2,400
        # frames, with no further cuts during any of the measured intervals.
        timeline.append(f"{tick}:BugItGo {poses['Skyline']}")
        tick += 256
        timeline.append(f"{tick}:BugItGo {poses['Lafayette-300']}")
        score = [[tick+a, tick+b] for a, b in zip(HOLD_EDGES, HOLD_EDGES[1:])]
        tick += HOLD_EDGES[-1] + 16
    else:
        for pose in poses.values():
            timeline.append(f"{tick}:BugItGo {pose}")
            score.append([tick + 144, tick + 240])
            tick += 256
    # No screenshots, disk writes or GPU profiles in a measured window.
    # Keep the directional light and weather fixed through all cuts. Without
    # this the long photo and GPU tail would reach dusk before ProfileGPU.
    photos = {}
    extra = ["38:Fred.Dev noon", "40:Fred.Dev clear", "195:Fred.Dev status"]
    for key, pose in poses.items():
        if linger:
            break
        if key.startswith("Glide") or key in ("City-384", "Lafayette-410"):
            continue
        if case.width > 2560 and key not in ("MS01", "Skyline", "PondCross", "RockRise"):
            continue
        timeline.append(f"{tick}:BugItGo {pose}")
        photos[key] = tick + 152
        extra.append(f"{photos[key]}:shot -nosuffix filename=@OUT@/{key}.png")
        tick += 162
    timeline.append(f"{tick}:BugItGo {poses['MS01']}")
    frames = tick + 320
    stationary = dict(commands=",".join(timeline), frames=frames, score=score, diag=False)
    m.check_travel({"hold": {"City": stationary}}, native_day=True)
    extra += [f"{60+i}:{key}" for i, key in enumerate(case.queries)]
    extra += [f"{tick+20+i}:{command}" for i, command in enumerate(features.GPU_SETUP)]
    extra.append(f"{tick+150}:Fred.Dev status")
    extra.append(f"{tick+164}:ProfileGPU")
    setup = [f"{k} {v}" for k, v in rhi.CVARS.items() if k.startswith("sg.")]
    setup += ["t.MaxFPS 0", "t.IdleWhenNotForeground 0", "r.VSync 0", "r.ScreenPercentage 100",
              "r.DynamicRes.OperationMode 0", "r.GPUCsvStatsEnabled 1",
              "CsvCategory LevelStreamingDetail enable", *case.commands]
    # The only additions to the approved cuts are readbacks, stills and the GPU profiler.
    if any(re.search(r"(?i)bugitgo|exec |defer |t\.maxfps|[,\r\n\"]", cmd)
           for cmd in [*extra, *case.commands, *case.flags]):
        raise ValueError("Unexpected command in renderer extras")
    events = sorted(timeline + extra, key=lambda item: int(item.partition(":")[0]))
    if len({s.partition(":")[0] for s in events}) != len(events):
        raise ValueError("CSV console commands require distinct ticks")
    return dict(manifest=manifest, case=case.name, width=case.width, height=case.height,
                flags=list(case.flags), photos=photos, frames=frames, score=score,
                startup=",".join([*setup, f"csvprofile STARTFILE={tag}", f"csvprofile FRAMES={frames}"]),
                commands=",".join(events))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def preflight(ssh, tag, expected):
    check = Path(m.__file__).with_name("preflight.ps1").read_text(encoding="ascii").strip()
    check = check.replace("BATCHES", tag).replace("EXPECTED", expected) + " -Reference4090"
    if expected != "empty":
        check += " -RunnerHash " + sha(RUNNER)
    output = subprocess.check_output([*ssh, "powershell -NoProfile -NonInteractive -Command -"],
                                     input=check + "\n\n", text=True)
    if output.strip() != "Ready":
        raise ValueError("Reference host preflight failed")


def install(ssh, scp, remote):
    import cook_sm6

    if OUT.exists():
        raise FileExistsError("Use the existing verified installation")
    windows = cook_sm6.verify()
    files = cook_sm6.stage.inventory(windows, True)
    package = cook_sm6.stage.digest(files)
    preflight(ssh, "fxsetup", "empty")
    OUT.mkdir()
    (OUT / "package_files.json").write_text(json.dumps(files, indent=2), encoding="ascii")
    (OUT / "inputs.json").write_text(json.dumps(dict(package=package)), encoding="ascii")
    shutil.copyfile(RUNNER, OUT / "bench.ps1")
    subprocess.run([*scp, windows, OUT / "bench.ps1", OUT / "package_files.json", remote], check=True)
    print("Transferred experimental package", package, flush=True)


def run(host, cases, deploy, suffix, *, make_plan=schedule):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host):
        raise ValueError("Use the approved 4090 SSH alias")
    ssh = ["ssh", "-o", "BatchMode=yes", host]
    scp = ["scp", "-q", "-o", "BatchMode=yes", "-r"]
    remote = host + ":FredPlaytest/"
    if deploy:
        install(ssh, scp, remote)
    manifest, _ = m.verify(OUT)
    for name in cases:
        tag = "fx" + name + suffix
        plan = make_plan(features.CASES[name], tag, manifest)
        target = OUT / (tag + ".json")
        if target.exists() or (OUT / tag).exists():
            raise FileExistsError("Use a new label for a different capture")
        preflight(ssh, tag, manifest)
        target.write_text(json.dumps(plan, indent=2), encoding="ascii")
        subprocess.run([*scp, target, remote], check=True)
        command = ("powershell -NoProfile -NonInteractive -File FredPlaytest/bench.ps1 "
                   f"-Tag {tag} -PlanHash {sha(target)}")
        print("Capture", name, flush=True)
        result = subprocess.run([*ssh, command])
        subprocess.run([*scp, remote + tag, OUT], check=True)
        result.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", choices=features.CASES, nargs="+")
    parser.add_argument("--host", help="Approved reference host. Omit for a local plan check.")
    parser.add_argument("--install", action="store_true")
    parser.add_argument("--suffix", default="", help="Reserve 'hold' for the long Lafayette diagnostic")
    args = parser.parse_args()
    if not re.fullmatch("[a-z0-9]{0,6}", args.suffix) or len(set(args.cases)) != len(args.cases):
        parser.error("Use unique cases and a short alphanumeric suffix")
    for name in args.cases:
        plan = schedule(features.CASES[name], "fx" + name + args.suffix, "local")
        print(name, plan["width"], plan["height"], len(plan["score"]), "holds", flush=True)
    if args.host:
        run(args.host, args.cases, args.install, args.suffix)


if __name__ == "__main__":
    main()
