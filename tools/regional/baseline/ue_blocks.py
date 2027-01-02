"""Unattended CityBlocks mesh batches, external actor binding and clean reload audit.

Run in the checkout with -run=PythonScript. FRED_BLOCKS_MODE is probe, assets,
sample, install or verify. Assets and read-only source sampling use half-open
FRED_BLOCKS_FIRST/LAST indices into sorted mesh keys. Verify reloads all
bindings independently without creating dynamic copies of the source meshes.
Only assets creates static meshes. Only install can save new ISM materials
and the affected external actors. Neither step saves the map package.
"""
from collections import Counter
import json
import os
from pathlib import Path
import re
import struct
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import downtown as d

MODE = os.environ["FRED_BLOCKS_MODE"]
INSTALL = MODE == "install"
OUT = d.ROLL / "CityBlocks"
TAG = "CityBlocks"
PROJECT = d.ROOT / d.PROJECT
# Share the existing UE importer and component checks, including dedicated
# ISM material copies. Scope its destination and metadata to this commandlet.
os.environ.update(FRED_DOWNTOWN_PROJECT=str(PROJECT), FRED_DOWNTOWN_MODE=MODE)
import ue_downtown as dt

dt.TAG = TAG
d.OUT, d.DEST = OUT, "/Game/World/Regional/CityBlocks"
A = u.get_editor_subsystem(u.EditorActorSubsystem)
E, W, V = dt.E, dt.W, dt.V


def checked_stock(plan):
    stock = {}
    for path, digest in plan["stock"].items():
        file = d.ROOT / d.filename(path)
        assert file.resolve() == file and d.sha(file) == digest, path
        obj = u.load_asset(path)
        assert isinstance(obj, (u.MaterialInterface, u.StaticMesh)), path
        stock[path] = obj
    return stock


def sample(sm, row, raw):
    """Check actual source positions, winding and all UVs at each slot boundary."""
    lod = u.GeometryScriptMeshReadLOD()
    lod.set_editor_property("lod_type", u.GeometryScriptLODType.SOURCE_MODEL)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS and dm.get_triangle_count() == row["triangles"]
    start = 0
    for slot, (_, count) in enumerate(row["slots"]):
        for i in {start, start + count // 2, start + count - 1}:
            mat, valid = dm.get_triangle_material_id(i)
            assert valid and mat == slot, (sm, i, slot, mat)
            valid, *xyz = dm.get_triangle_positions(i)
            assert valid
            tri = [v.to_tuple() for v in xyz]
            for channel in range(3):
                *uv, valid = dm.get_triangle_u_vs(channel, i)
                assert valid
                tri = [v + t.to_tuple() for v, t in zip(tri, uv)]
            expected = [struct.unpack_from("<8f", raw, i * 96 + j * 32) for j in range(3)]
            assert [v[:8] for v in tri] == expected and all(abs(v[8] - .84) < .000001 for v in tri), (sm, i)
        start += count


def city_lod():
    # Resolve the project's helper explicitly. UE has its own Python paths.
    import importlib.util
    spec = importlib.util.spec_from_file_location("fred_lod", HERE.parent / "r15/lod.py")
    lod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lod)
    return lod


