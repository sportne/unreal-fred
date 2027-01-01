"""Transfer selected regional geometry through source meshes on existing actors."""

import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import struct
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R18"
GEO = OUT / "geo"
sys.path.insert(0, str(HERE))
MODE = os.environ["FRED_CORRIDORS"]
LEVEL = "/Game/World/Regional/L_RegionalStream"
E = u.EditorAssetLibrary
W = u.WorldPartitionBlueprintLibrary


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    assert OUT in path.resolve().parents
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")


def pkg(obj):
    return obj.get_path_name().split(".")[0]


def file(path):
    assert path.startswith("/Game/") and ".." not in path and ":" not in path
    f = ROOT / "Content" / (path[6:] + ".uasset")
    assert f.resolve() == f
    return f


def digest(path):
    return hashlib.sha256(file(path).read_bytes()).hexdigest()


def source(sm):
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), opts, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dm


def scene(want):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    desc = [d for d in W.get_actor_descs() if want(str(d.label))]
    W.load_actors([d.guid for d in desc])
    labels = {str(d.label): d for d in desc}
    found = {
        a.get_actor_label(): a
        for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
        if a.get_actor_label() in labels
    }
    assert len(desc) == len(labels) and labels.keys() == found.keys(), labels.keys() - found.keys()
    return found


def actor_info(a):
    c = a.static_mesh_component
    assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation().is_near_equal(
        u.Rotator(), 0.0001
    )
    sm = c.static_mesh
    actor = a.get_package().get_name()
    assert actor.startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
    return dict(
        actor=actor,
        mesh=pkg(sm),
        origin=list(c.get_world_location().to_tuple()),
        visible=c.is_visible() and not c.get_editor_property("hidden_in_game"),
        collision=str(c.get_collision_enabled()),
        enabled=a.get_actor_enable_collision(),
        profile=str(c.get_collision_profile_name()),
        materials=[pkg(m) if m else None for m in c.get_materials()],
        spatial=bool(a.get_editor_property("is_spatially_loaded")),
        grid=str(a.get_editor_property("runtime_grid")),
        lods=sm.get_num_lods(),
        asset=digest(pkg(sm)),
        owner=digest(actor),
    )


def positions(dm, origin):
    x, y, z = origin
    raw = bytearray()
    point = struct.Struct("<3d").pack
    for i in range(dm.get_triangle_count()):
        valid, a, b, c = dm.get_triangle_positions(i)
        assert valid
        for v in (a, b, c):
            raw.extend(point((x + v.x) * 0.01, -(y + v.y) * 0.01, 10.0 + (z + v.z) * 0.01))
    return raw


def probe():
    GEO.mkdir(exist_ok=True)
    names = lambda label: bool(
        re.fullmatch(
            r"SM_WP_C\d+_(water_pass|terrain_block|terrain_far_block|riverbed_block|rail_block)|R8g(Terrain|Distant)_C320_.*|R8gDistant_C314_150_(100|150)",
            label,
        )
    )
    actors = scene(names)
    catalog = {k: actor_info(v) for k, v in actors.items()}
    write(GEO / "actors.json", catalog)
    result = {}
    for label, a in sorted(actors.items(), key=lambda p: (p[0].startswith("R8g"), p[0])):
        if not (
            re.fullmatch(
                r"SM_WP_C(1|2|315|320|321)_(water_pass|terrain_block|riverbed_block)|R8g(Terrain|Distant)_C320_.*|R8gDistant_C314_150_(100|150)",
                label,
            )
            or label.endswith("_rail_block")
        ):
            continue
        sm = a.static_mesh_component.static_mesh
        row = catalog[label].copy()
        dm = source(sm)
        if not result:
            u.log(
                "R18 geometry API "
                + str(
                    [
                        s
                        for s in dir(dm)
                        if ("vertex" in s or "triangle_indices" in s) and not s.startswith("_")
                    ]
                )
            )
        _, mats, ok = dm.get_all_triangle_material_i_ds()
        ids = (
            list(u.GeometryScript_List.convert_index_list_to_array(mats))
            if ok
            else [0] * dm.get_triangle_count()
        )
        slots = [[int(k), sum(1 for _ in g)] for k, g in itertools.groupby(ids)]
        assert len(ids) == dm.get_triangle_count()
        raw = positions(dm, row["origin"])
        row.update(
            file=label + ".bin",
            sha=hashlib.sha256(raw).hexdigest(),
            triangles=len(ids),
            slots=[[row["materials"][i], n] for i, n in slots],
            indices=slots,
        )
        (GEO / row["file"]).write_bytes(raw)
        result[label] = row
        u.log(f"R18 {label} {len(ids)} triangles, {len(slots)} runs")
        if len(result) % 8 == 0:
            write(GEO / "partial.json", result)
    write(GEO / "index.json", result)


