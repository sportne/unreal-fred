"""UE 5.9 Python commandlet. Only downtown.py may launch this script."""
from collections import Counter
import json
import math
import os
from pathlib import Path
import struct
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "buildings")]
import downtown as d

E = u.EditorAssetLibrary
W = u.WorldPartitionBlueprintLibrary
S = u.get_engine_subsystem(u.SubobjectDataSubsystem)
B = u.SubobjectDataBlueprintFunctionLibrary
EDITOR = u.get_default_object(u.StaticMeshEditorSubsystem)
CM = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
ISM = u.InstancedStaticMeshComponent
V = u.Vector
MODE = os.environ["FRED_DOWNTOWN_MODE"]
PROJECT = Path(os.environ["FRED_DOWNTOWN_PROJECT"])
INSTALL = MODE == "install"
TAG = "Downtown01"
FLAGS = ("affect_distance_field_lighting", "affect_dynamic_indirect_lighting",
         "visible_in_ray_tracing", "render_in_main_pass", "render_in_depth_pass",
         "enable_auto_lod_generation")


def read_faces(key, row):
    raw = (d.OUT / (key + ".bin")).read_bytes()
    assert d.digest(raw) == row["sha"] and len(raw) == 96 * row["triangles"]
    vertices = list(struct.iter_unpack("<8f", raw))
    ids = [i for i, (_, count) in enumerate(row["slots"]) for _ in range(count)]
    assert len(vertices) == 3 * len(ids)
    return vertices, ids


def make(path, data, materials, solid):
    vs, ids = data
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = [V(*p[:3]) for p in vs]
    b.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(vs), 3)]
    b.uv0 = [u.Vector2D(*p[3:5]) for p in vs]
    b.uv1 = [u.Vector2D(*p[5:7]) for p in vs]
    b.uv2 = [u.Vector2D(p[7], 0.84) for p in vs]
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(b)
    assert dm.get_triangle_count() == len(ids)
    dm.enable_material_i_ds()
    dm.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(ids))
    dm.set_per_face_normals()
    opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.enable_nanite = False
    opts.enable_collision = solid
    if solid:
        opts.collision_mode = CM
    sm, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    assert sm and status == u.GeometryScriptOutcomePins.SUCCESS, path
    slots = []
    for i, material in enumerate(materials):
        slot = u.StaticMaterial()
        slot.set_editor_property("material_interface", material)
        slot.set_editor_property("material_slot_name", u.Name(f"S{i}_{material.get_name()}"))
        slots.append(slot)
    sm.set_editor_property("static_materials", slots)
    if solid:
        sm.get_editor_property("body_setup").set_editor_property("double_sided_geometry", True)
    build = EDITOR.get_lod_build_settings(sm, 0)
    build.set_editor_property("use_full_precision_u_vs", True)
    build.set_editor_property("generate_lightmap_u_vs", False)
    build.set_editor_property("remove_degenerates", False)
    EDITOR.set_lod_build_settings(sm, 0, build)
    return sm


def canonical(slot, tri):
    return slot, min(tri[i:] + tri[:i] for i in range(3))


