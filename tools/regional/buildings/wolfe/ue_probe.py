"""Read-only M6 collision checks in a fresh UE Python commandlet.

Use the staged Wolfe6 project after installation, with WOLFE6_PROFILE set.
Coordinates and results are in UE cm. Clearance sweeps follow measured ground
and allow for the rounded capsule foot. They do not simulate CharacterMovement.
"""

import itertools
import json
import math
import os
from collections import namedtuple
from pathlib import Path

ROLL = Path(__file__).resolve().parents[4] / "Saved/regional-rollout"
ROOT = ROLL / "Wolfe6"
LEVEL = "/Game/World/Regional/L_RegionalStream"
NUMBERS = ("317", "319", "320", "324")
# BP_MarketWalker settings measured by regional/approaches/walk.py.
RADIUS, HALF, MAX_RISE, ANGLE = 34, 88, 45, 44.765
INTERVAL = 5
LANES = (-8, 0, 8)
JOINT_PAD = 3  # cm to either side, clear of the buried lip and shared triangle edge
Hit = namedtuple("Hit", "actor mesh point normal_z distance material")


def read(path):
    return json.loads(path.read_bytes())


def xyz(site, x, y, z):
    """M5 site coordinates in metres to Unreal world cm."""
    east, north, elevation = site["frame"]["origin"]
    a, b = site["frame"]["right"]
    return (
        100 * (east + a * x - b * y),
        -100 * (north + b * x + a * y),
        100 * (elevation + z - 10),
    )


class Entry:
    def __init__(self, site, door, landing, mesh):
        self.site, self.door, self.landing, self.mesh = site, door, landing, mesh
        self.floor_depth = 260  # cm below the threshold
        x, y, z = door["loc"]
        self.origin = xyz(site, x, y, z)
        theta = math.radians(door["yaw"])
        a, b = site["frame"]["right"]
        self.out = (
            a * math.sin(theta) + b * math.cos(theta),
            a * math.cos(theta) - b * math.sin(theta),
        )
        self.toe = 100 * math.dist(landing["toe"], (x, y))
        self.leaf = 100 * door["depth"] + 3.5
        self.front = door["side"] == "front"
        if self.front:
            self.start = 100 * (y - sum(site["walk"]) / 2)
            self.road = 100 * (y - site["curb_y"]) + 120
        else:
            self.start = self.toe + 100  # Service door at 324 opens into the yard.

    def at(self, out, side, dz):
        a, b = self.out
        x, y, z = self.origin
        return x + out * a + side * b, y + out * b - side * a, z + dz

    def floor(self, trace, out, side, **kwargs):
        return trace(self.at(out, side, 55), self.at(out, side, -self.floor_depth), **kwargs)


def capsule_feet(heights, spacing):
    """Lift only enough to clear nearby stair edges, checking rise separately.

    The next ledge may start just past the previous sample. Bound that interval
    by the taller surface. A point on the rounded foot at distance d from the
    axis already clears the floor by R - sqrt(RÂ² - dÂ²).
    """
    count = math.ceil(RADIUS / spacing) + 1
    for i in range(len(heights)):
        yield max(
            heights[j] - RADIUS + math.sqrt(RADIUS**2 - distance**2)
            for j in range(max(0, i - count), min(len(heights), i + count + 1))
            if (distance := max(0, abs(i - j) - 1) * spacing) <= RADIUS
        )


def stair_check(trace, e, issues):
    """Check centres and both margins of the real tread width, clear of rails."""
    s = e.landing
    width = s["extent"] * 50 - 4
    tread = e.door["landing"]["tread"] * 100
    rises = []
    for side in (-width, 0, width):
        # Clear the projecting nosing before measuring grade under the first rise.
        previous = e.floor(trace, e.toe + 6, side)
        for i in reversed(range(s["steps"])):
            out = s["depth"] * 100 + i * tread - tread / 2
            hit = e.floor(trace, out, side)
            expected = e.origin[2] - 1.2 - i * s["step"] * 100
            if not hit or hit.mesh != e.mesh or abs(hit.point[2] - expected) > 0.5:
                issues.append(f"tread {i} at {side:g}: {hit}")
            if previous and hit:
                rise = hit.point[2] - previous.point[2]
                rises.append(rise)
                if not 0 < rise <= MAX_RISE:
                    issues.append(f"rise {rise:.2f} at tread {i}, side {side:g}")
            else:
                issues.append(f"missing support at tread {i}, side {side:g}")
            previous = hit
    return [round(f(rises), 2) for f in (min, max)] if rises else None


