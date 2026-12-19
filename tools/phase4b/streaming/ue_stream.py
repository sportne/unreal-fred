"""UE 5.9 commandlet entry point. Run through build.py."""

import json
import math
import os
import runpy
import sys
from pathlib import Path

import unreal as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ue_far
from regional import ACTORS, BASE, MAP, ROOT, SOURCE, cell, disk, read, sha, write

if (
    not __debug__
    or Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    != ROOT
):
    raise RuntimeError("Use enabled assertions and the Fredericksburg project")

wp = runpy.run_path(str(ROOT / "tools/phase4handoff/ue_reimport.py"))["wp"]
wp.BASE, wp.MAP = BASE, MAP
E, A, L = wp.E, wp.A, wp.L
W = u.WorldPartitionBlueprintLibrary


def catalog():
    result = {}
    for k, a in wp.actors().items():
        if isinstance(a, (u.WorldDataLayers, u.WorldPartitionHLOD)):
            continue
        p, r = a.get_actor_bounds(False)
        result[k] = row = {
            "kind": a.get_class().get_name(),
            "pos": a.get_actor_location().to_tuple(),
            "center": p.to_tuple(),
            "radius": r.to_tuple(),
            "spatial": bool(a.get_editor_property("is_spatially_loaded")),
        }
        if isinstance(a, u.StaticMeshActor):
            c = a.static_mesh_component
            row.update(
                wp.component(a),
                mesh=c.static_mesh.get_path_name(),
                tri=c.static_mesh.get_num_triangles(0),
            )
    # Ensure JSON round-trip equality.
    return json.loads(json.dumps(result))


def source_catalog():
    assert L.load_level(SOURCE) and wp.package() == SOURCE
    data = catalog()
    patched = wp.actors()["SM_Regional02_0201"].static_mesh_component.static_mesh
    assert E.get_metadata_tag(patched, "Regional02") == read("offline")["batch_sha"]
    assert len(data) == 695
    rows = read("offline")["rows"]
    assert {k for k in data if k.startswith("SM_Regional02_")} == {
        r["name"] for r in rows
    }
    for name, a in data.items():
        a["spatial"] = name.startswith("SM_Regional02_")
    for row in rows:
        k = row["name"]
        a = data[k]
        assert a["mesh"].split(".")[0] == BASE + "/Source/Meshes/" + k
        assert a["tri"] == row["source"] and math.dist(a["pos"], row["pivot"]) < 0.1, k
        assert max(a["radius"][:2]) < 30000
    return data


def compare(original):
    actual = catalog()
    changed = {k for k in original if original[k] != actual.get(k)}
    assert not changed, sorted(changed)[:10]
    return actual


def prepare():
    assert not E.does_asset_exist(MAP)
    original = source_catalog()
    layer = u.AssetToolsHelpers.get_asset_tools().duplicate_asset(
        "HLOD_Proxy",
        BASE,
        u.load_asset("/Engine/Maps/Templates/HLODs/HLODLayer_Instanced"),
    )
    assert layer
    for k, v in {
        "is_spatially_loaded": True,
        "cell_size": 120000,
        "loading_range": 600000,
        "parent_layer": None,
    }.items():
        if layer.get_editor_property(k) != v:
            layer.set_editor_property(k, v)
        assert layer.get_editor_property(k) == v
    assert E.save_loaded_asset(layer, False)
    assert L.new_level_from_template(MAP, SOURCE) and wp.package() == MAP
    live = wp.actors()
    sky = runpy.run_path(str(ROOT / "tools/unreal/import_sky.py"))
    mpc = u.load_asset(sky["BASE"] + "/MPC_MS_Sky")
    for key in ("Day", "Weather"):
        assert not E.does_asset_exist(BASE + "/Sky/LS_MS_WP" + key)
        assert A.destroy_actor(live["MS_" + key])
    sky["cycle"](mpc, live["MS_Sun"], live["MS_Sky"], BASE + "/Sky", "WP")
    sky["weather"](mpc, live["MS_Sun"], BASE + "/Sky", "WP")
    for k, a in wp.actors().items():
        selected = original[k]["spatial"]
        a.set_editor_property("enable_auto_lod_generation", selected)
        if selected:
            a.set_editor_property("hlod_layer", layer)
        if selected != bool(a.get_editor_property("is_spatially_loaded")):
            a.set_editor_property("is_spatially_loaded", selected)
    assert len(compare(original)) == 695
    assert L.save_current_level()
    write(
        "prepared",
        {
            "sky": wp.sequences(),
            "actors": original,
            "rows": read("offline")["rows"],
            "source_sha": sha(disk(SOURCE, ".umap")),
        },
    )


