"""R8d diagnostic. Move existing hidden trunk bodies into a separate spatial grid.

Run install and then verify in separate Python commandlets on the isolated R8perf
copy. The binary snapshot preserves original world transforms across the reload.
"""
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import struct

import unreal as ue


BASE = Path(__file__).resolve().parents[3] / "Saved/regional-rollout"
ROOT = BASE / "R8d"
LEVEL = "/Game/World/Regional/L_RegionalStream"
GRID, PREFIX = "TrunkGrid", "R8dTrunk_"
SIZE, RANGE = 15000, 18000
CYLINDER = "/Engine/BasicShapes/Cylinder.Cylinder"
MODE = os.environ["R8D_MODE"]
INSTALL = MODE == "install"
W = ue.WorldPartitionBlueprintLibrary
L = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
A = ue.get_editor_subsystem(ue.EditorActorSubsystem)
V = ue.Vector
RECORD = struct.Struct("<6d")


def read(path):
    return json.loads(path.read_bytes())


def grid():
    spatial, = [obj for obj in ue.ObjectIterator(ue.WorldPartitionRuntimeSpatialHash)
                if obj.get_path_name().startswith(LEVEL + ".")]
    items = list(spatial.get_editor_property("grids"))
    assert len(items) == (1 if INSTALL else 2)
    buildings = items[0].export_text()
    assert 'GridName="Buildings",CellSize=60000,LoadingRange=100000.' in buildings
    if INSTALL:
        g = ue.SpatialHashRuntimeGrid()
        for key, value in dict(grid_name=GRID, cell_size=SIZE, loading_range=RANGE,
                               block_on_slow_streaming=True,
                               debug_color=ue.LinearColor(0.18, 0.6, 0.32, 1)).items():
            g.set_editor_property(key, value)
        spatial.modify()
        spatial.set_editor_property("grids", items + [g])
        items = list(spatial.get_editor_property("grids"))
    assert items[0].export_text() == buildings
    g = items[1]
    assert str(g.get_editor_property("grid_name")) == GRID
    assert g.get_editor_property("cell_size") == SIZE
    assert g.get_editor_property("loading_range") == RANGE
    assert g.get_editor_property("block_on_slow_streaming")
    assert "HLODLayer=None" in g.export_text()
    assert tuple(g.get_editor_property("origin").to_tuple()) == (0, 0)
    return [x.export_text() for x in items]


def new_owner(label, pivot, values, mesh):
    a = A.spawn_actor_from_class(ue.Actor, pivot, ue.Rotator())
    a.set_actor_label(label)
    a.set_editor_property("tags", [ue.Name("R8dTrunk")])
    a.set_editor_property("enable_auto_lod_generation", False)
    a.set_editor_property("is_spatially_loaded", True)
    a.set_editor_property("runtime_grid", GRID)
    a.set_actor_enable_collision(True)
    sub = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    handle = sub.k2_gather_subobject_data_for_instance(a)[0]
    handle, error = sub.add_new_subobject(ue.AddNewSubobjectParams(
        parent_handle=handle, new_class=ue.InstancedStaticMeshComponent))
    assert not str(error), str(error)
    helper = ue.SubobjectDataBlueprintFunctionLibrary
    c = helper.get_associated_object(helper.get_data(handle))
    if c.get_attach_parent() != a.root_component:
        snap = ue.AttachmentRule.SNAP_TO_TARGET
        c.attach_to_component(a.root_component, "None", snap, snap, snap, False)
    c.set_relative_location(V(0, 0, 0), False, True)
    a.root_component.set_mobility(ue.ComponentMobility.STATIC)
    c.set_mobility(ue.ComponentMobility.STATIC)
    c.set_static_mesh(mesh)
    c.set_editor_property("component_tags", [ue.Name(label)])
    c.set_collision_profile_name("BlockAll")
    c.set_cast_shadow(False)
    c.set_visibility(False, True)
    c.set_hidden_in_game(True, True)
    local = [ue.Transform(location=V(*v[:3]) - pivot, rotation=ue.Rotator(),
                          scale=V(*v[3:])) for v in values]
    c.add_instances(local, False, False, False)
    # A cylinder grazing the next cell would promote the entire group. Adjust
    # only the hidden component's bounds, leaving body transforms untouched.
    # A just-populated hidden ISM can still report an empty cached bound.
    factor = 1.
    for axis, pos in enumerate((pivot.x, pivot.y)):
        lo = min(v[axis] - v[axis+3]*50 for v in values)
        hi = max(v[axis] + v[axis+3]*50 for v in values)
        factor = min(factor, (SIZE-2*abs(.5*(lo+hi)-pos)-6)/(hi-lo))
    assert factor > .99, (label, factor)
    if factor < 1.:
        c.set_editor_property("bounds_scale", factor)
    return a


