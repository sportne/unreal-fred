"""Walk the installed city, recording its package identity independently of the checkout.

    python -B tools/regional/r15/walk.py before --only Signal Crown South
    python -B tools/regional/r15/walk.py after --nullrhi
    python -B tools/regional/r15/walk.py campus --legs Saved/R16/campus/routes.json --nullrhi

Each leg is a settled round trip. Adjacent campus legs share endpoints,
but the player is reset between them. These are continuity samples, not a
test of sidewalk appearance, correct furniture placement or wall contacts.
"""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "baseline"))
from access_walk import HZ, pilot, playtest, score

OUT = HERE.parents[2] / "Saved/R15/walk"
# phase3f/square.py routes stairs between rails at v=34 and 35.7.
# At u=63 inside the court, sidestep from alley v=41.25 to v=34.85.
# Straight ahead leads to a 48 cm seating tier beyond the 45 cm step limit.
TURN, OFFSET = 6300, 640


def routes():
    # (start, end, starting elevation NAVD88), metres. Square axes from
    # phase3m/pilot, waypoints from phase4a/views and character placements.
    # Approach from the roadway (integrated 3M Junction triangle samples).
    square = {
        "Signal": ((96, 7.55), (86, 7.55), 17.082),
        "Crown": ((7.65, 3), (7.65, 16), 12.150),
        "George": ((48.75, 119), (48.75, 84), 14.405),
        # Across Caroline, alley and court to the landing above nine risers.
        "Plaza": ((0, 41.25), (74.5, 41.25), 11.800),
    }
    # UMW block grid, against HS regional ground triangles and VGIN
    # footprints. West of Woodard instead of through the projecting wing.
    campus = {
        "South": ((-1246, 196), (-1244, 227), 45.486),
        "Bend": ((-1244, 227), (-1231, 243), 45.721),
        "Core": ((-1231, 243), (-1230, 409), 45.462),
        "Palmieri": ((-1247, 625), (-1253, 667), 38.788),
        "Slope": ((-1253, 667), (-1267, 684), 35.112),
        "Woodard": ((-1267, 684), (-1277, 756), 33.554),
    }
    # East and north metres. Lee runs 80 cm behind the two proposed
    # streetscene/street.json lamp axes, on the C314 east slab.
    result = {"Lee": ((-411.585, -646.094), (-433.003, -605.384), 16.517)}
    for group, sign in ((square, -1), (campus, 1)):
        def local(x, y):
            return sign*(2*x-y)/math.sqrt(5), sign*(x+2*y)/math.sqrt(5)
        for key, (a, b, z) in group.items():
            result[key] = local(*a), local(*b), z
    return result


def schedule(selected, speed, legs=None):
    commands = [
        "r1:LogLoc", "r1:" + pilot.MOVE + "MovementMode", "r1:" + pilot.MOVE + "CurrentFloor",
        "64:GetAll PlayerController Pawn", "65:GetAll CapsuleComponent CapsuleHalfHeight",
        "66:GetAll CapsuleComponent CapsuleRadius", "67:" + pilot.MOVE + "MaxWalkSpeed",
        "68:" + pilot.MOVE + "MaxStepHeight", "69:" + pilot.MOVE + "WalkableFloorAngle",
    ]
    strength = " 0.333333" if speed == 150 else ""
    trips, setup = {}, 80
    walks = routes() if legs is None else legs
    for key, ((east, north), (ex, ny), grade) in walks.items():
        if selected and key not in selected:
            continue
        x, y, z = east*100, -north*100, (grade-10)*100
        dx, dy = ex*100-x, -ny*100-y
        yaw = math.degrees(math.atan2(dy, dx))
        distance = math.hypot(dx, dy)
        if not math.isfinite(distance + z) or distance < 100:
            raise ValueError(f"Invalid walk geometry for {key}")
        lengths = [TURN, OFFSET, distance-TURN] if key == "Plaza" else [distance]
        keys = "WDWSAS" if key == "Plaza" else "WS"
        start = setup + 120
        commands.extend([
            f"{setup}:BugItGo {x:.4f} {y:.4f} {z+125:.4f} 0 {yaw:.6f} 0",
            f"{setup+45}:walk", f"{start-6}:GetAll StaticMeshComponent StaticMesh",
            f"{start-1}:{pilot.COLLISION}",
        ])
        tick, turns = start, []
        for index, button in enumerate(keys):
            length = (lengths + lengths[::-1])[index]
            if button in "DA":
                turns.append(tick)
            release = tick + round(length * HZ / speed) + 6
            commands.extend([f"{tick}:Input.+key {button}{strength}", f"{release}:Input.-key {button}"])
            tick = release + 20
            if button in "DA":
                turns.append(tick)
            if index+1 == len(lengths):
                stop, reverse = release, tick
                commands.append(f"{reverse-1}:{pilot.COLLISION}")
        end = release + 32
        commands.append(f"{end}:{pilot.COLLISION}")
        trips[key] = dict(x=x, y=y, z=z, ux=dx/distance, uy=dy/distance, distance=distance,
                          start=start, stop=stop, reverse=reverse, end=end, open=True, speed=speed, turns=turns)
        setup = end + 12
    commands.append(f"{setup}:quit")
    return trips, commands, setup + 30


