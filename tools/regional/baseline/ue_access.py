"""Read-only UE commandlet checks for the staged or installed downtown.

Use after downtown.py verify. Run access.py on desktop before this script.
Distances are cm. Sweeps check geometry. access_walk.py exercises the pawn.
"""

from itertools import pairwise
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "buildings")]
import downtown as dt
from fixture import fixture
from rehearsal.ue_probe import probe_actors
from wolfe.ue_probe import ANGLE, HALF, RADIUS


def up(p, dz):
    return p[0], p[1], p[2] + dz


def query(u, world):
    def trace(a, b, capsule=False):
        args = world, u.Vector(*a), u.Vector(*b)
        flags = u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE
        hit = (u.SystemLibrary.capsule_trace_single(*args, RADIUS, HALF, *flags)
               if capsule else u.SystemLibrary.line_trace_single(*args, *flags))
        if not hit:
            return None
        data = hit.to_dict()
        comp = data["hit_component"]
        tag = next((t for t in ("DT_Shell", "DT_Street") if comp.component_has_tag(t)), "")
        return dict(actor=data["hit_actor"].get_actor_label(), tag=tag,
                    z=data["impact_point"].z, normal=data["impact_normal"].z,
                    point=data["impact_point"].to_tuple(),
                    distance=data["distance"])
    return trace


def check_hit(hit, owner, tag, expected, tolerance):
    if not hit or (hit["actor"], hit["tag"]) != (owner, tag):
        raise ValueError(f"Expected {owner}/{tag}, hit {hit}")
    if abs(hit["distance"] - expected) > tolerance:
        raise ValueError(f"Expected {expected:.1f} ± {tolerance} cm, hit {hit}")


def uphill_stop(trace, p, floor_z, leaf):
    """Re-sweep to the closed leaf following the actual uphill walk."""
    length = math.dist(p[:2], leaf[:2])
    dx, dy = [(b-a) / length for a, b in zip(p[:2], leaf[:2])]
    a = p
    prior_d = 0
    # Cover the expected contact plus a small overshoot to detect a miss.
    span = length - RADIUS + 6
    count = math.ceil(span / 5)
    for i in range(1, count + 1):
        d = i * span / count
        xy = p[0] + dx*d, p[1] + dy*d
        ground = trace((*xy, floor_z+12), (*xy, floor_z-12))
        if (not ground or ground["normal"] < math.cos(math.radians(ANGLE))
                or abs(ground["z"] - floor_z) > 5):
            raise ValueError(f"Missing walkable support at {xy}, hit {ground}")
        floor_z = ground["z"]
        b = (*xy, floor_z + HALF + 3)
        hit = trace(a, b, True)
        if hit:
            return dict(hit, distance=prior_d + hit["distance"] * (d-prior_d) / math.dist(a, b))
        a, prior_d = b, d
    return None


