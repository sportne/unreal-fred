"""Seat two existing CityBlocks lanterns clear of the R16 left landings.

Use PythonScript -AllowCommandletRendering. FRED_CANAL=probe, apply or verify.
Historical street plans stay unchanged. Positions in UE world cm.
"""
import json
import math
import os
from pathlib import Path
import sys
from hashlib import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R16Traffic/canal"
LAMP = "SM_Fred_CurbLantern"
ORIGINS = {"X98Y97": (-40164.70022545, -59571.98141576),
           "X98Y100": (-39445.58076388, 18977.06171145)}


def load(u, m):
    assert __debug__ and "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(m.LEVEL)
    labels = {"CityBlocks_" + key for key in ORIGINS}
    w = u.WorldPartitionBlueprintLibrary
    desc = [d for d in w.get_actor_descs() if str(d.label) in labels]
    assert len(desc) == len(labels) and all(d.is_spatially_loaded for d in desc)
    w.load_actors([d.guid for d in desc])
    actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
              if a.get_actor_label() in labels}
    assert actors.keys() == labels
    return {k: actors["CityBlocks_" + k] for k in ORIGINS}


def components(u, a):
    return a.get_components_by_class(u.StaticMeshComponent)


def poses(u, c):
    if isinstance(c, u.InstancedStaticMeshComponent):
        for i in range(c.get_instance_count()):
            yield i, c.get_instance_transform(i, True)
    else:
        yield None, c.get_world_transform()


def probe(u, m, actors):
    OUT.mkdir(parents=True, exist_ok=True)
    for key, a in actors.items():
        data = dict(owner=a.get_package().get_name(), pivot=a.get_actor_location().to_tuple(), near=[])
        for c in components(u, a):
            sm = c.static_mesh
            if not sm:
                continue
            if c.component_has_tag(key+"_Proxy00"):
                data["proxy"] = sm.get_path_name()
                data["settings"] = m.settings(sm)
                data["city"] = str(u.EditorAssetLibrary.get_metadata_tag(sm, "CityBlocks"))
                raw = m.triangles(m.read(sm), data["settings"]["channels"])
                (OUT / (key+".bin")).write_bytes(raw)
            for i, t in poses(u, c):
                if math.dist(t.translation.to_tuple()[:2], ORIGINS[key]) < 300:
                    data["near"].append([sm.get_path_name(), i, t.translation.to_tuple(),
                                         t.rotation.rotator().to_tuple(), t.scale3d.to_tuple()])
        (OUT / (key+".json")).write_text(json.dumps(data, indent=2))


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    import unreal as u
    import ue_curb as m
    actors = load(u, m)
    mode = os.environ.get("FRED_CANAL", "probe")
    if mode == "probe":
        probe(u, m, actors)
    else:
        assert mode in ("apply", "verify")
        correct(u, m, actors, mode == "apply")


# ctstreet.json CTP_Walk5 / 353347s, afstreet.json AFW_Walk4 / 353374s.
# Shift 190 cm along each walk away from its crossing. At each new seat,
# clip the 29.2 cm oriented square to the installed core surface triangles.
# min(z) - .05 cm, matching expansion/street.py (finish lift already in mesh).
# X98Y97 Slab range 442.004–443.721, X98Y100 Brick 1054.630–1057.087 cm.
NEW = {"X98Y97": (-40249.14964152, -59742.18216718, 441.95407224),
       "X98Y100": (-39615.52193017, 19062.03229459, 1054.57976793)}
ACTORS = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/"
MESHES = "/Game/World/Regional/CityBlocks/SM_"
FILES = {
    "X98Y97": {
        ACTORS+"4/TN/369XYMIFZZPYY6M8X9QH2Q": "f5d0bc3db0ffda5ab4f0b5d187c4468a734c4a8b75e6116245f5c07ad8c8c186",
        MESHES+"X98Y97_Proxy00_fa20c4335068": "ac5c68f6612d2e2d1db3d71e96611618e681067894042480d10438ad96494e35"},
    "X98Y100": {
        ACTORS+"3/HX/9AKG99345PPQZESWHKD2HP": "aa71da6835b5efaaf4940376999e359c3472ebb260c5030dac629e4dd6f13d13",
        MESHES+"X98Y100_Proxy00_8e474489fabe": "979d028439bb4b7300f01b56de0186f7eb7123f598fceaf3f176d38b85aa3fb7"}}