def plaza_score(row, trace):
    # Keep actual uphill progress and elevation. Measure lateral drift
    # perpendicular to each active leg. The first and last use the same
    # orthonormal frame, so the 3D return error remains exact.
    xyz, modes, floors, collision = trace
    a, b, c, d = row["turns"]
    ux, uy = row["ux"], row["uy"]
    local = {}
    frames = range(row["start"], row["end"]+1)
    for i in frames:
        x, y, z = xyz[i]
        x, y = x-row["x"], y-row["y"]
        u, right = x*ux+y*uy, y*ux-x*uy
        drift = u-TURN if a <= i < b or c <= i < d else right-(OFFSET if b <= i < c else 0)
        local[i] = u, drift, z
    run = score(dict(row, x=0, y=0, ux=1, uy=0), (local, modes, floors, collision))
    if any(math.dist(xyz[i][:2], xyz[i+1][:2]) > row["speed"]/HZ+1 for i in frames[:-1]):
        run["issues"].append("horizontal discontinuity")
    top = row["reverse"]-1
    if abs(xyz[top][2]-pilot.HALF_HEIGHT-2.15-616) > 6:
        run["issues"].append("missed terrace landing")
    for leg in (range(b, top), range(top, c)):
        if not any((floors.get(i) or "").endswith("/SM_Stairs_Terrace") for i in leg):
            run["issues"].append("missing terrace stair contact")
    return run


def analyze(log, commands, trips):
    with log.open(encoding="utf-8", errors="replace") as stream:
        world = next((line.split("LogLoad: LoadMap: ")[1].partition("?")[0].strip()
                      for line in stream if "LogLoad: LoadMap: " in line), None)
    if world != playtest.CITY:
        raise ValueError(f"Unexpected startup level {world}")
    settings, trace = pilot.parse(log, commands)
    runs = {}
    for name, row in trips.items():
        run = plaza_score(row, trace) if row["turns"] else score(row, trace)
        a, b = row["start"], row["reverse"]-1
        run["grade_cm"] = [trace[0][i][2] - pilot.HALF_HEIGHT - 2.15 for i in (a, b)]
        runs[name] = run
        print(name, round(run["travel_cm"]), "cm", run["issues"])
    return dict(settings=settings, trips=trips, runs=runs,
                failures={k:v["issues"] for k,v in runs.items() if v["issues"]})


@playtest.exclusive()
def run(args):
    stage = playtest.stage
    package = playtest.fingerprint()
    receipt = json.loads((stage.LOCAL_PLAYTEST / "city.json").read_bytes())
    if package != receipt["package"] or package != stage.current_playtest().read_text().strip():
        raise RuntimeError("Installed game does not match the completed city cook")
    legs = None
    if args.legs:
        legs = json.loads(args.legs.read_bytes())
        if not legs or "Plaza" in legs or any(not re.fullmatch(r"[A-Za-z0-9_-]+", k) for k in legs):
            raise ValueError("Give each extra straight walk a name distinct from the plaza turn")
    trips, commands, frames = schedule(args.only, 450 if args.full else 150, legs)
    out = OUT / args.tag
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.tag) or out != out.resolve():
        raise ValueError(args.tag)
    out.mkdir(parents=True)
    log = out / "walk.log"
    launch = playtest.game_command(stage.LOCAL_PLAYTEST / "Windows")
    render = ["-nullRHI"] if args.nullrhi else ["-RenderOffscreen", "-ResX=480", "-ResY=270"]
    print(package[:16], frames, "frames", list(trips), flush=True)
    subprocess.run([
        *launch, playtest.CITY, *stage.STANDALONE_FLAGS, *render, "-NoSplash", "-NoSound",
        "-unattended", "-NoWrite", "-NoSaveConfig", "-nop4", "-UserDir=" + str(out / "user"),
        "-abslog=" + str(log), "-UseFixedTimeStep", f"-fps={HZ}", "-ExitAfterCsvProfiling",
        f"-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,csvprofile START,csvprofile FRAMES={frames}",
        "-csvExecCmds=" + ",".join(commands),
    ], cwd=launch[0].parent, check=True, timeout=1800, creationflags=subprocess.CREATE_NO_WINDOW)
    report = analyze(log, commands, trips)
    report.update(game=receipt, level=playtest.CITY, hz=HZ, render=render)
    log.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if report["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="New directory name under Saved/R15/walk")
    subset = parser.add_mutually_exclusive_group()
    subset.add_argument("--only", nargs="+", choices=routes())
    subset.add_argument("--legs", type=Path, help="Named start and end pairs in east/north metres and NAVD88 start grade")
    parser.add_argument("--full", action="store_true", help="4.5 m/s instead of 1.5 m/s")
    parser.add_argument("--nullrhi", action="store_true", help="No rendering, validate against a rendered run first")
    run(parser.parse_args())