def main():
    assert __debug__ and MODE in ("install", "verify")
    assert Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve() == ROOT/"region"
    assert read(ROOT/"stage.json")["independent"]
    assert L.load_level(LEVEL)
    grids = grid()
    mesh = ue.load_asset(CYLINDER)
    assert mesh.get_num_triangles(0) == 512
    descs = {str(d.label): d for d in W.get_actor_descs()
             if str(d.label).startswith(("R5Tree_", "R5Far_", PREFIX))}
    assert (len(descs) == 1342) == INSTALL
    W.load_actors([d.guid for d in descs.values()])
    actors = {a.get_actor_label(): a for a in A.get_all_level_actors() if a.get_actor_label() in descs}
    assert set(actors) == set(descs)
    source = read(BASE/"R5a/verified.json") | read(BASE/"R5a/verified_far.json")
    seen, packages, grouped = set(), [], defaultdict(list)
    snapshot = ROOT/"trunks.bin"
    visuals = []
    with snapshot.open("xb" if INSTALL else "rb") as f:
        for label, a in sorted(actors.items()):
            if label.startswith(PREFIX):
                continue
            for c in a.get_components_by_class(ue.InstancedStaticMeshComponent):
                tag = str(c.get_editor_property("component_tags")[0])
                r = source[tag]
                assert tag not in seen and r["actor"] == label
                seen.add(tag)
                if not r["collision"]:
                    assert c.get_instance_count() == r["count"]
                    assert c.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
                    assert c.get_editor_property("cast_shadow") and c.is_visible()
                    visuals.append([tag, c.static_mesh.get_path_name(), c.get_instance_count(),
                                    c.get_editor_property("instance_end_cull_distance"),
                                    [m.get_path_name() for m in c.get_materials()]])
                    continue
                assert c.static_mesh.get_path_name() == CYLINDER and c.get_editor_property("hidden_in_game")
                if INSTALL:
                    assert c.get_instance_count() == r["count"]
                    assert str(c.get_collision_profile_name()) == "BlockAll"
                for i in range(r["count"]):
                    if INSTALL:
                        t = c.get_instance_transform(i, True)
                        assert t.rotation.rotator().is_near_equal(ue.Rotator(), .0001)
                        value = (*t.translation.to_tuple(), *t.scale3d.to_tuple())
                        f.write(RECORD.pack(*value))
                    else:
                        value = RECORD.unpack(f.read(RECORD.size))
                    grouped[math.floor(value[0]/SIZE), math.floor(value[1]/SIZE)].append(value)
                if INSTALL:
                    a.modify()
                    c.modify()
                    c.clear_instances()
                    c.set_collision_profile_name("NoCollision")
                    packages.append(a.get_package())
                assert c.get_instance_count() == 0
                assert c.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
    assert len(seen) == len(source) == 3865 and snapshot.stat().st_size == 337813 * RECORD.size
    assert len(packages) == (671 if INSTALL else 0)
    assert len(grouped) == 4096 and max(map(len, grouped.values())) == 316
    result = {}
    error = 0.
    for i, ((x, y), values) in enumerate(sorted(grouped.items())):
        if i % 250 == 0:
            ue.log(f"R8d {MODE} {i}/{len(grouped)}")
        label = f"{PREFIX}{x}_{y}"
        pivot = V((x+.5)*SIZE, (y+.5)*SIZE, 0)
        a = new_owner(label, pivot, values, mesh) if INSTALL else actors[label]
        assert str(a.get_editor_property("runtime_grid")) == GRID
        assert a.get_editor_property("is_spatially_loaded") and a.get_actor_enable_collision()
        assert not a.get_editor_property("enable_auto_lod_generation")
        c, = a.get_components_by_class(ue.InstancedStaticMeshComponent)
        assert c.get_attach_parent() == a.root_component and c.static_mesh == mesh
        assert not c.is_visible() and c.get_editor_property("hidden_in_game")
        assert not c.get_editor_property("cast_shadow")
        assert str(c.get_collision_profile_name()) == "BlockAll"
        assert c.get_collision_enabled() == ue.CollisionEnabled.QUERY_AND_PHYSICS
        assert c.get_instance_count() == len(values)
        if INSTALL:
            packages.append(a.get_package())
        else:
            assert descs[label].is_spatially_loaded
            assert (c.get_world_location() - pivot).length() < .001
            bounds = descs[label].bounds
            for v in (bounds.min, bounds.max):
                assert max(abs(v.x-pivot.x), abs(v.y-pivot.y)) < SIZE/2, (label, bounds)
            for j,v in enumerate(values):
                t = c.get_instance_transform(j, True)
                error = max(error, (t.translation - V(*v[:3])).length())
                assert (t.scale3d - V(*v[3:])).length() < .00001
                assert t.rotation.rotator().is_near_equal(ue.Rotator(), .0001)
        result[label] = dict(source=a.get_path_name(), count=len(values),
                             bounds_scale=c.get_editor_property("bounds_scale"))
    assert error < .01, error
    record = dict(grids=grids, groups=result, visuals=sorted(visuals))
    if INSTALL:
        assert L.save_current_level()
        assert ue.EditorLoadingAndSavingUtils.save_packages(packages, False)
        (ROOT/"owners.json").write_text(json.dumps(record))
    else:
        assert len(descs) == len(result)+1342
        assert read(ROOT/"owners.json") == record
    report = dict(groups=len(grouped), trunks=sum(map(len, grouped.values())),
                  visual_components=len(visuals), max_error_cm=error,
                  min_scale=min(v["bounds_scale"] for v in result.values()))
    (ROOT/(MODE+".json")).write_text(json.dumps(report))
    ue.log("R8d "+str(report))


main()
