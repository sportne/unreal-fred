"""Install on existing owners only. Rehearse is in-memory and verify is read-only."""

from collections import defaultdict
from pathlib import Path
import os
import sys
import unreal as u

from ue_assets import dt, DEST, publish
import ue_trees

E = u.EditorAssetLibrary
TAG = "CorridorR18_"


def attached(a, key, row, sm, edit):
    tag = TAG + key
    hidden = row["hidden"]
    solid = row["solid"]
    cast = not (hidden or key.startswith("Canal_Pool"))
    profile = "BlockAll" if solid else "NoCollision"
    if edit:
        (parent,) = [
            h
            for h in dt.S.k2_gather_subobject_data_for_instance(a)
            if dt.B.get_associated_object(dt.B.get_data(h)) == a.root_component
        ]
        handle, err = dt.S.add_new_subobject(
            u.AddNewSubobjectParams(parent_handle=parent, new_class=u.StaticMeshComponent)
        )
        assert not str(err), str(err)
        c = dt.B.get_associated_object(dt.B.get_data(handle))
        c.modify()
        c.set_mobility(u.ComponentMobility.STATIC)
        c.set_editor_property("component_tags", [u.Name(tag)])
        c.set_collision_profile_name(profile)
        c.set_editor_property("generate_overlap_events", False)
        c.set_cast_shadow(cast)
        if hidden:
            c.set_visibility(False)
            c.set_hidden_in_game(True)
            for field in dt.FLAGS:
                c.set_editor_property(field, False)
        assert c.set_static_mesh(sm)
        c.set_relative_transform(u.Transform(location=u.Vector(0, 0, 0)), False, True)
    (check,) = [m for m in a.get_components_by_class(u.StaticMeshComponent) if m.component_has_tag(tag)]
    assert check.static_mesh == sm and check.get_attach_parent() == a.root_component
    assert check.get_world_location() == a.root_component.get_world_location()
    assert check.get_world_scale() == u.Vector(1, 1, 1) and check.get_world_rotation().is_near_equal(
        u.Rotator(), 0.0001
    )
    assert check.get_editor_property("cast_shadow") == cast and check.is_visible() != hidden
    assert check.get_editor_property("hidden_in_game") == hidden
    assert (check.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS) == solid
    assert str(check.get_collision_profile_name()) == profile
    assert all(check.get_material(i) == u.load_asset(mat) for i, (mat, _) in enumerate(row["slots"]))


def street(a, old, sm, edit, digest):
    assert a.get_package().get_name() == old["actor"] and digest(old["mesh"]) == old["asset"]
    donor = u.load_asset(old["mesh"])
    (c,) = [
        c
        for c in a.get_components_by_class(u.StaticMeshComponent)
        if c.static_mesh == (donor if edit else sm)
    ]
    assert list(c.get_world_location().to_tuple()) == old["origin"]
    assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation().is_near_equal(
        u.Rotator(), 0.0001
    )
    if edit:
        c.modify()
        assert c.set_static_mesh(sm)
    assert c.static_mesh == sm and str(c.get_collision_profile_name()) == old["profile"]
    assert [m.get_path_name().split(".")[0] if m else None for m in c.get_materials()] == old["materials"]
    return sm.get_path_name().split(".")[0]


