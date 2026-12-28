"""Install a Wolfe M6 profile, or verify it in a fresh UE 5.9 commandlet.

Set WOLFE6_PROFILE to earlier, light, mixed or detailed. Run once with
WOLFE6_MODE=install and again with WOLFE6_MODE=verify. Only the staged
near actor and assets in /Game/Wolfe6 can be saved. No HLOD rebuild.
"""

import json
import math
import os
import sys
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3] / "Saved/regional-rollout/Wolfe6"
LEVEL = "/Game/World/Regional/L_RegionalStream"
LABEL = "SM_Regional02_0196"
PROFILE = os.environ["WOLFE6_PROFILE"]
MODE = os.environ["WOLFE6_MODE"]
INSTALL = MODE == "install"
OUT = ROOT / PROFILE
GEOMETRY = ROOT / "geometry" / PROFILE
SITES = ("317", "319", "320", "324")
W = u.WorldPartitionBlueprintLibrary
S = u.get_engine_subsystem(u.SubobjectDataSubsystem)
B = u.SubobjectDataBlueprintFunctionLibrary
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import ue_assets as assets


def read(path):
    return json.loads(path.read_bytes())


def materials(c):
    return [
        c.get_material(i).get_path_name() if c.get_material(i) else None
        for i in range(c.get_num_materials())
    ]


def tag(site):
    return "Wolfe6_" + site


def children(actor):
    result = {}
    for c in actor.get_components_by_class(u.StaticMeshComponent):
        for site in SITES:
            if c.component_has_tag(tag(site)):
                assert (
                    site not in result and c.get_attach_parent() == actor.root_component
                )
                assert c.static_mesh.get_path_name().startswith(
                    assets.DEST + "/SM_" + site + "_"
                )
                result[site] = c
    assert not result or result.keys() == set(SITES), result
    return result


def retained(actor, groups, baseline, *, added_components=None):
    """Fingerprint all existing placements, overrides, UV transforms and collision."""
    records = {}
    comps = actor.get_components_by_class(u.StaticMeshComponent)
    if added_components is None:
        added_components = len(children(actor))
    assert len(comps) == 2 + len(groups) + added_components
    for key in [*groups, "R3A_Collision_0196"]:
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
                    (
                        t.translation.to_tuple(),
                        t.rotation.to_tuple(),
                        t.scale3d.to_tuple(),
                    )
                )
        else:
            assert row["mesh"] == baseline["meshes"][2]
            assert (
                c.static_mesh.get_num_triangles(0) == baseline["collision"]["triangles"]
            )
            assert row["profile"] == "BlockAll" and row["hidden"] and not row["visible"]
        records[key] = row
    assert materials(actor.root_component) == baseline["slots"]
    return assets.digest(records)


def handles(actor):
    return {
        B.get_associated_object(B.get_data(h)): h
        for h in S.k2_gather_subobject_data_for_instance(actor)
    }


def attach(actor, site):
    parent = handles(actor)[actor.root_component]
    handle, error = S.add_new_subobject(
        u.AddNewSubobjectParams(parent_handle=parent, new_class=u.StaticMeshComponent)
    )
    assert not str(error), str(error)
    c = B.get_associated_object(B.get_data(handle))
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_editor_property("component_tags", [u.Name(tag(site))])
    c.set_collision_profile_name("BlockAll")
    c.set_editor_property("generate_overlap_events", False)
    return c


def swap(actor, original, target, manifest, meshes):
    current = children(actor)
    root = actor.root_component
    if current:
        assert root.static_mesh.get_path_name().startswith(
            assets.DEST + "/SM_Near_0196_"
        )
        assert assets.E.get_metadata_tag(root.static_mesh, assets.TAG)
    else:
        assert root.static_mesh == original
    if not INSTALL:
        return False
    changed = root.static_mesh != target
    if changed:
        actor.modify()
        root.modify()
        assert root.set_static_mesh(target)
    if not manifest and current:
        sub = handles(actor)
        remove = [sub[c] for c in current.values()]
        assert S.k2_delete_subobjects_from_instance(
            sub[actor.root_component], remove
        ) == len(remove)
        assert not children(actor)
    for site, row in manifest.items():
        c = current.get(site)
        if (
            c
            and c.static_mesh == meshes[site]
            and math.dist(c.get_world_location().to_tuple(), row["pivot"]) < 0.001
        ):
            continue
        changed = True
        actor.modify()
        if not c:
            c = attach(actor, site)
        c.modify()
        if c.static_mesh != meshes[site]:
            assert c.set_static_mesh(meshes[site])
        delta = u.Vector(*row["pivot"]) - actor.get_actor_location()
        c.set_relative_transform(u.Transform(location=delta), False, True)
    return changed


def checked_site(actor, site, c, sm, row):
    assert c.static_mesh == sm and c.get_attach_parent() == actor.root_component
    assert c.is_visible() and not c.get_editor_property("hidden_in_game")
    assert c.get_editor_property("mobility") == u.ComponentMobility.STATIC
    assert str(c.get_collision_profile_name()) == "BlockAll"
    assert c.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    assert math.dist(c.get_world_location().to_tuple(), row["pivot"]) < 0.001
    assert c.get_world_scale() == u.Vector(1, 1, 1)
    assert c.get_world_rotation().is_near_equal(u.Rotator(), 0.0001)
    assert c.get_num_materials() == len(row["slots"])
    assert all(
        c.get_material(i) == sm.get_material(i) for i in range(c.get_num_materials())
    )
    return {
        "id": row["id"],
        "tag": tag(site),
        "pivot": row["pivot"],
        "mesh": sm.get_path_name(),
        "triangles": row["triangles"],
        "sha": row["sha"],
        "materials": dict(zip(row["slots"], materials(c))),
    }


