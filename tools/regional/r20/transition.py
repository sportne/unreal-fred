"""Compare grades, shadows, atmosphere or street lighting at fixed time steps. No performance scoring."""
import argparse
import json
import math
import re
import struct
import subprocess
import sys
import walk
import shadow_walk
import air
import night_views
from ambient import HOST, grades, m, reference, shades, states, check


def recipe(tag, package, mode, shade=False, atmosphere=False, night=False):
    # The cloud pair holds the camera still to isolate drift. The fade case
    # follows R20C exactly, using its existing clear-noon control footage.
    fixed = atmosphere and mode != 4
    fly = shade or (atmosphere and mode == 4)
    weather = "clouds" if fixed else "clear"
    plan = reference.schedule(tag, package, m.score.SETTINGS["gpu"], "night" if night else "noon", weather)
    route = night_views if night else shadow_walk if fly or fixed else walk
    poses = [route.path()[0]] * 180 if fixed else route.path()
    points = [list(map(float, pose.split())) for pose in poses]
    if route.FPS != 30 or len(points) != 180 or any(len(p) != 6 or not all(map(math.isfinite, p)) for p in points):
        raise ValueError("Require a six second path at 30 Hz")
    for a, b in zip(points, points[1:]):
        speed = math.dist(a[:3], b[:3])*route.FPS
        if night or fly:
            target = 450 if night else 1800
            if abs(speed-target) > (.06 if night else .01) or a[3:] != b[3:]:
                raise ValueError(f"Expected a fixed heading at {target} cm/s")
        elif speed > 151 or math.dist(a[3:], b[3:])*route.FPS > 47:
            raise ValueError("Unexpected cut or speed")
    variable = "Night" if night else "Air" if atmosphere else "Shade" if shade else "Grade"
    events = plan["events"].split(",")[:4] + [f"42:Fred.{variable} {mode}", f"60:BugItGo {poses[0]}"]
    events.extend(f"{200+i}:exec @OUT@/Binaries/{i}.txt" for i in range(len(poses)))
    events.extend(["382:Fred.Dev status", "385:Fred.Woodland.Status", "391:quit"])
    plan["events"] = ",".join(events)
    plan["startup"] = plan["startup"].replace("FRAMES=588", "FRAMES=398")
    report = plan["report"]
    del report["shots"]
    report.update(poses=poses, size=[960, 540], fps=route.FPS, grade=mode if variable == "Grade" else 0,
                  commands=plan["startup"].split(","))
    if shade:
        report["shade"] = mode
    if atmosphere:
        report["air"] = mode
    if night:
        report.update(air=1, night=mode)
    return plan


def collect(folder, tag, digest, plans):
    if (m.SCRATCH/tag).exists():
        raise FileExistsError(tag)
    script = reference.remote_script(folder, tag, digest, plans, False)
    # UE's 16K command line cannot carry the camera and shot instructions for all
    # 180 frames. Exec reads the per-frame script from the output's Binaries folder.
    marker = "        $game = Start-Process"
    insert = r"""
        if (($flags -join ' ').Length -gt 16000 -or $folder -match '\s') {throw 'Invalid capture path or length'}
        $scripts = New-Item -ItemType Directory -Path (Join-Path $folder Binaries)
        for ($i=0; $i -lt $p.report.poses.Count; $i++){
            $pose = $p.report.poses[$i]
            if ($pose -notmatch '^-?[0-9.]+( -?[0-9.]+){5}$') {throw 'Invalid pose'}
            $image = $folder.Replace('\','/') + ('/f{0:D3}.png' -f $i)
            $lines = @("BugItGo $pose", "LogLoc", "Fred.Lighting.Status", "shot -nosuffix filename=$image")
            [IO.File]::WriteAllLines((Join-Path $scripts.FullName "$i.txt"), [string[]]$lines, [Text.Encoding]::ASCII)
        }
"""
    for key, value in [("-fps=60", "-fps=30"), ("ResX=1920", "ResX=960"), ("ResY=1080", "ResY=540"),
                       (marker, insert+marker)]:
        if script.count(key) != 1:
            raise ValueError(key)
        script = script.replace(key, value)
    command = ["ssh", "-o", "BatchMode=yes", HOST, "powershell -NoProfile -NonInteractive -Command -"]
    if subprocess.check_output(command, input=script, text=True).strip() != "Ready":
        raise ValueError("Incomplete walk")
    subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-r", HOST+":FredPlaytest/"+tag, m.SCRATCH], check=True)


