"""Assemble the Phase 2A study in Blender 5.2. Use the project root as cwd.

Run blender --background --factory-startup --python-exit-code 1 --python
tools/phase2a/blender_scene.py after generating ground, buildings and review JSON.
Regenerating replaces Art/MarketSquare-2A.blend. Save hand edits separately.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "Saved/phase2a"
OUTPUT = ROOT / "Art/MarketSquare-2A.blend"
SURVEY = "03  Survey points  |  Toggle eye"
BUILDING = {"church", "museum", "building"}
COLORS = {
    "ground": (0.29, 0.36, 0.32), "road": (0.15, 0.19, 0.21),
    "sidewalk": (0.52, 0.49, 0.42), "square": (0.58, 0.34, 0.22),
    "alley": (0.65, 0.42, 0.28), "building": (0.74, 0.62, 0.46),
    "museum": (0.90, 0.81, 0.64), "church": (0.80, 0.66, 0.52),
    "roof": (0.23, 0.28, 0.30), "landmark roof": (0.15, 0.24, 0.27),
}


def collection(label):
    group = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(group)
    return group


def material(label, color):
    mat = bpy.data.materials.new(label)
    mat.diffuse_color = (*color, 1.0)
    mat.roughness = 0.85
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = mat.roughness
    return mat


def link(group, data):
    obj = bpy.data.objects.new(data.name, data)
    group.objects.link(obj)
    return obj


def surface(group, record, materials):
    kind = record["kind"]
    mesh = bpy.data.meshes.new(record["name"])
    mesh.from_pydata(record["vertices"], [], record["faces"])
    if mesh.validate(verbose=True) or not mesh.polygons:
        raise ValueError(f"Invalid mesh {mesh.name}")
    mesh.update()
    mesh.materials.append(materials[kind])
    if kind in BUILDING:
        mesh.materials.append(materials["roof" if kind == "building" else "landmark roof"])
        # Compute finish by slope so that the imported geometry stays unchanged.
        for face in mesh.polygons:
            face.material_index = int(face.normal.z > 0.04)
    else:
        for face in mesh.polygons:
            face.use_smooth = True
    obj = link(group, mesh)
    obj["kind"] = kind
    obj["confidence"] = record.get("confidence", "Interpolated ground, inferred surface extent")
    obj["source"] = "VGIN 2026-12-12 (CC0) + USGS 2022-12-27 (public domain)"
    for key, value in record.get("evidence", {}).items():
        if value is not None:
            obj["fit_" + key] = value if isinstance(value, (str, int, float)) else json.dumps(value)
    return obj


def survey(group, points):
    """Keep unshifted vertices editable. All display spheres are instanced."""
    mesh = bpy.data.meshes.new(f"3DEP  |  {len(points):,} returns  |  27 Dec 2022")
    mesh.from_pydata(points, [], [])
    mesh.update()
    obj = link(group, mesh)
    obj["source"] = "USGS 3DEP VA_NorthernVA_2_B22, public domain"
    obj["point_radius_m"] = 0.18
    tree = bpy.data.node_groups.new("NAVD 88 elevation bands", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    obj.modifiers.new("Survey markers", "NODES").node_group = tree

    def node(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = x, y
        return n

    connect = tree.links.new
    rows = node("NodeGroupInput", -1100, 200).outputs["Geometry"]
    position = node("GeometryNodeInputPosition", -1100, -60)
    xyz = node("ShaderNodeSeparateXYZ", -900, -60)
    connect(position.outputs["Position"], xyz.inputs["Vector"])
    ico = node("GeometryNodeMeshIcoSphere", -100, 490)
    ico.inputs["Radius"].default_value = obj["point_radius_m"]
    ico.inputs["Subdivisions"].default_value = 1
    join = node("GeometryNodeJoinGeometry", 660, 200)
    connect(join.outputs["Geometry"], node("NodeGroupOutput", 870, 200).inputs["Geometry"])
    # All bands are elevation bands, including trees and other non-roof returns.
    for i, (cutoff, label, color) in enumerate([
        (15, "Below 15 m", (0.03, 0.55, 0.83)),
        (20, "15 to 20 m", (0.03, 0.88, 0.64)),
        (25, "20 to 25 m", (1.00, 0.72, 0.08)),
        (None, "25 m and up", (1.0, 0.21, 0.07)),
    ]):
        y = 180 - 340*i
        if cutoff is not None:
            compare = node("ShaderNodeMath", -660, y)
            compare.operation = "LESS_THAN"
            connect(xyz.outputs["Z"], compare.inputs[0])
            compare.inputs[1].default_value = cutoff
            split = node("GeometryNodeSeparateGeometry", -400, y)
            split.domain = "POINT"
            connect(rows, split.inputs["Geometry"])
            connect(compare.outputs[0], split.inputs["Selection"])
            band, rows = split.outputs["Selection"], split.outputs["Inverted"]
        else:
            band = rows
        paint = node("GeometryNodeSetMaterial", 40, y)
        paint.inputs["Material"].default_value = material("Returns | " + label, color)
        connect(ico.outputs["Mesh"], paint.inputs["Geometry"])
        instance = node("GeometryNodeInstanceOnPoints", 340, y)
        connect(paint.outputs["Geometry"], instance.inputs["Instance"])
        connect(band, instance.inputs["Points"])
        connect(instance.outputs["Instances"], join.inputs["Geometry"])
    group.hide_render = True
    bpy.context.view_layer.layer_collection.children[group.name].hide_viewport = True


def camera(group, view):
    data = bpy.data.cameras.new(view["id"])
    data.sensor_fit = "VERTICAL"
    if "ortho_scale" in view:
        data.type = "ORTHO"
        data.ortho_scale = view["ortho_scale"]
    else:
        data.lens = data.sensor_height / (2 * math.tan(math.radians(view["fov"])/2))
    data.clip_start = 0.05
    data.clip_end = 1000
    obj = link(group, data)
    obj.location = view["eye"]
    obj.rotation_euler = (Vector(view["target"]) - obj.location).to_track_quat("-Z", "Y").to_euler()
    if "fov" in view:
        obj["vertical_fov_deg"] = view["fov"]
    if "note" in view:
        obj["review"] = view["note"]
    return obj


def assemble(terrain, buildings, review):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Fredericksburg  |  Market Square 2A"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    scene["origin_wgs84"] = [-77.45962408, 38.30369769]
    scene["frame"] = "+X east, +Y north, absolute +Z NAVD 88 meters (GEOID18)"
    scene["limits"] = "Phase 2A study. Roof forms, storefront divisions and paving limits inferred."
    scene["survey"] = "Enable the eye on collection 03. Hide 01 and 02 for survey alone."
    scene["documentation"] = "data/README.md"
    materials = {name: material(name.title(), rgb) for name, rgb in COLORS.items()}
    for label, records in [("01  Terrain and streets", terrain), ("02  Roofs and masses", buildings)]:
        group = collection(label)
        for record in records:
            surface(group, record, materials)
    survey(collection(SURVEY), review["points"])
    rig = collection("04  Views and daylight")
    center = (-18, -76, 16)
    scene.camera = camera(rig, dict(id="00  Block overview", eye=(115, -67, 144),
                                    target=center, ortho_scale=162))
    for view in review["views"]:
        camera(rig, view)
    sun = link(rig, bpy.data.lights.new("Morning sun", "SUN"))
    sun.location = (85, -112, 110)
    sun.rotation_euler = Vector((-1, 0.48, -1.4)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 4.25
    sun.data.angle = math.radians(3)
    sun.data.color = (1, 0.93, 0.84)
    scene.world = bpy.data.worlds.new("Daylight fill")
    scene.world.color = (0.45, 0.54, 0.65)
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*scene.world.color, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
            space.shading.cavity_type = "BOTH"
            space.overlay.show_floor = False
            space.overlay.show_axis_x = space.overlay.show_axis_y = False
            space.overlay.show_cursor = space.overlay.show_extras = False
            region = space.region_3d
            region.view_perspective = "ORTHO"
            region.view_location = center
            region.view_rotation = scene.camera.rotation_euler.to_quaternion()
            region.view_distance = 184
    bpy.context.view_layer.update()


def verify(terrain, buildings, review):
    scene = bpy.context.scene
    assert scene.unit_settings.scale_length == 1 and scene.unit_settings.system == "METRIC"
    for src in terrain + buildings:
        obj = scene.objects[src["name"]]
        assert len(obj.data.polygons) == len(src["faces"])
        assert len(obj.data.vertices) == len(src["vertices"])
        assert all((obj.matrix_world @ v.co - Vector(p)).length < 1e-4
                   for v, p in zip(obj.data.vertices, src["vertices"]))
    for view in review["views"]:
        cam = scene.objects[view["id"]]
        assert (cam.location - Vector(view["eye"])).length < 1e-4
        direction = (Vector(view["target"]) - cam.location).normalized()
        assert (cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))).dot(direction) > 0.99999
        assert abs(math.degrees(cam.data.angle_y) - view["fov"]) < 0.001
        hit, p, _, _, obj, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(),
                                             cam.location, (0, 0, -1), distance=5)
        assert hit and obj["kind"] not in BUILDING, cam.name
        print(f"{cam.name} eye {cam.location.z - p.z:.2f} m above {obj.name}")
    layer = bpy.context.view_layer.layer_collection.children[SURVEY]
    assert layer.hide_viewport and layer.collection.hide_render
    points = layer.collection.objects[0]
    assert len(points.data.vertices) == len(review["points"])
    layer.hide_viewport = False
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    count = sum(i.is_instance and i.parent.original == points for i in depsgraph.object_instances)
    layer.hide_viewport = True
    assert count == len(review["points"]), (count, len(review["points"]))
    print(f"Verified {len(terrain)} surfaces, {len(buildings)} solids, "
          f"{count} survey markers and {len(review['views'])} review cameras.")


def main():
    ground, buildings, review = [json.loads((CACHE / f"{key}.json").read_bytes())
                                 for key in ("ground", "buildings", "review")]
    inputs = ground["meshes"], buildings["meshes"], review
    assert len(review["points"]) == 51388 and len(review["views"]) >= 6
    assemble(*inputs)
    verify(*inputs)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(OUTPUT))
    verify(*inputs)


if __name__ == "__main__":
    main()
