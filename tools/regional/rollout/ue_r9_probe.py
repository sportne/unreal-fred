"""R9 read-only door collision and retained R3a assembly checks in a fresh commandlet."""

import json
import math
import os
from pathlib import Path

import unreal as u

BASE = Path(__file__).resolve().parents[3] / "Saved/regional-rollout"
ROOT = BASE / "R9"
assert os.environ["R9_PROFILE"] in ("expanded", "p25", "p50", "p100")
OUT = ROOT / os.environ["R9_PROFILE"]
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == OUT / "region"


def read(p):
    return json.loads(p.read_bytes())


plans = read(OUT / "plans.json")
owners = {site: label for label, p in plans.items() for site in p["removed"]}
data = read(ROOT / "kit/transfer.json")
prior = read(BASE / "R3a/verify.json")
stock = read(BASE / "R3a/buildings/transfer.json")
lookup = {o["id"]: o for s in stock["scenes"] for o in s["placements"]}
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level("/Game/World/Regional/L_RegionalStream")
W = u.WorldPartitionBlueprintLibrary
W.load_actors([d.guid for d in W.get_actor_descs() if str(d.label) in plans])
actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
for label in plans:
    for c in actors[label].get_components_by_class(u.StaticMeshComponent):
        c.static_mesh.get_num_triangles(0)
groups = kept = 0
for group in prior["groups"]:
    if group["batch"] not in plans:
        continue
    actor = actors[group["batch"]]
    (c,) = [
        comp
        for comp in actor.get_components_by_class(u.InstancedStaticMeshComponent)
        if comp.component_has_tag(group["label"])
    ]
    assert c.static_mesh.get_path_name() == group["asset"] and c.get_instance_count() == len(group["ids"])
    assert [c.get_material(j).get_path_name() for j in range(c.get_num_materials())] == group["materials"]
    custom = []
    for j, uid in enumerate(group["ids"]):
        o = lookup[uid]
        assert o["site"] not in owners
        x, y, z = o["loc"]
        t = c.get_instance_transform(j, True)
        assert math.dist(t.translation.to_tuple(), (100 * x, -100 * y, 100 * (z - 10))) < 0.1
        assert math.dist(t.scale3d.to_tuple(), o.get("scale", [1, 1, 1])) < 0.001
        assert t.rotation.rotator().is_near_equal(u.Rotator(yaw=-o.get("yaw", 0)), 0.01)
        if o["mesh"] == "wall_unit":
            du, dv, s, v = o["wall_uv"]
            custom.extend([du, dv, s, 1 - v - dv])
    if custom:
        actual = c.get_editor_property("per_instance_sm_custom_data")
        assert len(custom) == len(actual) and max(abs(x - y) for x, y in zip(actual, custom)) < 0.0002
    groups += 1
    kept += len(group["ids"])


def hit(start, end, cap=False):
    args = (u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE)
    trace = (
        u.SystemLibrary.capsule_trace_single(world, start, end, 35.0, 88.0, *args)
        if cap
        else u.SystemLibrary.line_trace_single(world, start, end, *args)
    )
    if not trace:
        return None
    h = trace.to_dict()
    c = h["hit_component"]
    return {
        "actor": h["hit_actor"].get_actor_label(),
        "component": c.get_name(),
        "mesh": c.static_mesh.get_path_name()
        if isinstance(c, u.StaticMeshComponent) and c.static_mesh
        else None,
        "distance": h["distance"],
    }


checks = {}
doors = [
    o for s in data["scenes"] for o in s["placements"] if o["mesh"] == "fitted_door" and o["site"] in owners
]
# The first traversal warms the static mesh collision caches. Score only the second.
for _ in range(2):
    for door in doors:
        label = owners[door["site"]]
        x, y, z = door["loc"]
        theta = math.radians(door["yaw"])
        center = u.Vector(100 * x, -100 * y, 100 * (z - 10) + 110)
        normal = u.Vector(math.sin(theta), math.cos(theta), 0)
        mesh = "SM_Collision_" + label[-4:]
        checks[door["site"]] = {
            "expected": "/Game/R9/" + mesh + "." + mesh,
            "ray": hit(center + normal * 45, center - normal * 45),
            "reverse": hit(center - normal * 45, center + normal * 45),
            "capsule": hit(center + normal * 70, center - normal * 45, True),
        }
assert checks.keys() == owners.keys()
settings = {}
for key in {g["mesh"] for g in read(OUT / "install.json")["groups"]}:
    sm = u.load_asset(key)
    settings[key] = {
        "lods": sm.get_num_lods(),
        "nanite": sm.get_editor_property("nanite_settings").enabled,
        "sections": sm.get_num_sections(0),
        "triangles": sm.get_num_triangles(0),
    }
summary = {"retained_groups": groups, "retained_placements": kept, "doors": checks, "settings": settings}
(OUT / "probe.json").write_text(json.dumps(summary, indent=2))
for site, check in checks.items():
    for kind, distance in (("ray", 61), ("reverse", 29), ("capsule", 51)):
        actual = check[kind]
        assert actual and actual["actor"] == owners[site] and actual["mesh"] == check["expected"], (site, check)
        assert abs(actual["distance"] - distance) < 0.1, (site, check)
