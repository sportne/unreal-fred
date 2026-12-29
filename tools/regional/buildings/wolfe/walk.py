"""Six closed-door W/S round trips in the staged Wolfe6 Development build.

Run with desktop Python after the matching probe and package, for example
    python -B tools/regional/buildings/wolfe/walk.py light

Use --read to score the existing log without starting the game.
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from approaches import walk as pilot

if __package__:
    from . import ue_probe as probe
else:
    import ue_probe as probe


GAME = probe.ROLL.parent / "LocalPlaytest/Windows/Engine/Binaries/Win64/UnrealGame.exe"
PROJECT = r"..\..\..\Fredericksburg\Fredericksburg.uproject"
HZ, RADIUS, HALF = pilot.HZ, pilot.RADIUS, pilot.HALF_HEIGHT


def plan(data, speed):
    """Schedule the actual character to settle, walk, stop, then back out."""
    move, collision = pilot.MOVE, pilot.COLLISION
    commands = [
        "r1:LogLoc",
        "r1:" + move + "MovementMode",
        "r1:" + move + "CurrentFloor",
        "64:GetAll PlayerController Pawn",
        "65:GetAll CapsuleComponent CapsuleHalfHeight",
        "66:GetAll CapsuleComponent CapsuleRadius",
        "67:" + move + "MaxWalkSpeed",
        "68:" + move + "MaxStepHeight",
        "69:" + move + "WalkableFloorAngle",
    ]
    strength = " 0.333333" if speed == 150 else ""
    trips = {}
    setup = 80
    for key, d in data["doors"].items():
        if d["issues"]:
            raise ValueError(f"{key} probe flagged {d['issues']}")
        center = d["routes"]["0"]
        x, y, z = center["start"]
        dx, dy = center["door"][0] - x, center["door"][1] - y
        length = math.hypot(dx, dy)
        angle = math.degrees(math.atan2(dy, dx))
        if abs(angle - d["yaw"]) > 0.01:
            raise ValueError(f"Unexpected approach direction at {key}")
        start = setup + 120
        travel = round((length - RADIUS) * HZ / speed)
        stop = start + travel + 32
        reverse = stop + 20
        # Same measured acceleration and braking allowance as approaches/walk.py.
        release = reverse + travel + 6
        end = release + 32
        commands.extend(
            [
                f"{setup}:BugItGo {x:.4f} {y:.4f} {z + 110:.4f} 0 {angle:.6f} 0",
                f"{setup + 45}:walk",
                f"{start - 6}:GetAll StaticMeshComponent StaticMesh",
                f"{start - 1}:{collision}",
                f"{start}:Input.+key W{strength}",
                f"{stop}:Input.-key W",
                f"{reverse - 1}:{collision}",
                f"{reverse}:Input.+key S{strength}",
                f"{release}:Input.-key S",
                f"{end}:{collision}",
            ]
        )
        surfaces = d["surfaces"]
        # A point halfway along the paved strip has a full capsule of clearance
        # from both joints. The 324 side door has a yard instead of a paved walk.
        path = (
            math.dist((x, y), surfaces["path"]["point"][:2])
            if "path" in surfaces
            else None
        )
        trips[key] = {
            "start": start,
            "stop": stop,
            "reverse": reverse,
            "release": release,
            "end": end,
            "sx": x,
            "sy": y,
            "sz": z,
            "ux": dx / length,
            "uy": dy / length,
            "length": length,
            "path": path,
            "speed": speed,
            "landing": center["landing"][2],
            "ground": surfaces["start"]["mesh"],
            "owner": d["mesh"],
        }
        setup = end + 12
    if set(trips) != {"317-1", "319-1", "319-2", "320-1", "324-1", "324-2"}:
        raise ValueError("Expected all Wolfe Street entries")
    commands.append(f"{setup}:quit")
    return trips, commands, setup + 30


def run(log, commands, frames):
    from playtest import game_command

    log.parent.mkdir(parents=True, exist_ok=True)
    launch = game_command(pilot.stage.LOCAL_PLAYTEST / "Windows")
    cmd = [
        *launch,
        probe.LEVEL,
        *pilot.stage.STANDALONE_FLAGS,
        "-nullRHI",
        "-NoSplash",
        "-nosound",
        "-unattended",
        "-NoWrite",
        "-NoSaveConfig",
        "-nop4",
        "-UserDir=" + str(log.parent / "user"),
        "-abslog=" + str(log),
        "-UseFixedTimeStep",
        f"-fps={HZ}",
        "-ExitAfterCsvProfiling",
        f"-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,csvprofile START,csvprofile FRAMES={frames}",
        "-csvExecCmds=" + ",".join(commands),
    ]
    subprocess.run(
        cmd,
        cwd=launch[0].parent,
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=240,
        check=True,
    )


def score(p, trace):
    """Check each movement tick, including support on the installed package meshes."""
    xyz, modes, floors, collision = trace
    start, stop, reverse, release, end = (
        p[k] for k in ("start", "stop", "reverse", "release", "end")
    )
    frames = range(start, end + 1)
    issues = []
    if not all(collision[n] for n in (start - 1, reverse - 1, end)):
        issues.append("collision off")
    if any(modes[n] != "MOVE_Walking" or not floors[n] for n in frames):
        issues.append("lost walkable support")
    if floors[start] != p["ground"] or floors[end] != p["ground"]:
        issues.append("wrong start or return surface")
    if any(floors[n] != p["owner"] for n in range(stop, reverse + 1)):
        issues.append("wrong landing")
    if any(floors[n] not in (p["ground"], p["owner"]) for n in frames):
        issues.append("unexpected floor mesh")
    # The strip, steps and landing are one component. Once on it, a fallback
    # to the old terrain can hide a hole even when the midpoint is supported.
    on_site = [n for n in frames if floors[n] == p["owner"]]
    if on_site and on_site[-1] - on_site[0] + 1 != len(on_site):
        issues.append("interrupted path or stair support")
    u, v = p["ux"], p["uy"]
    along = {n: (xyz[n][0] - p["sx"]) * u + (xyz[n][1] - p["sy"]) * v for n in frames}
    drift = max(
        abs((xyz[n][1] - p["sy"]) * u - (xyz[n][0] - p["sx"]) * v) for n in frames
    )
    if p["path"] is not None:
        for a, b in ((start, stop), (reverse, end)):
            middle = min(range(a, b + 1), key=lambda n: abs(along[n] - p["path"]))
            if abs(along[middle] - p["path"]) > 5 or floors[middle] != p["owner"]:
                issues.append("missed paved walk")
    if (
        math.dist(xyz[start][:2], (p["sx"], p["sy"])) > 1
        or abs(xyz[start][2] - HALF - 2.15 - p["sz"]) > 4
    ):
        issues.append("off start")
    door = p["length"] - along[stop]
    if (
        abs(door - RADIUS) > 2
        or p["length"] - max(along.values()) < RADIUS - 1
        or abs(xyz[stop][2] - HALF - 2.15 - p["landing"]) > 4
    ):
        issues.append("missed closed door")
    returned = math.dist(xyz[start], xyz[end])
    if returned > 6 or drift > 2:
        issues.append("left route")
    # Exclude acceleration, coasting and the last partial tick into the leaf.
    advance = p["speed"] / HZ
    cruise = [
        along[n + 1] - along[n]
        for n in range(start + 18, stop)
        if p["length"] - along[n] > RADIUS + advance + 0.2
    ]
    cruise += [along[n] - along[n + 1] for n in range(reverse + 18, release)]
    if not cruise or min(cruise) < advance * 0.95:
        issues.append("hesitation")
    dz = max(abs(xyz[n + 1][2] - xyz[n][2]) for n in range(start, end))
    if dz > probe.MAX_RISE or any(
        abs(along[n + 1] - along[n]) > advance + 0.1 for n in range(start, end)
    ):
        issues.append("movement discontinuity")
    return {
        "issues": issues,
        "frames": len(frames),
        "approach": "yard" if p["path"] is None else "sidewalk",
        "supports": sorted({floors[n] or "missing" for n in frames}),
        "door_gap_cm": round(door, 2),
        "return_error_cm": round(returned, 2),
        "lateral_drift_cm": round(drift, 2),
        "min_cruise_cm_s": round(min(cruise, default=0) * HZ, 2),
        "max_tick_z_cm": round(dz, 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("light", "mixed", "detailed", "palette", "pairs", "lod", "pairlod"))
    parser.add_argument(
        "--read", action="store_true", help="Rescore without running the game"
    )
    parser.add_argument(
        "--full", action="store_true", help="Use unscaled 4.5 m/s input"
    )
    args = parser.parse_args()
    speed = 450 if args.full else 150
    folder = probe.ROOT / "walk" / args.profile
    log = folder / ("full.log" if args.full else "walk.log")
    data = probe.read(probe.ROOT / "probes" / (args.profile + ".json"))
    if data["profile"] != args.profile or data["level"] != probe.LEVEL:
        raise ValueError("Unexpected commandlet record")
    trips, commands, frames = plan(data, speed)
    if not args.read:
        run(log, commands, frames)
    settings, trace = pilot.parse(log, commands)
    results = {name: score(trip, trace) for name, trip in trips.items()}
    report = {
        "profile": args.profile,
        "settings": settings,
        "hz": HZ,
        "speed_cm_s": speed,
        "runs": results,
    }
    log.with_suffix(".json").write_text(json.dumps(report, indent=2, allow_nan=False))
    failed = {name: rec["issues"] for name, rec in results.items() if rec["issues"]}
    print(
        f"{args.profile} at {speed} cm/s, {len(results)} round trips, {len(failed)} flagged",
        failed,
    )
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