def render_welds(name, expected, actual):
    """Only reuse UV0 from an uploaded corner at exactly this XYZ and palette.

    StaticMeshBuilder.cpp uses a zero position threshold when remove_degenerates
    is false. MeshBuild.h UVsEqual permits 1/1024 per axis. The facade U values
    are world projections. At U=34.64 the first A_Base weld spans three float32
    steps (1.1444e-5), while the largest observed C_Base shift was 0.00097430.
    Compare each UV component directly, as UE does, without rounding positions.
    """
    missing = {}
    # MeshBuilder welds the vertex buffer before section indexing. E.g. the
    # slot 4 A_Base face at U=-62.508 reused slot 3's corner, one ULP away.
    # The triangle match still requires *its own* source material and winding.
    corners = {v for _, face in expected for v in face}

    def identity(slot, face):
        # Canonicalize on XYZ/palette, *not* UV0, keeping the matching rotation.
        i = min(range(3), key=lambda i: face[i][:3])
        ordered = face[i:] + face[:i]
        return (slot, tuple(v[:3] + v[5:] for v in ordered)), tuple(v[3:5] for v in ordered)

    for slot, face in (expected - actual).elements():
        key, uv = identity(slot, face)
        missing.setdefault(key, []).append(uv)
    count, maximum, example = 0, 0.0, None
    for slot, face in (actual - expected).elements():
        assert all(v in corners for v in face), (name, "unpaired render corner", slot, face)
        key, uv = identity(slot, face)
        rows = missing.get(key)
        assert rows, (name, "changed render geometry, winding, slot or palette", key)
        diff, index = min((max(abs(x-y) for p, q in zip(row, uv) for x, y in zip(p, q)), j)
                          for j, row in enumerate(rows))
        previous = rows.pop(index)
        if diff > maximum:
            maximum, example = diff, (key, previous, uv)
        count += 1
    assert not any(missing.values()), name
    u.log(f"Downtown {name} render welds={count}, XYZ exact, max UV0 axis delta={maximum:.10g}")
    assert maximum <= 1 / 1024, (name, maximum, example)
    return maximum


def readback(sm, data):
    """Exact source XYZ/UV0/palette. Render data may only reuse uploaded corners."""
    vs, ids = data
    rough = struct.unpack("<f", struct.pack("<f", .84))[0]
    expected = Counter(canonical(slot, tuple((*v, rough) for v in vs[3*i:3*i+3]))
                       for i, slot in enumerate(ids))
    for kind in (u.GeometryScriptLODType.SOURCE_MODEL, u.GeometryScriptLODType.RENDER_DATA):
        lod = u.GeometryScriptMeshReadLOD()
        lod.set_editor_property("lod_type", kind)
        dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod)
        assert status == u.GeometryScriptOutcomePins.SUCCESS and dm.get_triangle_count() == len(ids)
        found = Counter()
        for i in range(len(ids)):
            valid, *xyz = dm.get_triangle_positions(i)
            slot, mapped = dm.get_triangle_material_id(i)
            assert valid and mapped
            tri = [p.to_tuple() for p in xyz]
            for channel in range(3):
                *uv, valid = dm.get_triangle_u_vs(channel, i)
                assert valid, (sm, channel, i)
                tri = [p + t.to_tuple() for p, t in zip(tri, uv)]
            found[canonical(slot, tuple(tri))] += 1
        if found != expected:
            assert kind == u.GeometryScriptLODType.RENDER_DATA, (
                sm, (expected-found).most_common(1), (found-expected).most_common(1))
            return render_welds(sm.get_name(), expected, found)
    return 0.0


def mesh(key, row, stock, report, welds):
    materials = [stock[name] for name, _ in row["slots"]]
    sig = d.digest(json.dumps([TAG, row], sort_keys=True).encode())
    path = f"{d.DEST}/SM_{key}_{sig[:12]}"
    data = read_faces(key, row)
    if INSTALL and not E.does_asset_exist(path):
        sm = make(path, data, materials, row["hidden"])
        E.set_metadata_tag(sm, TAG, sig)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, TAG) == sig, path
    assert sm.get_num_triangles(0) == row["triangles"], (path, sm.get_num_triangles(0), row["triangles"])
    assert sm.get_num_sections(0) == len(materials)
    assert len(sm.get_editor_property("static_materials")) == len(materials)
    assert all(sm.get_material(i) == m for i, m in enumerate(materials))
    settings = EDITOR.get_lod_build_settings(sm, 0)
    assert settings.get_editor_property("use_full_precision_u_vs")
    assert not settings.get_editor_property("generate_lightmap_u_vs")
    assert not settings.get_editor_property("recompute_normals")
    assert settings.get_editor_property("recompute_tangents")
    if row["hidden"]:
        body = sm.get_editor_property("body_setup")
        assert body.get_editor_property("double_sided_geometry")
        assert body.get_editor_property("collision_trace_flag") == CM
    if not INSTALL:
        welds[key] = readback(sm, data)
    report[path] = sig
    return sm


