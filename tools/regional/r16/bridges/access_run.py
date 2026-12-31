"""UE PythonScript, FRED_BRIDGE_ACCESS=apply then verify in a fresh process.

Run with -AllowCommandletRendering -RenderOffscreen -d3d11. After review
adopt Saved/R16/Bridges/Access/access.json beside this script. Adoption
disables writes. Verification then needs only the checked-in release.
"""
from contextlib import contextmanager
from pathlib import Path
import json
import os
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from access import BASE, HERE, OUT, ROAD_SHAPE, LANDING_SHAPE, build, p, probes, record
import bridge_run as bridge

RELEASE = HERE/"access.json"
RECEIPT = OUT/"install.json"
TILE = "C399"
SHAPE = "257e035aeea40fa0de5f5370f0de6692cf652399663f8353907f2e472ec19d70"
PREVIOUS = {ROAD_SHAPE, LANDING_SHAPE}


@contextmanager
def successor(r):
    # Reuse Cambridge's source, render, material, UV and collision checks.
    # Always restore its original counts, paths and metadata key.
    counts, tag = p.COUNTS[TILE], bridge.TAG
    try:
        bridge.TAG = "R16_BridgeAccess"
        p.PINS[TILE] = dict(BASE,derived=r["mesh"],target_shape=SHAPE)
        p.COUNTS[TILE] = (counts[0],counts[1]+24,counts[2]+22)
        yield
    finally:
        p.PINS[TILE], p.COUNTS[TILE], bridge.TAG = BASE, counts, tag


def trace(actor):
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    def vec(x,y,z):
        return u.Vector(100*x,-100*y,100*(z-10))
    for q in probes():
        hit = u.SystemLibrary.line_trace_single(world,vec(*q["start"]),vec(*q["end"]),
                  u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE)
        owner = hit.to_dict()["hit_actor"] if hit else None
        u.log(f"Bridge access {q['id']} {owner}")
        assert owner == (actor if q["hit"] else None), q["id"]


def write(path,data):
    assert path.resolve()==path
    if path.exists():
        assert json.loads(path.read_bytes())==data
        return
    with path.open("x",encoding="utf8") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


def install(r,rows,original,actor,previous,before):
    assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    path = p.file(r["actor"])
    mesh = p.file(r["mesh"])
    assert mesh.resolve()==mesh and not list(mesh.parent.glob(mesh.stem+".*"))
    assert OUT.resolve()==OUT
    OUT.mkdir(parents=True,exist_ok=True)
    backup = OUT/path.name
    if not backup.exists():
        with backup.open("xb") as f:
            f.write(path.read_bytes())
    assert p.check_package(backup)==p.check_package(path)==before
    with successor(r):
        new = bridge.create(TILE,original,bridge.construct(rows))
        bridge.validate(TILE,new,original)
    assert not mesh.exists() and bridge.E.save_loaded_asset(new,False)
    r["mesh_sha"] = p.check_package(mesh)
    write(OUT/"mesh.json",r)
    component = actor.static_mesh_component
    assert component.static_mesh==previous and actor.get_package().get_name()==r["actor"]
    actor.modify()
    component.modify()
    assert component.set_static_mesh(new) and component.static_mesh==new
    assert p.check_package(path)==before
    assert u.EditorLoadingAndSavingUtils.save_packages([actor.get_package()],False)
    r["actor_sha"] = p.check_package(path)
    assert r["actor_sha"]!=before
    write(RECEIPT,dict(pid=os.getpid(),actors={TILE:r}))


def main():
    mode = os.getenv("FRED_BRIDGE_ACCESS","verify")
    assert mode in ("apply","verify")
    apply = mode=="apply"
    flags = u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in flags and "-allowcommandletrendering" in flags and "-nullrhi" not in flags
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==p.ROOT
    p.check_layout()
    prior = None
    if apply:
        assert not RECEIPT.exists() and not (OUT/"access.json").exists()
        if RELEASE.exists():
            prior = json.loads(RELEASE.read_bytes())["actors"][TILE]
            assert prior["target_shape"] in PREVIOUS and prior["actor"] == BASE["actor"]
            assert p.check_package(p.file(prior["mesh"])) == prior["mesh_sha"]
        _,rows,_ = build()
        r = record(rows)
    else:
        receipt = json.loads(RELEASE.read_bytes()) if RELEASE.exists() else None
        if receipt is None or receipt["actors"][TILE]["target_shape"] in PREVIOUS:
            receipt = json.loads(RECEIPT.read_bytes())
        assert receipt.get("pid")!=os.getpid()
        r = receipt["actors"][TILE]
    assert r["target_shape"]==SHAPE and r["triangles"]==8528
    assert r["mesh"]=="/Game/World/Regional/Bridges/SM_R16_Access_C399_"+SHAPE[:12]
    assert r["actor"]==BASE["actor"] and r["before_sha"]==BASE["installed"]["actor_sha"]
    assert r["original"]==BASE["derived"] and r["original_sha"]==BASE["installed"]["mesh_sha"]
    assert p.check_package(p.file(r["original"]))==r["original_sha"]
    before = prior["actor_sha"] if prior else r["before_sha"]
    assert p.check_package(p.file(r["actor"]))==(before if apply else r["actor_sha"])
    original = u.load_asset(r["original"])
    bridge.check(original,TILE,True)
    meshes = {TILE:u.load_asset(prior["mesh"]) if prior else original}
    if not apply:
        assert p.check_package(p.file(r["mesh"]))==r["mesh_sha"]
        meshes[TILE] = u.load_asset(r["mesh"])
        with successor(r):
            bridge.validate(TILE,meshes[TILE],original)
    for k in ("C320","C326"):
        state = p.installed(k)
        assert p.check_package(p.file(p.PINS[k]["actor"]))==state["actor_sha"]
        meshes[k] = u.load_asset(state.get("successor",p.PINS[k]["derived"]))
    actors,identity,_ = bridge.actors(meshes,True)
    assert identity == {k:v["installed"]["identity"] for k,v in p.PINS.items()}
    if apply:
        install(r,rows,original,actors[TILE],meshes[TILE],before)
    else:
        trace(actors[TILE])
        if RECEIPT.exists():
            write(OUT/"access.json",dict(actors={TILE:r}))
    u.log("Bridge access "+mode+" passed "+json.dumps(r,sort_keys=True))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main()
