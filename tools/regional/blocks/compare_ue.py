"""In-game, transient replacement of named render meshes. Never writes a UE asset."""

import hashlib
import json
import os
import struct
import sys
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "streetscene"))
import lowplants_ue
import preview


def unpack(blob, entries, assets):
    groups = []
    for mat, offset, count in entries:
        b = u.GeometryScriptSimpleMeshBuffers()
        end = offset + count * 96
        verts = list(struct.iter_unpack("<8f", memoryview(blob)[offset:end]))
        b.vertices = [u.Vector(*p[:3]) for p in verts]
        b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(verts), 3)]
        b.uv0 = [u.Vector2D(*p[3:5]) for p in verts]
        b.uv1 = [u.Vector2D(*p[5:7]) for p in verts]
        b.uv2 = [u.Vector2D(p[7], 0.84) for p in verts]
        faces = [
            (
                tuple(p[:3] for p in verts[i : i + 3]),
                tuple(p[3:5] for p in verts[i : i + 3]),
                tuple(p[5:8] for p in verts[i : i + 3]),
            )
            for i in range(0, len(verts), 3)
        ]
        groups.append((assets[mat], b, faces))
    return groups


def find_originals(world, names, *, initial=False):
    wanted = set(names)
    originals = {}
    for actor in u.GameplayStatics.get_all_actors_of_class(world, u.StaticMeshActor):
        c = actor.static_mesh_component
        if c and c.static_mesh:
            name = c.static_mesh.get_name()
            if name in wanted:
                if name in originals or (initial and not c.is_visible()):
                    raise ValueError("Invalid source actor " + name)
                originals[name] = actor
    return originals


def hide_original(actor):
    c = actor.static_mesh_component
    mode = c.get_collision_enabled()
    # An installed base may have separate, still needed trim components.
    c.set_visibility(False, False)
    if c.is_visible() or c.get_collision_enabled() != mode:
        raise ValueError("Unexpected change to existing collision")


def setup(world, folder, data, after):
    assets = {}
    for path, digest in data["packages"].items():
        if not path.startswith("/Game/") or ".." in path:
            raise ValueError(path)
        f = preview.CONTENT / (path[6:] + ".uasset")
        if f.resolve() != f or hashlib.sha256(f.read_bytes()).hexdigest() != digest:
            raise ValueError(path)
        a = u.load_asset(path)
        if not isinstance(a, (u.StaticMesh, u.MaterialInterface)):
            raise TypeError("Missing or unexpected game asset: " + path)
        assets[path] = a
    game = u.get_default_object(u.GameplayStatics)
    originals = find_originals(world, data["hide"], initial=True)
    u.log("BLOCKBASE " + json.dumps(sorted(originals)))
    if set(originals) != set(data["hide"]):
        raise ValueError(
            "Missing original mesh: " + str(set(data["hide"]) - set(originals))
        )
    if not after:
        return 0
    blob = (folder / "shapes.bin").read_bytes()
    if hashlib.sha256(blob).hexdigest() != data["geometry_sha"]:
        raise ValueError("Geometry changed")
    mode = u.SpawnActorScaleMethod.OVERRIDE_ROOT_SCALE
    cache = {}
    placed = []
    for key, row in data["placements"].items():
        pitch, yaw, roll = row["rotation"]
        pos = u.Vector(*row["xyz_cm"])
        rot = u.Rotator(pitch=pitch, yaw=yaw, roll=roll)
        scale = u.Vector(*row["scale"])
        transform = u.Transform(location=pos, rotation=rot, scale=scale)
        path = row["mesh"]
        if path in data["bodies"]:
            if path not in cache:
                cache[path] = unpack(blob, data["bodies"][path], assets)
            actor, c = lowplants_ue.spawn(world, cache[path], transform)
        else:
            actor = game.call_method(
                "BeginDeferredActorSpawnFromClass",
                (
                    world,
                    u.StaticMeshActor.static_class(),
                    transform,
                    u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,
                    None,
                    mode,
                ),
            )
            c = actor.static_mesh_component
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            c.set_static_mesh(assets[path])
            game.call_method("FinishSpawningActor", (actor, transform, mode))
            if c.static_mesh != assets[path]:
                raise ValueError(key)
        if (
            not c.is_visible()
            or c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION
            or (actor.get_actor_location() - pos).length() > 0.01
            or (actor.get_actor_scale3d() - scale).length() > 0.00001
            or not actor.get_actor_rotation().is_near_equal(rot, 0.001)
        ):
            raise ValueError("Placement readback: " + key)
        placed.append(key)
    for actor in originals.values():
        hide_original(actor)
    u.log("BLOCKADDED " + json.dumps(placed))
    return len(placed)


def sample(key):
    folder = Path(os.environ["BLOCK_TRIAL"])
    side = os.environ["BLOCK_VERS"]
    city_trial = folder.parent in (preview.ROLL / "Blocks02", preview.ROLL / "Blocks03", preview.ROLL / "Blocks04")
    if city_trial:
        preview.PROJECT = preview.ROLL.parents[1] / "Fredericksburg.uproject"
        preview.CONTENT = preview.PROJECT.parent / "Content"
    project = Path(
        u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
    ).resolve()
    if (
        folder.resolve() != folder
        or not (city_trial or folder.parent == preview.ROLL / "Blocks01")
        or side not in ("before", "after")
        or project != preview.PROJECT.parent
        or "-game" not in u.SystemLibrary.get_command_line().split()
    ):
        raise ValueError("Expected the matching standalone game")
    world = u.find_object(None, preview.LEVEL + ".L_RegionalStream")
    if not world:
        raise RuntimeError("Missing regional game world")
    if key == "setup":
        return setup(
            world, folder, preview.read(folder / "inputs.json"), side == "after"
        )
    if side == "after" and folder.parent == preview.ROLL / "Blocks04":
        # A long teleport can unload a hidden cell and bring back fresh components.
        # This sample runs one frame before Shot. Distant cells may still be absent.
        names = preview.read(folder / "inputs.json")["hide"]
        for name, actor in find_originals(world, names).items():
            if actor.static_mesh_component.is_visible():
                hide_original(actor)
                u.log("BLOCKREHIDE " + json.dumps([key, name]))
    camera = u.GameplayStatics.get_player_camera_manager(world, 0)
    pos = camera.get_camera_location()
    rot = camera.get_camera_rotation()
    return [
        pos.x,
        pos.y,
        pos.z,
        rot.pitch,
        rot.yaw,
        rot.roll,
        camera.call_method("GetFOVAngle"),
    ]


u.log("R16DATA " + json.dumps([sys.argv[1], sample(sys.argv[1])], allow_nan=False))