def route(trace, stations, wall):
    centers, heights, seam = [], [], []
    edge_support = []
    curb_steps = []
    overhead = []
    minimum_normal = math.cos(math.radians(ANGLE))
    max_delta = 0
    for i, p in enumerate(stations):
        hit = trace(up(p, 50), up(p, -60))
        if hit and hit["normal"] < minimum_normal and hit["actor"] == "SM_WP_C1_terrain_block":
            # At the far Amelia curbs the retained 4 cm bevel itself is
            # steep. Check the actual gutter and curb top as a small step.
            a, b = stations[max(i-1, 0)], stations[min(i+1, len(stations)-1)]
            span = math.dist(a[:2], b[:2])
            sides = []
            for offset in (-5, 5):
                q = [x + offset * (v-u) / span for x, u, v in zip(p, a, b)]
                sides.append(trace(up(q, 20), up(q, -20)))
            if (not all(r and r["normal"] >= minimum_normal for r in sides)
                    or abs(sides[0]["z"] - sides[1]["z"]) > 10
                    or any(abs(r["z"] - hit["z"]) > 10 for r in sides)):
                raise ValueError(f"Unsafe curb at {i} {p}, hit {hit}")
            curb_steps.append(i)
        elif not hit or hit["normal"] < minimum_normal:
            # Only a matching pair of walkable supports either side of a
            # triangle join can replace a missing or steep ray. Sweep it too.
            a, b = stations[max(i-1, 0)], stations[min(i+1, len(stations)-1)]
            sides = []
            span = math.dist(a[:2], b[:2])
            for offset in (-1, 1):
                q = [x + offset * (v-u) / span for x, u, v in zip(p, a, b)]
                sides.append(trace(up(q, 50), up(q, -60)))
            if (not all(r and r["normal"] >= minimum_normal for r in sides)
                    or abs(sides[0]["z"] - sides[1]["z"]) > 6):
                raise ValueError(f"Unsupported or too steep at {i} {p}, hit {hit}")
            hit = sides[0]
            seam.append(i)
        z = hit["z"]
        max_delta = max(max_delta, abs(z - p[2]))
        # Allow for original landings beside doors and the new bevels.
        if abs(z - p[2]) > (45 if wall and hit["tag"] == "DT_Shell" else 12):
            raise ValueError(f"Unexpected grade at {i} {p}, hit {hit}")
        if heights and abs(z - heights[-1]) > 45:
            raise ValueError(f"Over-height step at {i} {p}")
        heights.append(z)
        # Locate the rounded foot on the real stair edge or crossfall before
        # sweeping along it. Reject penetration or support on a raised prop.
        support = trace(up(p, z - p[2] + HALF + 48), up(p, z - p[2] + HALF - 12), True)
        if (support and support["distance"] == 0 and support.get("tag") == "DT_Shell"
                and support["z"] - z > 2 * HALF + 8):
            # The high trace can start inside a canopy above the pawn.
            # Try again with 8 cm of headroom and reject any penetration.
            support = trace(up(p, z - p[2] + HALF + 8), up(p, z - p[2] + HALF - 12), True)
            if not support or support["distance"] <= 0:
                raise ValueError(f"Insufficient headroom at {i} {p}, hit {support}")
            support = dict(support, distance=support["distance"] + 40)
            overhead.append(i)
        # A rounded foot can reach the next tread before the centre ray.
        # Only an actual door landing can justify a lift above curb height.
        landing = wall and support and support["tag"] == "DT_Shell"
        if not support or not (3 if landing else 36) <= support["distance"] <= 55:
            raise ValueError(f"Capsule support at {i} {p}, hit {support}")
        if support["normal"] < minimum_normal:
            # A riser may supply the edge contact. Confirm a walkable tread
            # at the same height immediately beyond the contact, not below it.
            point = support["point"]
            span = math.dist(p[:2], point[:2])
            if not 1 <= span <= RADIUS + 1:
                raise ValueError(f"Steep capsule support at {i} {p}, hit {support}")
            q = [x + 2 * (x-y) / span for x, y in zip(point[:2], p[:2])] + [point[2]]
            tread = trace(up(q, 5), up(q, -5))
            if not tread or tread["normal"] < minimum_normal or abs(tread["z"] - point[2]) > 3:
                raise ValueError(f"No walkable tread at {i} {p}, hit {support}")
            edge_support.append(i)
        centers.append((p[0], p[1], z + HALF + 48 - support["distance"] + 3))
    for i, (a, b) in enumerate(pairwise(centers)):
        hit = trace(a, b, True)
        if hit:
            raise ValueError(f"Blocked at {i} {a}, hit {hit}")
    result = dict(samples=len(centers), max_step=max(abs(a-b) for a,b in pairwise(heights)),
                  max_grade_difference=max_delta, seam_checks=seam, edge_support=edge_support,
                  curb_steps=curb_steps, overhead_rechecks=overhead,
                  start=[*stations[0][:2], heights[0]], end=[*stations[-1][:2], heights[-1]])
    if wall:
        p = centers[-1]
        x, y, z = wall["leaf"]
        back = x + .25 * (x-p[0]), y + .25 * (y-p[1])
        dist = math.dist(p[:2], (x,y))
        ray = trace((*p[:2], z + 100), (*back, z + 100))
        check_hit(ray, wall["owner"], "DT_Shell", dist, 10)
        stop = trace(p, (*back, p[2]), True)
        if stop and stop["actor"] == "SM_WP_C1_terrain_block":
            stop = uphill_stop(trace, p, heights[-1], wall["leaf"])
            result["followed_grade"] = True
        # A narrow leaf can stop the walker at its projecting jamb.
        check_hit(stop, wall["owner"], "DT_Shell", dist - RADIUS, dist - 45)
        if stop["distance"] < 9 or stop["distance"] > dist - RADIUS + 10:
            raise ValueError(f"Unexpected stop {stop} outside the closed door at {wall}")
        if abs(z - heights[-1]) > 45:
            raise ValueError(f"Threshold {z - heights[-1]:.1f} above last support")
        result.update(door_distance=ray["distance"], stop=stop["distance"],
                      threshold=z - heights[-1])
    return result


def main():
    import unreal as u

    assert __debug__
    root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert root in (dt.STAGE, dt.ROOT)
    stage = root == dt.STAGE
    version = "trial" if stage else "root"
    plan = dt.read(dt.OUT / "access-plan.json")
    assert plan["inputs"] == dt.sha(dt.OUT / "inputs.json")
    verification = dt.read(dt.OUT / ("verify.json" if stage else "checkout.json"))
    assert verification["input_sha"] == plan["inputs"]
    assert dt.changes(root / dt.PROJECT, verification) == dt.read(dt.OUT / "changes.json")
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(dt.LEVEL)
    owners = set(dt.read(dt.OUT / "inputs.json")["actors"])
    # Include the old regional collision cells, not just the three hosts.
    actors = list(probe_actors(u, owners, [(-16000, 16000, -17000, 17000)]))
    for label, actor in actors:
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh or c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION:
                continue
            c.static_mesh.get_num_triangles(0)
            assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN) == (
                c.get_collision_response_to_channel(u.CollisionChannel.ECC_VISIBILITY)), label
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    trace = query(u, world)
    report = dict(project=str(root), level=dt.LEVEL, actors=len(actors),
                  plan=dt.sha(dt.OUT / "access-plan.json"), inputs=plan["inputs"],
                  roofs={}, blockers={}, routes={}, failures={})
    for name, row in plan["roofs"].items():
        try:
            hit = trace(up(row["point"], 10), up(row["point"], -10))
            check_hit(hit, row["owner"], "DT_Shell", 10, 3)
            report["roofs"][name] = hit
        except ValueError as err:
            report["failures"][name] = str(err)
    for name, row in plan["blockers"].items():
        try:
            report["blockers"][name] = fixture(trace, row)
        except ValueError as err:
            report["failures"][name] = str(err)
    for name, row in plan["routes"].items():
        try:
            report["routes"][name] = route(trace, row, plan["walls"].get(name))
        except ValueError as err:
            report["failures"][name] = str(err)
    dt.write(dt.OUT / f"access-{version}.json", report)
    u.log(f"Downtown access {version}: {len(report['routes'])} routes, "
          f"{len(report['blockers'])} blockers, {len(report['roofs'])} retained roofs")
    assert not report["failures"], report["failures"]


if __name__ == "__main__":
    main()
