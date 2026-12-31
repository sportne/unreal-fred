"""UE 5.9 PythonScript with FRED_BRIDGE=inspect (default), assets, install, verify.

Use separate processes and -AllowCommandletRendering -RenderOffscreen -d3d11.
The first verified installation writes release_pins.json for reviewed adoption.
Release checks use Content, bridge_pins.json and any installed bridge receipts.
"""
import os
from pathlib import Path
import sys
import json
from collections import Counter
import unreal as u

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge_plan as p

LEVEL="/Game/World/Regional/L_RegionalStream"
MODE=os.getenv("FRED_BRIDGE","inspect")
E=u.EditorAssetLibrary
UV=((0.,0.),(1.,0.),(0.,1.))

TAG="R16_Cambridge"

def check(sm,tile,derived):
    # Verify both the original and successor independently of the transfer cache.
    pin=p.PINS[tile]
    assert sm.get_num_lods()==1 and sm.get_num_sections(0)==1
    n,remove,add=p.COUNTS[tile]
    if derived:
        n+=add-remove
    assert sm.get_num_triangles(0)==n and sm.get_path_name().split(".")[0]==pin["derived" if derived else "mesh"]
    fp=E.get_metadata_tag(sm,"WP_Fingerprint")
    tags={TAG:pin["target_shape"]} if derived else pin["settings"]["tags"]
    assert not fp if derived else fp==tags["WP_Fingerprint"]
    assert settings(sm)==dict(pin["settings"],tags=tags), (tile,settings(sm))
    body=sm.get_editor_property("body_setup")
    if tile=="C399":
        assert body.get_editor_property("collision_trace_flag")==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        assert body.get_editor_property("double_sided_geometry")
        assert u.get_default_object(u.StaticMeshEditorSubsystem).is_section_collision_enabled(sm,0,0)
    mat=sm.get_material(0).get_name()
    assert mat==("MI_WP_barrier_215404bd4b748038" if tile=="C399" else "MI_WP_bridge_structure_5476bf9cc469da30")
    lod=u.GeometryScriptMeshReadLOD()
    lod.lod_type=u.GeometryScriptLODType.SOURCE_MODEL
    opts=u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings=False
    dm,status=u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm,u.DynamicMesh(),opts,lod)
    assert status==u.GeometryScriptOutcomePins.SUCCESS and dm.get_triangle_count()==n
    rows=[]
    for i in range(n):
        ok,*v=dm.get_triangle_positions(i)
        assert ok
        rows.append(tuple(a.to_tuple() for a in v))
        *uv,valid=dm.get_triangle_u_vs(0,i)
        assert valid and tuple(a.to_tuple() for a in uv)==UV
        assert dm.get_triangle_material_id(i)==(0,True)
    assert p.stamp(rows)==pin["target_shape" if derived else "source_shape"]
    # GeometryScript's render-to-dynamic converter loses coincident C399 triangles.
    # Read LOD0 index buffer directly. CPU access is available in the editor.
    pts,idx,_,uv,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(sm,0,0)
    assert len(idx)==3*len(rows)
    corners=[(a.to_tuple(),b.to_tuple()) for a,b in zip(pts,uv)]
    def canonical(t):
        return min(t,t[1:]+t[:1],t[2:]+t[:2])
    render=Counter(canonical(tuple(corners[idx[i+j]] for j in range(3))) for i in range(0,len(idx),3))
    expected=Counter(canonical(tuple(zip(tri,UV))) for tri in rows)
    assert render==expected,(tile,(render-expected).most_common(2),(expected-render).most_common(2))
    u.log(f"Cambridge {tile} source+render {len(rows)}")

def actors(meshes,updated):
    found,identity={},{}
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().split('.')[0]==LEVEL
    w=u.WorldPartitionBlueprintLibrary
    labels={r["label"] for r in p.PINS.values()}
    ds=[d for d in w.get_actor_descs() if str(d.label) in labels]
    assert len(ds)==3
    w.load_actors([d.guid for d in ds])
    live=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    for tile,r in p.PINS.items():
        a,=[a for a in live if a.get_actor_label()==r["label"]]
        c=a.static_mesh_component
        assert a.get_package().get_name()==r["actor"] and c.static_mesh==meshes[tile]
        desc,=[d for d in ds if str(d.label)==r["label"]]
        assert str(desc.actor_package)==r["actor"]
        assert list(c.get_world_location().to_tuple())==r["origin"]
        found[tile]=a
        identity[tile]=dict(guid=desc.guid.export_text(),spatial=bool(desc.is_spatially_loaded),
                            grid=str(a.get_editor_property("runtime_grid")),component=c.get_name(),
                            tags=[str(t) for t in a.get_editor_property("tags")],
                            shadow=c.get_editor_property("cast_shadow"),
                            overrides=[m.get_path_name() if m else None for m in c.get_editor_property("override_materials")])
        assert c.get_world_scale()==u.Vector(1,1,1) and c.get_world_rotation().is_near_equal(u.Rotator(),.0001)
        solid=tile=="C399"
        assert c.is_visible()!=solid and c.get_editor_property("hidden_in_game")==solid
        assert c.get_material(0)==meshes[tile].get_material(0)
        assert a.get_actor_enable_collision()==solid and str(c.get_collision_profile_name())==("BlockAll" if solid else "NoCollision")
    results={}
    for q in p.probes():
        def vec(x,y,z):return u.Vector(x*100,-100*y,(z-10)*100)
        hit=u.SystemLibrary.line_trace_single(world,vec(*q["start"]),vec(*q["end"]),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE)
        name=q["id"]
        results[name]=hit.to_dict()["hit_actor"].get_actor_label() if hit else None
        u.log(f"Cambridge trace {name} {results[name]}")
        required=q["expect"]=="hit" if updated else not name.startswith("Far")
        assert results[name]==(p.PINS["C399"]["label"] if required else None),name
    return found,identity,results