def mesh(key, row, stock, report):
    assert re.fullmatch(r"[A-Za-z0-9_-]+", key), key
    sig = d.digest(json.dumps([TAG, row], sort_keys=True).encode())
    path = f"{d.DEST}/SM_{key}_{sig[:12]}"
    solid = row.get("hidden", False) or row.get("solid", False)
    materials = [stock[name] for name, _ in row["slots"]]
    assert materials and all(isinstance(m, u.MaterialInterface) for m in materials)
    assert all(n > 0 for _, n in row["slots"]) and sum(n for _, n in row["slots"]) == row["triangles"]
    if MODE == "assets" and not E.does_asset_exist(path):
        file = d.ROOT / d.filename(path)
        assert file.resolve() == file and not file.exists(), path
        sm = dt.make(path, dt.read_faces(key, row), materials, solid)
        E.set_metadata_tag(sm, TAG, sig)
        if TAG == "CityBlocks" and not solid and re.fullmatch(r".+_Building[0-9]{2}", key):
            # Only a new visual receives reductions. Never edit a reused asset.
            result = city_lod().add_city_levels(sm)
            # The next sample sees the bounds of all generated levels together.
            bounds = {k: result["source"][k] for k in ("origin", "extent", "radius")}
            E.set_metadata_tag(sm, "CityD3Bounds", json.dumps(bounds))
        assert E.save_loaded_asset(sm, False), path
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, TAG) == sig, path
    if E.get_metadata_tag(sm, "R16_Hanover"):
        raise RuntimeError(f"{path} has a later Hanover sidewalk correction. "
                           "Verify that mesh with r16/hanover_run.py. See r16/hanover.md before reimporting.")
    if E.get_metadata_tag(sm, "R20_Lee703"):
        raise RuntimeError(f"{path} has the 703 Lee porch repair. Verify with r20/lee_porch.py "
                           "or regenerate the part from the corrected BN recipe.")
    assert sm.get_num_triangles(0) == row["triangles"], (path, sm.get_num_triangles(0), row["triangles"])
    assert sm.get_num_sections(0) == len(materials) == len(sm.get_editor_property("static_materials")), path
    assert all(sm.get_material(i) == material for i, material in enumerate(materials)), path
    settings = dt.EDITOR.get_lod_build_settings(sm, 0)
    assert settings.get_editor_property("use_full_precision_u_vs")
    assert not settings.get_editor_property("generate_lightmap_u_vs")
    assert not settings.get_editor_property("remove_degenerates")
    if solid:
        body = sm.get_editor_property("body_setup")
        assert body.get_editor_property("double_sided_geometry")
        assert body.get_editor_property("collision_trace_flag") == dt.CM
    if MODE in ("sample", "verify"):
        raw = (OUT / (key + ".bin")).read_bytes()
        assert len(raw) == row["triangles"] * 96 and d.digest(raw) == row["sha"], key
        if MODE == "sample":
            sample(sm, row, raw)
            bounds = E.get_metadata_tag(sm, "CityD3Bounds")
            if TAG == "CityBlocks" and bounds:
                city_lod().check_city_levels(sm, json.loads(bounds))
    report[path] = sig
    return sm


def probe():
    """Record the pre-install actor inventory used to find mesh owners and pivots."""
    d.OUT = OUT / "probe"
    assert d.OUT.resolve() == d.OUT
    d.OUT.mkdir(parents=True, exist_ok=True)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    descs = W.get_actor_descs()
    d.write(d.OUT / "descs.json", {str(a.label): [str(a.actor_package), a.is_spatially_loaded] for a in descs})
    W.load_actors([a.guid for a in descs if a.is_spatially_loaded])
    results = {}
    for actor in A.get_all_level_actors():
        if not isinstance(actor, u.StaticMeshActor):
            continue
        c = actor.static_mesh_component
        if not c.static_mesh:
            continue
        results.setdefault(c.static_mesh.get_name(), []).append([
            actor.get_actor_label(), actor.get_actor_location().to_tuple(), str(c.get_collision_profile_name()),
            c.get_editor_property("ld_max_draw_distance"), len(actor.get_components_by_class(u.StaticMeshComponent)),
            c.static_mesh.get_path_name(), c.is_visible(), actor.get_actor_rotation().to_tuple(),
            len(c.get_editor_property("override_materials"))])
    d.write(d.OUT / "results.json", results)