LEDGER = OUT / "installed.json"


def digest(package):
    file = ROOT / "Content" / (package[6:] + ".uasset")
    assert file.resolve() == file and file.stat().st_nlink == 1
    return sha256(file.read_bytes()).hexdigest()


def approved_owner(key, before_sha, actual_sha):
    """Narrow exception for verifying the earlier curb receipts."""
    if key not in FILES or not LEDGER.is_file():
        return False
    actor, proxy = FILES[key]
    row = json.loads(LEDGER.read_bytes())[key]
    return (row["before"] == FILES[key] and before_sha == FILES[key][actor]
            and actual_sha == row["after"][actor] == digest(actor)
            and digest(proxy) == row["after"][proxy] != FILES[key][proxy]
            and row["position"] == list(NEW[key]))


# Lamp instance number, Z, yaw, pivot Y, pre-edit proxy stream digest.
PINS = {
    "X98Y97": (39, 436.26489745, 63.610527, -62500., "9b26c3f73cbf9e156a8e698914b7ef8657adff73998ae32dc0ae99104f9aa533"),
    "X98Y100": (68, 1055.95359524, -26.565052, 12500., "4f7448773bf59d5f2c2c180adcedd08f5d41e0f425c1118d9a3927facfb9f2f8")}


def shift(key, raw, fmt):
    """Identify the exact 36 triangles from baseline/blocks_pack.barrier."""
    _, z, yaw, py, signature = PINS[key]
    assert sha256(raw).hexdigest() == signature
    old = (*ORIGINS[key], z)
    dx = [a-b for a, b in zip(NEW[key], old)]
    x, y = old[0]+37500, old[1]-py
    angles = [math.radians(yaw)+math.tau*i/10 for i in range(10)]
    points = [(x+11*math.cos(t), y+11*math.sin(t), z+h) for h in (-3.,210.) for t in angles]
    faces = []
    for i in range(10):
        j = (i-1)%10
        faces.extend([(j, j+10, i+10), (j, i+10, i)])
    for i in range(2, 10):
        faces.extend([(0, i-1, i), (10, i+10, i+9)])
    def cycle(f):
        return min(f[i:]+f[:i] for i in range(3))
    removed, changed, wanted = {}, [], []
    for i, (slot, *v) in enumerate(fmt.iter_unpack(raw)):
        assert slot == 0
        if math.dist(v[:2], (x,y)) < 12:
            ids = tuple(next(j for j, p in enumerate(points) if math.dist(v[k:k+3], p) < .002)
                        for k in (0, 3, 6))
            removed[i] = cycle(ids)
            v[:9] = [a+b for a,b in zip(v[:9], dx*3)]
            changed.append(v)
        wanted.append(fmt.pack(slot,*v))
    assert sorted(removed.values()) == sorted(map(cycle, faces))
    return set(removed), {0: changed}, wanted


def inspect(u, m, key, a, moved):
    """Hash every component mesh and world pose with the one permitted translation masked."""
    actor, proxy = FILES[key]
    index, z, yaw, py, _ = PINS[key]
    assert a.get_package().get_name() == actor and a.actor_has_tag("CityBlocks")
    assert a.get_actor_enable_collision() and a.get_actor_location().to_tuple() == (-37500., py, 0.)
    parts = components(u, a)
    c, = [c for c in parts if c.component_has_tag(key+"_Proxy00")]
    sm = c.static_mesh
    assert sm == u.load_asset(proxy) and not c.is_visible() and c.get_editor_property("hidden_in_game")
    assert c.get_world_location().to_tuple() == a.get_actor_location().to_tuple()
    assert c.get_world_rotation().is_near_equal(u.Rotator(), .0001) and c.get_world_scale() == u.Vector(1,1,1)
    assert str(c.get_collision_profile_name()) == "BlockAll"
    assert c.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    assert m.settings(sm)["double"] and m.settings(sm)["channels"] == 3
    assert sm.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    lantern, = [p for p in parts if p.static_mesh and p.static_mesh.get_name() == LAMP]
    assert isinstance(lantern, u.InstancedStaticMeshComponent)
    assert lantern.is_visible() and str(lantern.get_collision_profile_name()) == "NoCollision"
    assert not lantern.get_editor_property("hidden_in_game")
    assert lantern.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    assert index < lantern.get_instance_count()
    rows = []
    for part in parts:
        mesh = part.static_mesh.get_path_name() if part.static_mesh else ""
        for i, t in poses(u, part):
            xyz = t.translation.to_tuple()
            if part == lantern and i == index:
                assert math.dist(xyz, NEW[key] if moved else (*ORIGINS[key],z)) < .01
                assert t.rotation.rotator().is_near_equal(u.Rotator(yaw=yaw), .001)
                assert math.dist(t.scale3d.to_tuple(), (1,1,1)) < .0001
                xyz = ()
            rows.append((part.get_name(), mesh, i, xyz, t.rotation.rotator().to_tuple(), t.scale3d.to_tuple()))
    stamp = sha256(json.dumps(sorted(rows)).encode()).hexdigest()
    return sm, lantern, stamp


