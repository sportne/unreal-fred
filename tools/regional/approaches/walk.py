"""Exercise actual BP_MarketWalker input in the Development build, without changing assets.

Example (from the repo, desktop Python)
    python -B tools/regional/approaches/walk.py base
    python -B tools/regional/approaches/walk.py trial

The Development console's BugItGo puts the player in ghost mode. Use it only
to set up each independent start, restore walk, wait to settle, then measure
one uninterrupted W/S round trip. LogLoc prints coordinates as BugItGo text.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import subprocess

if __package__:
    from . import stage
else:
    import stage

ROOT = Path(__file__).resolve().parents[3] / "Saved/regional-rollout/R11"
PILOT = ROOT / "paths"
OUT = PILOT / "walk"
BASE = ROOT / "E/full"
MOVE = "GetAll CharacterMovementComponent "
COLLISION = "GetAll ArchVisCharacter bActorEnableCollision"
HZ = 60
RADIUS = 34
HALF_HEIGHT = 88


def read(path):
    return json.loads(path.read_bytes())


def plan(fits, sites, offset, full):
    doors = read(BASE / "probe.json")["doors"]
    schedule = ["r1:LogLoc", "r4:" + MOVE + "MovementMode", "r4:" + MOVE + "CurrentFloor",
                "64:GetAll PlayerController Pawn", "65:GetAll CapsuleComponent CapsuleHalfHeight",
                "66:GetAll CapsuleComponent CapsuleRadius", "67:" + MOVE + "MaxWalkSpeed",
                "68:" + MOVE + "MaxStepHeight", "69:" + MOVE + "WalkableFloorAngle"]
    trips = {}
    setup = 80
    speed = 450 if full else 150
    strength = "" if full else " 0.333333"
    for site in sites:
        fit = fits[site]
        if not fit.get("sidewalk"):
            if not sites[site]["control"] or fit.get("status") == "fit":
                raise ValueError(f"{site} is missing its sidewalk start")
            continue
        east, north, height = fit["sidewalk"]
        door = doors[site]
        x, y, _ = door["ray"]["impact"]
        dx, dy = x - east * 100, y + north * 100
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        sx, sy = 100 * east - offset * uy, -100 * north + offset * ux
        # The pilot uses straight centerlines. Project both ends into the direction
        # of travel from the sidewalk, independent of the height of the surface.
        limits = []
        for key in ("end", "toe"):
            ax, ay = fit[key][:2]
            ex, ey = (ax - east) * 100, (north - ay) * 100
            if abs(ex * uy - ey * ux) > 1:
                raise ValueError(f"{site} requires a turn at its {key}")
            limits.append(ex * ux + ey * uy)
        if not 0 < limits[0] < limits[1] < length:
            raise ValueError(f"{site} has out-of-order route endpoints")
        yaw = math.degrees(math.atan2(dy, dx))
        start = setup + 72
        travel = round((length - RADIUS) * HZ / speed)
        stop = start + travel + 32
        reverse = stop + 20
        # At 60 Hz acceleration costs ~9 ticks and coasting restores ~3.
        release = reverse + travel + 6
        end = release + 32
        schedule.extend([
            f"{setup}:BugItGo {sx:.4f} {sy:.4f} {height * 100 - 890:.4f} 0 {yaw:.6f} 0",
            f"{setup+30}:walk", f"{start-6}:GetAll StaticMeshComponent StaticMesh",
            f"{start-1}:{COLLISION}", f"{start}:Input.+key W{strength}",
            f"{stop}:Input.-key W", f"{reverse-1}:{COLLISION}",
            f"{reverse}:Input.+key S{strength}", f"{release}:Input.-key S",
            f"{end}:{COLLISION}",
        ])
        trips[site] = dict(start=start, stop=stop, reverse=reverse, release=release, end=end,
                           sx=sx, sy=sy, sz=100 * height - 1000, ux=ux, uy=uy, length=length,
                           landing=door["surfaces"]["15"]["impact"][2], speed=speed, offset=offset,
                           owner=door["expected"].split(".")[0], limits=limits)
        setup = end + 12
    if not trips:
        raise ValueError("No site has a sidewalk start")
    schedule.append(f"{setup}:quit")
    return trips, schedule, setup + 30


def run(package, log, schedule, frames):
    windows = stage.windows_for(package)
    if windows.parent == stage.LOCAL_PLAYTEST:
        expected = read(package / "audit.json")["digest"]
        if stage.current_playtest().read_text().strip() != expected:
            raise ValueError("The shared playtest no longer contains this trial")
    exe = windows / "Fredericksburg.exe"
    if not exe.is_file():
        raise FileNotFoundError(exe)
    args = [exe, *stage.STANDALONE_FLAGS, "-nullRHI", "-NoSplash", "-NoSound",
            "-unattended", "-NoSaveConfig", "-nop4",
            "-UserDir=" + str(log.parent / "user"), "-abslog=" + str(log),
            "-UseFixedTimeStep", "-fps=60", "-ExitAfterCsvProfiling",
            f"-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,csvprofile START,csvprofile FRAMES={frames}",
            "-csvExecCmds=" + ",".join(schedule)]
    log.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(args, cwd=exe.parent, creationflags=subprocess.CREATE_NO_WINDOW,
                   timeout=240, check=True)


def parse(log, schedule):
    """Join floor components to actual streamed mesh names, including the package path."""
    locations, modes, floors, collision = {}, {}, {}, {}
    meshes, settings, commands = {}, {}, []
    frame = None
    with log.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            if 'CSVEvent "CsvExecCommand : ' in line:
                command, number = line.split('CSVEvent "CsvExecCommand : ')[1].rsplit('" [Frame ', 1)
                frame = int(number.split("]")[0])
                if command not in ("LogLoc", MOVE + "MovementMode", MOVE + "CurrentFloor"):
                    commands.append(f"{frame}:{command}")
            elif "LogCheatManager: BugItGo " in line and "BugItGo to:" not in line:
                locations[frame] = tuple(map(float, line.split("BugItGo ")[1].split()[:3]))
            elif ".StaticMesh = /Script/Engine.StaticMesh'" in line:
                obj, mesh = line.split(".StaticMesh = /Script/Engine.StaticMesh'")
                meshes[obj.split()[-1]] = mesh.split(".")[0]
            elif ".Pawn = " in line and "PlayerController" in line:
                settings["pawn"] = line.split(".Pawn = ")[1].split("'")[0]
            elif ".BP_MarketWalker_C_" in line and " = " in line:
                obj, value = line.rstrip().split(" = ", 1)
                field = obj.split(".")[-1]
                if field == "CurrentFloor":
                    hit = re.search(r",Component=\"[^']+'([^']+)'", value)
                    valid = ("bBlockingHit=True,bWalkableFloor=True" in value
                             and "bStartPenetrating=False" in value)
                    floors[frame] = meshes.get(hit[1]) if valid and hit else None
                elif field == "MovementMode":
                    modes[frame] = value
                elif field == "bActorEnableCollision":
                    collision[frame] = value == "True"
                elif field in {"MaxWalkSpeed", "MaxStepHeight", "WalkableFloorAngle",
                               "CapsuleHalfHeight", "CapsuleRadius"}:
                    settings[field] = float(value)

    if commands != [s for s in schedule if not s.startswith("r")]:
        raise ValueError("Unexpected or missing CSV commands. Check the Development log.")
    if (settings.get("pawn") != "/Game/MarketSquare/Greybox/BP_MarketWalker.BP_MarketWalker_C"
            or settings.get("CapsuleRadius") != RADIUS or settings.get("CapsuleHalfHeight") != HALF_HEIGHT
            or settings.get("MaxWalkSpeed") != 450 or settings.get("MaxStepHeight") != 45
            or not math.isclose(settings.get("WalkableFloorAngle", 0), 44.765, abs_tol=.001)):
        raise ValueError(f"Unexpected player settings {settings}")
    return settings, (locations, modes, floors, collision)


def score(p, trace, fitted):
    """Distances in UE cm. Check progress per tick, support and mode at 15 Hz."""
    xyz, modes, floors, collision = trace
    start, stop, reverse, release, end = (p[k] for k in ("start", "stop", "reverse", "release", "end"))
    frames = range(start, end + 1)
    samples = [n for n in frames if n % 4 == 0]
    issues = []
    if not all(collision[n] for n in (start - 1, reverse - 1, end)):
        issues.append("collision off")
    if any(modes[n] != "MOVE_Walking" or not floors[n] for n in samples):
        issues.append("lost walkable support")
    if any(floors[n] != p["owner"] for n in samples if stop <= n <= reverse):
        issues.append("wrong landing")
    if not floors[samples[0]] or floors[samples[0]] != floors[samples[-1]]:
        issues.append("changed sidewalk support")

    # Compare the path with the matching R11E owner's collision, not a similarly named R3a mesh.
    mesh = "/Game/R11Paths/SM_Path_" + p["owner"].split("_")[-1]
    route = [n for n in samples if (floors[n] or "").startswith("/Game/R11Paths/")]
    contacts = [sum(floors[n] == mesh for n in route if a <= n <= b)
                for a, b in ((start, stop), (reverse, end))]
    if (fitted and min(contacts) == 0) or (route and (not fitted or sum(contacts) != len(route))):
        issues.append("unexpected path support")

    u, v = p["ux"], p["uy"]
    along = {n: (xyz[n][0] - p["sx"]) * u + (xyz[n][1] - p["sy"]) * v for n in frames}
    # Near the joins, a capsule may already be supported by the stair or sidewalk.
    # For short runs a sampling interval can exceed the whole interior span.
    lip, toe = p["limits"]
    interior = [n for n in samples if lip + RADIUS <= along[n] <= toe - RADIUS]
    supports = {leg: dict(Counter(floors[n] or "missing" for n in interior if a <= n <= b))
                for leg, a, b in (("in", start, stop), ("out", reverse, end))}
    misses = [dict(frame=n, cm_from_lip=round(along[n] - lip, 2), mesh=floors[n])
              for n in interior if fitted and floors[n] != mesh]
    if misses:
        issues.append("wrong interior support")
    interval = max(0, toe - lip - 2 * RADIUS)
    if not interval:
        coverage = "shorter than capsule diameter"
    elif all(supports.values()):
        coverage = "both directions sampled"
    else:
        coverage = "incomplete sampling"
    drift = max(abs((xyz[n][1] - p["sy"]) * u - (xyz[n][0] - p["sx"]) * v) for n in frames)
    door = p["length"] - along[stop]
    returned = math.dist(xyz[start], xyz[end])
    if (math.dist(xyz[start][:2], (p["sx"], p["sy"])) > 1
            or abs(xyz[start][2] - HALF_HEIGHT - 2.15 - p["sz"]) > 4):
        issues.append("off sidewalk start")
    if (abs(door - RADIUS) > 2 or p["length"] - max(along.values()) < RADIUS - 1
            or abs(xyz[stop][2] - HALF_HEIGHT - 2.15 - p["landing"]) > 4):
        issues.append("missed door")
    if returned > 6 or drift > 2:
        issues.append("left route")

    # Exclude acceleration and the final partial tick against the closed leaf.
    advance = p["speed"] / HZ
    progress = [along[n+1] - along[n] for n in range(start + 18, stop)
                if p["length"] - along[n] > RADIUS + advance + .2]
    progress += [along[n] - along[n+1] for n in range(reverse + 18, release)]
    if not progress or min(progress) < advance * .95:
        issues.append("hesitation")
    dz = max(abs(xyz[n+1][2] - xyz[n][2]) for n in range(start, end))
    if dz > 45 or any(abs(along[n+1] - along[n]) > advance + .1 for n in range(start, end)):
        issues.append("movement discontinuity")
    return dict(issues=issues, frames=len(frames), floor_samples=len(samples), path_contacts=contacts,
                interior_cm=round(interval, 2), interior_coverage=coverage, interior_support=supports,
                interior_misses=misses,
                sidewalk_to_door_cm=round(p["length"], 2), door_gap_cm=round(door, 2),
                return_error_cm=round(returned, 2), lateral_drift_cm=round(drift, 2),
                min_cruise_cm_s=round(min(progress, default=0) * HZ, 2), max_tick_z_cm=round(dz, 2),
                supports=sorted({floors[n] or "missing" for n in samples}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", choices=("base", "trial"))
    parser.add_argument("--fit", type=Path, default=PILOT / "fit/paths.json")
    parser.add_argument("--offset-cm", type=int, default=0, choices=(-12, 0, 12))
    parser.add_argument("--full", action="store_true", help="Use unscaled 4.5 m/s input")
    parser.add_argument("--read", action="store_true", help="Rescore the existing log only")
    args = parser.parse_args()
    roster = read(Path(__file__).with_name("pilot.json"))
    fits = read(args.fit)
    trips, schedule, frames = plan(fits, roster, args.offset_cm, args.full)
    name = args.build + ("_full" if args.full else "")
    if args.offset_cm:
        name += f"_{args.offset_cm:+}"
    log = OUT / f"{name}.log"
    trial = args.build == "trial"
    if not args.read:
        run(PILOT / "engine" if trial else BASE, log, schedule, frames)
    settings, trace = parse(log, schedule)
    report = {}
    for site, trip in trips.items():
        fitted = trial and not roster[site]["control"] and fits[site]["status"] != "hold"
        report[site] = score(trip, trace, fitted)
    skipped = [site for site in roster if site not in trips]
    result = dict(build=args.build, settings=settings, hz=HZ, input_scale=1 if args.full else .333333,
                  offset_cm=args.offset_cm, skipped_no_sidewalk=skipped, runs=report)
    log.with_suffix(".json").write_text(json.dumps(result, indent=2, allow_nan=False))
    failed = {site: r["issues"] for site, r in report.items() if r["issues"]}
    print(f"{name} {len(report)} round trips, {len(skipped)} skipped, {len(failed)} flagged", failed)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
