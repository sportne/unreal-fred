"""Editable Blender study and explicit round-trip for R17_ChathamManor.

Desktop Python writes a candidate in Saved/. Never regenerate over edits in Art/.
Blender's export mode reads the open scene and only writes the scratch transfer.
"""

import gzip
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "Saved/R17Chatham"
STUDY = OUT / "Chatham.blend"
SEED = OUT / "seed.json.gz"
EDIT = OUT / "edited.json.gz"
OFFSET = (341.24, 539.10, 29.0)


def save(path, data):
    with gzip.open(path, "wt", compresslevel=3) as file:
        json.dump(data, file, allow_nan=False, separators=(",", ":"))


def material(path):
    name = path.rsplit("/", 1)[1].removeprefix("MI_3L_")
    if mat := bpy.data.materials.get(name):
        return mat
    mat = bpy.data.materials.new(name)
    mat["unreal_path"] = path
    colors = {
        "M_BrickField": (0.29, 0.101, 0.061),
        "M_OTH_SlateField": (0.151, 0.175, 0.213),
        "Ivory": (0.745, 0.715, 0.641),
        "Sash": (0.032, 0.045, 0.046),
        "RetailDark": (0.057, 0.092, 0.122),
        "Gold": (0.62, 0.399, 0.143),
        "Stone": (0.47, 0.427, 0.36),
        "Flashing": (0.073, 0.077, 0.084),
    }
    mat.diffuse_color = (*colors[name], 1)
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = 0.28 if name == "RetailDark" else 0.71
    if name.startswith("M_"):
        brick = name == "M_BrickField"
        tile = nodes.new("ShaderNodeTexBrick")
        tile.location = (-420, 230)
        coord = nodes.new("ShaderNodeTexCoord")
        coord.location = (-650, 240)
        for label, value in {
            "Scale": 1,
            "Brick Width": 1 / 12 if brick else 1 / 9,
            "Row Height": 1 / 36 if brick else 1 / 24,
            "Mortar Size": 0.002 if brick else 0.001,
            "Color1": mat.diffuse_color,
            "Color2": (0.168, 0.049, 0.032, 1) if brick else (0.108, 0.131, 0.165, 1),
            "Mortar": (0.265, 0.219, 0.187, 1) if brick else (0.063, 0.072, 0.085, 1),
        }.items():
            tile.inputs[label].default_value = value
        mat.node_tree.links.new(coord.outputs["UV"], tile.inputs["Vector"])
        mat.node_tree.links.new(tile.outputs["Color"], shader.inputs["Base Color"])
    return mat


def make_object(group, name, source):
    points, faces, uvs, slots = {}, [], [], []
    for index, rows in enumerate(source.values()):
        for tri, uv, _ in rows:
            face = []
            for x, y, z in tri:
                pt = (x / 100 - OFFSET[0], -y / 100 - OFFSET[1], z / 100 - OFFSET[2])
                face.append(points.setdefault(pt, len(points)))
            faces.append(face)
            uvs.extend(uv)
            slots.append(index)
    data = bpy.data.meshes.new(name)
    data.from_pydata(list(points), [], faces)
    if data.validate():
        raise ValueError("Invalid triangles on " + name)
    for path in source:
        data.materials.append(material(path))
    data.polygons.foreach_set("material_index", slots)
    data.uv_layers.new().data.foreach_set("uv", [n for pair in uvs for n in pair])
    obj = bpy.data.objects.new(name, data)
    obj["building_id"] = "R17_ChathamManor"
    obj["part_id"] = name
    group.objects.link(obj)


def seed():
    import mathutils

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with gzip.open(SEED, "rt") as stream:
        objects, solid, panels = json.load(stream)
    scene["openings"] = json.dumps(panels)
    for key, source in (
        ("Architecture", objects),
        ("Collision", {"Closed exterior": solid}),
    ):
        group = bpy.data.collections.new(key)
        scene.collection.children.link(group)
        for name, mesh in source.items():
            make_object(group, name, mesh)
        group.hide_viewport = group.hide_render = key == "Collision"
    scene.world = bpy.data.worlds.new("Study sky")
    scene.world.color = (0.44, 0.51, 0.61)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1440, 810
    scene.render.resolution_percentage = 100

    def view(obj, at, focus):
        obj.location = at
        obj.rotation_euler = (
            (mathutils.Vector(focus) - obj.location).to_track_quat("-Z", "Y").to_euler()
        )

    bpy.ops.object.light_add(type="SUN")
    light = bpy.context.object
    light.data.energy = 3.8
    light.data.angle = 0.065
    view(light, (-14, -41, 34), (0, 0, 0))
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.lens = 33
    view(scene.camera, (-31, -50, 5.4), (2.8, 2.63, 4.78))
    bpy.ops.object.select_all(action="DESELECT")
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.shading.color_type = "MATERIAL"
            space.region_3d.view_location = (2.8, 2.63, 5)
            space.region_3d.view_distance = 47
            space.region_3d.view_rotation = scene.camera.rotation_euler.to_quaternion()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(STUDY), compress=True)
    scene.render.filepath = str(OUT / "river.png")
    bpy.ops.render.render(write_still=True)
    view(light, (29, 50, 40), (0, 0, 0))
    view(scene.camera, (9, 18, 1.79), (5.5, 5.26, 3.04))
    scene.render.filepath = str(OUT / "garden.png")
    bpy.ops.render.render(write_still=True)


def export():
    """Preserve world-space Blender edits, normals through winding, UVs and slots."""
    output = []
    for key in ("Architecture", "Collision"):
        mesh = {}
        ids = set()
        collection = bpy.data.collections[key]
        collection.hide_viewport = False
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        for obj in collection.all_objects:
            part = obj["part_id"]
            if part in ids or obj["building_id"] != "R17_ChathamManor":
                raise ValueError("Review part IDs for " + part)
            ids.add(part)
            evaluated = obj.evaluated_get(graph)
            data = evaluated.data
            if not data.polygons or evaluated.matrix_world.determinant() <= 0:
                raise ValueError("Check faces or apply mirrored transforms for " + part)
            points = []
            for v in data.vertices:
                x, y, z = evaluated.matrix_world @ v.co
                points.append(
                    (
                        (x + OFFSET[0]) * 100,
                        -(y + OFFSET[1]) * 100,
                        (z + OFFSET[2]) * 100,
                    )
                )
            uv = data.uv_layers.active.data
            for face in data.loop_triangles:
                path = data.materials[face.material_index]["unreal_path"]
                mesh.setdefault(path, []).append(
                    (
                        [points[i] for i in face.vertices],
                        [list(uv[i].uv) for i in face.loops],
                        [[0, 0, 0]] * 3,
                    )
                )
        if not mesh:
            raise ValueError("Empty " + key)
        output.append(mesh)
    OUT.mkdir(exist_ok=True)
    save(
        EDIT,
        {
            "source": sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
            "meshes": output,
            "panels": json.loads(bpy.context.scene["openings"]),
        },
    )


if __name__ == "__main__":
    if "bpy" in sys.modules:
        import bpy

        {"seed": seed, "export": export}[sys.argv[-1]]()
    else:
        sys.path.insert(0, str(HERE.parents[1]))
        from r17.chatham.manor import study

        OUT.mkdir(exist_ok=True)
        objects, solid, panels = study()
        save(SEED, (objects, solid, [vars(p) for p in panels]))
        blender = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
        subprocess.run(
            [
                blender,
                "--background",
                "--factory-startup",
                "--threads",
                "6",
                "--python-exit-code",
                "1",
                "--python",
                __file__,
                "--",
                "seed",
            ],
            check=True,
        )