def retained(actor):
    """Hash existing non-root visual/solid components, including stock instance poses."""
    rows = {}
    for c in actor.get_components_by_class(u.StaticMeshComponent):
        if c == actor.root_component or any(str(t).startswith(TAG + "_") for t in c.get_editor_property("component_tags")):
            continue
        transforms = [c.get_world_transform()]
        instance_data = None
        if isinstance(c, dt.ISM):
            transforms.extend(c.get_instance_transform(i, True) for i in range(c.get_instance_count()))
            instance_data = [c.get_editor_property("num_custom_data_floats"),
                             list(c.get_editor_property("per_instance_sm_custom_data")),
                             c.get_editor_property("instance_start_cull_distance"),
                             c.get_editor_property("instance_end_cull_distance")]
        rows[c.get_name()] = [
            c.static_mesh.get_path_name(), str(c.get_collision_profile_name()), c.is_visible(),
            c.get_editor_property("hidden_in_game"), c.get_editor_property("cast_shadow"),
            c.get_editor_property("ld_max_draw_distance"), instance_data,
            [c.get_material(i).get_path_name() for i in range(c.get_num_materials())],
            [[round(v, 5) for v in t.translation.to_tuple() + t.rotation.to_tuple() + t.scale3d.to_tuple()]
             for t in transforms]]
    return dict(count=len(rows), sha=d.digest(json.dumps(rows, sort_keys=True).encode()))


def owner(actor, name, keys, plan, meshes, info, save):
    root = actor.root_component
    assert isinstance(actor, u.StaticMeshActor) and root == actor.static_mesh_component
    assert actor.get_actor_enable_collision() and actor.get_actor_location() == V(*plan["pivots"][name]), name
    assert root.is_visible() and not root.get_editor_property("hidden_in_game")
    assert root.get_editor_property("mobility") == u.ComponentMobility.STATIC
    assert not root.get_editor_property("override_materials")
    dt.check_transform(root.get_world_transform(), u.Transform(location=actor.get_actor_location()))
    assert keys and not any(plan["meshes"][key].get("hidden") or plan["meshes"][key].get("solid") for key in keys)
    create = root.static_mesh.get_name() == name
    replacement = meshes[keys[0]]
    before = retained(actor)
    if create:
        assert INSTALL and len(actor.get_components_by_class(u.StaticMeshComponent)) == before["count"] + 1
        profile = str(root.get_collision_profile_name())
        assert profile in ("BlockAll", "NoCollision"), (name, profile)
        info.update(original=root.static_mesh.get_path_name(), profile=profile,
                    distance=root.get_editor_property("ld_max_draw_distance"),
                    shadow=root.get_editor_property("cast_shadow"), retained=before)
        actor.modify()
        root.modify()
        root.set_collision_profile_name("NoCollision")
        assert root.set_static_mesh(replacement)
        save.append(actor.get_package())
    assert root.static_mesh == replacement and root.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    assert root.get_editor_property("ld_max_draw_distance") == info["distance"]
    assert root.get_editor_property("cast_shadow") == info["shadow"]
    assert all(root.get_material(i) == replacement.get_material(i) for i in range(root.get_num_materials()))
    assert before == info["retained"], name
    collision = None
    override = plan.get("collision", {})
    if info["profile"] == "BlockAll":
        # Reuse the exact old solid except where the plan explicitly removes
        # obsolete obstructions. Hidden replacement meshes are complex solids.
        if name in override:
            key = override[name]
            assert plan["meshes"][key].get("hidden") is True, (name, key)
            solid = meshes[key]
            tag = TAG + "_Collision"
        else:
            key = name
            solid = u.load_asset(info["original"])
            assert solid and solid.get_name() == name
            tag = TAG + "_Original"
        collision = dt.component(actor, tag, dict(mesh=key, ids=[], distance=0, shadow=False), solid,
                                 dict(meshes={key: dict(hidden=True)}), create, {})
    else:
        assert name not in override, (name, info["profile"])
    for i, key in enumerate(keys[1:], 1):
        group = dict(mesh=key, ids=[], distance=info["distance"], shadow=info["shadow"])
        dt.component(actor, f"{TAG}_Part{i}", group, meshes[key], plan, create, {})
    assert len(actor.get_components_by_class(u.StaticMeshComponent)) == (
        before["count"] + len(keys) + int(info["profile"] == "BlockAll")), name
    assert not create or before == retained(actor), name
    return dict(**info, root=replacement.get_path_name(), meshes=keys, collision=collision)


