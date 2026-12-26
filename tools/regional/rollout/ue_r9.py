"""R9 near-only trial, executed twice in independent UE Python commandlets."""

import hashlib
import json
import math
import os
import struct
from collections import defaultdict
from pathlib import Path

import unreal as u

BASE = Path(__file__).resolve().parents[3] / "Saved/regional-rollout"
ROOT = BASE / "R9"
PROFILE = os.environ["R9_PROFILE"]
MODE = os.environ["R9_MODE"]
OUT = ROOT / PROFILE
INSTALL = MODE == "install"
assert PROFILE in ("p25", "p50", "p100", "expanded") and MODE in ("install", "verify")
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == OUT / "region"
LEVEL = "/Game/World/Regional/L_RegionalStream"
DEST = "/Game/R9/"
E = u.EditorAssetLibrary
W = u.WorldPartitionBlueprintLibrary
S = u.get_engine_subsystem(u.SubobjectDataSubsystem)
B = u.SubobjectDataBlueprintFunctionLibrary
V = u.Vector
ISM = u.InstancedStaticMeshComponent
COMPLEX = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
SUCCESS = u.GeometryScriptOutcomePins.SUCCESS
report = {"actors": {}, "assets": {}, "groups": []}


def read(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def stock(name):
    for folder in ("Germania", "Elm"):
        path = "/Game/" + folder + "/" + name
        if E.does_asset_exist(path):
            return u.load_asset(path)
    raise LookupError(name)


def buffers(points, uv, indices):
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = points
    b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(points), 3)]
    b.uv0 = uv
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(b)
    assert dm.get_triangle_count() * 3 == len(points)
    if indices:
        dm.enable_material_i_ds()
        dm.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(indices))
    dm.set_per_face_normals()
    return dm


def asset(key, n, sig, make, slots=None, source=None):
    """Duplicate residual near meshes, retaining all material slots and build settings."""
    path = DEST + "SM_" + key
    if INSTALL and not E.does_asset_exist(path):
        dm = make()
        if source:
            sm = E.duplicate_asset(source.get_path_name().split(".")[0], path)
            opts = u.GeometryScriptCopyMeshToAssetOptions()
            opts.enable_recompute_normals = False
            opts.enable_recompute_tangents = True
            opts.emit_transaction = False
            opts.replace_materials = False
            _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
                dm, sm, opts, u.GeometryScriptMeshWriteLOD()
            )
            editor = u.get_default_object(u.StaticMeshEditorSubsystem)
            editor.set_lod_build_settings(sm, 0, editor.get_lod_build_settings(source, 0))
            E.set_metadata_tag(sm, "Regional02", sig)
        else:
            opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_recompute_normals = False
            opts.enable_recompute_tangents = True
            opts.enable_collision = False
            sm, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
            if slots:
                materials = []
                for k in slots:
                    slot = u.StaticMaterial()
                    slot.set_editor_property("material_interface", mats[k])
                    slot.set_editor_property("material_slot_name", u.Name(k))
                    materials.append(slot)
                sm.set_editor_property("static_materials", materials)
            body = sm.get_editor_property("body_setup")
            body.set_editor_property("double_sided_geometry", True)
            body.set_editor_property("collision_trace_flag", COMPLEX)
        assert status == SUCCESS
        E.set_metadata_tag(sm, "R9", sig)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, "R9") == sig, path
    assert sm.get_num_triangles(0) == n, (path, n, sm.get_num_triangles(0))
    if source:

        def slots_of(obj):
            return [
                s.get_editor_property("material_interface") for s in obj.get_editor_property("static_materials")
            ]

        assert slots_of(sm) == slots_of(source)
        editor = u.get_default_object(u.StaticMeshEditorSubsystem)
        assert (
            editor.get_lod_build_settings(source, 0).export_text()
            == editor.get_lod_build_settings(sm, 0).export_text()
        )
    assert sm.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == COMPLEX
    report["assets"][path] = {"triangles": n, "sha": sig}
    return sm


def kit_mesh(key, tri, slots):
    if key.startswith("r9_"):

        def build():
            verts = [row[i : i + 5] for row in tri for i in (1, 6, 11)]
            return buffers(
                [V(100 * x, -100 * y, 100 * z) for x, y, z, _, _ in verts],
                [u.Vector2D(s, 1 - t) for _, _, _, s, t in verts],
                [slots.index(row[0]) for row in tri],
            )

        sm = asset(key, len(tri), sha(json.dumps(tri).encode()), build, slots)
    else:
        assert tri == reference["meshes"][key]["tri"], key
        sm = stock("SM_" + key)
    assert sm.get_num_triangles(0) == len(tri) and sm.get_num_sections(0) == len(slots), key
    assert all(sm.get_material(i) == mats[k] for i, k in enumerate(slots)), key
    return sm


