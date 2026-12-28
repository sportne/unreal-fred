"""In-memory bridge for the R16 preview's uncooked game. No asset saves."""

from pathlib import Path

import unreal as u

if __package__:
    from . import lowplants
else:
    import lowplants


def prepare(mesh, content_dir, sha256):
    """Build once per logical mesh in each side of the matched preview."""
    current = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    stage = Path(__file__).resolve().parents[3] / "Saved/regional-rollout/R12C/region"
    if (current != stage or Path(content_dir) != stage / "Content"
            or "-game" not in u.SystemLibrary.get_command_line().split()
            or lowplants.digest(mesh, content_dir) != sha256):
        raise ValueError(f"Wrong staged game or changed transfer for {mesh}")
    groups = []
    for path, faces in lowplants.geometry(mesh).items():
        material = u.load_asset(path)
        if not isinstance(material, u.MaterialInterface):
            raise ValueError(path)
        buffers = u.GeometryScriptSimpleMeshBuffers()
        buffers.vertices = [u.Vector(*p) for xyz, _, _ in faces for p in xyz]
        buffers.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(faces)*3, 3)]
        buffers.uv0 = [u.Vector2D(*t) for _, uv, _ in faces for t in uv]
        buffers.uv1 = [u.Vector2D(r, g) for _, _, colors in faces for r, g, b in colors]
        buffers.uv2 = [u.Vector2D(b, .84) for _, _, colors in faces for r, g, b in colors]
        groups.append((material, buffers, faces))
    return groups


def verify(dm, groups, component):
    start = 0
    for slot, (material, _, faces) in enumerate(groups):
        if component.get_material(slot) != material:
            raise ValueError(f"Wrong plant material at slot {slot}")
        # Check both ends of each append, including the transition to leaves.
        for i in (0, len(faces)-1):
            index = start+i
            xyz, uv, colors = faces[i]
            face, valid = dm.get_triangle_face_normal(index)
            _, *normals, present = dm.get_triangle_normals(index)
            ok, *points = dm.get_triangle_positions(index)
            if (not (valid and present and ok) or face.length() < .999
                    or dm.get_triangle_material_id(index) != (slot, True)
                    or any((face-n).length() > .0001 for n in normals)
                    or any((p-u.Vector(*v)).length() > .0001 for p, v in zip(points, xyz))):
                raise ValueError(f"Wrong plant geometry at triangle {index}")
            for channel, expected in enumerate((uv, [c[:2] for c in colors],
                                                [(c[2], .84) for c in colors])):
                *values, valid = dm.get_triangle_u_vs(channel, index)
                if not valid or any(abs(p.x-x) > .0001 or abs(p.y-y) > .0001
                                    for p, (x, y) in zip(values, expected)):
                    raise ValueError(f"Wrong plant UV{channel} at triangle {index}")
        start += len(faces)
    if (dm.get_triangle_count() != start or not component.is_visible()
            or component.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION):
        raise ValueError("Wrong plant triangle count, visibility or collision")


def spawn(world, template, transform):
    gameplay = u.get_default_object(u.GameplayStatics)
    mode = u.SpawnActorScaleMethod.OVERRIDE_ROOT_SCALE
    actor = gameplay.call_method("BeginDeferredActorSpawnFromClass", (
        world, u.DynamicMeshActor.static_class(), transform,
        u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None, mode))
    component = actor.root_component
    component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    dm = u.DynamicMesh()
    for slot, (material, buffers, _) in enumerate(template):
        component.set_material(slot, material)
        dm.append_buffers_to_mesh(buffers, slot, True)
    dm.set_per_face_normals()
    component.set_dynamic_mesh(dm)
    gameplay.call_method("FinishSpawningActor", (actor, transform, mode))
    verify(component.get_dynamic_mesh(), template, component)
    return actor, component