def solid_group(actor, tag, group, sm, create):
    """A visible driveway or barrier supplies its own collision surface."""
    assert not group["ids"]
    if create:
        parent, = [h for h in dt.S.k2_gather_subobject_data_for_instance(actor)
                   if dt.B.get_associated_object(dt.B.get_data(h)) == actor.root_component]
        handle, error = dt.S.add_new_subobject(u.AddNewSubobjectParams(
            parent_handle=parent, new_class=u.StaticMeshComponent))
        assert not str(error), str(error)
        c = dt.B.get_associated_object(dt.B.get_data(handle))
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_editor_property("component_tags", [u.Name(tag)])
        c.set_collision_profile_name("BlockAll")
        c.set_editor_property("generate_overlap_events", False)
        c.set_cast_shadow(group["shadow"])
        assert c.set_static_mesh(sm)
        c.set_relative_transform(u.Transform(location=V()), False, True)
        c.set_editor_property("ld_max_draw_distance", float(group["distance"]))
    c, = [c for c in actor.get_components_by_class(u.StaticMeshComponent) if c.component_has_tag(tag)]
    assert c.static_mesh == sm and c.get_attach_parent() == actor.root_component
    assert c.is_visible() and not c.get_editor_property("hidden_in_game")
    assert c.get_editor_property("cast_shadow") == group["shadow"]
    assert c.get_editor_property("mobility") == u.ComponentMobility.STATIC
    assert c.get_editor_property("ld_max_draw_distance") == group["distance"]
    assert not c.get_editor_property("generate_overlap_events")
    assert str(c.get_collision_profile_name()) == "BlockAll"
    assert c.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    assert all(c.get_material(i) == sm.get_material(i) for i in range(c.get_num_materials()))
    dt.check_transform(c.get_world_transform(), u.Transform(location=actor.get_actor_location()))
    return dict(mesh=sm.get_path_name(), collision="BlockAll", distance=group["distance"])


def cell(actor, label, spec, plan, meshes, report, save):
    create = actor is None
    pivot = V(*spec["pivot"])
    if create:
        assert INSTALL
        actor = A.spawn_actor_from_class(u.Actor, pivot, u.Rotator())
        actor.set_actor_label(label)
        actor.set_editor_property("tags", [u.Name(TAG)])
        actor.set_editor_property("enable_auto_lod_generation", False)
        actor.set_editor_property("is_spatially_loaded", True)
        actor.root_component.set_mobility(u.ComponentMobility.STATIC)
        save.append(actor.get_package())
    assert actor.get_actor_label() == label and actor.actor_has_tag(TAG)
    assert actor.get_editor_property("is_spatially_loaded") and actor.get_actor_enable_collision()
    assert not actor.get_editor_property("enable_auto_lod_generation")
    dt.check_transform(actor.root_component.get_world_transform(), u.Transform(location=pivot))
    groups = {}
    for tag, group in spec["groups"].items():
        mesh = group["mesh"]
        row = plan["meshes"].get(mesh, {})
        if row.get("solid") and not row.get("hidden"):
            groups[tag] = solid_group(actor, tag, group, meshes[mesh], create)
        else:
            groups[tag] = dt.component(actor, tag, group, meshes[mesh], plan, create, report["assets"])
    assert len(actor.get_components_by_class(u.StaticMeshComponent)) == len(groups) > 0, label
    return actor, dict(groups=groups)