def joint_check(trace, e, joint, issues):
    """Trace both sides of the skewed sidewalk joint, including the margins."""
    x, y, _ = e.door["loc"]
    sides = ((joint[0][0] - x) * 100 + 2, *LANES, (joint[-1][0] - x) * 100 - 2)
    edges, deltas = {}, []
    for side in sides:
        station = x + side / 100
        a, b = next(
            (a, b) for a, b in itertools.pairwise(joint) if a[0] <= station <= b[0]
        )
        t = (station - a[0]) / (b[0] - a[0])
        edge = edges[side] = 100 * (y - (a[1] + t * (b[1] - a[1])))
        slab = e.floor(trace, edge + JOINT_PAD, side, material=True)
        path = e.floor(trace, edge - JOINT_PAD, side)
        if (
            not slab
            or e.site["walk_material"] not in (slab.material or "")
            or slab.mesh == e.mesh
        ):
            issues.append(f"missing sidewalk at joint, side {side:g}: {slab}")
        if not path or path.mesh != e.mesh:
            issues.append(f"missing paving at joint, side {side:g}: {path}")
        if slab and path:
            delta = abs(slab.point[2] - path.point[2])
            deltas.append(delta)
            if delta > 2:
                issues.append(f"joint changes height {delta:.2f} cm at side {side:g}")
    return edges, round(max(deltas), 2) if deltas else None


def route(trace, e, side, issues, edge, *, inspect_curb=None):
    steps = math.ceil((e.start - 50) / INTERVAL)
    spacing = (e.start - 50) / steps
    outs = [e.start - spacing * i for i in range(steps + 1)]
    hits = [e.floor(trace, d, side) for d in outs]
    if None in hits:
        issues.append(f"missing floor at {outs[hits.index(None)]:.1f}, side {side}")
        return None
    heights = [h.point[2] for h in hits]
    worst = max(abs(a - b) for a, b in itertools.pairwise(heights))
    limit = math.cos(math.radians(ANGLE))
    steep = [d for d, h in zip(outs, hits) if h.normal_z < limit]
    pending = None
    if inspect_curb and len(steep) == 1 and worst <= MAX_RISE:
        pending = inspect_curb(side, steep[0])
    if worst > MAX_RISE or (steep and not pending):
        issues.append(f"step or slope exceeds walker limit at side {side}")
    # A clear sweep over the original terrain alone cannot verify the path.
    required = edge - JOINT_PAD if e.front else e.toe - 5
    for out, hit in zip(outs, hits):
        if out < required and hit.mesh != e.mesh:
            issues.append(f"wrong path support at {out:.1f}, side {side}: {hit.mesh}")
            break
    centers = [
        e.at(d, side, z - e.origin[2] + HALF + 2.15)
        for d, z in zip(outs, capsule_feet(heights, spacing))
    ]
    for i, (a, b) in enumerate(itertools.pairwise(centers)):
        block = trace(a, b, capsule=True)
        if block:
            issues.append(f"blocked at {outs[i]:.1f}, side {side}: {block}")
            break
    front = trace(e.at(50, side, 105), e.at(-60, side, 105))
    back = trace(e.at(-60, side, 105), e.at(50, side, 105))
    stop = trace(
        centers[-1], e.at(-60, side, centers[-1][2] - e.origin[2]), capsule=True
    )
    # At centre the paneled leaf has a full-height stile. Other rays may hit
    # the inset panels. The back of the leaf is 6.2 cm behind its front.
    for name, hit, target, tol in (
        ("front", front, 50 + e.leaf, 3.5 if side else 0.5),
        ("back", back, 60 - e.leaf - 6.2, 0.5),
        ("stop", stop, 50 + e.leaf - RADIUS, 1.5),
    ):
        if not hit or hit.mesh != e.mesh or abs(hit.distance - target) > tol:
            issues.append(f"door {name} at side {side}, expected {target:.1f}: {hit}")
    return {
        "start": hits[0].point,
        "landing": hits[-1].point,
        "door": front.point if front else None,
        "max_step": round(worst, 2),
        **({"curb_pending_packaged_walk": pending} if pending else {}),
        "stop_from_wall": round(50 - stop.distance, 2) if stop else None,
    }


