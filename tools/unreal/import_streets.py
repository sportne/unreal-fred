"""Import the street recipe into a new Unreal level based on the 3M.1 pilot.

Generate the transfer with tools/phase3m/run.py, save work, stop Play and run
this script in Unreal. To select another recipe use run(recipe_path=...) via
runpy. Each build replaces all three street surfaces in its own map, so list
every junction to retain. Repeating the same build leaves packages untouched.
After updating 3M4, run import_main.py to synchronize the playable map's ground.
"""
import importlib.util
import json
from pathlib import Path
import re
import time

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


runner = module("street_transfer", "tools/phase3m/run.py")
ground_collision = module("street_ground", "tools/unreal/ground_collision.py").ground_collision
pilot = module("street_pilot", "tools/unreal/import_3m.py")
model, builder = pilot.model, pilot.builder
assets, mel = pilot.ASSETS, pilot.MEL
require, read_only = runner.require, pilot.prior.read_only
LABELS = {"M_Road", "M_Sidewalk", "M_Junction"}
PILOT_LABELS = LABELS - {"M_Junction"} | {"M_William"}
EXTRA = {"Concrete": (.41, .395, .364, .8), "Stripe": (.76, .75, .68, .68)}
SLABS = {"Concrete": ("Formed", (.42, .385, .338, .86)),
         "SiteSlab": ("Slab", (.37, .324, .273, .87))}


def transfer(recipe_path):
    """Validate the offline job and exact supported UE bindings before editing."""
    path = (ROOT / recipe_path).resolve()
    require(path.is_relative_to(ROOT) and path.suffix == ".json", "Use a local JSON recipe")
    recipe = runner.read(path)
    ue = recipe["ue"]
    release = ue["release"]
    require(re.fullmatch(r"3M[1-9][0-9]*", release) and int(release[2:]) >= 2
            and ue["template"] == pilot.MAP, "Expected a new 3M release using the pilot map")
    source = (ROOT / ue["site"]).resolve()
    require(source.is_relative_to(ROOT / "Saved") and source.name == "site.json",
            "UE site must point to a generated site.json in Saved")
    manifest = runner.read(source.parent / "manifest.json")
    require(manifest["schema"] == 1 and manifest["generator"] == "MarketSquareStreets"
            and manifest["recipe_sha256"] == runner.digest(path),
            "Recipe changed since generation")
    for key, default in (("study", runner.STUDY), ("base", runner.BASE)):
        file = (ROOT / recipe.get(key, default)).resolve()
        require(file.is_relative_to(ROOT) and runner.digest(file) == manifest["inputs"][key],
                "Source changed since generation: " + key)
        if key == "study":
            study = runner.read(file)
    tiles = runner.validate_recipe(recipe, study)
    require(manifest["outputs"] == {f: runner.digest(source.parent / f) for f in runner.FILES},
            "Incomplete or changed street transfer")
    site, _, _ = runner.validate_outputs(source.parent, tiles)
    require(site["recipe_sha256"] == manifest["recipe_sha256"], "Mismatched recipe and site")
    frontages = bool(recipe.get("frontages"))
    retired = set(pilot.REPLACED)
    labels = set(LABELS)
    if frontages:
        labels.add("M_Ground")
        retired.update(("L_Site_Ground", "SM_Alley", "SM_Ground"))
        require(set(SLABS) <= site["materials"].keys(), "Missing sidewalk or ramp finish")
    require(set(site["collision"]) == labels and set(site["hide"]) == retired
            and {i["name"] for i in site["instances"]} == labels
            and len(site["collision"]) == len(labels) and len(site["hide"]) == len(site["disable_collision"]) == len(retired),
            "Unexpected street actor set")
    for i in site["instances"]:
        require(i["name"] in labels and i["mesh"] == "SM_3" + i["name"]
                and i["position"] == [0, 0, 10] and i.get("yaw", 0) == 0
                and i.get("scale", [1, 1, 1]) == [1, 1, 1], "Invalid street instance")
    allowed = {"Road", "SiteSidewalk", "SiteBrick", "SiteGround", *pilot.FINISHES, *EXTRA}
    if frontages:
        allowed.update(("SiteSlab", "Sod", "Whitewash"))
    require(all(alias == value and alias in allowed for alias, value in site["materials"].items()),
            "Unsupported material binding")
    for m in site["meshes"]:
        require("normals" not in m and all(type(i) is int for i in m["slots"]),
                "Street transfer expects flat normals and integer slots")
        directed = {(a, b) for t in m["faces"] for a, b in zip(t, t[1:] + t[:1])}
        require(len(directed) == 3*len(m["faces"]), "Duplicate edge in " + m["name"])
    return release, site, manifest