def instanced(source, report):
    """Keep shared masters untouched, including the R12 palette and 3I foliage."""
    if isinstance(source, u.Material):
        if source.get_editor_property("used_with_instanced_static_meshes"):
            return source
        parent = None
    else:
        assert isinstance(source, u.MaterialInstanceConstant), source
        original = source.get_editor_property("parent")
        parent = instanced(original, report)
        if original == parent:
            return source
    package = source.get_path_name().split(".")[0]
    sig = d.digest((package + d.sha(PROJECT.parent / d.filename(package))).encode())
    path = f"{d.DEST}/{source.get_name()}_ISM_{sig[:12]}"
    if INSTALL and not E.does_asset_exist(path):
        obj = E.duplicate_asset(package, path)
        assert obj
        if parent:
            u.MaterialEditingLibrary.set_material_instance_parent(obj, parent)
        else:
            obj.set_editor_property("used_with_instanced_static_meshes", True)
        E.set_metadata_tag(obj, TAG, sig)
        assert E.save_loaded_asset(obj, False)
    obj = u.load_asset(path)
    assert obj and E.get_metadata_tag(obj, TAG) == sig
    if parent:
        assert obj.get_editor_property("parent") == parent
    else:
        assert obj.get_editor_property("used_with_instanced_static_meshes")
    report[path] = sig
    return obj


def transform(row):
    pitch, yaw, roll = row["rotation"]
    return u.Transform(location=V(*row["xyz_cm"]), rotation=u.Rotator(pitch=pitch, yaw=yaw, roll=roll),
                       scale=V(*row["scale"]))


def check_transform(actual, target):
    assert (actual.translation - target.translation).length() < .1, (actual, target)
    assert (actual.scale3d - target.scale3d).length() < .0001, (actual, target)
    assert actual.rotation.rotator().is_near_equal(target.rotation.rotator(), .01), (actual, target)


