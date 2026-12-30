"""Walk the CityBlocks sample in the shared Windows Development game.

Use --before while the previous package is still installed, then run without
flags after cooking the city. Reports and logs live in CityBlocks/walk.
"""
import argparse
import json
import math
import subprocess

from access_walk import HZ, dt, pilot, playtest, score

OUT = dt.ROLL / "CityBlocks/walk"
STAGE = pilot.stage


def routes(before):
    # UE cm. The second bay of 2322066 has paired posts 3.42 m apart.
    # Cross both post lines, 13.15 m apart, with 2 m spare on either side.
    # Original game measurements at JQ. Other grades from street_ground.
    yield "JQ-2322066", (-69611, -144858, -530), 48.08, 201 if before else 1715, before
    yield "William-Caroline", (0, 0, 217), 63.435, 400, False
    yield "HWest-border0", (-10736, 21255, 930), 63.435, 470, False
    # Walk past the proxy, then drive into it normally. The capsule stops
    # one radius plus the radius of the post short of its center.
    for key, x, y, z, yaw, radius in (
        ("HG-West", -10688, 19494, 923, 153.435, 16),
        ("JS-Amelia", 2181, -16452, -30, -116.565, 11),
    ):
        ux, uy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        a, b = x + 115*uy, y - 115*ux
        yield key + "-pass", (a - 220*ux, b - 220*uy, z), yaw, 440, False
        yield key + "-post", (a, b, z), yaw+90, 230 if before else 115-radius-pilot.RADIUS, not before


def schedule(before):
    # Use the downtown player's settings probes and round-trip scoring.
    commands = [
        "r1:LogLoc", "r1:" + pilot.MOVE + "MovementMode", "r1:" + pilot.MOVE + "CurrentFloor",
        "64:GetAll PlayerController Pawn", "65:GetAll CapsuleComponent CapsuleHalfHeight",
        "66:GetAll CapsuleComponent CapsuleRadius", "67:" + pilot.MOVE + "MaxWalkSpeed",
        "68:" + pilot.MOVE + "MaxStepHeight", "69:" + pilot.MOVE + "WalkableFloorAngle",
    ]
    trips, setup = {}, 80
    for key, (x, y, z), yaw, distance, solid in routes(before):
        start = setup + 120
        travel = round(distance * HZ / 150)
        stop = start + travel + (32 if solid else 6)
        reverse = stop + 20
        release = reverse + travel + 6
        end = release + 32
        commands.extend([
            f"{setup}:BugItGo {x:.4f} {y:.4f} {z+125:.4f} 0 {yaw:.6f} 0",
            f"{setup+45}:walk", f"{start-6}:GetAll StaticMeshComponent StaticMesh",
            f"{start-1}:{pilot.COLLISION}", f"{start}:Input.+key W 0.333333",
            f"{stop}:Input.-key W", f"{reverse-1}:{pilot.COLLISION}",
            f"{reverse}:Input.+key S 0.333333", f"{release}:Input.-key S", f"{end}:{pilot.COLLISION}",
        ])
        trips[key] = dict(x=x, y=y, z=z, ux=math.cos(math.radians(yaw)), uy=math.sin(math.radians(yaw)),
                          start=start, stop=stop, reverse=reverse, end=end, distance=distance,
                          open=not solid, speed=150)
        setup = end + 12
    commands.append(f"{setup}:quit")
    return trips, commands, setup+30


def run(before):
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / ("before.log" if before else "after.log")
    trips, commands, frames = schedule(before)
    with playtest.exclusive():
        package = playtest.fingerprint()
        assert package == STAGE.current_playtest().read_text().strip()
        assert package == dt.read(STAGE.LOCAL_PLAYTEST / "city.json")["package"]
        if not before:
            playtest.verify_city(dt.ROOT / dt.PROJECT, package)
        launch = playtest.game_command(STAGE.LOCAL_PLAYTEST / "Windows")
        stamp = log.stat().st_mtime_ns if log.exists() else None
        subprocess.run([
            *launch, dt.LEVEL, *STAGE.STANDALONE_FLAGS, "-RenderOffscreen", "-ResX=480", "-ResY=270",
            "-NoSplash", "-NoSound", "-unattended", "-NoWrite", "-NoSaveConfig", "-nop4",
            "-UserDir=" + str(OUT / "user"), "-abslog=" + str(log),
            "-UseFixedTimeStep", f"-fps={HZ}", "-ExitAfterCsvProfiling",
            f"-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,csvprofile START,csvprofile FRAMES={frames}",
            "-csvExecCmds=" + ",".join(commands),
        ], cwd=launch[0].parent, check=True, timeout=360, creationflags=subprocess.CREATE_NO_WINDOW)
        assert log.stat().st_mtime_ns != stamp
        with log.open(encoding="utf-8", errors="replace") as stream:
            assert dt.LEVEL in next(line for line in stream if "LogLoad: LoadMap: " in line)
        settings, trace = pilot.parse(log, commands)
        runs = {}
        for key, row in trips.items():
            result = score(row, trace)
            result["grade_cm"] = trace[0][row["start"]][2] - pilot.HALF_HEIGHT - 2.15
            runs[key] = result
            print(key, round(result["grade_cm"]), round(result["travel_cm"]), result["issues"])
        failures = {k: v["issues"] for k, v in runs.items() if v["issues"]}
        report = dict(package=package, level=dt.LEVEL, settings=settings,
                      trips=trips, runs=runs, failures=failures)
        log.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        if failures:
            raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", action="store_true", help="Expect the old solid pavilion and absent posts")
    if not __debug__:
        raise RuntimeError("Enable assertions")
    run(parser.parse_args().before)