def check_owner(name, kind):
    obj = model.load(name)
    if obj:
        require(isinstance(obj, kind) and assets.get_metadata_tag(obj, model.TAG),
                "Refusing unrelated package " + name)
    return obj


def palette(used, updated):
    shared = {k: pilot.prior.ALIASES[k] for k in ("SiteBrick", "SiteSidewalk", "SiteGround")}
    shared["Sod"] = pilot.LIBRARY + "/MI_3L_Sod"
    shared["Whitewash"] = pilot.LIBRARY + "/MI_3L_Whitewash"
    shared["Road"] = pilot.ROAD
    for key in pilot.FINISHES:
        shared[key] = pilot.BASE + "/MI_3M_" + key
    colors = {k: read_only(shared[k], u.MaterialInterface) for k in used & shared.keys()}
    finishes = {k: ("Curb", v) for k, v in EXTRA.items()}
    if "SiteSlab" in used:
        finishes.update(SLABS)
    needed = sorted(used & finishes.keys())
    if not needed:
        return colors
    master = read_only(pilot.LIBRARY + "/M_3L_Finish", u.Material)
    for key in needed:
        name = "MI_3M_" + key
        family, values = finishes[key]
        maps = {}
        for param, suffix in (("Field", "C"), ("Relief", "N")):
            texture = "T_" + family + "_" + suffix
            if family == "Curb":
                maps[param] = read_only(pilot.BASE + "/" + texture, u.Texture2D)
            else:
                maps[param] = pilot.prior.texture(texture, updated)
        sig = model.digest((family, values))
        mat = check_owner(name, u.MaterialInstanceConstant)
        # A prior full-junction release may already own this exact finish.
        # Only borrow a matching instance. Never edit an earlier package.
        library = pilot.BASE + "/3M2/" + name
        if mat is None and model.BASE != pilot.BASE + "/3M2" and assets.does_asset_exist(library):
            shared_mat = read_only(library, u.MaterialInstanceConstant)
            if (assets.get_metadata_tag(shared_mat, "Street3M2_Source") == sig
                    and shared_mat.get_editor_property("parent") == master
                    and all(mel.get_material_instance_texture_parameter_value(shared_mat, k) == tex
                            for k, tex in maps.items())):
                colors[key] = shared_mat
                continue
        if not mat:
            mat = model.TOOLS.create_asset(name, model.BASE, u.MaterialInstanceConstant,
                                           u.MaterialInstanceConstantFactoryNew())
        if assets.get_metadata_tag(mat, model.TAG) != sig:
            mel.set_material_instance_parent(mat, master)
            for param, tex in maps.items():
                require(mel.set_material_instance_texture_parameter_value(mat, param, tex), name)
            require(mel.set_material_instance_vector_parameter_value(mat, "Tint", u.LinearColor(*values[:3], 1)), name)
            require(mel.set_material_instance_scalar_parameter_value(mat, "Rough", values[3]), name)
            require(mel.set_material_instance_scalar_parameter_value(mat, "Metal", 0), name)
            mel.update_material_instance(mat)
            model.save(mat, sig)
            updated.append(name)
        colors[key] = mat
    return colors


