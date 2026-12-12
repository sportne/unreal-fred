"""Run in the UE editor. Only the MS foundation map and its generated assets are managed."""
from pathlib import Path
import hashlib
import json
import math
import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Art/MarketSquare.json"
BASE = "/Game/MarketSquare/Foundation"
MAP = BASE + "/L_MarketSquare"
ASSETS = u.EditorAssetLibrary
LEVEL = u.get_editor_subsystem(u.LevelEditorSubsystem)
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
EDITOR = u.get_editor_subsystem(u.UnrealEditorSubsystem)
V = u.Vector
ROT = u.Rotator


def color_material(label, rgb):
    path = BASE + "/MI_" + label
    if ASSETS.does_asset_exist(path):
        mat = ASSETS.load_asset(path)
    else:
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_" + label, BASE, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        parent = ASSETS.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
        u.MaterialEditingLibrary.set_material_instance_parent(mat, parent)
    if not u.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            mat, "Color", u.LinearColor(*rgb, 1.0)):
        raise ValueError("Could not set Color on " + label)
    u.MaterialEditingLibrary.update_material_instance(mat)
    ASSETS.save_loaded_asset(mat)
    return mat


def import_mesh(record):
    name = record["name"]
    path = BASE + "/" + name
    sig = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
    existing = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else None
    if existing and ASSETS.get_metadata_tag(existing, "MS_Source") == sig:
        return existing, False
    # Blender X east, Y north. In UE X east, Y south. UE GeometryCore uses
    # edge2.Cross(edge1) for normals, so the reflection preserves outward faces.
    buffers = u.GeometryScriptSimpleMeshBuffers()
    buffers.vertices = [V(x * 100, -y * 100, z * 100) for x, y, z in record["vertices"]]
    # A valid UV0 channel is required by the UE 5.9 static mesh builder.
    # This oblique projection avoids collapsed UVs on vertical faces of the study solids.
    buffers.uv0 = [u.Vector2D(x + 0.37 * z, y + 0.53 * z) for x, y, z in record["vertices"]]
    buffers.triangles = [u.IntVector(*tri) for tri in record["triangles"]]
    mesh = u.DynamicMesh()
    mesh.append_buffers_to_mesh(buffers)
    assert mesh.get_num_uv_sets() > 0
    mesh.set_per_face_normals()
    assert mesh.get_triangle_count() == len(record["triangles"]), name
    if existing:
        asset = existing
        opts = u.GeometryScriptCopyMeshToAssetOptions()
        opts.enable_recompute_normals = False
        _, result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            mesh, asset, opts, u.GeometryScriptMeshWriteLOD())
    else:
        opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision = True
        opts.collision_mode = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        opts.enable_recompute_normals = False
        asset, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
            mesh, path, opts)
    if result != u.GeometryScriptOutcomePins.SUCCESS:
        raise RuntimeError(f"{name} failed to build ({result})")
    asset.set_material(0, color_material(name[3:], record["color"]))
    ASSETS.set_metadata_tag(asset, "MS_Source", sig)
    if not ASSETS.save_loaded_asset(asset, False):
        raise RuntimeError("Failed to save " + name)
    return asset, True


def actor(label, cls, location, rotation=ROT()):
    matches = [a for a in ACTORS.get_all_level_actors() if a.get_actor_label() == label]
    if len(matches) > 1:
        raise RuntimeError("Duplicate actor " + label)
    if matches:
        return matches[0]
    a = ACTORS.spawn_actor_from_class(cls, location, rotation)
    a.set_actor_location_and_rotation(location, rotation, False, True)
    a.set_actor_label(label)
    return a


def build_scene():
    if EDITOR.get_editor_world().get_path_name().split(".")[0] != MAP:
        if ASSETS.does_asset_exist(MAP):
            assert LEVEL.load_level(MAP)
        else:
            assert LEVEL.new_level(MAP, False)
    ground = actor("MS_Ground", u.StaticMeshActor, V(-1800, 7600, -25))
    gc = ground.static_mesh_component
    gc.set_static_mesh(ASSETS.load_asset("/Engine/BasicShapes/Cube"))
    ground.set_actor_scale3d(V(240, 240, 0.5))
    gc.set_material(0, color_material("Ground", (0.47, 0.49, 0.46)))
    sun = actor("MS_Sun", u.DirectionalLight, V(0, 0, 1600), ROT(pitch=-38, yaw=123))
    sun.light_component.set_mobility(u.ComponentMobility.MOVABLE)
    sun.light_component.set_intensity(5.0)
    actor("MS_Atmosphere", u.SkyAtmosphere, V(0, 0, 0))
    sky = actor("MS_Sky", u.SkyLight, V(0, 0, 1400))
    sky.light_component.set_mobility(u.ComponentMobility.MOVABLE)
    sky.light_component.set_intensity(1.0)
    sky.light_component.recapture_sky()
    walker = actor("MS_Walker", u.load_class(None, "/Script/ArchVisCharacter.ArchVisCharacter"),
                   V(-268, 806, 93), ROT(yaw=63.45))
    walker.set_editor_property("auto_possess_player", u.AutoReceiveInput.PLAYER0)


