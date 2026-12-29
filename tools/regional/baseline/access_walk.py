"""Exercise downtown round trips in the shared Development game.

Desktop Python, after the root access probe and city cook. Use --trial for
a city cook from the verified stage. Both runs and --read replays require
the installed game to match the selected project's current build inputs.
Use --houses to run the 146 R12C house approaches with the original scoring.
"""
import argparse
from itertools import groupby
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import downtown as dt
from approaches import walk as pilot
import playtest

HZ = pilot.HZ
OPEN = ("AmeliaGate", "CarolineCrossing", "AmeliaCrossing", "AmeliaAnne", "SophiaLane")
CLOSED = ("VGIN:2317360_487", "VGIN:2317424_4402", "VGIN:2317350_1091_shutter",
          "VGIN:2317350_1481_shutter")
SOLIDS = ("AW01", "AW_Lower", "Fence-35.6")


def targets(plan, probe):
    for name in (*OPEN, *CLOSED):
        row = probe["routes"][name]
        start, end = row["start"], row["end"]
        length = math.dist(start[:2], end[:2])
        # The static sweep can touch the raised sill before the recessed
        # leaf. A walking pawn steps onto it and stops one radius from the
        # verified leaf plane. Use that distance for both legs of the trip.
        extra = row["door_distance"] - pilot.RADIUS if name in CLOSED else 0
        yield name, start, [(b-a)/length for a, b in zip(start[:2], end[:2])], length + extra
    for name in SOLIDS:
        row = plan["blockers"][name]
        setback = math.dist(row["start"][:2], row["center"][:2])
        # DT_Street was swept from 85 cm outside the blocker in the commandlet.
        yield name, row["start"], row["direction"], setback - 85 + probe["blockers"][name]["stop"]


def schedule(plan, probe, speed):
    assert speed in (150, 450)
    move, collision = pilot.MOVE, pilot.COLLISION
    commands = [
        "r1:LogLoc", "r1:" + move + "MovementMode", "r1:" + move + "CurrentFloor",
        "64:GetAll PlayerController Pawn", "65:GetAll CapsuleComponent CapsuleHalfHeight",
        "66:GetAll CapsuleComponent CapsuleRadius", "67:" + move + "MaxWalkSpeed",
        "68:" + move + "MaxStepHeight", "69:" + move + "WalkableFloorAngle",
    ]
    strength = " 0.333333" if speed == 150 else ""
    trips, setup = {}, 80
    for key, (x, y, z), (ux, uy), distance in targets(plan, probe):
        angle = math.degrees(math.atan2(uy, ux))
        start = setup + 120
        travel = round(distance * HZ / speed)
        # Open runs get matching inputs. Keep pressing into a closed threshold
        # or a prop to detect both pass-through and lateral deflection.
        stop = start + travel + (6 if key in OPEN else 32)
        reverse = stop + 20
        release = reverse + travel + 6
        end = release + 32
        commands.extend([
            f"{setup}:BugItGo {x:.4f} {y:.4f} {z+125:.4f} 0 {angle:.6f} 0",
            f"{setup + 45}:walk", f"{start - 6}:GetAll StaticMeshComponent StaticMesh",
            f"{start - 1}:{collision}", f"{start}:Input.+key W{strength}",
            f"{stop}:Input.-key W", f"{reverse - 1}:{collision}",
            f"{reverse}:Input.+key S{strength}", f"{release}:Input.-key S", f"{end}:{collision}",
        ])
        trips[key] = dict(x=x, y=y, z=z, ux=ux, uy=uy, start=start, stop=stop, reverse=reverse,
                          end=end, distance=distance, open=key in OPEN, speed=speed)
        setup = end + 12
    commands.append(f"{setup}:quit")
    return trips, commands, setup + 30


def score(row, trace):
    xyz, modes, floors, collision = trace
    start, stop, reverse, end = [row[k] for k in ("start", "stop", "reverse", "end")]
    frames = range(start, end+1)
    issues = []
    if not all(collision.get(i) for i in (start-1, reverse-1, end)):
        issues.append("collision disabled or unconfirmed")
    if any(modes.get(i) != "MOVE_Walking" or not floors.get(i) for i in frames):
        issues.append("lost walkable support")
    dx, dy = row["ux"], row["uy"]
    relative = [(xyz[i][0]-row["x"], xyz[i][1]-row["y"]) for i in frames]
    along = [x*dx + y*dy for x,y in relative]
    drift = max(abs(x*dy - y*dx) for x,y in relative)
    returned = math.dist(xyz[start], xyz[end])
    expected = row["distance"]
    travel = max(along)
    if math.hypot(*relative[0]) > 2:
        issues.append("incorrect start")
    # CharacterMovement keeps a small clearance above the floor. Compare
    # the settled pawn to reference grade, independently of the surface name.
    if abs(xyz[start][2] - pilot.HALF_HEIGHT - 2.15 - row["z"]) > 6:
        issues.append("wrong starting grade")
    if row["open"]:
        if travel < expected - 15 or travel > expected + 50:
            issues.append("missed open route")
    elif max(abs(x-expected) for x in along[stop-start:reverse-start]) > 10 or travel > expected+10:
        issues.append("unexpected blocker position")
    if returned > (20 if row["speed"] == 450 else 12) or drift > 10:
        issues.append("left route")
    rise = max(abs(xyz[a][2] - xyz[b][2]) for a,b in zip(frames, frames[1:]))
    if rise > 45 or any(abs(a-b) > row["speed"]/HZ + 1 for a,b in zip(along, along[1:])):
        issues.append("movement discontinuity")
    return dict(issues=issues, expected_cm=expected, travel_cm=travel, lateral_cm=drift,
                return_error_cm=returned, max_tick_z_cm=rise, samples=len(frames),
                supports=[name for name,_ in groupby(floors.get(i) for i in frames)])