def prepare(original, baseline):
    if PROFILE == "earlier":
        return original, {}, {}
    selection = read(HERE.parent / "transfer/sample.json")["sites"]
    sites = {
        s["address"].split()[0]: s
        for s in selection
        if s["earlier"]["batch"] == LABEL and s["address"].endswith(" Wolfe Street")
    }
    manifest = read(GEOMETRY / "manifest.json")
    assert sites.keys() == manifest.keys() == set(SITES)
    plans = read(ROOT / "plans.json")
    assert set(plans) == {LABEL}
    p = plans[LABEL]
    assert len(p["removed"]) == 4 and set(p["removed"]) == {
        s["id"] for s in sites.values()
    }
    assert p["near_asset"].split(".")[0] == original.get_path_name().split(".")[0]
    assert (
        p["near_before"] == original.get_num_triangles(0)
        and p["pivot"] == baseline["pivot"]
    )
    assert p["near_sha"] == baseline["near_check"]["sha"]
    assert p["near_before"] - p["near_after"] == sum(
        s["earlier"]["triangles"] for s in sites.values()
    )
    inputs = {}
    for site, row in manifest.items():
        assert row["id"] == sites[site]["id"] and len(row["slots"]) == len(
            set(row["slots"])
        )
        detailed = (
            PROFILE == "detailed" or PROFILE == "mixed" and site in ("320", "324")
        )
        assert row["tier"] == ("detailed" if detailed else "economy"), (
            site,
            row["tier"],
        )
        assert (
            len(row["pivot"]) == 3
            and math.dist(row["pivot"], baseline["pivot"]) < 40000
        )
        inputs[site] = assets.read_buffer(
            GEOMETRY / (site + ".bin"), row["triangles"], row["sha"]
        )
    raw = assets.read_buffer(
        ROOT / "residual" / (LABEL + ".bin"), p["near_after"], p["new_near_sha"]
    )
    near = assets.mesh("Near_0196", raw, p["new_near_sha"], INSTALL, original=original)
    finishes = {
        k: assets.finish(k, INSTALL)
        for k in sorted({k for r in manifest.values() for k in r["slots"]})
    }
    meshes = {
        site: assets.mesh(
            site,
            inputs[site],
            row["sha"],
            INSTALL,
            materials={k: finishes[k] for k in row["slots"]},
        )
        for site, row in manifest.items()
    }
    return near, manifest, meshes


def main():
    assert (
        __debug__
        and PROFILE in ("earlier", "light", "mixed", "detailed")
        and MODE in ("install", "verify")
    )
    project = Path(
        u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
    ).resolve()
    assert (
        project == ROOT / "region" and (project / "Fredericksburg.uproject").is_file()
    ), project
    prior = read(ROOT.parent / "R3a/verify.json")
    baseline = prior["batches"]["0196"]
    groups = {g["label"]: g for g in prior["groups"] if g["batch"] == LABEL}
    assert len(groups) == 12 and len(baseline["removed"]) == 5
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    (desc,) = [d for d in W.get_actor_descs() if str(d.label) == LABEL]
    assert desc.is_spatially_loaded and str(desc.actor_package) == baseline["near"]
    W.load_actors([desc.guid])
    (actor,) = [
        a
        for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
        if a.get_actor_label() == LABEL
    ]
    pkg = actor.get_package()
    assert pkg.get_name() == baseline["near"] and pkg.get_name().startswith(
        "/Game/__ExternalActors__/"
    )
    file = project / "Content" / (pkg.get_name()[len("/Game/") :] + ".uasset")
    assert file.resolve() == file and file.is_file()
    assert (project / "Content/Wolfe6").resolve() == project / "Content/Wolfe6"
    root = actor.root_component
    assert (
        actor.get_actor_enable_collision()
        and math.dist(actor.get_actor_location().to_tuple(), baseline["pivot"]) < 0.01
    )
    assert root.get_world_rotation().is_near_equal(
        u.Rotator(), 0.0001
    ) and root.get_world_scale() == u.Vector(1, 1, 1)
    old = baseline["near_check"]
    original = u.load_asset(old["mesh"])
    assert original and original.get_num_triangles(0) == old["n"]
    assert assets.E.get_metadata_tag(original, "Regional02") == old["sha"]
    before = retained(actor, groups, baseline)
    target, manifest, meshes = prepare(original, baseline)
    changed = swap(actor, original, target, manifest, meshes)
    assert (
        root.static_mesh == target
        and root.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    )
    assert root.is_visible() and not root.get_editor_property("hidden_in_game")
    active = children(actor)
    assert active.keys() == manifest.keys()
    sites = {
        s: checked_site(actor, s, active[s], meshes[s], r) for s, r in manifest.items()
    }
    assert retained(actor, groups, baseline) == before
    report = {
        "profile": PROFILE,
        "label": LABEL,
        "package": pkg.get_name(),
        "near": target.get_path_name(),
        "near_triangles": target.get_num_triangles(0),
        "near_sha": assets.E.get_metadata_tag(target, "Regional02"),
        "prior_groups": len(groups),
        "prior_components_sha": before,
        "sites": sites,
    }
    if changed:
        assert INSTALL and file.stat().st_nlink == 1, file
        assert u.EditorLoadingAndSavingUtils.save_packages([pkg], False)
    if not INSTALL and (PROFILE != "earlier" or (OUT / "install.json").exists()):
        assert report == read(OUT / "install.json")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (MODE + ".json")).write_text(json.dumps(report, indent=2, sort_keys=True))
    u.log(f"Wolfe6 {PROFILE} {MODE} passed, changed={changed}, sites={len(sites)}")


if __name__ == "__main__":
    main()
