"""Retire Street_FW_Signal in its installed cell. See signals.md for rollback."""
from hashlib import sha256
from math import cos, dist, radians, sin, tau
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[4]
LABEL = "CityBlocks_X99Y100"
PACKAGE = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/B/FQ/FZT4YGY8GBNZNMNVDXUB2P"
PROXY = "/Game/World/Regional/CityBlocks/SM_X99Y100_Proxy00_3881ecb6e0f9"
ORIGINAL = {
    PACKAGE: "df20ce6c316dde3c939005ad619eec3d9516cf1910fff60d56405c68c44c4269",
    PROXY: "047b7661ffdf156c9e6a3ea512bf22bf858b74945de33b4e8938204f99109142",
}
CITY = "3881ecb6e0f9853cd364e33b7fa6f38b62b22737cd0339de3a6fd69a79a8f63b"
TAG = "R16_Charles"
PIVOT = (-12500., 12500., 0.)
BASE = (-17407.341991240362, 7938.935747315253, 1010.371460802827)
YAW = -26.56505117707799


def _backup(package):
    src = ROOT / "Content" / (package[6:] + ".uasset")
    target = ROOT / "Saved/R16Traffic/signal/before" / src.name
    assert src.resolve() == src and src.stat().st_nlink == 1 and target.resolve() == target
    assert sha256(src.read_bytes()).hexdigest() == ORIGINAL[package], src
    target.parent.mkdir(exist_ok=True, parents=True)
    if not target.exists():
        with src.open("rb") as source, target.open("xb") as dest:
            shutil.copyfileobj(source, dest)
    assert sha256(target.read_bytes()).hexdigest() == ORIGINAL[package]


def _barrier():
    # Reproduce baseline/blocks_pack.barrier for this one 22 cm post.
    # Use the complete oriented topology, not a bounding-box deletion.
    x, y, z = (a-b for a, b in zip(BASE, PIVOT))
    points = [(x+22*cos(radians(YAW) + i*tau/10), y+22*sin(radians(YAW) + i*tau/10), z+h)
              for h in (-3., 210.) for i in range(10)]
    faces = []
    for i in range(10):
        prev = (i-1) % 10
        faces.extend([(prev, prev+10, i+10), (prev, i+10, i)])
    for i in range(2, 10):
        faces.extend([(0, i-1, i), (10, i+10, i+9)])
    return points, faces


def _selection(rows, retired):
    points, faces = _barrier()
    def canonical(f):
        return min(f[i:] + f[:i] for i in range(3))
    drop = {}
    for i, (slot, corners) in enumerate(rows):
        assert slot == 0
        if dist(points[0][:2], corners[0][:2]) > 45.:
            continue
        indices = tuple(next(k for k, xyz in enumerate(points) if dist(xyz, c[:3]) < .002)
                        for c in corners)
        drop[i] = canonical(indices)
    assert len(rows) == (5832 if retired else 5868)
    assert sorted(drop.values()) == ([] if retired else sorted(map(canonical, faces)))
    return set(drop)


def _parts(actor, u):
    assert actor.get_actor_label() == LABEL and actor.get_package().get_name() == PACKAGE
    assert actor.actor_has_tag("CityBlocks") and actor.get_actor_location().to_tuple() == PIVOT
    assert actor.get_editor_property("is_spatially_loaded") and actor.get_actor_enable_collision()
    components = actor.get_components_by_class(u.StaticMeshComponent)
    proxy, = [c for c in components if c.component_has_tag("X99Y100_Proxy00")]
    assert proxy.static_mesh == u.load_asset(PROXY)
    assert proxy.get_world_location().to_tuple() == PIVOT
    assert proxy.get_world_rotation().is_near_equal(u.Rotator(), .0001)
    assert proxy.get_world_scale() == u.Vector(1, 1, 1)
    assert str(proxy.get_collision_profile_name()) == "BlockAll"
    assert not proxy.is_visible() and proxy.get_editor_property("hidden_in_game")
    parts = []
    for kind in ("Mast", "Arm", "Head", "Red"):
        name = "SM_Fred_Signal" + kind
        c, = [c for c in components if c.component_has_tag(name + "_45000")]
        assert c.static_mesh.get_path_name() == f"/Game/Streetscape/{name}.{name}"
        assert str(c.get_collision_profile_name()) == "NoCollision"
        assert c.get_attach_parent() == actor.root_component
        is_pair = kind in ("Head", "Red")
        assert isinstance(c, u.InstancedStaticMeshComponent) == is_pair
        if is_pair:
            assert c.get_instance_count() == 2
        for i, station in enumerate((495., 845.) if is_pair else (0.,)):
            t = c.get_instance_transform(i, True) if is_pair else c.get_world_transform()
            angle = radians(YAW)
            offset = 41 if kind == "Red" else 0
            pos = (BASE[0]-station*sin(angle)-offset*cos(angle),
                   BASE[1]+station*cos(angle)-offset*sin(angle),
                   BASE[2]+{"Mast": 0, "Arm": 595, "Head": 595, "Red": 613}[kind])
            assert dist(pos, t.translation.to_tuple()) < .02, (kind, pos, t)
            assert t.rotation.rotator().is_near_equal(u.Rotator(yaw=YAW+(90 if is_pair else 0)), .001)
            assert dist(t.scale3d.to_tuple(), (1., 1., 1.)) < .0001
        parts.append(c)
    return proxy.static_mesh, parts


def correct(actor, apply):
    """Run after loading LABEL. Saves only the two pinned packages on first apply."""
    if not __debug__:
        raise RuntimeError("Assertions required for Charles correction")
    import unreal as u
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import hanover_run as h
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    e = u.EditorAssetLibrary
    mesh, parts = _parts(actor, u)
    assert e.get_metadata_tag(mesh, "CityBlocks") == CITY
    saved = e.get_metadata_tag(mesh, TAG) or ""
    visible = all(c.is_visible() and not c.get_editor_property("hidden_in_game") for c in parts)
    hidden = all(not c.is_visible() and c.get_editor_property("hidden_in_game") for c in parts)
    assert hidden or visible
    assert apply or (saved and hidden)
    if visible:
        _backup(PACKAGE)
    if not saved:
        assert visible
        _backup(PROXY)
    dm, rows = h.read(mesh)
    drop = _selection(rows, bool(saved))
    signature = h.p.signature([r for i, r in enumerate(rows) if i not in drop])
    if saved:
        assert saved == signature
    else:
        settings = h.settings(mesh)
        h.revise(mesh, dm, drop)
        _, after = h.read(mesh)
        _selection(after, True)
        assert h.p.signature(after) == signature
        assert h.settings(mesh) == settings
        e.set_metadata_tag(mesh, TAG, signature)
        assert e.save_loaded_asset(mesh, False)
    body = mesh.get_editor_property("body_setup")
    assert body.get_editor_property("double_sided_geometry")
    assert body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if visible:
        actor.modify()
        for c in parts:
            c.modify()
            c.set_visibility(False)
            c.set_hidden_in_game(True)
        assert u.EditorLoadingAndSavingUtils.save_packages([actor.get_package()], False)
    assert all(not c.is_visible() and c.get_editor_property("hidden_in_game") for c in parts)
    return dict(actor=PACKAGE, mesh=PROXY, retained=signature, triangles=5832, hidden=4)