def proxies(save=False):
    rows = {r["name"]: r for r in read("offline")["rows"]}
    material = u.load_asset(BASE + "/M_Far")
    assert material and material.get_editor_property(
        "used_with_instanced_static_meshes"
    )
    assert L.load_level(MAP) and wp.package() == MAP
    descs = W.get_actor_descs()
    hlods = [d for d in descs if str(d.label).startswith("HLOD_Proxy/")]
    assert len(hlods) == 178 and all(d.is_spatially_loaded for d in hlods)
    # The editor's actor list excludes these HLOD actors. Keep package references live.
    packages = [u.load_package(str(d.actor_package)) for d in hlods]
    result = {}
    for desc, pkg in zip(hlods, packages):
        a = u.find_object(None, str(desc.actor_path))
        assert isinstance(a, u.WorldPartitionHLOD) and a.is_package_external()
        path = pkg.get_name()
        assert (
            path.startswith(ACTORS + "/L_RegionalStream/") and pkg == a.get_package()
        ), path
        for c in a.get_components_by_class(u.StaticMeshComponent):
            old = c.static_mesh
            k = old.get_name().replace("SM_Far_", "SM_Regional02_")
            assert k in rows and k not in result
            assert isinstance(c, u.InstancedStaticMeshComponent)
            assert c.get_instance_count() == 1
            pos = c.get_instance_transform(0, True).translation.to_tuple()
            assert math.dist(pos, rows[k]["pivot"]) < 0.1, k
            far = BASE + "/Far/" + k.replace("Regional02", "Far")
            if save:
                assert old.get_path_name().split(".")[0] == BASE + "/Source/Meshes/" + k
                a.modify()
                c.modify()
                assert c.set_static_mesh(u.load_asset(far))
                c.set_editor_property("override_materials", [])
                c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            sm = c.static_mesh
            assert sm.get_path_name().split(".")[0] == far
            assert E.get_metadata_tag(sm, "ProxyInput") == rows[k]["sha"]
            assert list(c.get_materials()) == [material]
            assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
            assert c.get_instance_count() == 1
            assert (
                math.dist(c.get_instance_transform(0, True).translation.to_tuple(), pos)
                < 0.1
            )
            result[k] = {
                "package": path,
                "actor": a.get_actor_label(),
                "proxy": far,
                "tri": sm.get_num_triangles(0),
                "pos": list(pos),
            }
    assert set(rows) == set(result) and sum(r["tri"] for r in result.values()) == 376828
    if save:
        assert u.EditorLoadingAndSavingUtils.save_packages(packages, False)
        write("swap", result)
        return
    assert result == read("swap")
    W.load_actors([d.guid for d in descs if not str(d.label).startswith("HLOD_Proxy/")])
    prepared = read("prepared")
    assert prepared["sky"] == wp.sequences()
    assert prepared["source_sha"] == sha(disk(SOURCE, ".umap"))
    original = prepared["actors"]
    compare(original)
    groups = {}
    for k, r in result.items():
        groups.setdefault(cell(original[k]["center"]), set()).add(r["package"])
    assert len(groups) == 178 and all(len(s) == 1 for s in groups.values())
    ids = {
        str(d.name): str(d.label)
        for d in descs
        if str(d.label) in rows and d.is_spatially_loaded
    }
    assert len(ids) == 323 and set(ids.values()) == set(rows)
    write("runtime_ids", ids)
    write("reload", result)


def refresh():
    original = read("prepared")
    updated = source_catalog()
    key = "SM_Regional02_0201"
    for name, actor in original["actors"].items():
        if name != key:
            assert updated[name] == actor, name
        else:
            assert all(
                updated[name][k] == v
                for k, v in actor.items()
                if k not in ("tri", "materials")
            )
    ue_far.refresh()
    original.update(actors=updated, rows=read("offline")["rows"])
    write("prepared", original)


task = os.environ["FRED_STREAM_TASK"]
if task == "prepare":
    prepare()
elif task == "meshes":
    ue_far.create()
elif task == "swap":
    proxies(save=True)
elif task == "reload":
    proxies()
elif task == "refresh":
    refresh()
elif task == "audit":
    import ue_audit

    ue_audit.check()
elif task == "entrance":
    import ue_collision

    ue_collision.entrance(wp)
elif task == "collision":
    import ue_collision

    ue_collision.check(wp)
else:
    raise ValueError(task)
u.log("Regional stream completed " + task)