def component(actor, tag, group, sm, plan, create, report):
    ids = group["ids"]
    shape = group["mesh"]
    hidden = plan["meshes"].get(shape, {}).get("hidden", False)
    cls = ISM if len(ids) > 1 else u.StaticMeshComponent
    profile = "BlockAll" if hidden else "NoCollision"
    distance = group["distance"]
    wanted = [transform(plan["placements"][key]) for key in ids]
    materials = [sm.get_material(i) for i in range(len(sm.get_editor_property("static_materials")))]
    assert all(materials), (tag, materials)
    if cls == ISM:
        materials = [instanced(m, report) for m in materials]
    if create:
        parent, = [h for h in S.k2_gather_subobject_data_for_instance(actor)
                   if B.get_associated_object(B.get_data(h)) == actor.root_component]
        handle, error = S.add_new_subobject(u.AddNewSubobjectParams(parent_handle=parent, new_class=cls))
        assert not str(error), str(error)
        c = B.get_associated_object(B.get_data(handle))
        c.modify()
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_editor_property("component_tags", [u.Name(tag)])
        c.set_collision_profile_name(profile)
        c.set_editor_property("generate_overlap_events", False)
        c.set_cast_shadow(group["shadow"])
        if hidden:
            c.set_visibility(False)
            c.set_hidden_in_game(True)
            for field in FLAGS:
                c.set_editor_property(field, False)
        # Bind dedicated ISM overrides *before* registering the mesh, so the
        # editor cannot auto-enable instance usage on a shared source master.
        if cls == ISM:
            for i, m in enumerate(materials):
                if sm.get_material(i) != m:
                    c.set_material(i, m)
        assert c.set_static_mesh(sm)
        c.set_relative_transform(u.Transform(location=V(0, 0, 0)), False, True)
        if cls == ISM:
            c.add_instances(wanted, True, True, False)
            c.set_cull_distances(distance - 3500, distance)
        else:
            c.set_editor_property("ld_max_draw_distance", float(distance))
            if wanted:
                t = wanted[0]
                c.set_relative_transform(u.Transform(location=t.translation - actor.get_actor_location(),
                                         rotation=t.rotation.rotator(), scale=t.scale3d), False, True)
    c, = [c for c in actor.get_components_by_class(cls) if c.component_has_tag(tag)]
    assert c.static_mesh == sm and c.get_attach_parent() == actor.root_component
    assert c.is_visible() != hidden and c.get_editor_property("hidden_in_game") == hidden
    assert c.get_editor_property("cast_shadow") == group["shadow"]
    assert c.get_editor_property("mobility") == u.ComponentMobility.STATIC
    assert not c.get_editor_property("generate_overlap_events")
    assert str(c.get_collision_profile_name()) == profile
    mode = u.CollisionEnabled.QUERY_AND_PHYSICS if hidden else u.CollisionEnabled.NO_COLLISION
    assert c.get_collision_enabled() == mode, tag
    assert not hidden or not any(c.get_editor_property(k) for k in FLAGS)
    assert c.get_num_materials() == len(materials) and all(
        c.get_material(i) == m for i, m in enumerate(materials)), tag
    if cls == ISM:
        assert c.get_instance_count() == len(wanted)
        assert c.get_editor_property("instance_end_cull_distance") == distance
        assert c.get_editor_property("instance_start_cull_distance") == distance - 3500
        for i, target in enumerate(wanted):
            check_transform(c.get_instance_transform(i, True), target)
    else:
        assert c.get_editor_property("ld_max_draw_distance") == distance
        target = wanted[0] if wanted else u.Transform(location=actor.get_actor_location())
        check_transform(c.get_world_transform(), target)
    return dict(mesh=sm.get_path_name(), materials=[m.get_path_name() for m in materials],
                collision=profile, distance=distance, placements=ids)


def sky(actors):
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    result = {}
    for key, count in (("Day", 4), ("Weather", 2)):
        a = actors["MS_" + key]
        seq = a.get_sequence()
        assert seq.get_path_name().split(".")[0] == "/Game/World/Regional/Sky/LS_MS_WP" + key
        assert a.get_editor_property("playback_settings").auto_play
        targets = {}
        for binding in seq.get_bindings():
            bound, = seq.locate_bound_objects(binding, world)
            assert bound.get_path_name().startswith(d.LEVEL + ".")
            targets[str(binding.get_name())] = bound.get_path_name()
        assert len(targets) == count
        result[key] = targets
    return result


def owner(actor, desc, spec, pins):
    package = actor.get_package().get_name()
    assert package == str(desc.actor_package) and package.startswith(d.ACTORS)
    name = d.filename(package)
    file = PROJECT.parent / name
    assert file.resolve() == file and file.stat().st_nlink == 1
    assert actor.get_actor_enable_collision() and actor.get_actor_location() == V(*d.PIVOT)
    root = actor.root_component
    assert root.get_world_rotation().is_near_equal(u.Rotator(), .0001)
    assert root.get_world_scale() == V(1, 1, 1) and root.is_visible()
    assert not root.get_editor_property("hidden_in_game")
    assert root.get_editor_property("mobility") == u.ComponentMobility.STATIC
    comps = actor.get_components_by_class(u.StaticMeshComponent)
    create = root.static_mesh.get_path_name() == spec["original"]
    assert len(comps) == (1 if create else 1 + len(spec["groups"])), package
    if create:
        assert INSTALL and d.sha(file) == pins[name], name
        assert root.static_mesh.get_num_triangles(0) == spec["triangles"]
        assert str(root.get_collision_profile_name()) == "BlockAll"
        assert [root.get_material(i).get_path_name() for i in range(root.get_num_materials())] == spec["slots"]
    return package, create


