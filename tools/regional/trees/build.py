"""Read the edited R5a scenes with Blender 5.2 and export the local meshes."""
import json
from pathlib import Path
import runpy

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / "Art/World/R5a/assets"
LIBRARY = ROOT / "Art/MarketSquare/3I/Planting.blend"
OUT = ROOT / "Saved/regional/trees"
exporter = runpy.run_path(str(ROOT / "tools/phase4a/export.py"))
sha = exporter["sha"]


def check_materials(obj):
    textures = {"MSG_Bark": "T_MSG_Bark.png", "MSG_Leaf": "T_MSG_Sprays.png"}
    for slot, (name, filename) in zip(obj.material_slots, textures.items(), strict=True):
        mat = slot.material
        assert mat.name == name and not mat.is_missing and mat.library, name
        assert mat.library.filepath.startswith("//") and not mat.library.is_missing, name
        image, = (n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
        assert image and image.filepath.startswith("//") and not image.is_missing, filename
        path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
        assert path == LIBRARY.with_name(filename) and path.is_file(), path


def check_scaffolds(obj, count):
    # The R5a far mesh splits the leaf faces into equal runs, one per scaffold.
    # Reject topology edits that would silently mix two branches in one hull.
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    leaves = [tri for tri in mesh.loop_triangles if tri.material_index == 1]
    per_group, remainder = divmod(len(leaves), count)
    assert per_group and not remainder, obj.name
    for i, tri in enumerate(leaves):
        group = obj.vertex_groups[f"Scaffold {1 + i // per_group:02d}"]
        for index in tri.vertices:
            assert any(g.group == group.index and g.weight > 0
                       for g in mesh.vertices[index].groups), (group.name, tri.index)


def export(tag, scaffolds):
    scene = ART / f"{tag}.blend"
    bpy.ops.wm.open_mainfile(filepath=str(scene), load_ui=False, use_scripts=False)
    obj = bpy.context.scene.objects["SM_Fred_" + tag]
    assert obj.asset_data and obj.matrix_world == Matrix.Identity(4)
    assert bpy.context.scene.unit_settings.scale_length == 1
    check_materials(obj)
    check_scaffolds(obj, scaffolds)
    palette = {}
    mesh = exporter["export_object"](obj, palette)
    assert mesh["collision"] == "none" and mesh["materials"] == ["MSG_Bark", "MSG_Leaf"]
    points = np.array(mesh["vertices"])
    # The low seat includes the foot of the trunk and projecting buttress ends.
    seats = np.flatnonzero(points[:, 2] < -.057)
    leaves = np.array(mesh["faces"])[np.array(mesh["slots"]) == 1]
    heights = points[leaves.ravel(), 2]
    stem = points[(points[:, 2] > .25) & (points[:, 2] < 2)]
    mesh["root_seat_indices"] = seats.tolist()
    mesh["trunk_radius_m"] = float(np.linalg.norm(stem[:, :2], axis=1).max())
    mesh["root_radius_m"] = float(np.linalg.norm(points[seats, :2], axis=1).max())
    mesh["max_near_radius_m"] = float(np.linalg.norm(points[:, :2], axis=1).max())
    mesh["leaf_z_m"] = [float(heights.min()), float(heights.max())]
    files = dict(editable=sha(scene), linked_materials=sha(LIBRARY))
    data = dict(files=files, materials=palette, meshes=[mesh])
    (OUT / f"{tag}.json").write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    export("MatureShade", 16)
    export("TallWood", 19)
