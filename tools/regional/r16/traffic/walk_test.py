"""Exercise the actual packaged player's collision across R16 paint and the retired mast.

walks.json stores [arm, set, start X/Y/Z in UE cm, yaw degrees, distance cm].
For a short smoke check use --group 0. By default run all 294 crossings and
both directions through the former mast. The last group extends two routes
through the new Fall Hill median paving to the far sidewalks.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
import math
import re
import subprocess

from phase_test import HERE, ROOT, playtest

SIZE = 16
FPS = 30
SPEED = 450  # cm/s with the regular Market Walker


def schedule(rows):
    events = {15: "FOV 78", 22: "Fred.Dev noon", 24: "Fred.Dev clouds"}
    probes = {}
    t = 46
    for arm, category, x, y, z, yaw, distance in rows:
        # The camera travels to the site in ghost mode. Restore the normal
        # capsule and allow the player's feet to settle before pressing W.
        events[t] = f"BugItGo {x} {y} {z} 0 {yaw} 0"
        events[t+53] = "walk"
        duration = round(distance*FPS/SPEED) + 4
        go = t+83
        stop = go+duration
        back = stop+14
        end = back+duration
        probes[arm] = (go-5, back-5, end+12)
        for s in probes[arm]:
            events[s] = "LogLoc"
            events[s+1] = "GetAll ArchVisCharacter bActorEnableCollision"
            events[s+2] = "GetAll CharacterMovementComponent MovementMode"
            events[s+3] = "GetAll CharacterMovementComponent CurrentFloor"
        events[go], events[stop] = "Input.+key W", "Input.-key W"
        events[back], events[end] = "Input.+key S", "Input.-key S"
        t = end+22
        events[t-2] = "Ghost"
    events[t] = "quit"
    return dict(sorted(events.items())), probes


def evaluate(rows, log):
    _, probes = schedule(rows)
    parts = re.split(r'CSVEvent "CsvExecCommand : (.*?)" \[Frame (\d+)\]', log)
    trace = dict(zip(map(int, parts[2::3]), parts[3::3]))
    results = {}
    for arm, category, x, y, z, yaw, distance in rows:
        u = math.cos(math.radians(yaw))
        v = math.sin(math.radians(yaw))
        samples = []
        for frame in probes[arm]:
            position = re.search(r'LogCheatManager: BugItGo ([-.0-9]+) ([-.0-9]+) ([-.0-9]+)', trace[frame])
            if not position:
                raise ValueError(f"No position for {arm} at frame {frame}")
            px, py, height = map(float, position.groups())
            grounded = ("bActorEnableCollision = True" in trace[frame+1]
                        and "MOVE_Walking" in trace[frame+2]
                        and "bWalkableFloor=True" in trace[frame+3]
                        and "bBlockingHit=True" in trace[frame+3])
            samples.append(dict(along=round((px-x)*u+(py-y)*v, 1),
                                lateral=round((px-x)*v-(py-y)*u, 1),
                                z=round(height, 1), grounded=grounded))
        # Allow for the capsule and deceleration. Start and end are already
        # 44 cm beyond the measured landing points. Report deviations in cm.
        passed = (all(s["grounded"] and abs(s["lateral"])<55 for s in samples)
                  and abs(samples[0]["along"])<25 and samples[1]["along"]>=distance-58
                  and abs(samples[2]["along"])<85)
        results[arm] = dict(category=category, distance=distance, samples=samples, passed=passed)
    return results


def run_batch(folder, rows, package):
    folder.mkdir(parents=True)
    events, _ = schedule(rows)
    launch = [*playtest.CITY_COMMANDS, "t.IdleWhenNotForeground 0", "r.VSync 0",
              "csvprofile START", f"csvprofile FRAMES={max(events)+8}"]
    stage = playtest.stage
    exe = stage.LOCAL_PLAYTEST/"Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    args = [str(exe), playtest.CITY, "-nullRHI", *stage.STANDALONE_FLAGS, "-unattended",
            "-NoSplash", "-NoSound", "-NoWrite", "-NoSaveConfig", "-nop4",
            f"-UserDir={folder}/user", f"-abslog={folder}/run.log", "-UseFixedTimeStep",
            f"-fps={FPS}", "-ExitAfterCsvProfiling", "-ExecCmds=t.MaxFPS 0,"+",".join(launch),
            "-csvExecCmds="+",".join(f"{t}:{cmd}" for t,cmd in events.items())]
    assert len(subprocess.list2cmdline(args)) < 16000
    subprocess.run(args, cwd=exe.parent, check=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=900)
    log = (folder/"run.log").read_text(encoding="utf-8-sig", errors="replace")
    result = evaluate(rows, log)
    (folder/"walks.json").write_text(json.dumps(dict(package=package, routes=result), indent=2)+"\n")
    return result


@playtest.exclusive()
def test(out, rows, indices):
    package = playtest.fingerprint()
    playtest.verify_city(ROOT/"Fredericksburg.uproject", package)
    assert package == playtest.stage.current_playtest().read_text().strip()
    failures = []
    for i in indices:
        report = run_batch(out/str(i), rows[i*SIZE:(i+1)*SIZE], package)
        failed = [k for k,row in report.items() if not row["passed"]]
        print("Group", i, len(report)-len(failed), "of", len(report), *failed, flush=True)
        failures.extend(failed)
    if failures:
        raise SystemExit(f"Blocked or incomplete routes {failures}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--group", type=int, nargs="+", help="Only the selected group numbers, starting at zero")
    args = parser.parse_args()
    path = ROOT/"Saved/R16Traffic/walk"/args.tag
    if not __debug__ or not re.fullmatch(r"[A-Za-z0-9_-]+", args.tag) or path.resolve()!=path or re.search(r'[\s,"]',str(path)):
        parser.error("Use assertions and a simple tag inside the checkout")
    data = json.loads((HERE/"walks.json").read_bytes())
    assert len(data)==len({r[0] for r in data})==298
    assert Counter(r[1] for r in data)==dict(level=186, other=88, square=16, mid=4, mast=2, median=2)
    batches = range(math.ceil(len(data)/SIZE))
    if args.group and (len(set(args.group))!=len(args.group) or any(i not in batches for i in args.group)):
        parser.error(f"Use distinct group numbers between 0 and {batches.stop-1}")
    test(path, data, args.group or batches)