def street():
    owners = scene(lambda s: s.endswith("_X100Y102"))
    records = {}
    for label, a in owners.items():
        for c in a.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh or isinstance(c, u.InstancedStaticMeshComponent):
                continue
            sm = c.static_mesh
            if sm.get_num_triangles(0) < 10 or not "X100Y102" in sm.get_name():
                continue
            key = "CharlesWalk" if sm.get_name() == "SM_X100Y102_Surface00_620bc7f963cf" else sm.get_name()
            origin = c.get_world_location().to_tuple()
            assert c.get_world_scale() == u.Vector(1, 1, 1) and c.get_world_rotation().is_near_equal(
                u.Rotator(), 0.0001
            )
            dm = source(sm)
            raw = positions(dm, origin)
            _, mats, ok = dm.get_all_triangle_material_i_ds()
            ids = (
                list(u.GeometryScript_List.convert_index_list_to_array(mats))
                if ok
                else [0] * dm.get_triangle_count()
            )
            slots = [[int(k), sum(1 for _ in g)] for k, g in itertools.groupby(ids)]
            mats = [pkg(m) if m else None for m in c.get_materials()]
            (GEO / (key + ".bin")).write_bytes(raw)
            actor = a.get_package().get_name()
            records[key] = dict(
                actor=actor,
                label=label,
                mesh=pkg(sm),
                origin=origin,
                file=key + ".bin",
                asset=digest(pkg(sm)),
                owner=digest(actor),
                profile=str(c.get_collision_profile_name()),
                sha=hashlib.sha256(raw).hexdigest(),
                triangles=len(raw) // 72,
                indices=slots,
                materials=mats,
                slots=[[mats[i], n] for i, n in slots],
            )
            u.log("R18 street " + str((key, origin, len(raw) // 72)))
    write(GEO / "street.json", records)
    assert "CharlesWalk" in records


def bind():
    import ue_bind

    ue_bind.install(MODE, OUT, scene, source, actor_info, digest, read, write)


def assets():
    import ue_assets

    plan = read(OUT / "plan.json")
    for k, v in plan["owners"].items():
        assert digest(v["mesh"]) == v["asset"], k
    if MODE == "assets":
        sys.path.insert(0, str(HERE / "water"))
        import ue_water

        water = ue_water.publish(True, review=os.environ["FRED_CORRIDORS_REVIEW"] == "1")
        write(OUT / "water.json", water)
        write(OUT / "water_mode.json", "review" if os.environ["FRED_CORRIDORS_REVIEW"] == "1" else "final")
    ue_assets.publish(plan, source, True, skip_water=MODE == "geometry")


def main():
    assert __debug__ and "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    {
        "probe": probe,
        "street": street,
        "geometry": assets,
        "assets": assets,
        "rehearse": bind,
        "install": bind,
        "update": bind,
        "verify": bind,
    }[MODE]()
    u.log(f"R18 {MODE} complete")


if __name__ == "__main__":
    main()
