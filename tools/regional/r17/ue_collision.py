"""Run main() after ue_bridges.main() in the same regional commandlet.

C315's original collidable deck is visible. Leave it in place and attach
one hidden solid mesh to its actor so both stream and unload together.
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

import unreal as u

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r16/bridges"))
import ue_bridges as b

OUT = b.ROOT / "Saved/R17"
LABEL = "SM_WP_C315_bridge_structure_block"
ACTOR = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/7/62/I1NZ9HFUKE8UQMN7TLO80I"
BEFORE = "688c80443a9dcd4183eafe7d162f933748fbee838e1cff3d34dd6abc3efc8d87"
ORIGINAL = "/Game/World/C3/C315/Meshes/" + LABEL + "_4f1417615d630ede"
SOURCE = "9974679409d0a4d9f4f6795441f9bea957db58c8988be6ca94e01c9c312b0349"
TAG = "R17StationCollision"


def build(origin, material, old):
    raw = None
    if b.APPLY:
        data = (OUT / "collision.json").read_bytes()
        faces = json.loads(data)
        assert faces and all(len(t) == 3 for t in faces)
        ox, oy, oz = origin
        vertices = [(100*x-ox, -100*y-oy, 100*(z-10)-oz, 0, 0, 0, 0, 0)
                    for t in faces for x, y, z in t]
        assert all(math.isfinite(v) for p in vertices for v in p)
        raw = b"".join(struct.pack("<8f", *p) for p in vertices)
        count = len(faces)
        input_sha = sha256(data).hexdigest()
        sig = sha256(raw).hexdigest()
    else:
        count, input_sha, sig = old["triangles"], old["input_sha"], old["shape"]
    path = f"{b.DEST}/SM_StationCollision_{sig[:12]}"
    if b.APPLY and not b.E.does_asset_exist(path):
        assert not b.file(path).exists()
        sm = b.dt.make(path, (vertices, [0]*count), [material], True)
        b.E.set_metadata_tag(sm, TAG, sig)
        assert b.E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and b.E.get_metadata_tag(sm, TAG) == sig
    body = sm.get_editor_property("body_setup")
    assert body.get_editor_property("collision_trace_flag") == b.dt.CM
    assert body.get_editor_property("double_sided_geometry")
    render = b.render(sm, dict(triangles=count, slots=[[b.pkg(material), count]]), raw)
    return sm, dict(mesh=path, mesh_sha=b.digest(path), shape=sig, render=render,
                    triangles=count, input_sha=input_sha)


def main():
    if not __debug__ or "-run=pythonscript" not in u.SystemLibrary.get_command_line().lower().split():
        raise RuntimeError("Use PythonScript with assertions enabled")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == b.ROOT
    assert OUT.resolve() == OUT
    path = OUT / "collision_release.json"
    adopted = HERE / path.name
    prior = path if path.exists() and (b.APPLY or not adopted.exists()) else adopted
    old = json.loads(prior.read_bytes()) if prior.exists() else {}
    assert b.APPLY or old
    desc, = [d for d in b.W.get_actor_descs() if str(d.label) == LABEL]
    assert str(desc.actor_package) == ACTOR
    before = b.digest(ACTOR)
    assert before == (old["actor_sha"] if old else BEFORE), before
    assert b.digest(ORIGINAL) == SOURCE
    b.W.load_actors([desc.guid])
    actor, = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
              if a.get_actor_label() == LABEL]
    assert actor.get_package().get_name() == ACTOR
    root = actor.static_mesh_component
    original = u.load_asset(ORIGINAL)
    origin = list(actor.get_actor_location().to_tuple())
    assert actor.get_actor_scale3d() == u.Vector(1, 1, 1) and actor.get_actor_rotation() == u.Rotator()

    def check_root():
        assert root.static_mesh == original and original.get_num_triangles(0) == 188
        assert root.is_visible() and not root.get_editor_property("hidden_in_game")
        assert actor.get_actor_enable_collision() and str(root.get_collision_profile_name()) == "BlockAll"

    check_root()
    parts = [c for c in actor.get_components_by_class(u.StaticMeshComponent) if c.component_has_tag(TAG)]
    assert len(parts) == int(bool(old))
    if old:
        assert b.pkg(parts[0].static_mesh) == old["mesh"] and b.digest(old["mesh"]) == old["mesh_sha"]
        assert origin == old["origin"] and old["actor"] == ACTOR
    sm, result = build(origin, original.get_material(0), old)
    change = b.APPLY and (not parts or parts[0].static_mesh != sm)
    if change:
        source = b.file(ACTOR)
        backup = OUT / "before" / before / source.name
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            with backup.open("xb") as stream:
                stream.write(source.read_bytes())
        assert backup.read_bytes() == source.read_bytes()
        actor.modify()
        if parts:
            parts[0].modify()
            assert parts[0].set_static_mesh(sm)
    group = dict(ids=[], mesh=TAG, distance=0, shadow=False)
    plan = dict(meshes={TAG: dict(hidden=True)})
    b.dt.component(actor, TAG, group, sm, plan, change and not parts, {})
    check_root()
    if change:
        assert u.EditorLoadingAndSavingUtils.save_packages([actor.get_package()], False)
    result.update(actor=ACTOR, actor_sha=b.digest(ACTOR), before_sha=BEFORE, origin=origin,
                  original=ORIGINAL, original_sha=SOURCE, label=LABEL, component_tag=TAG)
    if b.APPLY:
        path.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    else:
        assert result == old, "Unexpected station collision or actor package"
    u.log("R17 station collision " + b.MODE + " passed " + b.signature(result))