def measure_boundary(asset, record):
    mesh = u.DynamicMesh()
    _, result = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        asset, mesh, u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
    assert result == u.GeometryScriptOutcomePins.SUCCESS
    vertices = [mesh.get_vertex_position(i)[0] for i in range(mesh.get_vertex_count())]
    # Static mesh compilation can reorder vertices. Recover each ribbon cross-section
    # from the actual asset by matching its four corners to the Blender controls.
    centers = []
    for i in range(0, len(record["vertices"]), 4):
        section = []
        for x, y, z in record["vertices"][i:i+4]:
            target = V(100*x, -100*y, 100*z)
            found = min(vertices, key=lambda p: (p-target).length())
            assert (found-target).length() < 0.1, "Boundary vertex mismatch"
            section.append(found)
        centers.append(tuple(sum(getattr(v, axis) for v in section)/400 for axis in "xy"))
    william = math.dist(centers[0], centers[1]) + math.dist(centers[1], centers[2])
    caroline = math.dist(centers[0], centers[-1])
    assert abs(william - 100.601) < 0.01 and abs(caroline - 121.134) < 0.01
    return {"William": round(william, 3), "Caroline": round(caroline, 3)}


def sync(source):
    records = json.loads(source.read_text(encoding="utf-8"))["objects"]
    names = {r["name"] for r in records}
    expected = {"SM_Footprint_" + str(f["id"]) for f in
                json.loads((ROOT / "data/footprints.geojson").read_text())["features"]}
    assert names == expected | {"SM_Boundary", "SM_MetreCube", "SM_North", "SM_East"}
    assert len(names) == len(records)
    changed, bounds = [], {}
    for record in records:
        asset, update = import_mesh(record)
        name = record["name"]
        if update:
            changed.append(name)
        a = actor(name, u.StaticMeshActor, V())
        component = a.static_mesh_component
        component.set_static_mesh(asset)
        if name == "SM_Boundary":
            lengths = measure_boundary(asset, record)
        if name in ("SM_Boundary", "SM_North", "SM_East"):
            component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        assert a.get_actor_location().length() < 0.01
        center, extent = a.get_actor_bounds(False)
        bounds[name] = [round(v, 3) for v in (center.x, center.y, center.z,
                                             2 * extent.x, 2 * extent.y, 2 * extent.z)]
        assert asset.get_num_triangles(0) == len(record["triangles"]), name
    assert len([a for a in ACTORS.get_all_level_actors() if a.get_actor_label() in names]) == 8
    return dict(changed=changed, bounds_cm=bounds, centerlines_m=lengths)


def run():
    if EDITOR.get_game_world():
        raise RuntimeError("Stop Play before importing")
    build_scene()
    baseline = sync(SOURCE)
    assert baseline["bounds_cm"]["SM_MetreCube"][3:] == [100, 100, 100]
    results = {"baseline": baseline}
    variant = ROOT / "Saved/MarketSquare-test.json"
    if variant.exists():
        try:
            test = results["variant"] = sync(variant)
            assert test["changed"] == ["SM_MetreCube"]
            assert test["bounds_cm"]["SM_MetreCube"][3:] == [100, 100, 150]
            for key, value in baseline["bounds_cm"].items():
                if key != "SM_MetreCube":
                    assert value == test["bounds_cm"][key]
        finally:
            restored = results["restored"] = sync(SOURCE)
        assert restored["bounds_cm"] == baseline["bounds_cm"]
    ACTORS.select_nothing()
    EDITOR.set_level_viewport_camera_info(V(-12300, -2450, 16200), ROT(pitch=-48, yaw=44))
    assert LEVEL.save_current_level()
    (ROOT / "Saved/import-report.json").write_text(json.dumps(results, indent=2))
    u.log("MS_FOUNDATION_OK")


if __name__ == "__main__":
    run()
