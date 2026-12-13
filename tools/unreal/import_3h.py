"""Finish the Market Square paving in a dedicated copy of the 3G level.

From the repository root generate the 3G mesh transfer (tools/phase3f/square.py)
and run tools/phase3h/build.py. Regenerate original maps only when needed with
tools/phase3h/pavers.py and masonry.py. In the editor stop Play, save edits
and run this file via Execute Python Script. Only 3H packages are written.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Saved/phase3h/site/hardscape.json"
SWATCHES = ROOT / "Art/MarketSquare/Surfaces"
SITE = ROOT / "Saved/phase3f/site/square.json"
PILOT = ROOT / "Art/MarketSquare-2B.json"
BASE = "/Game/MarketSquare/Detail"
MAP = BASE + "/L_MarketSquare_3H"
TEMPLATE = "/Game/MarketSquare/Square/L_MarketSquare_3F"
TAG = "MarketSurface_Source"


def helpers():
    # Reuse the building importer's proven paired texture and UV0 paths in
    # fresh modules. Redirect all writes before invoking either helper.
    spec = importlib.util.spec_from_file_location("surface_materials", ROOT/"tools/unreal/import_3d.py")
    materials = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(materials)
    model, mesh = materials.helpers()
    model.BASE = mesh.BASE = materials.BASE = BASE
    model.TAG = materials.TAG = TAG
    model.MAP, model.TEMPLATE = MAP, TEMPLATE
    materials.SOURCE = SWATCHES / "surface.png"  # texture() resolves sibling files
    model.local = lambda x,y,z: u.Vector(100*x, -100*y, 100*(z-10))
    return model, mesh, materials


def preflight(model, data):
    site, pilot = SITE.read_bytes(), PILOT.read_bytes()
    assert hashlib.sha256(site).hexdigest() == data["source_sha256"]
    square = json.loads(site)
    assert hashlib.sha256(pilot).hexdigest() == square["source_sha256"]
    assert square["zero_navd88_m"] == data["zero_navd88_m"] == 10
    records = {m["name"]:m for m in square["meshes"]}
    north, = [m for m in json.loads(pilot)["meshes"] if m["name"] == "SM_Stairs_North"]
    records[north["name"]] = north
    assert len({m["name"] for m in data["meshes"]}) == len(data["meshes"]) == 13
    assert set(data["materials"]) == {"MS_"+n for n in ("Brick","Soil","Walk","Stone","Panel","Cobble")}
    for key in data["materials"]:
        for suffix in ("C","N"):
            assert (SWATCHES / f"T_{key}_{suffix}.png").is_file()
    paths = {}
    for m in data["meshes"]:
        name = m["name"]
        src = records[name]
        folder = "/Game/MarketSquare/Greybox" if name == north["name"] else TEMPLATE.rsplit("/",1)[0]
        paths[name] = folder+"/"+name
        asset = model.ASSETS.load_asset(paths[name])
        assert asset and asset.get_path_name() == paths[name]+"."+name
        assert model.ASSETS.get_metadata_tag(asset,"MS_Source") == model.digest([3,10,src]), name
        assert src["visible"] and src["collision"] == m["collision"]
        if name == "SM_MarketPanels":
            assert m["materials"] == ["MS_Panel", "MS_Soil"]
        else:
            assert len(m["materials"]) == 1 and m["materials"][0] in data["materials"]
        assert set(m["slots"]) == set(range(len(m["materials"])))
        assert len(m["slots"]) == len(src["faces"])
        assert asset.get_num_sections(0) == 1
        assert len(m["faces"]) == asset.get_num_triangles(0) == len(src["faces"])
        assert len(m["vertices"]) == len(m["uv0"])
        assert all(len(uv)==2 and all(math.isfinite(x) for x in uv) for uv in m["uv0"])
        for face, original in zip(m["faces"], src["faces"]):
            assert [m["vertices"][i] for i in face] == [src["vertices"][i] for i in original]
    return paths


def run():
    model, mesh, materials = helpers()
    payload = SOURCE.read_bytes()
    data = json.loads(payload)
    paths = preflight(model, data)
    model.review_level()
    mesh.WALLS = set(paths)
    actors = model.ACTORS.get_all_level_actors()
    targets = {}
    for name, path in paths.items():
        actor, = [a for a in actors if a.get_actor_label()==name]
        assert isinstance(actor,u.StaticMeshActor)
        assert actor.get_actor_location().length() < .01 and actor.get_actor_rotation()==u.Rotator()
        assert (actor.get_actor_scale3d()-u.Vector(1,1,1)).length() < .001
        part = actor.static_mesh_component
        assert part.static_mesh.get_path_name().split(".")[0] in (path,BASE+"/"+name)
        targets[name] = actor, part
    palette = {key: materials.masonry(model, key) for key in data["materials"]}
    changed, assigned = [], []
    for rec in data["meshes"]:
        name = rec["name"]
        actor, part = targets[name]
        asset, updated = mesh.wall(model,rec,palette)
        if updated:
            changed.append(name)
        if part.static_mesh != asset:
            part.set_static_mesh(asset)
            assigned.append(name)
        # The original greybox level has per-actor swatches, which take
        # precedence over the new mesh's material until explicitly changed.
        for i, key in enumerate(rec["materials"]):
            if part.get_material(i) != palette[key]:
                part.set_material(i,palette[key])
        assert part.static_mesh == asset and part.is_visible()
        assert list(part.get_materials()) == [palette[key] for key in rec["materials"]]
        assert actor.get_actor_enable_collision() == (
            part.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION) == rec["collision"]
    model.ACTORS.select_nothing()
    if assigned or u.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        assert model.LEVEL.save_current_level()
    result = dict(map=MAP, template=TEMPLATE, source_sha256=data["source_sha256"],
                  transfer_sha256=hashlib.sha256(payload).hexdigest(), changed=changed,
                  assigned=assigned, sections=sum(p.static_mesh.get_num_sections(0) for a,p in targets.values()),
                  materials=len(palette),
                  triangles=sum(len(m["faces"]) for m in data["meshes"]))
    output = ROOT/"Saved/phase3h/ue"
    output.mkdir(exist_ok=True,parents=True)
    (output/"import.json").write_text(json.dumps(result,indent=2))
    u.log("MS_3H_IMPORT_OK "+json.dumps(result))
    return result


if __name__ == "__main__":
    run()
