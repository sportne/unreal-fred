"""Walk the paths2 review cases in isolated Windows Development packages.

Run python -B tools/regional/approaches/walk_routes.py control or trial.
Repeat with --full for 4.5 m/s. Use --read to rescore an existing log.
The optional base command runs the trial trajectories on unmodified R11E.
"""

import argparse
import json
import math
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

import walk
from walk import COLLISION, HALF_HEIGHT, HZ, MOVE, RADIUS, read

PILOT = walk.ROOT / "paths2"
OUT = PILOT / "walk"
FLOOR_INTERVAL = 2


def select_routes(sites, trial, installed, roster):
    """Use a build's own walk when present. A yard crossing follows the trial route."""
    routes = {}
    for site in sites:
        row = installed[site]
        expected = "hold" if roster[site]["control"] else "fit"
        if row["status"] != expected:
            raise ValueError(f"{site} fit and installed roster disagree")
        routes[site] = row if row["status"] == "fit" else trial[site]
        # Compare the same interval of grade before and after a raised landing.
        if trial[site].get("steps") and not routes[site].get("steps"):
            routes[site] = dict(routes[site], step_station_m=trial[site]["step_station_m"])
    return routes


def xy(point):
    """Horizontal location in Unreal cm. Complex numbers let us rotate the input axes."""
    return complex(100 * point[0], -100 * point[1])


def waypoints(row, door):
    """Follow sidewalk or driveway, bend, lowest tread and closed door, in that order."""
    driveway = row.get("driveway_anchor")
    anchor = row.get("onward_sidewalk") or driveway or row.get("sidewalk")
    if not anchor:
        raise ValueError("Missing sidewalk or driveway start")
    lip, toe = xy(row["end"]), xy(row["toe"])
    leaf = complex(*door["ray"]["impact"][:2])
    if abs(leaf - toe) <= RADIUS:
        raise ValueError("No room on the landing")
    facing = (leaf - toe) / abs(leaf - toe)
    path = [xy(anchor)]
    if driveway and row.get("onward_sidewalk"):
        path.append(xy(driveway))
    path.append(lip)
    lip_index = len(path) - 1
    if row.get("via"):
        path.append(xy(row["via"]))
    path.extend((toe, leaf - RADIUS * facing))
    distances = [abs(b - a) for a, b in pairwise(path)]
    if min(distances) <= 0:
        raise ValueError("Duplicate waypoint")
    limits = sum(distances[:lip_index]), sum(distances[:-1])
    # Preserve full speed through every straight joint, including the stair toe.
    points = []
    for p in path:
        if len(points) >= 2:
            a, b = points[-2:]
            local = (p - b) / (b - a)
            if local.real > 0 and abs(local.imag) < 0.001 * abs(local):
                points.pop()
        points.append(p)
    return points, facing, limits, 100 * (anchor[2] - 10)


@dataclass
class Leg:
    origin: complex
    target: complex
    station: float
    start: int
    release: int
    end: int


def plan(fits, sites, doors, full):
    floor = f"r{FLOOR_INTERVAL}:" + MOVE
    schedule = [
        "r1:LogLoc",
        floor + "MovementMode",
        floor + "CurrentFloor",
        "64:GetAll PlayerController Pawn",
        "65:GetAll CapsuleComponent CapsuleHalfHeight",
        "66:GetAll CapsuleComponent CapsuleRadius",
        "67:" + MOVE + "MaxWalkSpeed",
        "68:" + MOVE + "MaxStepHeight",
        "69:" + MOVE + "WalkableFloorAngle",
    ]
    speed = 450 if full else 150
    setup = 80
    trips = {}
    for site, review in sites.items():
        row, door = fits[site], doors[site]
        if review["control"] and not (row.get("sidewalk") or row.get("driveway_anchor")):
            continue
        if not review["control"] and row["status"] != "fit":
            raise ValueError(f"{site} is not a fitted path")
        points, facing, limits, z = waypoints(row, door)
        start = setup + 72
        yaw = math.degrees(math.atan2(facing.imag, facing.real))
        p = points[0]
        schedule.extend(
            [
                f"{setup}:BugItGo {p.real:.4f} {p.imag:.4f} {z + 110:.4f} 0 {yaw:.6f} 0",
                f"{setup + 30}:walk",
                f"{start - 6}:GetAll StaticMeshComponent StaticMesh",
            ]
        )
        legs = []
        station = 0
        for sign, route in [(1, points), (-1, points[::-1])]:
            for a, b in pairwise(route):
                distance = abs(b - a)
                # The pawn takes ~9 ticks to accelerate and coasts ~3 ticks on release.
                # Push against the closed leaf, then brake to rest at each direction change.
                release = start + round(distance * HZ / speed + 6.2)
                if sign == 1 and b == points[-1]:
                    release += 24
                leg = Leg(a, b, station, start, release, release + 30)
                vector = (b - a) / distance / facing * (speed / 450)
                keys = [
                    (v, k)
                    for v, k in (
                        (vector.real, "W" if vector.real > 0 else "S"),
                        (vector.imag, "D" if vector.imag > 0 else "A"),
                    )
                    if abs(v) > 0.00001
                ]
                schedule.append(f"{start - 1}:{COLLISION}")
                schedule.extend(f"{start}:Input.+key {k} {abs(v):.7f}" for v, k in keys)
                schedule.extend(f"{release}:Input.-key {k}" for v, k in keys)
                legs.append(leg)
                start = leg.end + 1
                station += sign * distance
        schedule.append(f"{legs[-1].end}:{COLLISION}")
        # Step stations are measured from the toe out towards the sidewalk.
        step = limits[1] - 100 * row["step_station_m"] if "step_station_m" in row else None
        trips[site] = {
            "legs": legs,
            "z": z,
            "limits": limits,
            "speed": speed,
            "step": step,
            "raised": bool(row.get("steps")),
            "owner": door["expected"].split(".")[0],
            "landing": door["surfaces"]["15"]["impact"][2],
        }
        setup = legs[-1].end + 12
    if not trips:
        raise ValueError("No review site has a known start")
    schedule.append(f"{setup}:quit")
    return trips, schedule, setup + 30