def settings(sm):
    sub=u.get_editor_subsystem(u.EditorAssetSubsystem)
    tags={str(k):str(v) for k,v in sub.get_metadata_tag_values(sm).items()}
    editor=u.get_default_object(u.StaticMeshEditorSubsystem)
    body=sm.get_editor_property("body_setup")
    build=editor.get_lod_build_settings(sm,0)
    flags={key:build.get_editor_property(key) for key in (
        "recompute_normals","recompute_tangents","remove_degenerates","use_full_precision_u_vs",
        "generate_lightmap_u_vs")}
    assert len(sm.get_editor_property("static_materials"))==1
    return dict(tags=tags,material=sm.get_material(0).get_path_name(),build=flags,
                simple=editor.get_simple_collision_count(sm),convex=editor.get_convex_collision_count(sm),
                section=editor.is_section_collision_enabled(sm,0,0),
                trace=str(body.get_editor_property("collision_trace_flag")),
                double=body.get_editor_property("double_sided_geometry"),
                collision_lod=sm.get_editor_property("lod_for_collision"))

def construct(rows):
    # Recreate the original ue_pilot.make_sm triangle soup and per-corner UVs.
    buf=u.GeometryScriptSimpleMeshBuffers()
    buf.vertices=[u.Vector(*v) for tri in rows for v in tri]
    buf.triangles=[u.IntVector(i,i+1,i+2) for i in range(0,3*len(rows),3)]
    buf.uv0=[u.Vector2D(*v) for v in UV]*len(rows)
    dm=u.DynamicMesh()
    dm.append_buffers_to_mesh(buf)
    dm.set_per_face_normals()
    assert dm.get_triangle_count()==len(rows)
    return dm

def create(tile, source, dm):
    # Follow the original C3 maker. A new asset has no inherited registry identity.
    pin=p.PINS[tile]
    path=pin["derived"]
    assert not E.does_asset_exist(path) and not p.file(path).exists()
    opts=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_collision=tile=="C399"
    opts.collision_mode=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    opts.enable_recompute_normals=False
    opts.enable_recompute_tangents=True
    opts.enable_nanite=False
    sm,status=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opts)
    assert status==u.GeometryScriptOutcomePins.SUCCESS and sm.get_path_name().split(".")[0]==path
    sm.set_editor_property("static_materials",list(source.get_editor_property("static_materials")))
    if tile=="C399":
        sm.get_editor_property("body_setup").set_editor_property("double_sided_geometry",True)
    E.set_metadata_tag(sm,TAG,pin["target_shape"])
    return sm

def output(name,data):
    path=p.OUT/(name+".json")
    assert path.resolve()==path
    if name in ("verify","release_pins") and path.exists():
        assert json.loads(path.read_bytes())==data
        return
    with path.open("x",encoding="utf8") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")

def receipt(name):
    data=json.loads((p.OUT/(name+".json")).read_bytes())
    assert data["pid"]!=os.getpid() and data["repair"]==p.REPAIR
    return data["tiles"]

def read_originals():
    originals={}
    for k,r in p.PINS.items():
        sm=originals[k]=u.load_asset(r["mesh"])
        check(sm,k,False)
    return originals

def validate(tile,sm,source):
    check(sm,tile,True)
    assert sm!=source and sm.get_material(0)==source.get_material(0)
    def slot(obj):
        return str(obj.get_editor_property("static_materials")[0].get_editor_property("material_slot_name"))
    assert slot(sm)==slot(source)

