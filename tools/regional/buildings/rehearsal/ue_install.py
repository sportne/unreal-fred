"""Commandlet-only near installer and independent source/render readback."""

import math
import os
import sys
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rehearsal import stage, ue_finishes
from runtime import ue_palette

W = u.WorldPartitionBlueprintLibrary
S = u.get_engine_subsystem(u.SubobjectDataSubsystem)
B = u.SubobjectDataBlueprintFunctionLibrary
MODE = os.environ["M9_MODE"]
INSTALL = MODE == "install"
BLOCK = u.CollisionEnabled.QUERY_AND_PHYSICS


def materials(comp):
    return [
        comp.get_material(i).get_path_name() if comp.get_material(i) else None
        for i in range(comp.get_num_materials())
    ]


def retained(actor, plan, old, groups, count):
    """Fingerprint all pre-existing components on the batch, including instance UVs."""
    comps = actor.get_components_by_class(u.StaticMeshComponent)
    assert len(comps) == 1 + len(groups) + int(bool(old)) + count, (actor, len(comps))
    records = {}
    assert materials(actor.root_component) == plan["slots"]
    labels = list(groups)
    if old:
        labels.append("R3A_Collision_" + actor.get_actor_label()[-4:])
    for key in labels:
        (c,) = [c for c in comps if c.component_has_tag(key)]
        assert c.get_attach_parent() == actor.root_component
        row = {
            "mesh": c.static_mesh.get_path_name(),
            "materials": materials(c),
            "location": c.get_world_location().to_tuple(),
            "scale": c.get_world_scale().to_tuple(),
            "rotation": c.get_world_rotation().to_tuple(),
            "profile": str(c.get_collision_profile_name()),
            "visible": c.is_visible(),
            "hidden": c.get_editor_property("hidden_in_game"),
        }
        if key in groups:
            g = groups[key]
            assert row["mesh"] == g["asset"] and row["materials"] == g["materials"]
            assert c.get_instance_count() == len(g["ids"])
            assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
            row["uv"] = list(c.get_editor_property("per_instance_sm_custom_data"))
            row["stride"] = c.get_editor_property("num_custom_data_floats")
            row["instances"] = []
            for i in range(c.get_instance_count()):
                t = c.get_instance_transform(i, True)
                row["instances"].append(
                    (t.translation.to_tuple(), t.rotation.to_tuple(), t.scale3d.to_tuple())
                )
        else:
            assert row["mesh"] == old["meshes"][2]
            assert c.static_mesh.get_num_triangles(0) == old["collision"]["triangles"]
            assert row["profile"] == "BlockAll" and row["hidden"] and not row["visible"]
        records[key] = row
    return stage.common.digest(records)


def component(actor, ref, mesh, row, create):
    tag = stage.DEST.rsplit("/", 1)[-1] + "_" + ref
    if create:
        (parent,) = [
            h
            for h in S.k2_gather_subobject_data_for_instance(actor)
            if B.get_associated_object(B.get_data(h)) == actor.root_component
        ]
        handle, error = S.add_new_subobject(
            u.AddNewSubobjectParams(parent_handle=parent, new_class=u.StaticMeshComponent)
        )
        assert not str(error), str(error)
        comp = B.get_associated_object(B.get_data(handle))
        comp.modify()
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_editor_property("component_tags", [u.Name(tag)])
        comp.set_collision_profile_name("BlockAll")
        comp.set_editor_property("generate_overlap_events", False)
        assert comp.set_static_mesh(mesh)
        delta = u.Vector(*row["pivot"]) - actor.get_actor_location()
        comp.set_relative_transform(u.Transform(location=delta), False, True)
    (c,) = [c for c in actor.get_components_by_class(u.StaticMeshComponent) if c.component_has_tag(tag)]
    assert c.static_mesh == mesh and c.get_attach_parent() == actor.root_component
    assert c.is_visible() and not c.get_editor_property("hidden_in_game")
    assert c.get_editor_property("mobility") == u.ComponentMobility.STATIC
    assert str(c.get_collision_profile_name()) == "BlockAll" and c.get_collision_enabled() == BLOCK
    assert math.dist(c.get_world_location().to_tuple(), row["pivot"]) < 0.001
    assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation().is_near_equal(
        u.Rotator(), 0.0001
    )
    assert c.get_num_materials() == len(row["slots"])
    assert all(c.get_material(i) == mesh.get_material(i) for i in range(c.get_num_materials()))
    return {
        "id": row["id"],
        "owners": row["owners"],
        "batch": row["batch"],
        "tag": tag,
        "pivot": row["pivot"],
        "mesh": mesh.get_path_name(),
        "triangles": mesh.get_num_triangles(0),
        "sections": mesh.get_num_sections(0),
        "sha": row["sha"],
        "palette_sha": row["palette_sha"],
        "materials": dict(zip(row["slots"], materials(c))),
    }