def correct(u, m, actors, apply):
    pending = apply and not LEDGER.exists()
    expected = {} if pending else json.loads(LEDGER.read_bytes())
    staged, save = {}, []
    for key, a in actors.items():
        owner, proxy = FILES[key]
        if pending:
            for package, pin in FILES[key].items():
                assert digest(package) == pin
                backup = OUT / "before" / m.package(package).name
                assert backup.resolve() == backup
                backup.parent.mkdir(parents=True, exist_ok=True)
                if not backup.exists():
                    with backup.open("xb") as stream:
                        stream.write(m.package(package).read_bytes())
                assert sha256(backup.read_bytes()).hexdigest() == pin
            assert [str(r) for r in m.E.find_package_referencers_for_asset(proxy, False)] == [owner]
        else:
            assert approved_owner(key, FILES[key][owner], digest(owner))
        sm, lamp, stamp = inspect(u, m, key, a, not pending)
        if pending:
            dm = m.read(sm)
            drop, add, wanted = shift(key, m.triangles(dm, 3), m.row(3))
            staged[key] = dm, drop, add, wanted
            expected[key] = dict(before=FILES[key], position=NEW[key], poses=stamp,
                                 settings=m.settings(sm), sections=m.section_info(sm),
                                 faces=None)
        else:
            assert stamp == expected[key]["poses"]

    for key, a in actors.items():
        row = expected[key]
        sm, lamp, _ = inspect(u, m, key, a, not pending)
        if pending:
            dm, drop, add, wanted = staged[key]
            sm.modify()
            m.revise(dm, drop, add, 3)
            m.write(sm, dm, row["settings"]["build"])
            # MeshDescription may rotate triangle start corners or normalize
            # signed zeros. Prove winding and attributes before pinning bytes.
            try:
                m.check_faces(sm, wanted, 3)
            except AssertionError:
                (OUT / (key+".unexpected")).write_bytes(m.triangles(m.read(sm), 3))
                raise
            i = PINS[key][0]
            pose = lamp.get_instance_transform(i, True)
            pose.translation = u.Vector(*NEW[key])
            a.modify()
            lamp.modify()
            assert lamp.update_instance_transform(i, pose, True, True, True)
            assert inspect(u, m, key, a, True)[2] == row["poses"]
            save.extend([sm.get_package(), a.get_package()])
        assert m.settings(sm) == row["settings"] and m.section_info(sm) == row["sections"]
        raw = m.triangles(m.read(sm), 3)
        stride = m.row(3).size
        faces = [bytes(raw[i:i+stride]) for i in range(0,len(raw),stride)]
        signature = sha256(b"".join(sorted(faces))).hexdigest()
        if pending:
            row["faces"] = signature
        assert signature == row["faces"]
        m.check_faces(sm, faces, 3, True)
    if pending:
        assert len(save) == 4 and u.EditorLoadingAndSavingUtils.save_packages(save, False)
        for key in actors:
            after = {p:digest(p) for p in FILES[key]}
            assert all(after[p] != pin for p,pin in FILES[key].items())
            expected[key]["after"] = after
        with LEDGER.open("x") as f:
            json.dump(expected, f, indent=2)
    u.log("R16 Canal and William: two lanterns and two 36-triangle barriers checked")



if __name__ == "__main__":
    main()