def stage(originals,state):
    assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    staged={k:construct(p.plan(k)[2]) for k in p.PINS}
    if MODE=="inspect":
        return
    backup=p.OUT/"before"
    assert backup.resolve()==backup
    backup.mkdir(exist_ok=True)
    for k,r in p.PINS.items():
        actor=p.file(r["actor"])
        dest=backup/actor.name
        if not dest.exists():
            with dest.open("xb") as f:
                f.write(actor.read_bytes())
        assert p.check_package(dest)==p.check_package(actor)==r["actor_hash"]
    created={}
    for k,r in p.PINS.items():
        created[k]=create(k,originals[k],staged[k])
        validate(k,created[k],originals[k])
    for k,sm in created.items():
        pkg=p.PINS[k]["derived"]
        assert not p.file(pkg).exists()
        assert E.save_loaded_asset(sm,False)
        state[k]["mesh_sha"]=p.check_package(p.file(pkg))
        output(k+"_mesh",dict(path=pkg,sha=state[k]["mesh_sha"]))

def bind(found,new,state):
    for k,r in p.PINS.items():
        actor=p.file(r["actor"])
        assert p.check_package(p.OUT/"before"/actor.name)==p.check_package(actor)==r["actor_hash"]
    for k,a in found.items():
        c=a.static_mesh_component
        a.modify()
        c.modify()
        assert c.set_static_mesh(new[k]) and c.static_mesh==new[k]
        assert c.get_material(0)==new[k].get_material(0)
    for k,a in found.items():
        r=p.PINS[k]
        assert p.check_package(p.file(r["actor"]))==r["actor_hash"]
        assert a.get_package().get_name()==r["actor"]
        assert u.EditorLoadingAndSavingUtils.save_packages([a.get_package()],False)
        state[k]["actor_sha"]=p.check_package(p.file(r["actor"]))
        assert state[k]["actor_sha"]!=r["actor_hash"]
        output(k+"_actor",dict(path=r["actor"],sha=state[k]["actor_sha"]))

def main():
    assert MODE in ("inspect","assets","install","verify")
    flags=u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in flags and "-allowcommandletrendering" in flags and "-nullrhi" not in flags
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==p.ROOT
    p.check_layout()
    release=all("installed" in r for r in p.PINS.values())
    verify=MODE=="verify"
    if release:
        assert verify, "Published installation permits verification only"
        state={k:p.installed(k) for k in p.PINS}
    elif MODE in ("install","verify"):
        state=receipt("install" if verify else "assets")
    else:
        state={k:{} for k in p.PINS}
    assert state.keys()==p.PINS.keys()
    if MODE in ("assets","install"):
        p.OUT.mkdir(parents=True,exist_ok=True)
        names=["install","verify","release_pins"]+[k+"_actor" for k in p.PINS]
        if MODE=="assets":
            names+=["assets"]+[k+"_mesh" for k in p.PINS]
        assert not any((p.OUT/(name+".json")).exists() for name in names)
    for k,r in p.PINS.items():
        expected=state[k]["actor_sha"] if verify else r["actor_hash"]
        assert p.check_package(p.file(r["actor"]))==expected
        path=p.file(r["derived"])
        if MODE in ("assets","inspect"):
            assert path.resolve()==path and not list(path.parent.glob(path.stem+".*"))
            assert not E.does_asset_exist(r["derived"])
        else:
            assert p.check_package(path)==state[k]["mesh_sha"]
    originals=read_originals()
    derived={}
    if MODE in ("install","verify"):
        for k,r in p.PINS.items():
            derived[k]=u.load_asset(r["derived"])
            validate(k,derived[k],originals[k])
            if "successor" in state[k]:
                path = state[k]["successor"]
                derived[k] = u.load_asset(path)
                assert derived[k] and derived[k].get_path_name().split(".")[0] == path
    found,identity,hits=actors(derived if verify else originals,verify)
    for k,s in state.items():
        if MODE in ("assets","inspect"):
            s["identity"]=identity[k]
        assert s["identity"]==identity[k]
    if MODE in ("assets","inspect"):
        stage(originals,state)
    elif MODE=="install":
        bind(found,derived,state)
    p.check_layout()
    packages={}
    for k,r in p.PINS.items():
        for key,expected in (("actor",state[k].get("actor_sha",r["actor_hash"])),
                             ("derived",state[k].get("mesh_sha"))):
            if expected:
                assert p.check_package(p.file(r[key]))==expected
                packages[r[key]]=expected
    if MODE in ("assets","install"):
        output(MODE,dict(pid=os.getpid(),repair=p.REPAIR,tiles=state,packages=packages))
    elif verify and not release:
        output("verify",dict(repair=p.REPAIR,tiles=state,packages=packages,hits=hits))
        output("release_pins",{k:dict(r,installed=state[k]) for k,r in p.PINS.items()})
    u.log("Cambridge "+MODE+" passed "+json.dumps(packages,sort_keys=True))

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    main()
