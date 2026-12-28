"""PY console entry for preview.py. Runs in an uncooked UE 5.9 game only."""

import hashlib
import json
import os
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview


def setup(world, run, side):
    inputs = preview.read(preview.destination(run) / "inputs.json")
    rows = preview.active_rows(inputs, side)
    # Prepare every material and geometry template even on the control side.
    meshes = {}
    for row in preview.active_rows(inputs, "after").values():
        path = row["mesh"]
        if path not in meshes:
            if path in preview.lowplants.SIZES_CM:
                import lowplants_ue
                meshes[path] = lowplants_ue.prepare(path, preview.CONTENT, row["sha256"])
                continue
            file = preview.CONTENT / (path[6:] + ".uasset")
            if file.resolve() != file or hashlib.sha256(file.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(path)
            meshes[path] = u.load_asset(path)
            if not isinstance(meshes[path], u.StaticMesh):
                raise ValueError(path)
    if not rows:
        return 0

    # The two Blueprint spawn functions are reflected but have no Python glue.
    # The game owns these actors until exit. No editor world or level is saved.
    gameplay = u.get_default_object(u.GameplayStatics)
    mode = u.SpawnActorScaleMethod.OVERRIDE_ROOT_SCALE
    for key, row in rows.items():
        pitch, yaw, roll = row["rotation"]
        pos = u.Vector(*row["xyz_cm"])
        scale = u.Vector(*row["scale"])
        rot = u.Rotator(pitch=pitch, yaw=yaw, roll=roll)
        transform = u.Transform(location=pos, rotation=rot, scale=scale)
        mesh = meshes[row["mesh"]]
        if row["mesh"] in preview.lowplants.SIZES_CM:
            actor, component = lowplants_ue.spawn(world, mesh, transform)
        else:
            actor = gameplay.call_method("BeginDeferredActorSpawnFromClass", (
                world, u.StaticMeshActor.static_class(), transform,
                u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None, mode))
            component = actor.static_mesh_component
            component.set_mobility(u.ComponentMobility.MOVABLE)
            component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            component.set_static_mesh(mesh)
            gameplay.call_method("FinishSpawningActor", (actor, transform, mode))
            if component.static_mesh != mesh:
                raise ValueError(f"Mesh readback failed for {key}")
        if (not component.is_visible()
                or component.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION
                or (actor.get_actor_location() - pos).length() > 0.01
                or (actor.get_actor_scale3d() - scale).length() > 0.00001
                or not actor.get_actor_rotation().is_near_equal(rot, 0.001)):
            raise ValueError(f"Placement readback failed for {key}")
    return len(rows)


def sample(key):
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if project != preview.PROJECT.parent or "-game" not in u.SystemLibrary.get_command_line().split():
        raise ValueError("Expected a standalone R12C game")
    world = u.find_object(None, preview.LEVEL + ".L_RegionalStream")
    if not world:
        raise RuntimeError("Missing regional game world")
    if key == "setup":
        return setup(world, os.environ["R16_RUN"], os.environ["R16_SIDE"])
    if key not in preview.PLANTING_VIEWS:
        raise ValueError(key)
    camera = u.GameplayStatics.get_player_camera_manager(world, 0)
    pos = camera.get_camera_location()
    rot = camera.get_camera_rotation()
    return [pos.x, pos.y, pos.z, rot.pitch, rot.yaw, rot.roll, camera.call_method("GetFOVAngle")]


u.log("R16DATA " + json.dumps([sys.argv[1], sample(sys.argv[1])], allow_nan=False))
