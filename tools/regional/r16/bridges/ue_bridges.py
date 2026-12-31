"""UE PythonScript, FRED_BRIDGES=apply or verify. No map package save.

Apply reads generate.py output and writes a candidate release.json to Saved.
Retain the verified receipt alongside this script. Fresh verification then
needs only the checked-in packages and scripts.
"""

from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R16/Bridges"
DEST = "/Game/World/Regional/Bridges"
MODE = os.environ["FRED_BRIDGES"]
assert MODE in ("apply","verify")
APPLY = MODE=="apply"
TAG = "R16Bridge"
TILES = {"C1","C2","C315","C321","C320","C326"}
E,M = u.EditorAssetLibrary,u.MaterialEditingLibrary
W = u.WorldPartitionBlueprintLibrary
sys.path.insert(0,str(HERE.parents[1] / "baseline"))
os.environ.update(FRED_DOWNTOWN_PROJECT=str(ROOT / "Fredericksburg.uproject"),
                  FRED_DOWNTOWN_MODE="assets" if APPLY else "verify")
import ue_downtown as dt
import downtown as d
d.OUT = OUT


def pkg(obj):
    return obj.get_path_name().split(".")[0]


def file(path):
    assert path.startswith("/Game/") and ".." not in path and ":" not in path
    f = ROOT / "Content" / (path[6:]+".uasset")
    assert f.resolve()==f and (not f.exists() or f.stat().st_nlink==1)
    return f


def digest(path):
    return sha256(file(path).read_bytes()).hexdigest()


def signature(row):
    return sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()


def materials(plan):
    stock={}
    for path,h in plan["stock"].items():
        assert digest(path)==h,path
        stock[path]=u.load_asset(path)
        assert isinstance(stock[path],u.MaterialInterface)
    base=stock[plan["form"]]
    for path,values in plan["mix"].items():
        assert path.startswith(DEST+"/MI_Bridge_")
        if APPLY and not E.does_asset_exist(path):
            assert not file(path).exists()
            mat=E.duplicate_asset(plan["form"],path)
            assert mat
            assert M.set_material_instance_vector_parameter_value(mat,"Tint",u.LinearColor(*values[:3],1))
            for key,value in zip(("Rough","Metal"),values[3:]):
                assert M.set_material_instance_scalar_parameter_value(mat,key,value)
            M.update_material_instance(mat)
            E.set_metadata_tag(mat,TAG,signature(values))
            assert E.save_loaded_asset(mat,False)
        mat=stock[path]=u.load_asset(path)
        assert E.get_metadata_tag(mat,TAG)==signature(values)
        assert mat.get_editor_property("parent")==base.get_editor_property("parent")
        col=M.get_material_instance_vector_parameter_value(mat,"Tint")
        actual=[col.r,col.g,col.b]+[M.get_material_instance_scalar_parameter_value(mat,k)
                                    for k in ("Rough","Metal")]
        assert max(abs(x-y) for x,y in zip(values,actual))<.0001
        for k in ("Field","Relief"):
            assert M.get_material_instance_texture_parameter_value(mat,k)==M.get_material_instance_texture_parameter_value(base,k)
    return stock


def render(sm,row,raw):
    # Read the render index buffers directly. The old sheets intentionally
    # retain back faces. GeometryScript's render converter can drop duplicates.
    assert sm.get_num_lods()==1 and sm.get_num_triangles(0)==row["triangles"]
    assert sm.get_num_sections(0)==len(row["slots"])
    assert len(sm.get_editor_property("static_materials"))==len(row["slots"])
    h=sha256()
    offset=0
    for slot,(mat,n) in enumerate(row["slots"]):
        assert pkg(sm.get_material(slot))==mat
        pts,idx,_,uv,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(sm,0,slot)
        assert len(idx)==3*n and len(pts)==len(uv)
        corners=[a.to_tuple()+b.to_tuple() for a,b in zip(pts,uv)]
        def ordered(t):
            return min(t,t[1:]+t[:1],t[2:]+t[:2])
        actual=sorted(ordered(tuple(corners[idx[j+k]] for k in range(3))) for j in range(0,len(idx),3))
        for tri in actual:
            for v in tri:
                h.update(struct.pack("<5f",*v))
        if raw is not None:
            # StaticMeshBuilder may reuse the UV of a coincident corner
            # within 1/1024. Winding, positions and section must match.
            expected=sorted(ordered(tuple(struct.unpack_from("<5f",raw,j+k*32)
                                         for k in range(3))) for j in range(offset,offset+96*n,96))
            def positions(t):
                return tuple(v[:3] for v in t)
            for orig,saved in zip(sorted(expected,key=positions),sorted(actual,key=positions)):
                for a,b in zip(orig,saved):
                    assert a[:3]==b[:3] and max(abs(a[3]-b[3]),abs(a[4]-b[4]))<=1/1024,(sm,slot,a,b)
        offset+=96*n
    return h.hexdigest()


def visual(tile,row,stock):
    sig=signature(row)
    name="Bridge_"+tile
    path=f"{DEST}/SM_{name}_{sig[:12]}"
    raw=None
    if APPLY:
        raw=(OUT/(name+".bin")).read_bytes()
        assert sha256(raw).hexdigest()==row["sha"] and len(raw)==row["triangles"]*96
        if not E.does_asset_exist(path):
            assert not file(path).exists()
            sm=dt.make(path,dt.read_faces(name,row),[stock[k] for k,n in row["slots"]],False)
            E.set_metadata_tag(sm,TAG,sig)
            assert E.save_loaded_asset(sm,False)
    sm=u.load_asset(path)
    assert sm and E.get_metadata_tag(sm,TAG)==sig
    flags=dt.EDITOR.get_lod_build_settings(sm,0)
    assert flags.get_editor_property("use_full_precision_u_vs")
    assert not flags.get_editor_property("remove_degenerates")
    proof=render(sm,row,raw)
    u.log(f"Bridge {tile} rendered {row['triangles']} triangles")
    return sm,dict(mesh=path,mesh_sha=digest(path),render=proof)