def batch_mesh(key, raw, source=None):
    n = len(raw) // (64 if source else 36)

    def build():
        vertices = [V(*v) for v in struct.iter_unpack("<3f", raw[: 36 * n])]
        if source:
            uv = [u.Vector2D(*v) for v in struct.iter_unpack("<2f", raw[36 * n : 60 * n])]
            ids = list(struct.unpack("<" + str(n) + "i", raw[60 * n :]))
        else:
            uv = [u.Vector2D(0, 0), u.Vector2D(1, 0), u.Vector2D(0, 1)] * n
            ids = None
        return buffers(vertices, uv, ids)

    sm = asset(key, n, sha(raw), build, source=source)
    if not INSTALL:
        dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD()
        )
        assert status == SUCCESS and dm.get_triangle_count() == n
        for i in sorted(set(range(0, n, max(1, n // 256))) | {n - 1}):
            valid, *vs = dm.get_triangle_positions(i)
            assert valid and all(
                math.dist(v.to_tuple(), struct.unpack_from("<3f", raw, 36 * i + j * 12)) < 0.01
                for j, v in enumerate(vs)
            )
            if source:
                mat, valid = dm.get_triangle_material_id(i)
                assert valid and mat == struct.unpack_from("<i", raw, n * 60 + 4 * i)[0]
                *uv, valid = dm.get_triangle_u_vs(0, i)
                assert valid and all(
                    math.dist(v.to_tuple(), struct.unpack_from("<2f", raw, 36 * n + 24 * i + j * 8)) < 0.001
                    for j, v in enumerate(uv)
                )
    return sm


def component(cls, tag):
    if INSTALL:
        sub, error = S.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent, new_class=cls))
        assert not str(error), str(error)
        c = B.get_associated_object(B.get_data(sub))
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_editor_property("component_tags", [u.Name(tag)])
    else:
        (c,) = [child for child in actor.get_components_by_class(cls) if child.component_has_tag(tag)]
    assert c.get_attach_parent() == actor.root_component
    return c


def instances(label, key, overrides, tag, items):
    c = component(ISM, tag)
    slots = keys[key]
    assert set(dict(overrides)) <= set(slots)
    transforms, custom = [], []
    for o in items:
        x, y, z = o["loc"]
        scale = o.get("scale", [1, 1, 1])
        assert min(scale) > 0
        transforms.append(
            u.Transform(
                location=V(100 * x, -100 * y, 100 * (z - 10)),
                rotation=u.Rotator(yaw=-o.get("yaw", 0)),
                scale=V(*scale),
            )
        )
        if "wall_uv" in o:
            du, dv, s, t = o["wall_uv"]
            custom.extend([du, dv, s, 1 - t - dv])
    if INSTALL:
        assert c.set_static_mesh(meshes[key])
        for k, v in overrides:
            c.set_material(slots.index(k), mats[v])
        c.set_collision_profile_name("NoCollision")
        if custom:
            c.set_editor_property("num_custom_data_floats", 4)
        c.add_instances(transforms, True, True, False)
        if custom:
            c.set_editor_property("per_instance_sm_custom_data", custom)
    assert c.static_mesh == meshes[key] and c.is_visible() and not c.get_editor_property("hidden_in_game")
    assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    assert c.get_instance_count() == len(items)
    assert all(c.get_material(j) == mats[dict(overrides).get(k, k)] for j, k in enumerate(slots))
    if custom:
        actual = c.get_editor_property("per_instance_sm_custom_data")
        assert len(actual) == len(custom) == 4 * len(items)
        assert max(abs(x - y) for x, y in zip(actual, custom)) < 0.0002
    for j, t in enumerate(transforms):
        live = c.get_instance_transform(j, True)
        assert math.dist(live.translation.to_tuple(), t.translation.to_tuple()) < 0.1, (tag, j, t, live)
        assert (live.scale3d - t.scale3d).length() < 0.001
        assert t.rotation.rotator().is_near_equal(live.rotation.rotator(), 0.01)
    report["groups"].append(
        {
            "label": label,
            "tag": tag,
            "mesh": meshes[key].get_path_name(),
            "materials": [c.get_material(i).get_path_name() for i in range(len(slots))],
            "placements": [o["id"] for o in items],
            "sha": sha(json.dumps(items).encode()),
        }
    )


def blocker(no, sm):
    c = component(u.StaticMeshComponent, "R9_Collision_" + no)
    flags = (
        "affect_distance_field_lighting",
        "affect_dynamic_indirect_lighting",
        "visible_in_ray_tracing",
        "render_in_main_pass",
        "render_in_depth_pass",
        "enable_auto_lod_generation",
    )
    if INSTALL:
        c.set_visibility(False)
        c.set_hidden_in_game(True)
        c.set_cast_shadow(False)
        for k in flags:
            c.set_editor_property(k, False)
        assert c.set_static_mesh(sm)
        c.set_collision_profile_name("BlockAll")
        c.set_relative_transform(u.Transform(location=V(0, 0, 0)), False, True)
    assert c.static_mesh == sm and not c.is_visible() and c.get_editor_property("hidden_in_game")
    assert not any(c.get_editor_property(k) for k in flags + ("cast_shadow",))
    assert str(c.get_collision_profile_name()) == "BlockAll"
    assert sm.get_editor_property("body_setup").get_editor_property("double_sided_geometry")
    assert math.dist(c.get_world_location().to_tuple(), actor.get_actor_location().to_tuple()) < 0.01
    assert c.get_world_scale() == V(1, 1, 1) and c.get_world_rotation().is_near_equal(u.Rotator(), 0.0001)


plans = read(OUT / "plans.json")
data = read(ROOT / "kit/transfer.json")
reference = read(BASE / "R3a/buildings/transfer.json")
owners = {s: k for k, p in plans.items() for s in p["removed"]}
groups = defaultdict(lambda: defaultdict(list))
for scene in data["scenes"]:
    for o in scene["placements"]:
        if o["site"] in owners:
            groups[owners[o["site"]]][o["mesh"], tuple(sorted(o.get("overrides", {}).items()))].append(o)
mats = {k: stock("MI_" + k) for k in data["materials"]}
keys, meshes = {}, {}
for k in sorted({k for g in groups.values() for k, _ in g}):
    tri = data["meshes"][k]["tri"]
    keys[k] = sorted({t[0] for t in tri})
    meshes[k] = kit_mesh(k, tri, keys[k])
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
descs = {str(d.label): d for d in W.get_actor_descs()}
W.load_actors([descs[k].guid for k in plans])
actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
packages = []
for label, p in plans.items():
    u.log("R9 " + MODE + " " + label)
    no = label[-4:]
    actor = actors[label]
    assert descs[label].is_spatially_loaded
    old = u.load_asset(p["near_asset"])
    assert old and old.get_num_triangles(0) == p["near_before"], (label, p["near_asset"])
    assert E.get_metadata_tag(old, "Regional02") == p["near_sha"], label
    assert (
        actor.get_actor_enable_collision()
        and math.dist(actor.get_actor_location().to_tuple(), p["pivot"]) < 0.1
    )
    raw = (ROOT / "sites" / PROFILE / no / "neighbor.bin").read_bytes()
    assert sha(raw) == p["new_near_sha"]
    near = batch_mesh("Near_" + no, raw, old)
    solid = batch_mesh("Collision_" + no, (OUT / (no + ".bin")).read_bytes())
    assert solid.get_num_triangles(0) == p["collision"] and near.get_num_triangles(0) == p["near_after"]
    root = actor.root_component
    if INSTALL:
        assert root.static_mesh == old, (label, root.static_mesh, old)
        actor.modify()
        root.modify()
        assert root.set_static_mesh(near)
        parent = next(
            x
            for x in S.k2_gather_subobject_data_for_instance(actor)
            if B.get_associated_object(B.get_data(x)) == root
        )
    assert root.static_mesh == near and root.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    for i, ((key, overrides), items) in enumerate(groups[label].items()):
        instances(label, key, overrides, f"R9_{no}_{i:03d}", items)
    blocker(no, solid)
    packages.append(actor.get_package())
    report["actors"][label] = {
        "package": actor.get_package().get_name(),
        "sites": p["removed"],
        "groups": len(groups[label]),
        "placements": p["placements"],
        "components": len(actor.get_components_by_class(u.StaticMeshComponent)),
    }
    if len(packages) % 5 == 0:
        u.SystemLibrary.collect_garbage()
if INSTALL:
    assert u.EditorLoadingAndSavingUtils.save_packages(packages, False)
assert sum(len(g["placements"]) for g in report["groups"]) == sum(p["placements"] for p in plans.values())
(OUT / (MODE + ".json")).write_text(json.dumps(report, indent=2))
