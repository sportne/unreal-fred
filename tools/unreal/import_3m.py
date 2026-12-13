"""Build the William Street pilot as a separate UE 5.9 level.

Generate the block, detail and pilot transfers with tools/phase3k/block.py,
tools/phase3l/build.py, tools/phase3l/site_detail.py and tools/phase3m/pilot.py.
This pilot owns two facade revisions and leaves all other exteriors alone.
Save work and stop Play before running. Earlier assets stay read-only.
The two building actors keep their existing transforms and collision proxies.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import time

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Saved/phase3m1/detail/block.json"
SITE = ROOT / "Saved/phase3m1/site/site.json"
BASE = "/Game/MarketSquare/Streets"
MAP = BASE + "/L_MarketSquare_3M1"
TAG = "MS_3M1_Street"
META = "Street3M1_Source"
spec = importlib.util.spec_from_file_location("exteriors", ROOT / "tools/unreal/import_3l.py")
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
TEMPLATE, LIBRARY = prior.MAP, prior.BASE
ASSETS, MEL = prior.ASSETS, prior.MEL
model, builder = prior.model, prior.builder
# These helper instances are private to this import. Redirect every write,
# including metadata and texture tasks, before resolving assets.
model.BASE = builder.BASE = prior.BASE = BASE
model.TAG = prior.META = META
prior.SURFACES = ROOT / "Art/MarketSquare/3M/Surfaces"
# Canonical model.digest signatures of the 3L.2 baseline. Key meshes by
# name so transfer order is immaterial. Preserve the original comparison
# without shipping a second full block just to identify two old meshes.
BASELINE = "14cfd00086effad1956ad5fba9358ba278784c3f662f78f5d7152894a1b2212e"
UPDATES = {
    "SM_3L_William_Corner": "bea35dead103a824543a60f22f8cb74e7071cda45dfcc939a9d1174024537788",
    "SM_3L_William_West": "b3a62ffafbcf8b8e033fde25d082c3f57200f58bcc083c0f803858df369d8a8b",
}
STREETS = {"Road", "Sidewalk", "William"}
REPLACED = {"SM_Road": "SM_Road", "L_Site_Sidewalk": "SM_3L_Site_Sidewalk"}
ROAD = "/Game/MarketSquare/Greybox/MI_road"
# Linear pigment, roughness, metal. One finish master and two texture pairs.
FINISHES = {
    "Asphalt": ("Asphalt", (.098, .108, .118, .86, 0)),
    "Curb": ("Curb", (.435, .411, .367, .76, 0)),
    "Gutter": ("Curb", (.177, .17, .156, .84, 0)),
}


def validate(buildings, site):
    prior.validate(buildings, json.loads(prior.GREY.read_bytes()))
    originals = {m["name"]: m for m in buildings["meshes"]}
    for name, original in UPDATES.items():
        if model.digest(originals.pop(name)) == original:
            raise ValueError("Expected the corrected William Street mesh " + name)
    if model.digest(dict(buildings, meshes=originals)) != BASELINE:
        raise ValueError("The 3M pilot must preserve all other meshes, layout and palette.")
    names = {"SM_3M_" + k for k in STREETS}
    labels = {"M_" + k for k in STREETS}
    if (set(site["hide"]) != REPLACED.keys() or set(site["disable_collision"]) != REPLACED.keys()
            or set(site["collision"]) != labels or len(site["meshes"]) != len(names)
            or len(site["instances"]) != len(labels) or {m["name"] for m in site["meshes"]} != names
            or {i["name"] for i in site["instances"]} != labels):
        raise ValueError("A complete William Street transfer is required.")
    for i in site["instances"]:
        assert i["mesh"] == "SM_3" + i["name"] and i["position"] == [0, 0, 10]
        assert i.get("yaw", 0) == 0 and i.get("scale", [1, 1, 1]) == [1, 1, 1]
    aliases = {"Road", "SiteSidewalk", "SiteBrick", *FINISHES}
    assert site["materials"] == {k: k for k in aliases}
    for m in site["meshes"]:
        n = len(m["vertices"])
        assert len(m["uv0"]) == n > 0 and set(m["materials"]) <= aliases
        assert len(m["faces"]) == len(m["slots"]) > 0
        assert set(m["slots"]) == set(range(len(m["materials"])))
        for key, size in (("vertices", 3), ("uv0", 2)):
            assert all(len(v) == size and all(map(math.isfinite, v)) for v in m[key])
        if "normals" in m:
            assert len(m["normals"]) == n and all(len(v) == 3 and abs(math.hypot(*v)-1) < .0001 for v in m["normals"])
        assert all(len(t) == len(set(t)) == 3 and min(t) >= 0 and max(t) < n for t in m["faces"])
        directed = {(a, b) for t in m["faces"] for a, b in zip(t, t[1:] + t[:1])}
        if len(directed) != 3 * len(m["faces"]):
            raise ValueError("Non-manifold edge in " + m["name"])


def street_materials(changed):
    colors = {k: prior.read_only(prior.ALIASES[k], u.MaterialInterface) for k in ("SiteBrick", "SiteSidewalk")}
    colors["Road"] = prior.read_only(ROAD, u.MaterialInterface)
    master = prior.read_only(LIBRARY + "/M_3L_Finish", u.Material)
    pairs = {family: [prior.texture("T_" + family + suffix, changed) for suffix in ("_C", "_N")]
             for family in sorted({k for k, values in FINISHES.values()})}
    for key, (family, values) in FINISHES.items():
        name, sig = "MI_3M_" + key, model.digest((family, values))
        mat = model.load(name)
        if mat:
            assert isinstance(mat, u.MaterialInstanceConstant) and ASSETS.get_metadata_tag(mat, META)
        else:
            mat = model.TOOLS.create_asset(name, BASE, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        if ASSETS.get_metadata_tag(mat, META) != sig:
            MEL.set_material_instance_parent(mat, master)
            for param, tex in zip(("Field", "Relief"), pairs[family]):
                assert MEL.set_material_instance_texture_parameter_value(mat, param, tex)
            assert MEL.set_material_instance_vector_parameter_value(mat, "Tint", u.LinearColor(*values[:3], 1))
            assert MEL.set_material_instance_scalar_parameter_value(mat, "Rough", values[3])
            assert MEL.set_material_instance_scalar_parameter_value(mat, "Metal", values[4])
            MEL.update_material_instance(mat)
            model.save(mat, sig)
            changed.append(name)
        assert mat.get_editor_property("parent") == master
        for param, tex in zip(("Field", "Relief"), pairs[family]):
            assert MEL.get_material_instance_texture_parameter_value(mat, param) == tex
        colors[key] = mat
    return colors


def street_actor(name, asset, actor):
    created = not actor
    if created:
        actor = model.ACTORS.spawn_actor_from_class(u.StaticMeshActor, u.Vector(), u.Rotator())
        actor.set_actor_label(name)
        actor.set_folder_path("3M/William")
        actor.set_editor_property("tags", [u.Name(TAG)])
    part = actor.static_mesh_component
    assert actor.get_actor_location().length() < .001 and actor.get_actor_rotation() == u.Rotator()
    assert actor.get_actor_scale3d() == u.Vector(1, 1, 1)
    if created:
        part.set_static_mesh(asset)
        part.set_collision_profile_name("BlockAll")
        actor.set_actor_enable_collision(True)
    assert part.static_mesh == asset and part.is_visible() and part.get_editor_property("cast_shadow")
    assert str(part.get_collision_profile_name()) == "BlockAll" and actor.get_actor_enable_collision()
    assert asset.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    return created


def run(source=SOURCE, site_source=SITE):
    start = time.perf_counter()
    io = u.EditorLoadingAndSavingUtils
    if model.EDITOR.get_game_world() or io.get_dirty_map_packages() or io.get_dirty_content_packages():
        raise RuntimeError("Save work and stop Play before applying the street pilot.")
    payload, ground = Path(source).read_bytes(), Path(site_source).read_bytes()
    buildings, site = json.loads(payload), json.loads(ground)
    validate(buildings, site)
    for key in ("Asphalt", "Curb"):
        for suffix in ("_C.png", "_N.png"):
            assert (prior.SURFACES / ("T_" + key + suffix)).is_file()
    units = [m for m in buildings["meshes"] if m["name"] in UPDATES]
    builder.WALLS = {m["name"] for m in units + site["meshes"]}
    for key in builder.WALLS:
        asset = model.load(key)
        if asset:
            assert isinstance(asset, u.StaticMesh) and ASSETS.get_metadata_tag(asset, META)
    colors = {}
    for key in {s for m in units for s in m["materials"]}:
        spec = buildings["materials"][key]
        path = prior.ALIASES[spec] if isinstance(spec, str) and spec in prior.ALIASES else LIBRARY + "/MI_3L_" + key
        colors[key] = prior.read_only(path, u.MaterialInterface)
    if not ASSETS.does_asset_exist(MAP):
        assert model.LEVEL.new_level_from_template(MAP, TEMPLATE)
    elif model.EDITOR.get_editor_world().get_path_name().split(".")[0] != MAP:
        assert model.LEVEL.load_level(MAP, u.LevelEditorUnsavedChangesPolicy.FAIL)
    assert model.EDITOR.get_editor_world().get_path_name().split(".")[0] == MAP
    actors, targets = {}, {i["name"]: i["mesh"] for i in buildings["instances"] if i["mesh"] in UPDATES}
    for actor in model.ACTORS.get_all_level_actors():
        name = actor.get_actor_label()
        if name in targets or name in REPLACED or name in site["collision"] or actor.actor_has_tag(TAG):
            assert name not in actors and isinstance(actor, u.StaticMeshActor)
            assert actor.actor_has_tag(TAG) == (name in site["collision"])
            actors[name] = actor
    for key, name in {**targets, **REPLACED}.items():
        assert actors[key].static_mesh_component.static_mesh.get_name() == name
    changed, swatches, toggled, placed, meshes = [], [], [], [], {}
    colors.update(street_materials(swatches))
    for m in units + site["meshes"]:
        name = m["name"]
        record = dict(m, bindings=[colors[k].get_path_name() for k in m["materials"]])
        meshes[name], updated = builder.wall(model, record, colors)
        if updated:
            changed.append(name)
    for key, name in targets.items():
        part = actors[key].static_mesh_component
        if part.static_mesh != meshes[name]:
            assert part.static_mesh.get_path_name().startswith(LIBRARY + "/")
            part.modify()
            part.set_static_mesh(meshes[name])
            placed.append(key)
        assert list(part.get_materials()) == [meshes[name].get_material(k) for k in range(meshes[name].get_num_sections(0))]
    for key in REPLACED:
        actor = actors[key]
        part = actor.static_mesh_component
        if (part.is_visible() or not part.get_editor_property("hidden_in_game") or part.get_editor_property("cast_shadow")
                or actor.get_actor_enable_collision() or part.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION):
            actor.modify()
            part.modify()
            part.set_visibility(False, True)
            part.set_hidden_in_game(True, True)
            part.set_cast_shadow(False)
            part.set_collision_profile_name("NoCollision")
            actor.set_actor_enable_collision(False)
            toggled.append(key)
    for inst in site["instances"]:
        key = inst["name"]
        if street_actor(key, meshes[inst["mesh"]], actors.get(key)):
            placed.append(key)
    if io.get_dirty_map_packages() or toggled or placed:
        model.ACTORS.select_nothing()
        assert model.LEVEL.save_current_level()
    return dict(map=MAP, source_sha256=hashlib.sha256(payload).hexdigest(), site_sha256=hashlib.sha256(ground).hexdigest(),
                changed=changed, swatches=swatches, placed=placed, toggled=toggled,
                triangles=sum(m.get_num_triangles(0) for m in meshes.values()),
                sections=sum(m.get_num_sections(0) for m in meshes.values()), elapsed_s=time.perf_counter()-start)


if __name__ == "__main__":
    u.log("MS_3M1_IMPORT_OK " + json.dumps(run()))
