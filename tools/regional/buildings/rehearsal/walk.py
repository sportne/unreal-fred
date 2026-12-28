"""Packaged BP_MarketWalker round trips for the selected trial. Run after snapshot.

Use --full for 4.5 m/s instead of 1.5 m/s. Use --read to rescore exactly
the recorded batch schedules without starting the packaged game.
"""

import argparse
import math
import re
import sys
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rehearsal import stage
from wolfe import walk as wolfe

pilot = wolfe.pilot
HZ = wolfe.HZ
OUT = stage.OUT / "walk"
BATCH = 8
TERRAIN = re.compile(r"/Game/World/(?:C3/)?(C\d+)/Meshes/SM_WP_\1_terrain_block_[0-9a-f]{16}")


def street_terrain(door):
    """Use the probe's ordered centerline hits up to the first stair."""
    hits = door["transitions"]
    meshes = [hit["mesh"] for hit in hits]
    assert len(meshes) >= 3 and len(set(meshes)) == len(meshes), meshes
    assert hits[0]["at"] == 0 and all(a["at"] < b["at"] for a, b in zip(hits, hits[1:])), hits
    assert meshes[0] == door["surfaces"]["start"]["mesh"], meshes
    assert meshes[-2:] == [door["surfaces"]["yard"]["mesh"], door["mesh"]], meshes
    for mesh in meshes[1:-1]:
        # Only installed world terrain may divide the yard across tile boundaries.
        assert TERRAIN.fullmatch(mesh), mesh
    return meshes[1:-1]


def plan(doors, speed):
    """Use the Wolfe movement schedule in small groups to fit UE's command line."""
    assert speed in (150, 450) and 0 < len(doors) <= BATCH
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
    trips, setup = {}, 80
    for key, d in doors.items():
        assert not d["issues"], (key, d["issues"])
        side = d.get("lane_cm", 0)
        route, surfaces = d["routes"][str(side)], d["surfaces"]
        x, y, z = route["start"]
        dx, dy = route["door"][0] - x, route["door"][1] - y
        length = math.hypot(dx, dy)
        angle = math.degrees(math.atan2(dy, dx))
        assert length > wolfe.RADIUS and abs(math.remainder(angle - d["yaw"], 360)) < 0.01, key
        ux, uy = dx / length, dy / length
        if side:
            # The side ray may reach an inset panel. The capsule still spans
            # the central stile, so measure its stop against the same plane.
            center = d["routes"]["0"]
            cx, cy, _ = center["start"]
            assert math.hypot(x - cx + side * uy, y - cy - side * ux) < 0.1, key
            length = math.dist(center["start"][:2], center["door"][:2])
        path = math.dist((x, y), surfaces["path"]["point"][:2]) if "path" in surfaces else None
        assert (path is not None) == (d["approach"] == "sidewalk")
        start = setup + 120
        travel = round((length - wolfe.RADIUS) * HZ / speed)
        stop = start + travel + 32
        reverse = stop + 20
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
        trips[key] = {
            "start": start,
            "stop": stop,
            "reverse": reverse,
            "release": release,
            "end": end,
            "sx": x,
            "sy": y,
            "sz": z,
            "ux": ux,
            "uy": uy,
            "length": length,
            "path": path,
            "speed": speed,
            "landing": route["landing"][2],
            "ground": surfaces["start"]["mesh"],
            "owner": d["mesh"],
        }
        if d["approach"] == "street":
            terrain = street_terrain(d)
            trips[key]["before_yard"] = terrain[:-1]
            trips[key]["yard"] = terrain[-1]
        setup = end + 12
    commands.append(f"{setup}:quit")
    return trips, commands, setup + 30


def pending_lanes(probe):
    """Keep the original street key for the center, even when its curb needs confirmation."""
    extra = {}
    for key, door in probe.get("street_doors", {}).items():
        for lane, route in door.get("routes", {}).items():
            if lane != "0" and "curb_pending_packaged_walk" in route:
                side = int(lane)
                assert side in wolfe.probe.LANES and side and door["approach"] == "street"
                extra[f"{key}-lane{side:+d}"] = dict(door, lane_cm=side)
    return extra


