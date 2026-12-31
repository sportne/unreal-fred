"""UE PythonScript commandlet. FRED_ELEVATORS=probe|apply|verify."""
from hashlib import sha256
import struct
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODE = os.getenv("FRED_ELEVATORS", "probe")
sys.path.insert(0, str(HERE.parent / "baseline"))
os.environ.update(FRED_DOWNTOWN_PROJECT=str(ROOT / "Fredericksburg.uproject"),
                  FRED_DOWNTOWN_MODE="install" if MODE == "apply" else "verify")
import ue_downtown as dt

A = u.get_editor_subsystem(u.EditorActorSubsystem)
W, E = dt.W, dt.E
OUT = ROOT / "Saved/R17Elevators"
LABEL = "SM_Regional02_0197"


def read(sm):
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), opts, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dm


def probe():
    OUT.mkdir(parents=True, exist_ok=True)
    match = [d for d in W.get_actor_descs() if "0197" in str(d.label)]
    W.load_actors([d.guid for d in match])
    for actor in A.get_all_level_actors():
        if actor.get_actor_label() not in [str(d.label) for d in match]:
            continue
        for c in actor.get_components_by_class(u.StaticMeshComponent):
            sm = c.static_mesh
            if not sm:
                continue
            u.log(f"Elevator {actor.get_actor_label()} {sm.get_path_name()} {c.get_world_transform()} {c.get_collision_profile_name()}")
            if "0197" not in sm.get_name():
                continue
            dm = read(sm)
            loc = c.get_world_location().to_tuple()
            rows = {}
            for i in range(dm.get_triangle_count()):
                ok, *pts = dm.get_triangle_positions(i)
                assert ok
                p = pts[0]
                if any((p.x+loc[0]-x)**2+(p.y+loc[1]-y)**2 < 1400**2 for x,y in ((21200,60500),(28400,59500))):
                    rows[i] = [p.to_tuple() for p in pts]
            u.log(f"Elevator {sm.get_name()} {len(rows)}/{dm.get_triangle_count()}")
            (OUT / (sm.get_name()+".json")).write_text(json.dumps([loc, dm.get_triangle_count(), rows]))


DEST = "/Game/World/Regional/Elevators/"
SOURCE = "/Game/World/Regional/CityBlocks/"
TAG = "StationElevators"
PIVOT = (28700,79000,300)
# Inclusive LOD0 source ranges on the pinned packages. In particular, exclude
# the adjoining wing returns inside the north tower bounds (e.g. 554-561 in
# Building00 and 53669-53672 on the solid). Spatial cuts alone lose them.
DONORS = {
    "SM_Near_0197_df3d858f45b2ca74_Building00_44a0c05b0d43": (
        "ba30b1d6f0bfa8a719f6bd1be89a5a6960c1c33575ca1924d05aafb00f03d152", 110000,
        [(252,507),(4256,4267),(4784,4895),(11836,11871),(13564,15171),
         (84483,84520),(92219,92228),(92705,92706),(94542,94581),(99180,99369)]),
    "SM_Near_0197_df3d858f45b2ca74_Building01_f9118b896755": (
        "250c6c8e21218a0fa2c3d1f05f13cf3a4257fef1f12c776209c87254d65be17c", 110000,
        [(834,945),(1138,1149),(5602,5713),(9890,9925),(37701,38348),
         (80737,80750),(87827,87836),(88027,88028),(96543,96582),(102582,102651)]),
    "SM_Z_Solid_Near_0197_df3d858f45b2ca74_cd7c8770c4db": (
        "3134d99f94735858905458380b619d6364e3e52ad0d831efa808d11039f199cf", 62547,
        [(26776,26885),(45166,45281),(58099,58142),(61003,61026),(61807,61808),
         (32170,32351),(41736,41855),(51751,51788),(59521,59538),(62110,62111)]),
}


def cached(name, signature, make):
    path = DEST+name
    if not E.does_asset_exist(path):
        assert MODE=="apply" and not (ROOT / dt.d.filename(path)).exists()
        sm = make(path)
        E.set_metadata_tag(sm,TAG,signature)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm,TAG)==signature, path
    return sm


def inventory(dm, skip):
    # UE may sort by section or rotate the first corner. Check every
    # neighbor's coordinates, winding and assigned material.
    rows = []
    for i in range(dm.get_triangle_count()):
        if i in skip:
            continue
        ok, *points = dm.get_triangle_positions(i)
        slot, valid = dm.get_triangle_material_id(i)
        assert ok and valid
        tri = tuple(t.to_tuple() for t in points)
        j = tri.index(min(tri))
        rows.append((slot, tri[j:]+tri[:j]))
    return sorted(rows)


