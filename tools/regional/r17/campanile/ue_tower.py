"""PythonScript commandlet. FRED_TOWER=probe, offline court.py, then apply and verify."""
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MODE = os.getenv("FRED_TOWER", "probe")
sys.path.insert(0, str(HERE.parents[1] / "baseline"))
os.environ.update(FRED_DOWNTOWN_PROJECT=str(ROOT / "Fredericksburg.uproject"), FRED_DOWNTOWN_MODE="install" if MODE == "apply" else "verify")
import ue_downtown as dt

A = u.get_editor_subsystem(u.EditorActorSubsystem)
W, E = dt.W, dt.E
LABEL = "SM_Regional02_0116"
PIVOT = (-109000,14800,1400)


def read(sm):
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), opts, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dm


def cuts(dm):
    found = []
    for i in range(dm.get_triangle_count()):
        ok, *pts = dm.get_triangle_positions(i)
        assert ok
        if all((p.x+11121)**2+(p.y-19154)**2 < 750**2 for p in pts):
            found.append(i)
    return found


import hashlib
import json
import struct

OUT = ROOT / "Saved/R17Tower"
DEST = "/Game/World/Regional/Campanile/"
TAG = "CentennialCampanile"
KIT = "/Game/MarketSquare/Exteriors_3L1/MI_3L_"
MATS = dict(White=KIT+"Ivory", Gold=KIT+"Gold", Bronze=KIT+"Bronze", Metal=KIT+"steel",
            Dial="/Game/Fredericksburg/Library/Materials/MI_Porcelain", Limestone=KIT+"Limestone", BrickTrim=KIT+"InfillBrick",
            Brick="/Game/Fredericksburg/Library/Masonry/CarolineBrick/M_BrickField",
            Black="/Game/Fredericksburg/Library/Materials/MI_Black", Collision=KIT+"Stone")
# USGS dome centroid and VGIN 2310225 edge direction. Seat the low piers
# under the lowest local terrain sample (45.24 m). UE cm above datum 10 m.
SITE = dict(xyz_cm=[-120110,34020,3520], rotation=[0,-29,0], scale=[1,1,1])
BUILDING = LABEL + "_Building00_844c402b812b"
CUT = {LABEL:(64880,1556), BUILDING:(110000,2416)}
WORK = ROOT / "Saved/R17CampusWork"
COURT = "CentennialCourt"


def grade_probe():
    """Survey nearby source triangles, including the city's visible paths."""
    x, y, z = SITE["xyz_cm"]
    def near(d):
        b = d.bounds
        return (not str(d.label).startswith("HLOD_Proxy/") and
                b.min.x <= x+2400 and b.max.x >= x-2400 and
                b.min.y <= y+2400 and b.max.y >= y-2400)
    descs = [d for d in W.get_actor_descs() if near(d)]
    W.load_actors([d.guid for d in descs])
    labels = {str(d.label) for d in descs}
    records = {}
    for a in A.get_all_level_actors():
        if a.get_actor_label() not in labels:
            continue
        for c in a.get_components_by_class(u.StaticMeshComponent):
            sm = c.static_mesh
            if not sm or isinstance(c,dt.ISM):
                continue
            name = sm.get_name()
            if not name.startswith(("SM_Curb_C314", "SM_WP_C314_terrain_block_11", "SM_Finish_")):
                continue
            loc = c.get_world_location()
            dx,dy,dz = x-loc.x, y-loc.y, z-loc.z
            u.log(f"Campus probe {name} {a.get_actor_label()}")
            dm = read(sm)
            rows = []
            for i in range(dm.get_triangle_count()):
                ok, *p = dm.get_triangle_positions(i)
                assert ok
                if (min(v.x for v in p)>dx+2400 or max(v.x for v in p)<dx-2400 or
                    min(v.y for v in p)>dy+2400 or max(v.y for v in p)<dy-2400 or
                    min(v.z for v in p)>dz+200 or max(v.z for v in p)<dz-200):
                    continue
                slot, _ = dm.get_triangle_material_id(i)
                *uv, valid = dm.get_triangle_u_vs(0, i)
                rows.append([slot, [[v.x-dx,v.y-dy,v.z-dz] for v in p],
                             [v.to_tuple() for v in uv] if valid else None])
            if rows:
                dt.check_transform(c.get_world_transform(), u.Transform(location=loc))
                mats = [m.get_path_name().split(".")[0] if m else None for m in c.get_materials()]
                records[name] = dict(materials=mats, profile=str(c.get_collision_profile_name()), rows=rows)
                u.log(f"Campus samples {name} {len(rows)}")
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "grade.json").write_text(json.dumps(records))


def cached(name, signature, make):
    path = DEST + "SM_" + name
    if not E.does_asset_exist(path):
        assert MODE == "apply" and not (ROOT / dt.d.filename(path)).exists()
        sm = make(path)
        E.set_metadata_tag(sm, TAG, signature)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, TAG) == signature
    return sm