def groups(probe):
    """Check the accepted door identities, then batch all required round trips."""
    entries = stage.read(stage.GEOMETRY / "entries.json")
    expected = {
        f"{ref}-{i}": door["id"]
        for ref, data in entries.items()
        for i, door in enumerate(data["design"]["doors"], 1)
    }
    doors = probe["doors"] | probe.get("street_doors", {})
    expected.update(
        {
            f"{ref}-{i}-street": door["id"]
            for ref, data in entries.items()
            for i, door in enumerate(data["design"]["doors"], 1)
            if door.get("side") == "front" and probe["doors"][f"{ref}-{i}"]["approach"] == "yard"
        }
    )
    assert expected == {name: door["door"] for name, door in doors.items()} and doors
    doors.update(pending_lanes(probe))
    names = sorted(doors)
    for first in range(0, len(names), BATCH):
        yield {key: doors[key] for key in names[first : first + BATCH]}


def score(trip, trace):
    if "yard" not in trip:
        return wolfe.score(trip, trace)
    # Keep the raw support sequence for both legs. Only the ordinary Wolfe
    # movement checks see the probed terrain as a single pre-stair surface.
    xyz, modes, floors, collision = trace
    frames = range(trip["start"], trip["end"] + 1)
    supports = [k for k, _ in groupby(floors[n] for n in frames)]
    terrain = [*trip.get("before_yard", ()), trip["yard"]]
    ground, house = trip["ground"], trip["owner"]
    approach = {n: ground if floors[n] in terrain else floors[n] for n in frames}
    result = wolfe.score(trip, (xyz, modes, approach, collision))
    if supports != [ground, *terrain, house, *reversed(terrain), ground]:
        result["issues"].append("unexpected road, yard or stair transition")
    return dict(result, approach="street", supports=supports)


def run(full, read_only):
    from playtest import exclusive, fingerprint

    speed = 450 if full else 150
    label = "full" if full else "walk"
    snap = stage.read(stage.OUT / "snapshot.json")
    assert snap["profile"] == stage.PROFILE
    if stage.PRODUCTION:
        from production.receipt import check_build

        check_build(stage.read(stage.OUT / "cook.json"), snap, stage.common.REPO / "Plugins/FredDevMenu")
    probe = stage.read(stage.OUT / "probe.json")
    assert stage.inputs()[2] == snap["input_sha"] == probe["input_sha"]
    assert (
        not probe["failures"] and probe["level"] == stage.LEVEL and snap["doors"] == len(probe["doors"])
    )
    settings, results = None, {}
    with exclusive():
        if not read_only:
            assert snap["sha"] == stage.common.current_playtest().read_text().strip() == fingerprint()
        for i, doors in enumerate(groups(probe)):
            trips, commands, frames = plan(doors, speed)
            log = OUT / f"{label}_{i:02}.log"
            receipt = {
                "package": snap["sha"],
                "input_sha": snap["input_sha"],
                "speed_cm_s": speed,
                "commands_sha": stage.common.digest(commands),
            }
            if not read_only:
                print("Running", label, *trips, flush=True)
                wolfe.run(log, commands, frames)
                stage.write(log.with_suffix(".json"), receipt)
            assert stage.read(log.with_suffix(".json")) == receipt
            current, trace = pilot.parse(log, commands)
            assert settings is None or settings == current
            settings = current
            for name, trip in trips.items():
                assert name not in results
                results[name] = score(trip, trace)
    streets = probe["street_doors"] | pending_lanes(probe)
    assert results.keys() == probe["doors"].keys() | streets.keys()
    report = {
        "package": snap["sha"],
        "input_sha": snap["input_sha"],
        "speed_cm_s": speed,
        "settings": settings,
        "hz": HZ,
        "runs": {k: results[k] for k in probe["doors"]},
        "street_runs": {k: results[k] for k in streets},
    }
    stage.write(OUT / (label + ".json"), report)
    failed = {k: v["issues"] for k, v in results.items() if v["issues"]}
    print(f"{speed} cm/s, {len(results)} round trips, {len(failed)} flagged", failed)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks must be enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    run(args.full, args.read)