def verify(folder, plan):
    meta = plan["report"]
    log = (folder/"capture.log").read_text(encoding="utf-8-sig")
    reference.verify_profile(folder, plan, log)
    if (json.loads((folder/"views.json").read_bytes()) != meta
            or "-UseFixedTimeStep" not in log or "-fps=30" not in log):
        raise ValueError("Invalid schedule or game state")
    seen = re.findall(r'CsvExecCommand : exec .*/Binaries/(\d+).txt" \[Frame (\d+)\]', log)
    if seen != [(str(i), str(200+i)) for i in range(len(meta["poses"]))]:
        raise ValueError("Incomplete macro sequence")
    locs = re.findall(r"\?BugLoc=X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)\?BugRot=P=([-\d.]+) Y=([-\d.]+) R=([-\d.]+)", log)
    for i, (pose, actual) in enumerate(zip(meta["poses"], locs, strict=True)):
        # In the same Exec as BugItGo, LogLoc reports the new pawn location
        # and the view rotation from the last camera update.
        prior = meta["poses"][max(0, i-1)]
        expected = pose.split()[:3] + prior.split()[3:]
        errors = [float(a)-float(b) for a,b in zip(expected, actual, strict=True)]
        if any(abs(x)>.1 for x in errors[:3]) or any(abs((x+180)%360-180)>.01 for x in errors[3:]):
            raise ValueError((i, errors))
        with (folder/f"f{i:03}.png").open("rb") as f:
            if struct.unpack(">II", f.read(24)[16:]) != tuple(meta["size"]):
                raise ValueError("Wrong dimensions")
    clock = meta["lighting"]
    values = grades(log, [(meta["grade"], clock)] * len(locs))
    if "air" in meta:
        reports = air.verify(log, [(meta["air"], clock, meta["weather"])] * len(locs))
        t = [float(r["seconds"]) for r in reports]
        if any(abs(b - a - 1/30) > .001 for a, b in zip(t, t[1:])):
            raise ValueError("Unexpected game time step")
    if "shade" in meta or "air" in meta:
        shades(log, [meta.get("shade", 0)] * len(locs))
        for sample, _ in zip(states(log), locs, strict=True):
            check(sample, 0, clock)
    if "night" in meta:
        samples = night_views.verify(log, [(meta["night"], clock)] * len(locs), moving=True)
        night_views.check_sweep(samples)
    print(folder.name, len(values), "frames, exposure range", min(values), max(values))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["collect", "verify", "plan"])
    parser.add_argument("label")
    kind = parser.add_mutually_exclusive_group()
    kind.add_argument("--shade", action="store_true", help="Use the R20C downtown shadow flyover")
    kind.add_argument("--air", action="store_true", help="Use the R20D fade and cloud tests")
    kind.add_argument("--night", action="store_true", help="Use the R20E Caroline lantern sweep")
    args = parser.parse_args()
    if not re.fullmatch("[a-z][a-z0-9]{0,4}", args.label):
        parser.error("Invalid label")
    folder = m.SCRATCH/args.label
    tag = args.label+"w"
    modes = (0, 2, 4) if args.air else range(4 if args.shade else 3)
    if args.action == "plan":
        for i in modes:
            preview = recipe(tag, "", i, args.shade, args.air, args.night)
            print(i, len(preview["report"]["poses"]), "poses", len(preview["events"]), "characters before path expansion")
        sys.exit()
    digest, receipt = m.verify(folder)
    plans = {f"m{i}": recipe(tag, receipt["package"], i, args.shade, args.air, args.night) for i in modes}
    if args.action == "collect":
        collect(folder, tag, digest, plans)
    for name, plan in plans.items():
        verify(m.SCRATCH/tag/name, plan)