def trim(original, nm):
    total, removed = CUT[nm]
    def make(path):
        dm = read(original)
        ids = cuts(dm)
        assert dm.get_triangle_count() == total and len(ids) == removed
        dm.delete_triangles_from_mesh(u.GeometryScript_List.convert_array_to_index_list(ids))
        assert dm.get_triangle_count() == total-removed
        sm = E.duplicate_asset(original.get_path_name().split(".")[0], path)
        assert sm
        opts = u.GeometryScriptCopyMeshToAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, opts, u.GeometryScriptMeshWriteLOD())
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        return sm
    sm = cached(nm+"_Retained", f"{nm}_{total}_{removed}", make)
    assert sm.get_num_triangles(0) == total-removed
    assert not cuts(read(sm))
    assert [s.material_interface for s in sm.get_editor_property("static_materials")] == [
        s.material_interface for s in original.get_editor_property("static_materials")]
    return sm


def tower(hidden):
    counts = json.loads((OUT/"counts.json").read_bytes())
    assert counts.keys() == MATS.keys()
    vs, ids, mats = [], [], []
    digest = hashlib.sha256()
    for name in sorted(counts):
        if (name == "Collision") != hidden:
            continue
        raw = (OUT/(name+".bin")).read_bytes()
        assert len(raw) == 96*counts[name]
        digest.update(raw + MATS[name].encode())
        vs.extend(struct.iter_unpack("<8f", raw))
        ids.extend([len(mats)]*counts[name])
        mats.append(u.load_asset(MATS[name]))
    assert all(mats) and len(ids) == (252 if hidden else 21868)
    key = TAG + ("_Collision" if hidden else "")
    sm = cached(key, digest.hexdigest(), lambda path: dt.make(path, (vs, ids), mats, hidden))
    assert read(sm).get_triangle_count() == len(ids)
    assert [sm.get_material(i) for i in range(len(mats))] == mats
    return key, sm


def court(hidden):
    slots = json.loads((WORK/"court.json").read_bytes())
    vs, ids, mats = [], [], []
    digest = hashlib.sha256()
    for name, (material, count) in slots.items():
        if (name == "Collision") != hidden:
            continue
        raw = (WORK/(name+".bin")).read_bytes()
        assert len(raw) == 96*count
        digest.update(raw + material.encode())
        vs.extend(struct.iter_unpack("<8f", raw))
        ids.extend([len(mats)]*count)
        mats.append(u.load_asset(material))
    assert mats and all(mats) and ids
    key = COURT + ("_Collision" if hidden else "")
    sm = cached(key, digest.hexdigest(), lambda path: dt.make(path, (vs, ids), mats, hidden))
    assert sm.get_num_triangles(0) == len(ids)
    assert sm.get_num_sections(0) == len(mats)
    assert [sm.get_material(i) for i in range(len(mats))] == mats
    if hidden:
        body = sm.get_editor_property("body_setup")
        assert body.get_editor_property("double_sided_geometry")
        assert body.get_editor_property("collision_trace_flag") == dt.CM
    if MODE == "verify":
        dt.readback(sm, (vs,ids))
    return key, sm


def main():
    assert __debug__ and MODE in ("probe","apply","verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(dt.d.LEVEL)
    desc, = [d for d in W.get_actor_descs() if str(d.label) == LABEL]
    W.load_actors([desc.guid])
    actor, = [a for a in A.get_all_level_actors() if a.get_actor_label() == LABEL]
    assert actor.get_actor_enable_collision() and actor.get_actor_location().to_tuple() == PIVOT
    parts = actor.get_components_by_class(u.StaticMeshComponent)
    create = not any(c.component_has_tag(TAG) for c in parts)
    add_court = not any(c.component_has_tag(COURT) for c in parts)
    assert not create or add_court
    assert len(parts) == (4 if create else 6 if add_court else 8)
    if MODE == "probe":
        for c in parts:
            dm = read(c.static_mesh)
            u.log(f"Tower {c.static_mesh.get_name()} {len(cuts(dm))}/{dm.get_triangle_count()}")
        grade_probe()
        return
    assert MODE == "apply" or not add_court
    changes = []
    for nm in CUT:
        orig = "/Game/World/Regional/" + ("Source/Meshes/" if nm == LABEL else "CityBlocks/") + nm
        original = u.load_asset(orig)
        assert original
        replacement = trim(original, nm)
        c, = [c for c in parts if c.static_mesh == (original if create else replacement)]
        dt.check_transform(c.get_world_transform(), u.Transform(location=actor.get_actor_location()))
        assert str(c.get_collision_profile_name()) == ("BlockAll" if nm == LABEL else "NoCollision")
        changes.append((c,replacement))
    towers = [tower(hidden) for hidden in (False,True)]
    courts = [court(hidden) for hidden in (False,True)]
    if add_court:
        actor.modify()
    if create:
        for c, sm in changes:
            c.modify()
            assert c.set_static_mesh(sm)
    for batch, add in [(towers,create), (courts,add_court)]:
        for hidden, (key, sm) in enumerate(batch):
            group = dict(mesh=key, ids=["site"], distance=0, shadow=not hidden)
            plan = dict(meshes={key:dict(hidden=bool(hidden))}, placements={"site":SITE})
            dt.component(actor,key,group,sm,plan,add,{})
            u.log(f"Tower {key} {sm.get_num_triangles(0)} render triangles")
    if add_court:
        package = actor.get_package()
        assert package.get_name() == str(desc.actor_package)
        assert u.EditorLoadingAndSavingUtils.save_packages([package], False)
    u.log(f"Tower {MODE} complete {actor.get_package().get_name()}")

main()