def retain(original, name):
    pin,total,ranges = DONORS[name]
    source = SOURCE + name
    assert sha256((ROOT / dt.d.filename(source)).read_bytes()).hexdigest()==pin, name
    ids = {i for a,b in ranges for i in range(a,b+1)}
    donor = read(original)
    assert donor.get_triangle_count()==total
    kept = inventory(donor,ids)

    def make(path):
        donor.delete_triangles_from_mesh(u.GeometryScript_List.convert_array_to_index_list(sorted(ids)))
        assert donor.get_triangle_count()==len(kept)
        sm = E.duplicate_asset(source,path)
        assert sm
        opts = u.GeometryScriptCopyMeshToAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            donor, sm, opts, u.GeometryScriptMeshWriteLOD())
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        return sm

    sig = sha256((pin+str(ranges)).encode()).hexdigest()
    sm = cached(name+"_Retained",sig,make)
    assert inventory(read(sm),set()) == kept, name
    assert sm.get_num_triangles(0)==len(kept)
    assert [s.material_interface for s in sm.get_editor_property("static_materials")] == [
        s.material_interface for s in original.get_editor_property("static_materials")]
    if name.startswith("SM_Z_"):
        assert sm.get_editor_property("body_setup").get_editor_property("collision_trace_flag")==dt.CM
    u.log(f"Elevator retained {name} {len(kept)}/{total}")
    return sm


def elevators(hidden):
    vertices, slots, mats = [], [], []
    digest = sha256()
    for name,(material,count,pin) in sorted(json.loads((OUT/"manifest.json").read_bytes()).items()):
        if (name=="solid")!=hidden:
            continue
        raw = (OUT/(name+".bin")).read_bytes()
        assert len(raw)==96*count and sha256(raw).hexdigest()==pin
        digest.update(raw+material.encode())
        vertices.extend(struct.iter_unpack("<8f",raw))
        slots.extend([len(mats)]*count)
        mats.append(u.load_asset(material))
    assert all(mats) and slots
    tag = TAG + ("_Collision" if hidden else "")
    sm = cached("SM_"+tag, digest.hexdigest(),
                lambda path: dt.make(path, (vertices,slots), mats,hidden))
    assert sm.get_num_triangles(0)==len(slots)
    assert [sm.get_material(i) for i in range(len(mats))]==mats
    if hidden:
        assert sm.get_editor_property("body_setup").get_editor_property("collision_trace_flag")==dt.CM
    return tag,sm


def install():
    desc, = [d for d in W.get_actor_descs() if str(d.label)==LABEL]
    W.load_actors([desc.guid])
    actor, = [a for a in A.get_all_level_actors() if a.get_actor_label()==LABEL]
    assert actor.get_actor_enable_collision() and actor.get_actor_location().to_tuple()==PIVOT
    parts = actor.get_components_by_class(u.StaticMeshComponent)
    create = not any(c.component_has_tag(TAG) for c in parts)
    assert len(parts)==(10 if create else 12)
    assert MODE=="apply" or not create
    changes = []
    for name in DONORS:
        original = u.load_asset(SOURCE+name)
        replacement = retain(original,name)
        c, = [c for c in parts if c.static_mesh==(original if create else replacement)]
        dt.check_transform(c.get_world_transform(), u.Transform(location=actor.get_actor_location()))
        assert str(c.get_collision_profile_name())==("BlockAll" if name.startswith("SM_Z_") else "NoCollision")
        changes.append((c,replacement))
    lifts = [elevators(hidden) for hidden in (False,True)]
    if create:
        actor.modify()
        for c,sm in changes:
            c.modify()
            assert c.set_static_mesh(sm)
    for hidden,(key,sm) in enumerate(lifts):
        group = dict(mesh=key, ids=["site"], distance=0, shadow=not hidden)
        site = dict(xyz_cm=list(PIVOT), rotation=[0,0,0], scale=[1,1,1])
        plan = dict(meshes={key:dict(hidden=bool(hidden))}, placements={"site":site})
        dt.component(actor,key,group,sm,plan,create,{})
        u.log(f"Elevator {key} {sm.get_num_triangles(0)} triangles")
    if create:
        package = actor.get_package()
        assert package.get_name()==str(desc.actor_package)
        assert u.EditorLoadingAndSavingUtils.save_packages([package], False)
    u.log(f"Elevator {MODE} complete {actor.get_package().get_name()}")


def main():
    assert __debug__ and MODE in ("probe", "apply", "verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(dt.d.LEVEL)
    if MODE == "probe":
        return probe()
    install()

main()