def install(mode, out, scene, source, actor_info, digest, read, write):
    plan = read(out / "plan.json")
    initial = mode in ("rehearse", "install")
    assert initial or mode in ("update", "verify")
    report = read(out / "install.json") if not initial else None
    before = read(out / "before.json")
    water = read(out / "water.json")
    if not initial:
        sys.path.insert(0, str(Path(__file__).resolve().parent / "water"))
        import ue_water

        assert ue_water.publish(False, review=os.environ["FRED_CORRIDORS_REVIEW"] == "1") == water
    meshes = publish(plan, source, False)
    river = u.load_asset(DEST + "M_R18_River")
    assert river and river.get_path_name().split(".")[0] in water
    trees = ue_trees.targets(plan["trees"])
    components = defaultdict(list)
    for key in plan["street"]:
        components[plan["owners"][key]["label"]].append(key)
    labels = (plan["owners"].keys() - set(plan["street"])) | trees.keys() | components.keys()
    if mode == "update":
        assert labels == report["actors"].keys()
    actors = scene(labels.__contains__)
    save = []
    by_owner = defaultdict(dict)
    for key, row in plan["meshes"].items():
        by_owner[row["label"]][key] = row
    entries = {}
    assets = {row["asset"]: digest(row["asset"]) for row in (plan["changes"] | plan["meshes"]).values()}
    retired = set()
    for label, a in sorted(actors.items()):
        edit = initial
        path = a.get_package().get_name()
        assert path.startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
        pin = before["Content/" + path[6:] + ".uasset"]
        assert digest(path) == (pin if edit else report["actors"][label]["sha"]), label
        row = entries[label] = dict(path=path)
        if edit:
            a.modify()
        if label in components:
            row["components"] = {}
            for key in components[label]:
                old = plan["owners"][key]
                retired.add(old["mesh"])
                row["components"][key] = street(a, old, meshes[key], edit, digest)
        elif label in trees:
            row["trees"] = ue_trees.fit(a, trees[label], None if edit else report["actors"][label]["trees"])
        else:
            old = plan["owners"][label]
            assert digest(old["mesh"]) == old["asset"] and old["actor"] == path
            if edit:
                live = actor_info(a)
                assert live == old, (label, {k: (v, old[k]) for k, v in live.items() if v != old[k]})
            c = a.static_mesh_component
            parts = by_owner[label]
            patch = label in plan["changes"] or label in parts and parts[label]["mode"] == "replace"
            hide = any(r["hide_original"] for r in parts.values())
            wet = label in plan["water"]
            if patch:
                retired.add(old["mesh"])
            if edit:
                c.modify()
                if patch:
                    assert c.set_static_mesh(meshes[label])
                if wet:
                    c.set_material(0, river)
                if hide:
                    c.set_cast_shadow(False)
                    c.set_visibility(False)
                    c.set_hidden_in_game(True)
            for key, r in parts.items():
                if r["mode"] == "attach":
                    attached(a, key, r, meshes[key], edit)
            current = actor_info(a)
            for prop in ("actor", "origin", "collision", "profile", "enabled", "grid", "spatial", "lods"):
                assert old[prop] == current[prop], (label, prop, current[prop], old[prop])
            expected = (plan["changes"] | plan["meshes"])[label]["asset"] if patch else old["mesh"]
            assert current["mesh"] == expected and current["visible"] == (old["visible"] and not hide), label
            mats = old["materials"]
            if wet:
                assert not current["enabled"]
                mats = [DEST + "M_R18_River"]
            if label in parts and parts[label]["mode"] == "replace":
                mats = [mat for mat, n in parts[label]["slots"]]
            assert mats == current["materials"], (label, mats, current["materials"])
            row["mesh"] = expected
            row["attachments"] = [r["asset"] for r in parts.values() if r["mode"] == "attach"]
        if edit:
            save.append(a.get_package())
    # Commit external actors only once, after every component and instance agrees.
    assert len(entries) == len(labels)
    if mode == "install":
        assert u.EditorLoadingAndSavingUtils.save_packages(save, False)
    for label, entry in entries.items():
        entry["sha"] = digest(entry["path"])
    result = dict(actors=entries, meshes=assets, retired=sorted(retired))
    if not initial:
        if mode == "update":
            # A finish-only revision may replace owned mesh data without touching actors.
            assert report["meshes"].keys() == assets.keys()
            for key, mesh in plan["meshes"].items():
                if mesh["solid"]:
                    assert assets[mesh["asset"]] == report["meshes"][mesh["asset"]], key
            for key, mesh in plan["changes"].items():
                assert assets[mesh["asset"]] == report["meshes"][mesh["asset"]], key
            report["meshes"] = assets
        assert report == result, "The reloaded actor or mesh report differs from the install"
        write(out / "checked_water.json", {pkg: digest(pkg) for pkg in water})
    if mode == "update":
        write(out / "install.json", result)
        write(out / "verify.json", result)
    else:
        write(out / (mode + ".json"), result)
    u.log(
        f"R18 {len(entries)} owners, {len(assets)} meshes, {len(trees)} tree groups and {len(retired)} replaced roots"
    )
