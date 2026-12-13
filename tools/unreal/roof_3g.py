"""Update the shared Old Town Hall roof in place after the 3D import.

Run with Play stopped and edits saved. Full rebuilds via import_3d.py
already include the finish. This targeted update never opens or saves a map.
"""
from pathlib import Path
import json
import runpy

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
HALL = runpy.run_path(str(ROOT / "tools/unreal/import_3d.py"))
KEY = "OTH_SlateField"
NAME = "SM_OTH_Roofs"


def run():
    io = u.EditorLoadingAndSavingUtils
    model, pilot, data, _ = HALL["prepare"]()
    if model.EDITOR.get_game_world() or io.get_dirty_map_packages() or io.get_dirty_content_packages():
        raise RuntimeError("Save edits and stop Play before updating the Old Town Hall roof.")
    mesh = model.load(NAME)
    bp = model.load(HALL["BP"])
    if not mesh or not bp:
        raise RuntimeError("Import Old Town Hall with import_3d.py first.")
    # Refuse to patch a different version of the building.
    assert model.ASSETS.get_metadata_tag(bp, model.TAG) == model.digest(data["instances"])
    record, = [m for m in data["meshes"] if m["name"] == NAME]
    assert record["materials"] == [KEY] and set(record["slots"]) == {0}
    assert mesh.get_num_triangles(0) == len(record["faces"])
    assert mesh.get_num_sections(0) == 1
    assert mesh.get_material(0) in (model.load("MI_OTH_Slate"), model.load("M_" + KEY))
    for item in data["meshes"]:
        if item["name"] != NAME:
            other = model.load(item["name"])
            assert other and model.ASSETS.get_metadata_tag(other, model.TAG) == model.digest(item), item["name"]

    material = HALL["masonry"](model, KEY)
    roof, changed = pilot.wall(model, record, {KEY: material})
    assert roof == mesh and roof.get_material(0) == material
    assert model.ASSETS.get_metadata_tag(roof, model.TAG) == model.digest(record)
    if any(p.get_name() == model.BASE + "/" + HALL["BP"] for p in io.get_dirty_content_packages()):
        assert model.ASSETS.save_loaded_asset(bp, True)
    check = runpy.run_path(str(ROOT / "tools/unreal/check_3d.py"))
    assert check["finish"](model, KEY, data["materials"][KEY]) == material
    result = dict(mesh=NAME, material=material.get_name(), changed=changed,
                  triangles=roof.get_num_triangles(0), sections=roof.get_num_sections(0),
                  verified_other_meshes=len(data["meshes"])-1)
    u.log("MS_3G_ROOF_OK " + json.dumps(result))
    return result


if __name__ == "__main__":
    run()
