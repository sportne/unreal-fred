from pathlib import Path
from hashlib import sha256
from collections import Counter
import json
import sys
import math
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
C3 = ROOT/"Saved/phase4c/c3"
OUT = ROOT/"Saved/R16/bridgeUE"
SHAPE = ROOT/"Saved/R16/bridge"
PINS = json.loads((HERE/"bridge_pins.json").read_bytes())
assert set(PINS) == {"C320","C326","C399"}
REPAIR = "91c48031d74f58984b8a8397bf2755f0cd081c755ff5a8eabe95fe6e8f03af94"
# The generated Windows input uses CRLF. Embedded values use canonical LF JSON.
PROBES_RAW = "201f5bd2af64cbc27465354660ae5af61d8c8ef4acfb75705730003feef3f013"
PROBES = "d2fcdfb7ff8d869d87c1c800fd0e8981fc096eae118154ba27c2429a2a55c869"
COUNTS = {"C320": (1568,16,16), "C326": (424,136,72), "C399": (8546,38,22)}

def file(package):
    assert package.startswith("/Game/") and ".." not in package and ":" not in package and "\\" not in package
    return ROOT/"Content"/(package[6:]+".uasset")

def digest(path):
    assert path.resolve() == path and path.is_file()
    return sha256(path.read_bytes()).hexdigest()

