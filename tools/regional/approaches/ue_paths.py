"""Attach each approved path to its owning R11E near batch in the trial copy.

Invoked by stage.py in separate UE 5.9 install and verify commandlets. No level,
existing mesh, material, texture or distant proxy is saved.
"""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import struct

import unreal as u


BASE = Path(__file__).resolve().parents[3] / "Saved/regional-rollout/R11"
VARIANT = os.environ.get("PATH_TRIAL_VARIANT", "paths")
assert VARIANT in ("paths", "paths2", "paths2/control")
OUT = BASE / VARIANT / "engine"
PILOT = (Path(__file__).parent if VARIANT == "paths" else OUT.parent) / "pilot.json"
CONTROL = BASE / "E/full"
MODE = os.environ["PATH_TRIAL"]
INSTALL = MODE == "install"
LEVEL = "/Game/World/Regional/L_RegionalStream"
E = u.EditorAssetLibrary
W = u.WorldPartitionBlueprintLibrary
EDITOR = u.get_default_object(u.StaticMeshEditorSubsystem)
COMPLEX = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
SUCCESS = u.GeometryScriptOutcomePins.SUCCESS
FINISH = {
    # Original tiles in tools/phase3m/concrete.py and tools/phase4roads/regional_geo.py.
    # The unscored Formed texture leaves the control grooves to the actual mesh.
    "concrete": ("/Game/MarketSquare/Streets/3M4/MI_3M_Concrete", 1.5),
    "joint": ("/Game/MarketSquare/Streets/MI_3M_Gutter", 2.0),
    "brick": ("/Game/MarketSquare/Detail/M_MS_Brick", 2.4),
}


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def retained_components(actor, tag, expected):
    """Compare actual pre-existing children before editing and after reopening."""
    prior = {}
    for c in actor.get_components_by_class(u.StaticMeshComponent):
        if c.component_has_tag(tag):
            continue
        mesh = c.static_mesh
        row = dict(mesh=mesh.get_path_name(),
                   position=c.get_world_location().to_tuple(), scale=c.get_world_scale().to_tuple(),
                   rotation=c.get_world_rotation().to_tuple(),
                   profile=str(c.get_collision_profile_name()), collision=str(c.get_collision_enabled()),
                   visible=c.is_visible(), hidden=c.get_editor_property("hidden_in_game"),
                   materials=[c.get_material(i).get_path_name() if c.get_material(i) else None
                              for i in range(c.get_num_materials())])
        if isinstance(c, u.InstancedStaticMeshComponent):
            row["custom"] = list(c.get_editor_property("per_instance_sm_custom_data"))
            row["stride"] = c.get_editor_property("num_custom_data_floats")
            row["instances"] = []
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True)
                row["instances"].append((t.translation.to_tuple(), t.rotation.to_tuple(), t.scale3d.to_tuple()))
        prior[c.get_name()] = row
    assert len(prior) == expected, (actor, len(prior), expected)
    return digest(prior)


def geometry(paths, sites, pivot):
    vertices, uv, keys, ranges = [], [], [], {}
    for site in sites:
        row = paths[site]
        assert row["status"] == "fit" and row["tri"]
        ranges[site] = [len(keys), len(row["tri"])]
        for tri in row["tri"]:
            keys.append(tri[0])
            tile = FINISH[tri[0]][1]
            for start in (1, 6, 11):
                x, y, z, across, along = tri[start:start+5]
                # Preserve triangle order when reflecting north to Unreal's -Y.
                vertices.append((100*x - pivot[0], -100*y - pivot[1], 100*(z-10) - pivot[2]))
                uv.append((along/tile, 1 - across/tile))
    slots = sorted(set(keys))
    return vertices, uv, slots, [slots.index(k) for k in keys], ranges