def fence_base(actor, changed):
    """Reassign only the 20 masonry panels of the existing churchyard enclosure."""
    name = "SM_3M_Garden"
    source = read_only(pilot.LIBRARY + "/SM_3L_Site_Garden", u.StaticMesh)
    painted = read_only(pilot.LIBRARY + "/MI_3L_Whitewash", u.MaterialInstanceConstant)
    original = [source.get_material(i) for i in range(source.get_num_sections(0))]
    clay = original.index(read_only(pilot.prior.ALIASES["BrickField"], u.MaterialInterface))
    signature = model.digest(("enclosure-white-v1", source.get_path_name(),
                              assets.get_metadata_tag(source, "Exterior3L1_Source"), painted.get_path_name()))
    out = check_owner(name, u.StaticMesh)
    if out and assets.get_metadata_tag(out, model.TAG) == signature:
        require(out.get_material(len(original)) == painted, "Unexpected churchyard paint")
        return out
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    options = u.GeometryScriptCopyMeshFromAssetOptions()
    options.apply_build_settings = False
    mesh, result = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        source, u.DynamicMesh(), options, lod)
    require(result == u.GeometryScriptOutcomePins.SUCCESS, "Missing churchyard source")
    origin = actor.get_actor_location()

    def enclosure(point):
        # Same local axes and fence paths as phase3k/block.py parish_yard.
        x, y = (point.x + origin.x)/100, (point.y + origin.y)/100
        a, b = (-2*x + y)/5**.5, (x + 2*y)/5**.5
        return ((abs(a-90.25) < .112 and 66.2 <= b <= 90.4)
                or (abs(b-90.42) < .112 and 88.5 <= a <= 90.30)
                or (abs(b-109.54) < .112 and 59.8 <= a <= 88.6)
                or (abs(a-88.57) < .112 and 107.3 <= b <= 109.6))

    indices = [i for i in range(mesh.get_triangle_count())
               if mesh.get_triangle_material_id(i)[0] == clay
               and all(enclosure(p) for p in mesh.get_triangle_positions(i)[1:])]
    require(len(indices) == 240, "Expected twenty wall panels, preserving garden brick elsewhere")
    for i in indices:
        require(mesh.set_triangle_material_id(i, len(original), True)[1], "Could not paint enclosure")
    if out:
        opts = u.GeometryScriptCopyMeshToAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        _, result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, out, opts, u.GeometryScriptMeshWriteLOD())
    else:
        opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        opts.enable_collision = False
        out, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
            mesh, model.BASE + "/" + name, opts)
    require(result == u.GeometryScriptOutcomePins.SUCCESS, "Churchyard copy failed")
    for i, mat in enumerate(original + [painted]):
        if i >= len(out.get_editor_property("static_materials")):
            out.add_material(mat)
        out.set_material(i, mat)
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    settings = editor.get_lod_build_settings(out, 0)
    settings.set_editor_property("use_full_precision_u_vs", True)
    editor.set_lod_build_settings(out, 0, settings)
    require(out.get_num_triangles(0) == source.get_num_triangles(0)
            and out.get_num_sections(0) == len(original)+1, "Unexpected churchyard copy")
    model.save(out, signature)
    changed.append(name)
    return out


def frontage_actors(fresh):
    names = {"SM_Alley", "L_Site_Garden", "L_Site_Ground" if fresh else "M_Ground"}
    matches = [a for a in model.ACTORS.get_all_level_actors() if a.get_actor_label() in names]
    records = {a.get_actor_label(): a for a in matches}
    require(records.keys() == names and len(matches) == len(names), "Missing or duplicate frontage actors")
    alley = records["SM_Alley"]
    garden = records["L_Site_Garden"]
    ground = records["L_Site_Ground" if fresh else "M_Ground"]
    require(alley.static_mesh_component.static_mesh.get_path_name().split(".")[0] ==
            "/Game/MarketSquare/Greybox/SM_Alley", "Unexpected alley")
    for actor, key in ((garden, "Garden"), (ground, "Ground")):
        part = actor.static_mesh_component
        path = (pilot.LIBRARY + "/SM_3L_Site_" if fresh else model.BASE + "/SM_3M_") + key
        require(part.static_mesh.get_path_name().split(".")[0] == path
                and not part.get_editor_property("override_materials"), "Unexpected " + key)
        if fresh or key == "Garden":
            require(not actor.get_actor_enable_collision()
                    and part.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION, "Collision on " + key)
    return alley, garden, ground


def street_actors(fresh, tag):
    expected = PILOT_LABELS if fresh else LABELS
    owner = pilot.TAG if fresh else tag
    actors = {}
    for a in model.ACTORS.get_all_level_actors():
        label = a.get_actor_label()
        if label in pilot.REPLACED:
            c = a.static_mesh_component
            require(c.static_mesh.get_name() == pilot.REPLACED[label] and not c.is_visible()
                    and c.get_editor_property("hidden_in_game") and not c.get_editor_property("cast_shadow")
                    and not a.get_actor_enable_collision() and c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION,
                    "An old street surface is active: " + label)
        elif (label not in LABELS | PILOT_LABELS and not a.actor_has_tag(tag)
              and not a.actor_has_tag(pilot.TAG)):
            continue
        else:
            require(label in expected and a.actor_has_tag(owner) and isinstance(a, u.StaticMeshActor),
                    "Unexpected street actor: " + label)
            c = a.static_mesh_component
            path = (pilot.BASE if fresh else model.BASE) + "/SM_3" + label
            require(c.static_mesh.get_path_name().split(".")[0] == path
                    and not c.get_editor_property("override_materials"), "Edited street actor: " + label)
            pilot.street_actor(label, c.static_mesh, a)
        require(label not in actors, "Duplicate street actor: " + label)
        actors[label] = a
    require(actors.keys() == expected | pilot.REPLACED.keys(), "Incomplete street actors")
    return actors