def door_check(trace, e, owner, joint):
    issues = []
    surfaces = {"start": e.floor(trace, e.start, 0, material=True)}
    edges, joint_delta = {}, None
    if e.front:
        edges, joint_delta = joint_check(trace, e, joint, issues)
        surfaces["street"] = e.floor(trace, e.road, 0, material=True)
        middle = (edges[0] + e.toe) / 2
        surfaces["path"] = e.floor(trace, middle, 0, material=True)
        surfaces["terrain"] = e.floor(trace, middle, 0, ignore=[owner], material=True)
        start = surfaces["start"]
        if start and start.material and e.site["walk_material"] not in start.material:
            issues.append(f"unexpected sidewalk material {start.material}")
        if not surfaces["path"] or surfaces["path"].mesh != e.mesh:
            issues.append("missing path")
        elif surfaces["terrain"]:
            lift = surfaces["path"].point[2] - surfaces["terrain"].point[2]
            if not 0 < lift < 3:
                issues.append(f"path height above grade {lift:.2f} cm")
        if not surfaces["street"] or "road" not in surfaces["street"].actor.lower():
            issues.append("street sample missed road")
    for name, hit in surfaces.items():
        if name in ("start", "terrain") and (
            not hit or "terrain" not in hit.actor.lower()
        ):
            issues.append(f"{name} did not hit existing walk or grade")
    rises = stair_check(trace, e, issues)
    routes = {
        str(side): route(trace, e, side, issues, edges.get(side)) for side in LANES
    }
    yaw = math.degrees(math.atan2(-e.out[1], -e.out[0]))
    return {
        "door": e.door["id"],
        "mesh": e.mesh,
        "yaw": yaw,
        "origin": e.origin,
        "joint_max_delta_cm": joint_delta,
        "surfaces": {k: v._asdict() if v else None for k, v in surfaces.items()},
        "risers": e.landing["steps"],
        "rise_range": rises,
        "routes": routes,
        "issues": issues,
    }


def neighbours(trace, sites, meshes):
    # Cross each gap from a point between opposite side walls, 1 m up.
    # The empty gap must stay open even if the facing walls share a batch.
    pairs = [
        ("317", 8.2, 1, "2316881"),
        ("319", -0.44, -1, "2316833"),
        ("319", 9.75, 1, "317"),
        ("320", -0.85, -1, "2316807"),
        ("320", 9.6, 1, "2316795"),
        ("324", -1, -1, "2316795"),
    ]
    result = {}
    for number, x, direction, other in pairs:
        center, near, far = (
            xyz(sites[number], x + offset * direction, 5.8, 1) for offset in (0, -4, 4)
        )
        a, b = trace(center, near), trace(center, far)
        match = bool(
            a
            and b
            and a.distance + b.distance > 1.0
            and a.mesh == meshes[number]
            and (
                b.mesh == meshes[other]
                if other in meshes
                else b.actor.startswith("SM_Regional02_")
                and b.mesh not in meshes.values()
            )
        )
        result[number + "/" + other] = {
            "gap": round(a.distance + b.distance, 2) if a and b else None,
            "near": a.mesh if a else None,
            "far": b.mesh if b else None,
            "match": match,
        }
    # 2316783 is mapped but absent from the regional02 ownership index.
    # Check that the new building leaves that rear opening clear to grade.
    aux = trace(*(xyz(sites["320"], 3.07, 15.63, z) for z in (8, -3)))
    result["320/2316783"] = {
        "mesh": aux.mesh if aux else None,
        "match": bool(aux and "terrain" in aux.actor.lower()),
    }
    return result


def query(u, world):
    def trace(a, b, capsule=False, ignore=(), material=False):
        args = (world, u.Vector(*a), u.Vector(*b))
        opts = (
            u.TraceTypeQuery.ECC_VISIBILITY,
            False,
            list(ignore),
            u.DrawDebugTrace.NONE,
        )
        raw = (
            u.SystemLibrary.capsule_trace_single(*args, RADIUS, HALF, *opts)
            if capsule
            else u.SystemLibrary.line_trace_single(*args, *opts)
        )
        if not raw:
            return None
        h = raw.to_dict()
        c = h["hit_component"]
        mesh = c.static_mesh if isinstance(c, u.StaticMeshComponent) else None
        mat = None
        if material and mesh and h.get("face_index", -1) >= 0:
            mat, _ = c.get_material_from_collision_face_index(h["face_index"])
        return Hit(
            h["hit_actor"].get_actor_label(),
            mesh.get_path_name().split(".")[0] if mesh else c.get_name(),
            h["impact_point"].to_tuple(),
            h["impact_normal"].z,
            h["distance"],
            mat.get_name() if mat else None,
        )

    return trace