def check_original(row):
    path=row["original"]
    assert digest(path)==row["original_sha"]
    original=u.load_asset(path)
    assert original.get_num_triangles(0)==row["triangles"]
    lod=u.GeometryScriptMeshReadLOD()
    lod.lod_type=u.GeometryScriptLODType.SOURCE_MODEL
    opts=u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings=False
    dm,status=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(original,u.DynamicMesh(),opts,lod)
    assert status==u.GeometryScriptOutcomePins.SUCCESS and dm.get_triangle_count()==row["triangles"]
    h=sha256()
    for i in range(dm.get_triangle_count()):
        valid,*v=dm.get_triangle_positions(i)
        assert valid
        for p in v:
            h.update(struct.pack("<3f",*p.to_tuple()))
    assert h.hexdigest()==row["shape"],(path,h.hexdigest(),row["shape"])


def inspect(actor,desc,row):
    c=actor.static_mesh_component
    assert actor.get_actor_label()==row["label"]
    assert actor.get_package().get_name()==str(desc.actor_package)
    assert list(c.get_world_location().to_tuple())==row["origin"],row["label"]
    assert c.get_world_scale()==u.Vector(1,1,1) and c.get_world_rotation().is_near_equal(u.Rotator(),.0001)
    assert c.is_visible() and not c.get_editor_property("hidden_in_game")
    assert not actor.get_actor_enable_collision() and str(c.get_collision_profile_name())=="NoCollision"
    assert not list(c.get_editor_property("override_materials"))
    return dict(guid=desc.guid.export_text(),spatial=bool(desc.is_spatially_loaded),
                grid=str(actor.get_editor_property("runtime_grid")),component=c.get_name(),
                tags=[str(t) for t in actor.get_editor_property("tags")],
                shadow=c.get_editor_property("cast_shadow"),overrides=[])


def main():
    flags=u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in flags and "-allowcommandletrendering" in flags and "-nullrhi" not in flags
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==ROOT
    path=OUT/"release.json"
    adopted=HERE/"release.json"
    previous=path if path.exists() and (APPLY or not adopted.exists()) else adopted
    old=json.loads(previous.read_bytes()) if previous.exists() else {}
    plan=json.loads((OUT/"inputs.json").read_bytes()) if APPLY else old["inputs"]
    assert set(plan["meshes"])==set(plan["sources"])==TILES
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    labels={row["label"] for row in plan["sources"].values()}
    descs=[a for a in W.get_actor_descs() if str(a.label) in labels]
    assert len(descs)==len(labels)==len(TILES)
    W.load_actors([a.guid for a in descs])
    live=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    receipts,actors={},{}
    for tile,row in plan["sources"].items():
        check_original(row)
        actor,=[a for a in live if a.get_actor_label()==row["label"]]
        desc,=[a for a in descs if str(a.label)==row["label"]]
        actors[tile]=actor,desc
        identity=inspect(actor,desc,row)
        package=str(desc.actor_package)
        assert package.startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
        before=digest(package)
        expected=row["original"]
        if old:
            prior=old["actors"][tile]
            assert package==prior["actor"] and before==prior["actor_sha"]
            assert prior["identity"]==identity and row["original"]==prior["original"]
            expected=prior["mesh"]
            before=prior["before_sha"]
        assert pkg(actor.static_mesh_component.static_mesh)==expected,(tile,expected)
        receipts[tile]=dict(identity=identity,actor=package,before_sha=before,
                            original=row["original"],original_sha=row["original_sha"])
    stock=materials(plan)
    new={}
    for tile,row in plan["meshes"].items():
        new[tile],proof=visual(tile,row,stock)
        receipts[tile].update(proof)
    if APPLY:
        assert OUT.resolve()==OUT
        for tile,(actor,_) in actors.items():
            row=receipts[tile]
            original=file(row["actor"])
            backup=OUT/"before"/digest(row["actor"])/original.name
            backup.parent.mkdir(parents=True,exist_ok=True)
            if not backup.exists():
                with backup.open("xb") as stream:
                    stream.write(original.read_bytes())
            assert backup.read_bytes()==original.read_bytes()
        changed=[]
        for tile,(actor,desc) in actors.items():
            c=actor.static_mesh_component
            if c.static_mesh!=new[tile]:
                actor.modify()
                c.modify()
                assert c.set_static_mesh(new[tile])
                changed.append(actor.get_package())
            assert inspect(actor,desc,plan["sources"][tile])==receipts[tile]["identity"]
        if changed:
            assert u.EditorLoadingAndSavingUtils.save_packages(changed,False)
    for tile,(actor,desc) in actors.items():
        c=actor.static_mesh_component
        assert c.static_mesh==new[tile]
        assert all(c.get_material(i)==stock[k] for i,(k,n) in enumerate(plan["meshes"][tile]["slots"]))
        receipts[tile]["actor_sha"]=digest(receipts[tile]["actor"])
    result=dict(inputs=plan,actors=receipts,materials={k:digest(k) for k in plan["mix"]})
    if APPLY:
        path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    else:
        assert result==old,"Unexpected bridge package, material, identity or render data"
    u.log("R16 Bridges "+MODE+" passed "+signature(result))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main()