def run_batch(name, commands, frames, receipt, read):
    log = dt.OUT / f"{name}.log"
    assert log.resolve() == log and (not log.exists() or log.stat().st_nlink == 1)
    pins = log.with_suffix(".receipt.json")
    receipt = dict(receipt, commands=pilot.stage.digest(commands))
    if not read:
        before = log.stat().st_mtime_ns if log.exists() else None
        launch = playtest.game_command(pilot.stage.LOCAL_PLAYTEST / "Windows")
        args = [
            *launch, dt.LEVEL, *pilot.stage.STANDALONE_FLAGS, "-nullRHI", "-NoSplash", "-NoSound",
            "-unattended", "-NoWrite", "-NoSaveConfig", "-nop4",
            "-UserDir=" + str(dt.OUT / "walk-user"), "-abslog=" + str(log),
            "-UseFixedTimeStep", f"-fps={HZ}", "-ExitAfterCsvProfiling",
            f"-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,csvprofile START,csvprofile FRAMES={frames}",
            "-csvExecCmds=" + ",".join(commands),
        ]
        print(name, receipt["package"][:16], flush=True)
        subprocess.run(args, cwd=launch[0].parent, check=True, timeout=360,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        assert log.stat().st_mtime_ns != before, "No fresh movement log"
        dt.write(pins, dict(receipt, log=pilot.stage.sha(log)))
    assert dt.read(pins) == dict(receipt, log=pilot.stage.sha(log))
    with log.open(encoding="utf-8", errors="replace") as stream:
        world = next((line.split("LogLoad: LoadMap: ")[1].partition("?")[0].strip()
                      for line in stream if "LogLoad: LoadMap: " in line), None)
    assert world == dt.LEVEL, ("Unexpected startup level", world)
    return pilot.parse(log, commands)


def house_batches(speed, version, read, receipt):
    # The historical runner expects its own R12C cook and snapshot. Use its
    # unchanged movement plan and scorer against this game's fingerprint.
    os.environ["FRED_NEIGHBORHOOD"] = "R12C"
    sys.path.insert(0, str(HERE.parent / "buildings"))
    from rehearsal import walk

    root = dt.STAGE if version == "trial" else dt.ROOT
    source = walk.stage.OUT
    assert source == dt.ROLL / "R12C"
    probe = dt.read(source / "probe.json")
    assert not probe["failures"] and probe["level"] == dt.LEVEL
    assert dt.read(source / "verify.json") == dt.read(source / "install.json")
    expected = dt.read(HERE.parent / "buildings/production/Arc/outcomes.json")["frozen_transfer_seal"]
    assert walk.stage.inputs()[2] == probe["input_sha"] == expected == dt.read(source / "verify.json")["input_sha"]
    changes = dt.read(source / "changes.json")
    assert changes and all(dt.sha(root / name) == sha for name, sha in changes.items())
    receipt.update(inputs=expected, probe=dt.sha(source / "probe.json"))
    settings, results = None, {}
    for i, doors in enumerate(walk.groups(probe)):
        trips, commands, frames = walk.plan(doors, speed)
        current, trace = run_batch(f"houses-{version}-{speed}-{i:02}", commands, frames, receipt, read)
        assert settings is None or settings == current
        settings = current
        assert results.keys().isdisjoint(trips)
        results.update({k:walk.score(row, trace) for k,row in trips.items()})
    assert len(probe["doors"]) == 134 and len(results) == 146
    return settings, results


def run(speed, version, read, houses):
    with playtest.exclusive():
        package = playtest.fingerprint()
        assert package == pilot.stage.current_playtest().read_text().strip()
        project = {"root": dt.ROOT, "trial": dt.STAGE}[version] / dt.PROJECT
        playtest.verify_city(project, package)
        receipt = dict(package=package, level=dt.LEVEL)
        if houses:
            prefix = "houses"
            settings, results = house_batches(speed, version, read, receipt)
        else:
            prefix = "walk"
            path = dt.OUT / "access-plan.json"
            plan = dt.read(path)
            probe = dt.read(dt.OUT / f"access-{version}.json")
            assert probe["plan"] == dt.sha(path) and probe["inputs"] == dt.sha(dt.OUT / "inputs.json")
            assert probe["level"] == dt.LEVEL and not probe["failures"]
            receipt.update(plan=probe["plan"], inputs=probe["inputs"])
            trips, commands, frames = schedule(plan, probe, speed)
            settings, trace = run_batch(f"{prefix}-{version}-{speed}", commands, frames, receipt, read)
            results = {k:score(row, trace) for k,row in trips.items()}
        failed = {k:r["issues"] for k,r in results.items() if r["issues"]}
        dt.write(dt.OUT / f"{prefix}-{version}-{speed}.json", dict(receipt=receipt, settings=settings,
                 speed_cm_s=speed, runs=results, failures=failed))
        print(len(results), "round trips,", sum(r.get("samples", r.get("frames")) for r in results.values()),
              "movement frames, failures", failed)
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="4.5 m/s instead of 1.5 m/s")
    parser.add_argument("--read", action="store_true", help="Analyze the matching log only")
    parser.add_argument("--trial", action="store_true", help="Require the staged city cook and access probes")
    parser.add_argument("--houses", action="store_true", help="Run all R12C entrances and extensions")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run(450 if args.full else 150, "trial" if args.trial else "root", args.read, args.houses)