def create_mesh(path, data, materials, signature):
    vertices, uv, slots, ids, _ = data
    buffers = u.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [u.Vector(*v) for v in vertices]
    buffers.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(vertices), 3)]
    buffers.uv0 = [u.Vector2D(*v) for v in uv]
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(buffers)
    assert dm.get_triangle_count() == len(ids)
    dm.enable_material_i_ds()
    dm.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(ids))
    dm.set_per_face_normals()
    opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.enable_nanite = False
    opts.enable_collision = True
    opts.collision_mode = COMPLEX
    mesh, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    assert status == SUCCESS and mesh
    table = []
    for key in slots:
        slot = u.StaticMaterial()
        slot.set_editor_property("material_interface", materials[key])
        slot.set_editor_property("material_slot_name", u.Name(key))
        table.append(slot)
    mesh.set_editor_property("static_materials", table)
    mesh.get_editor_property("body_setup").set_editor_property("double_sided_geometry", True)
    settings = EDITOR.get_lod_build_settings(mesh, 0)
    settings.set_editor_property("use_full_precision_u_vs", True)
    EDITOR.set_lod_build_settings(mesh, 0, settings)
    E.set_metadata_tag(mesh, "R11Paths", signature)
    assert E.save_loaded_asset(mesh, False)


def canonical(mat, positions, coords):
    # Render LOD optimization can rotate a triangle and reorder the triangles.
    # Canonicalize cyclic permutations only. Reversed winding must still fail.
    # UE can store -0.0 UVs as +0.0. Compare exact float32 values so only
    # the sign of zero is immaterial, with no tolerance on nonzero values.
    tri = tuple(struct.unpack("<5f", struct.pack("<5f", *v, *st)) for v, st in zip(positions, coords))
    return mat, min(tri[i:]+tri[:i] for i in range(3))


def check_render(mesh, data):
    vertices, uv, _, ids, _ = data
    expected = Counter(canonical(mat, vertices[3*i:3*i+3], uv[3*i:3*i+3]) for i, mat in enumerate(ids))
    lod = u.GeometryScriptMeshReadLOD()
    lod.set_editor_property("lod_type", u.GeometryScriptLODType.RENDER_DATA)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod)
    assert status == SUCCESS and dm.get_triangle_count() == len(ids)
    actual = Counter()
    for i in range(len(ids)):
        ok, *vs = dm.get_triangle_positions(i)
        *st, valid = dm.get_triangle_u_vs(0, i)
        mat, mapped = dm.get_triangle_material_id(i)
        assert ok and valid and mapped
        actual[canonical(mat, [v.to_tuple() for v in vs], [p.to_tuple() for p in st])] += 1
    assert actual == expected, (mesh, len(expected-actual), len(actual-expected))


def attach(actor, mesh, tag):
    sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    helper = u.SubobjectDataBlueprintFunctionLibrary
    actor.modify()
    parent = next(h for h in sub.k2_gather_subobject_data_for_instance(actor)
                  if helper.get_associated_object(helper.get_data(h)) == actor.root_component)
    handle, error = sub.add_new_subobject(u.AddNewSubobjectParams(
        parent_handle=parent, new_class=u.StaticMeshComponent))
    assert not str(error), str(error)
    child = helper.get_associated_object(helper.get_data(handle))
    child.set_mobility(u.ComponentMobility.STATIC)
    child.set_editor_property("component_tags", [u.Name(tag)])
    assert child.set_static_mesh(mesh)
    child.set_collision_profile_name("BlockAll")
    child.set_editor_property("generate_overlap_events", False)
    child.set_relative_transform(u.Transform(location=u.Vector(0, 0, 0)), False, True)