def validate_actor(actor, label, plan, old, original, pins, create):
    package = actor.get_package().get_name()
    name = stage.actor_file(package)
    assert name in pins and (not plan["actor_package"] or package == plan["actor_package"])
    assert actor.get_actor_enable_collision()
    assert math.dist(actor.get_actor_location().to_tuple(), plan["pivot"]) < 0.01
    root = actor.root_component
    assert root.get_world_rotation().is_near_equal(u.Rotator(), 0.0001)
    assert root.get_world_scale() == u.Vector(1, 1, 1)
    if old:
        assert old["near"] == package and old["pivot"] == plan["pivot"]
        assert old["slots"] == plan["slots"] and old["removed"] == plan["preserved_assemblies"]
        check = old["near_check"]
        assert (check["mesh"], check["n"], check["sha"]) == (
            plan["near_asset"],
            plan["near_before"],
            plan["near_sha"],
        )
    else:
        previous = stage.read(stage.ROLL / "R1/actors.json")[label]
        assert not plan["preserved_assemblies"] and previous["pos"] == plan["pivot"]
        assert previous["materials"] == plan["slots"]
        assert previous["mesh"] == plan["near_asset"] and previous["tri"] == plan["near_before"]
    assert original and original.get_num_triangles(0) == plan["near_before"]
    assert u.EditorAssetLibrary.get_metadata_tag(original, "Regional02") == plan["near_sha"]
    if create:
        assert root.static_mesh == original
        assert stage.common.sha(stage.TRIAL / name) == pins[name]
    return package


def main():
    assert __debug__ and MODE in ("install", "verify")
    path = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert path == stage.TRIAL and stage.PROJECT.is_file()
    folder = path / "Content" / stage.DEST.removeprefix("/Game/")
    assert folder.resolve() == folder
    manifest, plans, signature = stage.inputs()
    keep = {}
    if INSTALL and stage.PRODUCTION:
        pending = stage.read(stage.OUT / "pending.json")
        assert pending["input_sha"] == signature
        keep = pending["batches"]
        assert keep.keys() <= plans.keys()
    pins = stage.pins()
    prior = stage.read(stage.ROLL / "R3a/verify.json")
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(stage.LEVEL)
    descs = [d for d in W.get_actor_descs() if str(d.label) in plans]
    assert len(descs) == len(plans) and all(d.is_spatially_loaded for d in descs)
    W.load_actors([d.guid for d in descs])
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    keys = {k for row in manifest.values() for k in row["slots"]}
    assets = ue_finishes.configure(keys, INSTALL)
    batches, sites, packages = {}, {}, []
    for d in descs:
        label = str(d.label)
        create = INSTALL and label not in keep
        plan = plans[label]
        (actor,) = [a for a in actors if a.get_actor_label() == label]
        root = actor.root_component
        old = prior["batches"].get(label[-4:])
        groups = {g["label"]: g for g in prior["groups"] if g["batch"] == label}
        original = u.load_asset(plan["near_asset"])
        package = validate_actor(actor, label, plan, old, original, pins, create)
        assert package == str(d.actor_package)
        raw = assets.read_buffer(
            stage.RESIDUAL / (label + ".bin"), plan["near_after"], plan["new_near_sha"]
        )
        near = assets.mesh("Near_" + label[-4:], raw, plan["new_near_sha"], create, original=original)
        if create:
            before = retained(actor, plan, old, groups, 0)
            actor.modify()
            root.modify()
            assert root.set_static_mesh(near)
            packages.append(actor.get_package())
        assert root.static_mesh == near and root.get_collision_enabled() == BLOCK
        assert root.is_visible() and not root.get_editor_property("hidden_in_game")
        subjects = {s: r for s, r in manifest.items() if r["batch"] == label}
        for ref, row in subjects.items():
            data = assets.read_buffer(stage.GEOMETRY / (ref + ".bin"), row["triangles"], row["sha"])
            mesh, packed = ue_palette.mesh(assets, ref, data, row, create)
            sites[ref] = component(actor, ref, mesh, packed, create)
        after = retained(actor, plan, old, groups, len(subjects))
        assert not create or before == after
        batches[label] = {
            "package": package,
            "mesh": near.get_path_name(),
            "near_sha": plan["new_near_sha"],
            "triangles": near.get_num_triangles(0),
            "prior_groups": len(groups),
            "prior_components_sha": after,
            "retained": len(plan["retained"]),
            "removed": sorted(plan["removed"]),
        }
        u.log(
            f"{stage.PROFILE} {label} {MODE} passed {len(subjects)} houses, {len(plan['retained'])} retained owners"
        )
    assert set(sites) == set(manifest) and set(batches) == set(plans)
    report = {"level": stage.LEVEL, "input_sha": signature, "batches": batches, "sites": sites}
    if INSTALL:
        assert len(packages) == len(plans) - len(keep)
        assert all(batches[key] == previous for key, previous in keep.items())
        if packages:
            assert u.EditorLoadingAndSavingUtils.save_packages(packages, False)
    else:
        assert report == stage.read(stage.OUT / "install.json")
    stage.write(stage.OUT / (MODE + ".json"), report)
    u.log(f"{stage.PROFILE} {MODE} passed {len(sites)} Light houses, {len(batches)} batches")


if __name__ == "__main__":
    main()