def step_profile(samples):
    """Measure the pawn at five fixed stations, irrespective of input speed and direction."""
    samples = sorted(samples)
    heights = []
    for cm in (-40, -20, 0, 20, 40):
        for (a, za), (b, zb) in pairwise(samples):
            if a <= cm <= b and b > a:
                heights.append(za + (zb - za) * (cm - a) / (b - a))
                break
        else:
            return []
    return [round(z - heights[0], 1) for z in heights]


def score(trip, trace, fitted):
    xyz, modes, floors, collision = trace
    legs = trip["legs"]
    halfway = len(legs) // 2
    door_leg = legs[halfway - 1]
    start, end = legs[0].start, legs[-1].end
    frames = range(start, end + 1)
    samples = range(start + (-start % FLOOR_INTERVAL), end + 1, FLOOR_INTERVAL)
    issues = []
    if not collision[end] or not all(collision[leg.start - 1] for leg in legs):
        issues.append("collision off")
    if any(modes[n] != "MOVE_Walking" or not floors[n] for n in samples):
        issues.append("lost walkable support")
    if floors[samples[0]] != floors[samples[-1]]:
        issues.append("changed start support")
    if any(floors[n] != trip["owner"] for n in samples if door_leg.release <= n <= door_leg.end):
        issues.append("wrong landing")

    def feet(n):
        return xyz[n][2] - HALF_HEIGHT - 2.15  # Walking maintains a small floor gap.

    def pos(n):
        return complex(*xyz[n][:2])

    if abs(pos(start) - legs[0].origin) > 10 or abs(feet(start) - trip["z"]) > 10:
        issues.append("off start")
    facing = (door_leg.target - door_leg.origin) / abs(door_leg.target - door_leg.origin)
    gap = RADIUS + ((door_leg.target - pos(door_leg.end)) / facing).real
    if abs(gap - RADIUS) > 6 or abs(feet(door_leg.end) - trip["landing"]) > 8:
        issues.append("missed door")
    returned = math.dist(xyz[start], xyz[end])
    errors = [abs(pos(leg.end) - leg.target) for leg in legs]
    if returned > 15 or max(errors) > 15:
        issues.append("missed turn or return")

    mesh = "/Game/R11Paths/SM_Path_" + trip["owner"].split("_")[-1]
    lip, toe = trip["limits"]
    interior = [Counter(), Counter()]
    contacts = [0, 0]
    step_samples = [[], []]
    drift = 0
    speeds = []
    for i, leg in enumerate(legs):
        direction = int(i >= halfway)
        axis = leg.target - leg.origin
        length = abs(axis)
        unit = axis / length
        along = {}
        for n in range(leg.start, leg.end + 1):
            local = (pos(n) - leg.origin) / unit
            along[n] = local.real
            drift = max(drift, abs(local.imag))
            station = leg.station + (-local.real if direction else local.real)
            if trip["step"] is not None:
                step_samples[direction].append((station - trip["step"], feet(n)))
            if n not in samples:
                continue
            contacts[direction] += floors[n] == mesh
            # The capsule can already rest on a tread or sidewalk at a join.
            if lip + RADIUS <= station <= toe - RADIUS:
                interior[direction][floors[n] or "missing"] += 1
        # A slow tick on a riser is fine. Look for sustained loss of progress
        # during cruise, excluding acceleration and the push on the closed door.
        for n in range(leg.start + 18, leg.release - 5):
            if leg is not door_leg or length - along[n] > 6 * trip["speed"] / HZ + 6:
                speeds.append((along[n + 6] - along[n]) * HZ / 6)
    if drift > 15:
        issues.append("left route")
    if speeds and min(speeds) < 0.6 * trip["speed"]:
        issues.append("stalled during cruise")
    dz = max(abs(xyz[n + 1][2] - xyz[n][2]) for n in range(start, end))
    dx = max(abs(pos(n + 1) - pos(n)) for n in range(start, end))
    if dz > 45 or dx > trip["speed"] / HZ + 3:
        issues.append("movement discontinuity")

    actual = {floors[n] for n in samples if (floors[n] or "").startswith("/Game/R11Paths/")}
    if actual != ({mesh} if fitted else set()) or (fitted and not min(contacts)):
        issues.append("unexpected path support")
    if fitted and any(set(counts) - {mesh} for counts in interior):
        issues.append("wrong interior support")
    if fitted and toe - lip > 2 * RADIUS + FLOOR_INTERVAL * trip["speed"] / HZ and not all(interior):
        issues.append("missing interior coverage")
    # Both original slopes gain >8 cm over 80 cm. Look for a concentrated rise
    # within that span. At up to 18% grade the old ramps gain ~3.6 cm per 20 cm.
    profiles = [step_profile(p) for p in step_samples] if trip["step"] is not None else []
    if profiles and not all(profiles):
        issues.append("missed step measurement")
    elif fitted and trip["raised"] and any(max(b - a for a, b in pairwise(p)) < 6 for p in profiles):
        issues.append("missed raised landing")
    return {
        "issues": issues,
        "frames": len(frames),
        "floor_samples": len(samples),
        "turns": halfway - 1,
        "path_contacts": contacts,
        "route_m": round((door_leg.station + abs(door_leg.target - door_leg.origin) + RADIUS) / 100, 2),
        "rise_across_step_80cm": [p[-1] for p in profiles if p],
        "height_profile_every_20cm": profiles,
        "interior_support": interior,
        "interior_cm": round(max(0, toe - lip - 2 * RADIUS), 1),
        "door_gap_cm": round(gap, 1),
        "return_error_cm": round(returned, 1),
        "waypoint_errors_cm": [round(e, 1) for e in errors],
        "lateral_drift_cm": round(drift, 1),
        "min_cruise_cm_s": round(min(speeds), 1) if speeds else None,
        "max_tick_z_cm": round(dz, 1),
        "supports": sorted({floors[n] or "missing" for n in samples}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", choices=("base", "control", "trial"))
    parser.add_argument("--full", action="store_true", help="Use 4.5 m/s input")
    parser.add_argument("--read", action="store_true", help="Rescore the existing log only")
    args = parser.parse_args()
    sites = read(PILOT / "review.json")
    trial = read(PILOT / "fit/paths.json")
    pilot = read(PILOT / "pilot.json")
    if any(sites[k]["control"] != pilot[k]["control"] for k in sites):
        raise ValueError("Review and installation rosters disagree about controls")
    folder = PILOT / "control" if args.build == "control" else PILOT
    roster = read(folder / "pilot.json")
    fits = select_routes(sites, trial, read(folder / "fit/paths.json"), roster)
    planned = {k: roster[k] for k in sites}
    trips, schedule, frames = plan(fits, planned, read(walk.BASE / "probe.json")["doors"], args.full)
    package = walk.BASE if args.build == "base" else folder / "engine"
    build_id = read(package / "audit.json")["build_id"]
    name = args.build + ("_full" if args.full else "")
    log = OUT / f"{name}.log"
    if not args.read:
        walk.run(package, log, schedule, frames)
    settings, trace = walk.parse(log, schedule)
    runs = {}
    for site, trip in trips.items():
        row = fits[site]
        fitted = args.build != "base" and not roster[site]["control"]
        runs[site] = dict(
            code=sites[site]["code"],
            kind=row.get("kind", "straight"),
            steps=row.get("steps", 0) if fitted else 0,
            fitted=fitted,
            **score(trip, trace, fitted),
        )
    skipped = [k for k in sites if k not in trips]
    yards = [r["code"] for r in runs.values() if not r["fitted"]]
    report = {
        "build_id": build_id,
        "hz": HZ,
        "floor_hz": HZ // FLOOR_INTERVAL,
        "speed_cm_s": 450 if args.full else 150,
        "no_path_yard_crossings": yards,
        "settings": settings,
        "skipped_no_start": skipped,
        "runs": runs,
    }
    log.with_suffix(".json").write_text(json.dumps(report, allow_nan=False))
    failed = {k: r["issues"] for k, r in runs.items() if r["issues"]}
    print(f"{name} {len(runs)} round trips, {len(skipped)} skipped, {len(failed)} flagged", failed)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