def integrate(actor, label, sites, paths, baseline, pivot):
    suffix = label[-4:]
    path = "/Game/R11Paths/SM_Path_" + suffix
    tag = "R11Path_" + suffix
    assert actor.get_package().get_name() == baseline["package"]
    assert actor.get_actor_enable_collision() and math.dist(actor.get_actor_location().to_tuple(), pivot) < .01
    assert actor.root_component.static_mesh == u.load_asset("/Game/R11E/SM_Near_" + suffix)
    before = retained_components(actor, tag, baseline["components"])
    data = geometry(paths, sites, pivot)
    _, _, slots, ids, ranges = data
    materials = {k: u.load_asset(FINISH[k][0]) for k in slots}
    assert all(materials.values())
    signature = digest([sites, data, FINISH])
    if INSTALL:
        assert not E.does_asset_exist(path)
        create_mesh(path, data, materials, signature)
    mesh = u.load_asset(path)
    assert mesh and E.get_metadata_tag(mesh, "R11Paths") == signature
    assert mesh.get_num_triangles(0) == len(ids) and mesh.get_num_sections(0) == len(slots)
    assert EDITOR.get_lod_build_settings(mesh, 0).get_editor_property("use_full_precision_u_vs")
    body = mesh.get_editor_property("body_setup")
    assert body.get_editor_property("double_sided_geometry")
    assert body.get_editor_property("collision_trace_flag") == COMPLEX
    if INSTALL:
        attach(actor, mesh, tag)
    else:
        check_render(mesh, data)
    children = actor.get_components_by_class(u.StaticMeshComponent)
    assert len(children) == baseline["components"] + 1
    child, = [c for c in children if c.component_has_tag(tag)]
    assert child.get_attach_parent() == actor.root_component and child.static_mesh == mesh
    assert child.is_visible() and not child.get_editor_property("hidden_in_game")
    assert str(child.get_collision_profile_name()) == "BlockAll"
    assert child.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    assert child.get_world_location() == actor.get_actor_location()
    assert child.get_world_scale() == u.Vector(1, 1, 1)
    assert child.get_world_rotation().is_near_equal(u.Rotator(), 0.0001)
    assert all(child.get_material(i) == mesh.get_material(i) == materials[k] for i, k in enumerate(slots))
    return dict(tag=tag, package=baseline["package"], mesh=path, signature=signature,
                prior_components_sha=before, prior_components=baseline["components"], ranges=ranges,
                materials={k: FINISH[k][0] for k in slots}, triangles=len(ids), pivot=pivot)


def main():
    assert __debug__ and MODE in ("install", "verify")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == OUT / "region"
    assert (OUT / "region").resolve() == OUT / "region" and read(OUT / "stage.json")["independent"]
    assert not (OUT / "package").exists() and not (OUT / (MODE + ".json")).exists()
    selection = read(OUT / "selection.json")
    fit = (OUT.parent / "fit/paths.json").read_bytes()
    roster = PILOT.read_bytes()
    assert hashlib.sha256(fit).hexdigest() == selection["fit_sha"]
    assert hashlib.sha256(roster).hexdigest() == selection["roster_sha"]
    paths, pilot = json.loads(fit), json.loads(roster)
    plans = read(CONTROL / "plans.json")
    baseline = read(CONTROL / "verify.json")["actors"]
    if VARIANT != "paths":
        assert pilot.keys() == paths.keys() == {s for v in baseline.values() for s in v["sites"]}
        assert all(pilot[s]["control"] or paths[s]["status"] == "fit" for s in pilot)
    owners = selection["actors"]
    assert Counter(s for sites in owners.values() for s in sites) == Counter(
        s for s in pilot if not pilot[s]["control"] and paths[s]["status"] == "fit")
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    descs = {str(d.label): d for d in W.get_actor_descs() if str(d.label) in owners}
    assert descs.keys() == owners.keys() and all(d.is_spatially_loaded for d in descs.values())
    W.load_actors([d.guid for d in descs.values()])
    actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(u.EditorActorSubsystem)
              .get_all_level_actors() if a.get_actor_label() in owners}
    report = {}
    for label, sites in owners.items():
        assert sites and set(sites) <= set(baseline[label]["sites"])
        report[label] = integrate(actors[label], label, sites, paths, baseline[label], plans[label]["pivot"])
    if INSTALL:
        assert u.EditorLoadingAndSavingUtils.save_packages([a.get_package() for a in actors.values()], False)
    else:
        assert report == read(OUT / "install.json")
    with (OUT / (MODE + ".json")).open("x") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