def read(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin, path
    return json.loads(data)

def shape():
    return read(SHAPE/"repair.json", REPAIR)

def probes():
    values = PINS["C399"]["probes"]
    assert sha256((json.dumps(values,indent=2)+"\n").encode()).hexdigest() == PROBES
    return values

def cm(xyz):
    return tuple(struct.unpack("<3f", struct.pack("<3f", *(x*m for x,m in zip(xyz,(100,-100,100))))))

def key(tri):
    # Original geometry is millimetre precision. Blender split and reordered faces.
    rows = tuple(tuple(round(x*1000) for x in p) for p in tri)
    return min(rows[i:]+rows[:i] for i in range(3))

def plan(tile):
    pin = PINS[tile]
    data = read(C3/"geo/final/tiles"/("T_"+tile+".json"), pin["source"])
    pivot = data["pivot"]
    pub = read(C3/"blender/publish"/tile/"current.json", pin["publish"])
    batch, = [m for m in pub["meshes"] if m["name"] == pin["label"]]
    geo, = [m for m in data["meshes"] if m["kind"] == batch["kind"]]
    change = shape()[tile]
    remove = set(change["remove"])
    add = {r["source"]:r["xyz"] for r in change["add"]}
    assert (len(batch["faces"]),len(remove),len(add)) == COUNTS[tile]
    assert add.keys() <= remove and len(geo["faces"]) == len(batch["faces"])
    def local(p):
        return tuple(a-b for a,b in zip(p,pivot))
    edits = {}
    for i in remove:
        owner, = [o for o in geo["objects"] if o["face_start"] <= i < o["face_start"]+o["face_count"]]
        if tile=="C399":
            assert owner["kind"]=="deck_parapet" and owner["deck"] in ("VGIN_RCL:757386","VGIN_RCL:757387","VGIN_RCL:823755")
        else:
            assert owner["id"] == ("fascia:-02_+03" if tile=="C320" else "fascia:-02_+04")
        tri = [local(geo["vertices"][j]) for j in geo["faces"][i]]
        edits[key(tri)] = i, tri
    assert len(edits)==len(remove)
    before, after = [], []
    found = []
    for face in batch["faces"]:
        tri = [batch["vertices"][j] for j in face]
        old = tuple(map(cm,tri))
        before.append(old)
        if key(tri) not in edits:
            after.append(old)
            continue
        i, ref = edits[key(tri)]
        found.append(i)
        if i in add:
            start, = [j for j in range(3) if math.dist(tri[0],ref[j])<.00045]
            new = [local(v) for v in add[i]]
            # Preserve unchanged corners in the published numeric representation.
            after.append(tuple(old[j] if math.dist(new[k],ref[k])<1e-8 else cm(new[k])
                               for j,k in enumerate((start,(start+1)%3,(start+2)%3))))
    assert Counter(found) == Counter(remove)
    assert stamp(before)==pin["source_shape"] and stamp(after)==pin["target_shape"]
    origin = cm((pivot[0],pivot[1],pivot[2]-10))
    assert list(origin)==pin["origin"]
    return origin, before, after

def stamp(rows):
    return sha256(b"".join(struct.pack("<3f",*v) for tri in rows for v in tri)).hexdigest()

def check_layout():
    # Only these six packages can be written. Never reuse an original or a different tile.
    for tile,r in PINS.items():
        assert r["derived"] == "/Game/World/Regional/StreetFinish/SM_R16_Cambridge_"+tile+"_"+r["target_shape"][:12]
        assert r["actor"].startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
        assert r["mesh"].startswith("/Game/World/C3/"+tile+"/Meshes/"+r["label"]+"_")
        assert digest(file(r["mesh"]))==r["before"]
    assert len({r["actor"] for r in PINS.values()})==3
    assert sum("installed" in r for r in PINS.values()) in (0,3)
    assert OUT.resolve()==OUT

def check_package(path):
    assert path.resolve()==path and path.stat().st_nlink==1
    assert list(path.parent.glob(path.stem+".*"))==[path]
    return digest(path)

def installed(tile):
    """Follow the Cambridge repair to its verified bridge art or guard replacement."""
    original = PINS[tile]
    state = original["installed"]
    receipt = HERE / "bridges" / ("access.json" if tile == "C399" else "release.json")
    if not receipt.is_file():
        return state
    part = json.loads(receipt.read_bytes())["actors"][tile]
    assert part["actor"] == original["actor"]
    assert part["before_sha"] == state["actor_sha"]
    assert part["original"] == original["derived"]
    assert part["original_sha"] == state["mesh_sha"]
    assert part["mesh"].startswith("/Game/World/Regional/Bridges/")
    assert check_package(file(part["mesh"])) == part["mesh_sha"]
    return dict(state, actor_sha=part["actor_sha"], successor=part["mesh"])

def rollback_plan():
    # Only for the unpromoted installation, with all Unreal processes closed.
    # Validate all backups and successors before touching even one package.
    check_layout()
    assert all("installed" not in r for r in PINS.values())
    actors,meshes=[],[]
    for tile,r in PINS.items():
        actor=file(r["actor"])
        derived=file(r["derived"])
        assert derived.resolve()==derived
        if check_package(actor)!=r["actor_hash"]:
            backup=OUT/"before"/actor.name
            assert check_package(backup)==r["actor_hash"]
            receipt=json.loads((OUT/(tile+"_actor.json")).read_bytes())
            assert receipt["path"]==r["actor"] and receipt["sha"]==digest(actor)
            actors.append((actor,backup,receipt["sha"],r["actor_hash"]))
        if derived.exists():
            receipt=json.loads((OUT/(tile+"_mesh.json")).read_bytes())
            assert receipt["path"]==r["derived"] and receipt["sha"]==check_package(derived)
            meshes.append((derived,receipt["sha"]))
    return actors,meshes

def rollback():
    actors,meshes=rollback_plan()
    quarantine=OUT/"rolled_back"
    assert quarantine.resolve()==quarantine
    quarantine.mkdir()
    for actor,backup,current,original in actors:
        temp=quarantine/actor.name
        with temp.open("xb") as f:
            f.write(backup.read_bytes())
        assert check_package(temp)==original and check_package(actor)==current
        temp.replace(actor)
    assert all(digest(file(r["actor"]))==r["actor_hash"] for r in PINS.values())
    for path,current in meshes:
        assert check_package(path)==current
        path.rename(quarantine/path.name)
    print("Restored original references and quarantined",len(meshes),"derivatives")

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    if sys.argv[1:]==["restore"]:
        rollback()
    else:
        assert len(sys.argv)==1
        check_layout()
        for k,r in PINS.items():
            origin,old,new=plan(k)
            print(k,origin,len(old),len(new),stamp(old),stamp(new))
            expected=installed(k)["actor_sha"] if "installed" in r else r["actor_hash"]
            assert digest(file(r["actor"]))==expected
        assert read(SHAPE/"probes.json",PROBES_RAW)==probes()
