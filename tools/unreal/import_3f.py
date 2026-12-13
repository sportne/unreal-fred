"""Regenerate Market Square and its site furnishings in the square study level.

First run python tools/phase3f/square.py at the project root. Then run
this script in UE 5.9 with Play stopped and edits saved. Existing study
terrain is replaced. Buildings and 2B source assets are never rewritten.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
BASE = "/Game/MarketSquare/Square"
MAP = BASE + "/L_MarketSquare_3F"
TEMPLATE = "/Game/MarketSquare/OldTownHall/L_OldTownHall_3D"
SOURCE = ROOT / "Saved/phase3f/site/square.json"
OUTPUT = ROOT / "Saved/phase3f/ue"
spec = importlib.util.spec_from_file_location("square_dressing", ROOT / "tools/phase3f/dressing.py")
dressing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dressing)
RECORDS = {
    "SM_Square": "square", "SM_StairRamps": "stairs",
    "SM_Stairs_Terrace": "stairs", "SM_MarketUpperSteps": "blocks",
    "SM_MarketTiers": "tiers", "SM_MarketRail": "rail", "SM_MarketFloor": "paving",
    "SM_MarketLanding": "landing", "SM_MarketPanels": "panels", "SM_MarketSoil": "soil",
    "SM_ChurchPassage": "blocks", "SM_ChurchIron": "rail", "SM_ChurchBase": "plaster",
    "SM_ChurchThreshold": "landing",
    "SM_ChurchCobbles": "cobble",
    "SM_HallCanopyPosts": "rail",
    "SM_WilliamBeds": "tiers", "SM_WilliamFence": "timber", "SM_WilliamRail": "rail",
    "SM_WilliamHedge": "hedge", **dressing.RECORDS,
}
SEAMS = {"SM_Sidewalk": "sidewalk", "SM_Ground": "ground"}
# Simple flat swatches distinguish volumes. No photographic materials enter this map.
PALETTE = {
    "stairs": (.305, .276, .254), "blocks": (.335, .37, .395),
    "tiers": (.205, .086, .056), "rail": (.028, .032, .035),
    "paving": (.37, .355, .327), "landing": (.35, .138, .086),
    "panels": (.31, .147, .101), "square": (.47, .36, .26),
    "soil": (.095, .078, .052), "cobble": (.235, .218, .193), **dressing.PALETTE,
}


def run():
    payload = SOURCE.read_bytes()
    data = json.loads(payload)
    assert data["zero_navd88_m"] == 10
    assert data["source_sha256"] == hashlib.sha256((ROOT / "Art/MarketSquare-2B.json").read_bytes()).hexdigest()
    meshes = data["meshes"]
    kinds = {r["name"]: r["kind"] for r in meshes}
    assert len(kinds) == len(meshes)
    assert RECORDS.items() <= kinds.items() <= (RECORDS | SEAMS).items()
    for rec in meshes:
        assert rec["visible"] == (rec["name"] != "SM_StairRamps")
        assert rec["collision"] == (rec["name"] not in dressing.VISUAL_ONLY)
    spec = importlib.util.spec_from_file_location("square_assets", ROOT / "tools/unreal/import_2b.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    io = u.EditorLoadingAndSavingUtils
    if module.EDITOR.get_game_world() or io.get_dirty_map_packages() or io.get_dirty_content_packages():
        raise RuntimeError("Save your work and stop Play before updating the Market Square greybox.")
    # Keep surrounding terrain on the original palette.
    for kind in SEAMS.values():
        module.CACHE[kind] = module.ASSETS.load_asset(module.BASE + "/MI_" + kind)
        assert module.CACHE[kind]
    module.BASE = module.helper.BASE = BASE
    if module.ASSETS.does_asset_exist(MAP):
        if module.EDITOR.get_editor_world().get_path_name().split(".")[0] != MAP:
            assert module.LEVEL.load_level(MAP, u.LevelEditorUnsavedChangesPolicy.FAIL)
    else:
        assert module.LEVEL.new_level_from_template(MAP, TEMPLATE)
    assert module.EDITOR.get_editor_world().get_path_name().split(".")[0] == MAP
    for kind, color in PALETTE.items():
        name = "Market_" + kind
        path = BASE + "/MI_" + name
        if module.ASSETS.does_asset_exist(path):
            module.CACHE[kind] = module.ASSETS.load_asset(path)
        else:
            module.CACHE[kind] = module.helper.color_material(name, color)
    # Apply per-instance color to the inherited greybox walls in this level only.
    # Their existing roof materials, geometry, collision and 2B assets stay intact.
    inherited = {}
    for name, kind in dressing.WALL_COLORS.items():
        actor, = [a for a in module.ACTORS.get_all_level_actors() if a.get_actor_label() == name]
        part = actor.static_mesh_component
        assert part.static_mesh.get_name() == name
        if part.get_material(0) != module.CACHE[kind]:
            part.set_material(0, module.CACHE[kind])
        inherited[name] = part.get_material(0).get_name()
    changed = [m["name"] for m in meshes if module.build_mesh(m, 10)]
    for rec in meshes:
        name = rec["name"]
        actor, = [a for a in module.ACTORS.get_all_level_actors() if a.get_actor_label() == name]
        asset = actor.static_mesh_component.static_mesh
        assert asset.get_path_name() == BASE + "/" + name + "." + name
        actor.set_folder_path("3F/" + rec["kind"])
    module.ACTORS.select_nothing()
    assert module.LEVEL.save_current_level()
    result = dict(map=MAP, template=TEMPLATE, source_sha256=hashlib.sha256(payload).hexdigest(),
                  changed=changed, wall_overrides=inherited)
    OUTPUT.mkdir(exist_ok=True, parents=True)
    (OUTPUT / "import.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    run()