def load(u, meshes):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    wp = u.WorldPartitionBlueprintLibrary
    descs = []
    for d in wp.get_actor_descs():
        b = d.bounds
        if (
            not str(d.label).startswith("HLOD_Proxy/")
            and b.min.x <= 5000
            and b.max.x >= -1500
            and b.min.y <= 58500
            and b.max.y >= 49000
        ):
            descs.append(d)
    wp.load_actors([d.guid for d in descs])
    actors = {
        a.get_actor_label(): a
        for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    }
    wanted = {str(d.label) for d in descs}
    assert wanted <= actors.keys(), wanted - actors.keys()
    owners, trunks = {}, []
    for label in sorted(wanted):
        a = actors[label]
        for c in a.get_components_by_class(u.StaticMeshComponent):
            if (
                not c.static_mesh
                or c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
            ):
                continue
            # Wait for async compilation and require matching query responses.
            c.static_mesh.get_num_triangles(0)
            assert c.get_collision_response_to_channel(
                u.CollisionChannel.ECC_PAWN
            ) == c.get_collision_response_to_channel(
                u.CollisionChannel.ECC_VISIBILITY
            ), label
            mesh = c.static_mesh.get_path_name().split(".")[0]
            if mesh in meshes.values():
                assert mesh not in owners
                owners[mesh] = a
            if label.startswith("R8dTrunk_"):
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True)
                    x, y, z = t.translation.to_tuple()
                    if -1500 < x < 5000 and 49000 < y < 58500:
                        trunks.append((label, x, y, z, 50 * t.scale3d.x))
    assert set(owners) == set(meshes.values()) and trunks, (owners, trunks)
    return owners, trunks


def main():
    import unreal as u

    profile = os.environ["WOLFE6_PROFILE"]
    assert profile in ("light", "mixed", "detailed", "palette", "pairs", "lod", "pairlod")
    assert (
        Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
        == ROOT / "region"
    )
    installed = read(ROOT / profile / "install.json")["sites"]
    meshes = {n: installed[n]["mesh"].split(".")[0] for n in NUMBERS}
    owners, trunks = load(u, meshes)
    trace = query(u, u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world())
    sites, doors = {}, {}
    contacts = read(ROOT / "geometry/contacts.json")
    for number in NUMBERS:
        model = read(ROLL / f"Transfer5/models/{number}.json")
        sites[number] = model["site"]
        joints = {p["door"]: p["joint"] for p in contacts[number]["paths"]}
        landings = {s["door"]: s for s in model["design"]["landings"]}
        for i, d in enumerate(model["design"]["doors"]):
            e = Entry(model["site"], d, landings[d["id"]], meshes[number])
            doors[f"{number}-{i + 1}"] = door_check(
                trace, e, owners[e.mesh], joints.get(d["id"])
            )
    assert len(doors) == 6
    adjacent = neighbours(trace, sites, meshes)
    trees = []
    for label, x, y, z, r in trunks:
        hit = trace((x + r + 15, y, z), (x, y, z))
        trees.append(
            {
                "actor": label,
                "center": (x, y, z),
                "radius": r,
                "hit": hit.actor if hit else None,
                "match": bool(hit and hit.actor == label),
            }
        )
    report = {
        "level": LEVEL,
        "profile": profile,
        "doors": doors,
        "neighbours": adjacent,
        "trunks": trees,
    }
    path = ROOT / "probes" / (profile + ".json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf8")
    failures = [k for k, v in doors.items() if v["issues"]]
    failures += [k for k, v in adjacent.items() if not v["match"]]
    failures += [v["actor"] for v in trees if not v["match"]]
    assert not failures, (path, failures)
    u.log(
        f"Wolfe6 {profile}: 6 doors, 18 approaches, {len(adjacent)} neighbour checks, {len(trees)} trunks"
    )


if __name__ == "__main__":
    main()