def bind(plan, meshes, report):
    labels = plan["labels"]
    cells = {TAG + "_" + k: row for k, row in plan["cells"].items()}
    assert labels.keys() == plan["owners"].keys() == plan["pivots"].keys()
    assert plan.get("collision", {}).keys() <= labels.keys()
    assert len(set(labels.values())) == len(labels)
    assert all(label.startswith(("SM_Regional02_", "SM_Keep_")) for label in labels.values())
    ids = Counter()
    for spec in cells.values():
        for group in spec["groups"].values():
            ids.update(group["ids"])
            assert all(plan["placements"][key]["mesh"] == group["mesh"] for key in group["ids"])
    assert ids == Counter(plan["placements"].keys())
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    expected = set(labels.values()) | cells.keys()
    descs = [a for a in W.get_actor_descs() if str(a.label) in expected]
    by_label = {str(a.label): a for a in descs}
    assert len(descs) == len(by_label) and set(labels.values()) <= by_label.keys()
    W.load_actors([a.guid for a in descs])
    loaded = {a.get_actor_label(): a for a in A.get_all_level_actors() if a.get_actor_label() in expected}
    assert loaded.keys() == by_label.keys()
    report["sky"] = dt.sky({a.get_actor_label(): a for a in A.get_all_level_actors()})
    # Journal original owner properties before saving any external packages.
    # A retry can then distinguish completed owners from untouched ones.
    path = OUT / "owners.json"
    state = d.read(path) if path.exists() else dict(input_sha=report["input_sha"], owners={})
    assert state["input_sha"] == report["input_sha"]
    save = []
    for name, label in labels.items():
        actor = loaded[label]
        info = state["owners"].setdefault(name, {})
        report["actors"][label] = owner(actor, name, plan["owners"][name], plan, meshes, info, save)
    for label, spec in cells.items():
        loaded[label], report["actors"][label] = cell(loaded.get(label), label, spec, plan, meshes, report, save)
    for label, actor in loaded.items():
        package = actor.get_package().get_name()
        assert package.startswith(d.ACTORS), (label, package)
        file = d.ROOT / d.filename(package)
        assert file.resolve() == file
        spatial = actor.get_editor_property("is_spatially_loaded")
        if label in by_label:
            assert package == str(by_label[label].actor_package) and spatial == by_label[label].is_spatially_loaded
            assert file.stat().st_nlink == 1
        else:
            assert INSTALL and label in cells and not file.exists()
        report["actors"][label].update(package=package, spatial=spatial)
    if save:
        assert INSTALL
        d.write(path, state)
        assert u.EditorLoadingAndSavingUtils.save_packages(save, False)


def main():
    assert __debug__ and MODE in ("probe", "assets", "sample", "install", "verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == PROJECT.parent
    assert OUT.resolve() == OUT
    if MODE == "probe":
        return probe()
    raw = (OUT / "inputs.json").read_bytes()
    plan = json.loads(raw)
    report = dict(input_sha=d.digest(raw), level=d.LEVEL, assets={}, actors={})
    stock = checked_stock(plan)
    keys = sorted(plan["meshes"])
    name = MODE
    batched = MODE in ("assets", "sample")
    if batched:
        first = int(os.getenv("FRED_BLOCKS_FIRST", "0"))
        last = int(os.getenv("FRED_BLOCKS_LAST", str(len(keys))))
        assert 0 <= first < last <= len(keys)
        keys = keys[first:last]
        name = f"{MODE}_{first}_{last}"
    meshes = dict(stock)
    for i, key in enumerate(keys, 1):
        u.log(f"{TAG} {name} mesh {i}/{len(keys)} {key}")
        meshes[key] = mesh(key, plan["meshes"][key], stock, report["assets"])
        if batched:
            del meshes[key]
        if i % 40 == 0:
            u.SystemLibrary.collect_garbage()
    if not batched:
        bind(plan, meshes, report)
        if not INSTALL:
            assert report == d.read(OUT / "install.json"), "Reload differs from installation"
    d.write(OUT / (name + ".json"), report)
    u.log(f"{TAG} {name} passed, {len(report['assets'])} assets, {len(report['actors'])} actors")


if __name__ == "__main__":
    main()