def house_clearance(actors):
    """Compare full projected component bounds with each verified R12C mesh."""
    boxes = []
    for actor in actors:
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            if c.is_visible() or c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION:
                center, extent, _ = u.SystemLibrary.get_component_bounds(c)
                boxes.append(((center - extent).to_tuple(), (center + extent).to_tuple()))
    closest = math.inf
    for ref, site in d.read(d.ROLL / "R12C/verify.json")["sites"].items():
        box = u.load_asset(site["mesh"]).get_bounding_box()
        pivot = V(*site["pivot"])
        lo, hi = (box.min + pivot).to_tuple(), (box.max + pivot).to_tuple()
        for a, b in boxes:
            gap = math.hypot(*(max(0, lo[i] - b[i], a[i] - hi[i]) for i in range(2)))
            assert gap > 100, (ref, gap, a, b)
            closest = min(closest, gap)
    u.log(f"Downtown minimum plan separation from R12C: {closest:.1f} cm")


def main():
    assert __debug__ and MODE in ("install", "verify")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == PROJECT.parent
    d.check_project(PROJECT, MODE)
    plan = d.inputs(PROJECT)
    pins = d.pins()
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    descs = {str(a.label): a for a in W.get_actor_descs() if str(a.label) in plan["actors"]}
    assert descs.keys() == plan["actors"].keys() and all(not a.is_spatially_loaded for a in descs.values())
    W.load_actors([a.guid for a in descs.values()])
    actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    report = dict(input_sha=d.sha(d.OUT / "inputs.json"), level=d.LEVEL, sky=sky(actors), actors={}, assets={})
    initial = {label: owner(actors[label], desc, plan["actors"][label], pins)
               for label, desc in descs.items()}
    stock = {path: u.load_asset(path) for path in plan["stock"]}
    assert all(isinstance(obj, (u.MaterialInterface, u.StaticMesh)) for obj in stock.values())
    welds = {}
    built = {key: mesh(key, row, stock, report["assets"], welds) for key, row in plan["meshes"].items()}
    if welds:
        u.log(f"Downtown maximum render UV0 axis delta={max(welds.values()):.10g} over {len(welds)} assets")
    meshes = stock | built
    save = []
    for label, (package, create) in initial.items():
        actor = actors[label]
        spec = plan["actors"][label]
        root = actor.root_component
        replacement = built[spec["root"]]
        if create:
            actor.modify()
            root.modify()
            root.set_collision_profile_name("NoCollision")
            root.set_editor_property("override_materials", [])
            assert root.set_static_mesh(replacement)
            save.append(actor.get_package())
        assert root.static_mesh == replacement and root.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
        assert all(root.get_material(i) == replacement.get_material(i) for i in range(root.get_num_materials()))
        groups = {tag: component(actor, tag, group, meshes[group["mesh"]], plan, create, report["assets"])
                  for tag, group in spec["groups"].items()}
        assert len(actor.get_components_by_class(u.StaticMeshComponent)) == 1 + len(groups)
        report["actors"][label] = dict(package=package, root=replacement.get_path_name(),
                                       owners=spec["ids"], groups=groups)
        u.log(f"Downtown {label}: {len(groups)} groups, create={create}")
    assert report["sky"] == sky(actors)
    house_clearance(actors[k] for k in descs)
    if save:
        assert INSTALL and u.EditorLoadingAndSavingUtils.save_packages(save, False)
    if not INSTALL:
        assert report == d.read(d.OUT / "install.json")
    name = MODE if PROJECT.parent == d.STAGE else "checkout"
    d.write(d.OUT / (name + ".json"), report)
    u.log(f"Downtown {name} passed, {len(report['assets'])} assets")


if __name__ == "__main__":
    main()