def run(recipe_path=runner.DEFAULT):
    start = time.perf_counter()
    io = u.EditorLoadingAndSavingUtils
    require(__debug__ and not model.EDITOR.get_game_world() and not io.get_dirty_map_packages()
            and not io.get_dirty_content_packages(), "Save work and stop Play before importing streets")
    release, site, manifest = transfer(recipe_path)
    level = pilot.BASE + "/L_MarketSquare_" + release
    model.BASE = builder.BASE = pilot.BASE + "/" + release
    model.TAG = "Street" + release + "_Source"
    actor_tag = "MS_" + release + "_Street"
    builder.WALLS = {m["name"] for m in site["meshes"]}
    frontages = "SM_3M_Ground" in builder.WALLS
    if frontages:
        pilot.prior.BASE, pilot.prior.META = model.BASE, model.TAG
        pilot.prior.SURFACES = ROOT / "Art/MarketSquare/3M4/Surfaces"
        check_owner("SM_3M_Garden", u.StaticMesh)
        for family, _ in SLABS.values():
            for suffix in ("_C", "_N"):
                name = "T_" + family + suffix
                require((pilot.prior.SURFACES / (name + ".png")).is_file(), "Missing texture " + name)
                check_owner(name, u.Texture2D)
    for name in builder.WALLS:
        check_owner(name, u.StaticMesh)
    used = {k for m in site["meshes"] for k in m["materials"]}
    for key in used & (EXTRA.keys() | SLABS.keys()):
        check_owner("MI_3M_" + key, u.MaterialInstanceConstant)
    fresh = not assets.does_asset_exist(level)
    if fresh:
        require(model.LEVEL.new_level_from_template(level, pilot.MAP), "Cannot copy pilot level")
    elif model.EDITOR.get_editor_world().get_path_name().split(".")[0] != level:
        require(model.LEVEL.load_level(level, u.LevelEditorUnsavedChangesPolicy.FAIL), "Cannot load " + level)
    require(model.EDITOR.get_editor_world().get_path_name().split(".")[0] == level, "Wrong target level")
    actors = street_actors(fresh, actor_tag)
    if frontages:
        alley, garden, ground = frontage_actors(fresh)
    swatches, changed, placed, meshes = [], [], [], {}
    colors = palette(used, swatches)
    for m in site["meshes"]:
        name = m["name"]
        record = dict(m, bindings=[colors[k].get_path_name() for k in m["materials"]])
        meshes[name], updated = builder.wall(model, record, colors)
        if updated:
            changed.append(name)
    for i in site["instances"]:
        label = i["name"]
        if label == "M_Ground":
            continue
        a = actors["M_William" if fresh and label == "M_Junction" else label]
        asset = meshes[i["mesh"]]
        if fresh:
            a.modify()
            a.static_mesh_component.modify()
            a.set_actor_label(label)
            a.set_folder_path("Streets/" + release)
            a.set_editor_property("tags", [u.Name(actor_tag)])
            a.static_mesh_component.set_static_mesh(asset)
            placed.append(label)
        pilot.street_actor(label, asset, a)
    if frontages:
        garden_mesh = fence_base(garden, changed)
        if fresh:
            for actor, asset in ((garden, garden_mesh), (ground, meshes["SM_3M_Ground"])):
                actor.modify()
                actor.static_mesh_component.modify()
                actor.static_mesh_component.set_static_mesh(asset)
            ground.set_actor_label("M_Ground")
            alley.modify()
            c = alley.static_mesh_component
            c.modify()
            c.set_visibility(False, True)
            c.set_hidden_in_game(True, True)
            c.set_cast_shadow(False)
            c.set_collision_profile_name("NoCollision")
            alley.set_actor_enable_collision(False)
            placed.extend(["M_Ground", "L_Site_Garden"])
        require(not alley.get_actor_enable_collision() and not alley.static_mesh_component.is_visible()
                and alley.static_mesh_component.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
                and not alley.static_mesh_component.get_editor_property("cast_shadow"), "Active old alley")
        require(garden.static_mesh_component.static_mesh == garden_mesh
                and ground.static_mesh_component.static_mesh == meshes["SM_3M_Ground"], "Missing frontage mesh")
        if ground_collision(migrate=True, folder=model.BASE):
            placed.append("M_Ground collision")
    if fresh or io.get_dirty_map_packages():
        model.ACTORS.select_nothing()
        require(model.LEVEL.save_current_level(), "Unable to save " + level)
    return dict(map=level, recipe_sha256=manifest["recipe_sha256"], site_sha256=manifest["outputs"]["site.json"],
                changed=changed, swatches=swatches, placed=placed,
                triangles=sum(m.get_num_triangles(0) for m in meshes.values()),
                sections=sum(m.get_num_sections(0) for m in meshes.values()), elapsed_s=time.perf_counter()-start)


if __name__ == "__main__":
    u.log("STREETS_IMPORT_OK " + json.dumps(run()))
