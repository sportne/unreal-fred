"""Build the exterior template from the current complete building transfer.

Generate both transfers with tools/phase3l/build.py and site_detail.py.
Save editor work, stop Play and run this file in Unreal. The 3L benchmark and
earlier levels remain read-only. Keep the 3L.1 site's sidewalk collision.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import time

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Saved/phase3m1/detail/block.json"
SITE = ROOT / "Saved/phase3l1/site/site.json"
SURFACES = ROOT / "Art/MarketSquare/3L/Surfaces"
FINISHES = {"Wood", "Panel", "Stone", "Canvas", "Turf"}
GREY = ROOT / "Saved/phase3l/grey/block.json"
TEMPLATE = "/Game/MarketSquare/Block/L_MarketSquare_3K"
BASE = "/Game/MarketSquare/Exteriors_3L1"
MAP = BASE + "/L_MarketSquare_3L1"
TAG = "MS_3L1_Managed"
META = "Exterior3L1_Source"
ASSETS = u.EditorAssetLibrary
MEL = u.MaterialEditingLibrary
spec = importlib.util.spec_from_file_location("exterior", ROOT / "tools/unreal/import_3b.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
model = builder.script("import_3a")
builder.BASE = model.BASE = BASE
model.TAG = META
ALIASES = {
    "SiteGround": "/Game/MarketSquare/Greybox/MI_ground",
    "SiteSidewalk": "/Game/MarketSquare/Greybox/MI_sidewalk",
    "SiteBrick": "/Game/MarketSquare/Detail/M_MS_Brick",
    "BrickField": builder.MASONRY + "/M_BrickField",
    "SlateField": "/Game/Fredericksburg/Buildings/OldTownHall/M_OTH_SlateField",
    **{k: model.LIBRARY + "/Materials/MI_" + k for k in ("Glass", "DarkGlass", "LightGlass", "BlueGlass")},
}
CONTEXT = {"SM_MarketContext" + k for k in ("Openings", "Trim", "Iron", "Stack", "Plant")}
KEEP = {"SM_3K_" + k for k in ("E_steps", "C_walk", "C_fence", "C_marker", "C_shrub", "C_umber", "C_clay")}
SITE_UNITS = {"Site_Garden", "Site_Ground", "Site_Sidewalk"}
SITE_HIDE = {"SM_Ground", "SM_Sidewalk"} | (KEEP - {"SM_3K_E_steps", "SM_3K_C_fence"})
UNITS = set("""
    Alley_South George_Service George_Low St_Georges Church_Link Church_Hall Church_Annex Church_West
    Caroline_01 Caroline_02 Caroline_03 Caroline_04 Caroline_05
    William_Corner William_West William_02 William_03 William_04 William_05 William_06
""".split())
# Display shaders use one opaque surface per pane. The swatches describe
# reflected street color, warm display fill, and cool sky light respectively.
DISPLAY = {
    "DisplayGlass": ((.077, .123, .135), (.166, .106, .058), (.093, .168, .258)),
    "DisplayLight": ((.116, .162, .174), (.224, .164, .102), (.174, .254, .343)),
    "DisplayDark":  ((.045, .077, .092), (.105, .063, .037), (.065, .117, .176)),
}


def validate(data, grey, site=False):
    # --only is for offline previews. A subset must never enter a map-wide
    # reconciliation, even if its filename has been changed to block.json.
    allowed = set(grey["wall_overrides"]) | CONTEXT | ({m["name"] for m in grey["meshes"]} - KEEP)
    units = UNITS
    if site:
        allowed, units = SITE_HIDE, SITE_UNITS
        if data.get("disable_collision") != ["SM_Sidewalk"] or data.get("collision") != ["L_Site_Sidewalk"]:
            raise ValueError("Only the sidewalk may replace collision.")
    if (set(data["hide"]) != allowed or {m["name"] for m in data["meshes"]} != {"SM_3L_" + k for k in units}
            or {(i["name"], i["mesh"]) for i in data["instances"]} != {("L_" + k, "SM_3L_" + k) for k in units}):
        raise ValueError("Expected the full 3L exterior transfer. Run tools/phase3l/build.py without --only.")
    def identifiers(names, prefix):
        assert len({n.lower() for n in names}) == len(names) > 0
        assert all(re.fullmatch(prefix + "[a-zA-Z0-9_]+", n) for n in names)
    names = [m["name"] for m in data["meshes"]]
    identifiers(names, "SM_3L_")
    identifiers([i["name"] for i in data["instances"]], "L_")
    identifiers(data["materials"], "")
    assert {i["mesh"] for i in data["instances"]} == set(names)
    for i in data["instances"]:
        scale = i.get("scale", [1, 1, 1])
        assert len(scale) == len(i["position"]) == 3 and all(v > 0 for v in scale)
        assert all(map(math.isfinite, [*i["position"], i.get("yaw", 0), *scale]))
    for k, v in data["materials"].items():
        if isinstance(v, str):
            assert v in ALIASES or v in DISPLAY, k
        elif isinstance(v, list):
            assert len(v) == 5 and all(0 <= a <= 1 for a in v), k
        elif set(v) == {"finish", "tint"}:
            assert v["finish"] in FINISHES and len(v["tint"]) == 5 and all(0 <= a <= 1 for a in v["tint"]), k
        else:
            assert set(v) == {"paint"} and len(v["paint"]) == 3 and all(0 <= a <= 1 for a in v["paint"]), k
    for m in data["meshes"]:
        key = m["name"]
        assert set(m["materials"]) <= data["materials"].keys(), key
        assert len(m["slots"]) == len(m["faces"]) > 0, key
        assert set(m["slots"]) == set(range(len(m["materials"]))), key
        n = len(m["vertices"])
        assert len(m["uv0"]) == n > 0, key
        assert all(len(v) == 3 and all(map(math.isfinite, v)) for v in m["vertices"]), key
        assert all(len(v) == 2 and all(map(math.isfinite, v)) for v in m["uv0"]), key
        if "normals" in m:
            assert len(m["normals"]) == n
            assert all(len(v) == 3 and abs(math.hypot(*v) - 1) < 1e-4 for v in m["normals"]), key
        assert all(len(t) == len(set(t)) == 3 and min(t) >= 0 and max(t) < n for t in m["faces"]), key
        # GeometryScript drops triangles on a third use of an indexed edge.
        directed = {(a, b) for t in m["faces"] for a, b in zip(t, t[1:] + t[:1])}
        if len(directed) != 3 * len(m["faces"]):
            raise ValueError(f"Non-manifold or inconsistent triangle edges on {key}")
    return allowed


def read_only(path, cls):
    obj = ASSETS.load_asset(path)
    assert isinstance(obj, cls) and obj.get_path_name().split(".")[0] == path, path
    return obj


def paint_master(changed):
    """Tint a restrained monochrome version of the bond, preserving mortar relief."""
    name, sig = "M_3L_PaintedBrick", "3b-uv0-painted-a-roughness-dx-v1"
    mat = model.load(name)
    if mat and ASSETS.get_metadata_tag(mat, META) == sig:
        return mat
    if not mat:
        mat = model.TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
    assert not ASSETS.get_metadata_tag(mat, META) or ASSETS.get_metadata_tag(mat, META).startswith("3b-uv0-")
    MEL.delete_all_material_expressions(mat)
    def node(cls, x, y, **values):
        expr = MEL.create_material_expression(mat, cls, x, y)
        for k, v in values.items():
            expr.set_editor_property(k, v)
        return expr
    st, mp = u.MaterialSamplerType, u.MaterialProperty
    color = node(u.MaterialExpressionTextureSample, -1024, -320, sampler_type=st.SAMPLERTYPE_COLOR,
                 texture=read_only(builder.MASONRY + "/T_BrickField_C", u.Texture2D))
    normal = node(u.MaterialExpressionTextureSample, -450, 140, sampler_type=st.SAMPLERTYPE_NORMAL,
                  texture=read_only(builder.MASONRY + "/T_BrickField_N", u.Texture2D))
    tint = node(u.MaterialExpressionVectorParameter, -530, -530, parameter_name="Tint",
                default_value=u.LinearColor(.58, .59, .60, 1))
    contrast = node(u.MaterialExpressionMultiply, -730, -320, const_b=.70)
    base = node(u.MaterialExpressionAdd, -520, -320, const_b=.79)
    paint = node(u.MaterialExpressionMultiply, -265, -320)
    assert MEL.connect_material_expressions(color, "R", contrast, "A")
    assert MEL.connect_material_expressions(contrast, "", base, "A")
    assert MEL.connect_material_expressions(tint, "", paint, "A")
    assert MEL.connect_material_expressions(base, "", paint, "B")
    assert MEL.connect_material_property(paint, "", mp.MP_BASE_COLOR)
    assert MEL.connect_material_property(color, "A", mp.MP_ROUGHNESS)
    assert MEL.connect_material_property(normal, "RGB", mp.MP_NORMAL)
    MEL.recompile_material(mat)
    model.save(mat, sig)
    changed.append(name)
    return mat


def display_graph(mat):
    """A stylized street horizon in reflection space, no textures or translucency."""
    def node(name, x, y, **values):
        expr = MEL.create_material_expression(mat, getattr(u, "MaterialExpression" + name), x, y)
        for k, v in values.items():
            expr.set_editor_property(k, v)
        return expr

    def join(kind, x, y, first, second=None, pin="A", **values):
        expr = node(kind, x, y, **values)
        assert MEL.connect_material_expressions(first, "", expr, pin)
        if second is not None:
            assert MEL.connect_material_expressions(second, "", expr, "B")
        return expr

    def swatch(x, y, i):
        return node("VectorParameter", x, y, parameter_name=("Street", "Window", "Sky")[i],
                    default_value=u.LinearColor(*DISPLAY["DisplayGlass"][i], 1))

    # Broad variations in the skyline move with the viewer across each return.
    ray = node("ReflectionVectorWS", -1900, 0)
    axis = node("Constant3Vector", -1900, 210, constant=u.LinearColor(.84, -1.23, 0, 1))
    angle = join("DotProduct", -1650, 120, ray, axis)
    bend = join("Sine", -1460, 120, angle, pin="Input")
    offset = join("Multiply", -1260, 120, bend, const_b=.024)
    height = join("ComponentMask", -1270, -90, ray, pin="Input", r=False, g=False, b=True, a=False)
    horizon = join("Add", -1060, 10, height, offset)
    sky = join("SmoothStep", -860, 20, horizon, pin="Value", const_min=-.031, const_max=.145)
    lower = join("SmoothStep", -860, 300, horizon, pin="Value", const_min=-.24, const_max=.03)
    fill = join("OneMinus", -665, 300, lower, pin="Input")
    grazing = node("Fresnel", -855, -185, exponent=2.6, base_reflect_fraction=.16)
    sheen = join("Add", -650, 20, sky, grazing)
    bright = join("Multiply", -412, 20, sheen, swatch(-655, -210, 2))
    warm = join("Multiply", -412, 300, fill, swatch(-655, 480, 1))
    radiance = join("Add", -192, 160, bright, warm)
    mp = u.MaterialProperty
    assert MEL.connect_material_property(swatch(-310, -405, 0), "", mp.MP_BASE_COLOR)
    assert MEL.connect_material_property(node("Constant", -305, -180, r=.26), "", mp.MP_ROUGHNESS)
    assert MEL.connect_material_property(radiance, "", mp.MP_EMISSIVE_COLOR)


def display_master(changed):
    name, sig = "M_3L_Display", "display-horizon-v1"
    mat = model.load(name)
    if mat:
        assert ASSETS.get_metadata_tag(mat, META).startswith("display-horizon-")
        if ASSETS.get_metadata_tag(mat, META) == sig:
            return mat
        MEL.delete_all_material_expressions(mat)
    else:
        mat = model.TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
    display_graph(mat)
    MEL.recompile_material(mat)
    model.save(mat, sig)
    changed.append(name)
    return mat


def texture(name, changed):
    source = SURFACES / (name + ".png")
    sig = hashlib.sha256(source.read_bytes()).hexdigest()
    tex = model.load(name)
    if tex:
        assert isinstance(tex, u.Texture2D) and ASSETS.get_metadata_tag(tex, META), name
        if ASSETS.get_metadata_tag(tex, META) == sig:
            return tex
    task = u.AssetImportTask()
    for prop, value in (("filename", str(source)), ("destination_path", BASE),
                        ("automated", True), ("replace_existing", True), ("save", False)):
        task.set_editor_property(prop, value)
    model.TOOLS.import_asset_tasks([task])
    tex, = task.get_objects()
    assert tex == model.load(name) and tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
    normal = name.endswith("_N")
    compression = u.TextureCompressionSettings
    tex.set_editor_property("compression_settings", compression.TC_NORMALMAP if normal else compression.TC_DEFAULT)
    tex.set_editor_property("srgb", not normal)
    tex.set_editor_property("flip_green_channel", False)
    tex.set_editor_property("never_stream", False)
    if not normal:
        tex.set_editor_property("compression_no_alpha", False)
    model.save(tex, sig)
    changed.append(name)
    return tex


def finish_master(pair, changed):
    """One shader for all tiling finishes. Pigment and roughness are linear multipliers."""
    name, sig = "M_3L_Finish", "surface-uv0-tint-rough-dx-v1"
    mat = model.load(name)
    if mat:
        assert ASSETS.get_metadata_tag(mat, META).startswith("surface-")
        if ASSETS.get_metadata_tag(mat, META) == sig:
            return mat
        MEL.delete_all_material_expressions(mat)
    else:
        mat = model.TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
    def node(cls, x, y, **props):
        expr = MEL.create_material_expression(mat, cls, x, y)
        for key, value in props.items():
            expr.set_editor_property(key, value)
        return expr
    st, mp = u.MaterialSamplerType, u.MaterialProperty
    color, normal = pair
    albedo = node(u.MaterialExpressionTextureSampleParameter2D, -895, -380,
                  parameter_name="Field", texture=color, sampler_type=st.SAMPLERTYPE_COLOR)
    relief = node(u.MaterialExpressionTextureSampleParameter2D, -350, 375,
                  parameter_name="Relief", texture=normal, sampler_type=st.SAMPLERTYPE_NORMAL)
    assert MEL.connect_material_property(relief, "RGB", mp.MP_NORMAL)
    metal = node(u.MaterialExpressionScalarParameter, -320, 200, parameter_name="Metal", default_value=0.)
    assert MEL.connect_material_property(metal, "", mp.MP_METALLIC)
    tint = node(u.MaterialExpressionVectorParameter, -927, -630, parameter_name="Tint",
                default_value=u.LinearColor(.45, .43, .41, 1))
    rough = node(u.MaterialExpressionScalarParameter, -895, 18, parameter_name="Rough", default_value=.7)
    for pin, param, prop, y in (("RGB", tint, mp.MP_BASE_COLOR, -410), ("A", rough, mp.MP_ROUGHNESS, -80)):
        scale = node(u.MaterialExpressionMultiply, -605, y, const_b=2.)
        mixed = node(u.MaterialExpressionMultiply, -406, y)
        limited = node(u.MaterialExpressionSaturate, -205, y)
        assert MEL.connect_material_expressions(param, "", scale, "A")
        assert MEL.connect_material_expressions(scale, "", mixed, "A")
        assert MEL.connect_material_expressions(albedo, pin, mixed, "B")
        assert MEL.connect_material_expressions(mixed, "", limited, "Input")
        assert MEL.connect_material_property(limited, "", prop)
    MEL.recompile_material(mat)
    model.save(mat, sig)
    changed.append(name)
    return mat


def palette(materials, changed):
    result = {}
    surface = model.published(model.LIBRARY + "/Materials/M_Surface", u.Material, "surface-v1")
    fields = {v["finish"] for v in materials.values() if isinstance(v, dict) and "finish" in v}
    textures = {k: [texture("T_" + k + suffix, changed) for suffix in ("_C", "_N")] for k in sorted(fields)}
    finish = finish_master(textures[min(fields)], changed) if fields else None
    brick = paint_master(changed) if any(isinstance(v, dict) and "paint" in v for v in materials.values()) else None
    display = display_master(changed) if any(isinstance(v, str) and v in DISPLAY for v in materials.values()) else None
    for key, value in materials.items():
        if isinstance(value, str) and value in ALIASES:
            result[key] = read_only(ALIASES[value], u.MaterialInterface)
            continue
        painted = isinstance(value, dict) and "paint" in value
        values, parent = (value["paint"], brick) if painted else (value, surface)
        if isinstance(value, dict) and "finish" in value:
            values, parent = value["tint"], finish
        if isinstance(value, str):
            values, parent = DISPLAY[value], display
        name, sig = "MI_3L_" + key, model.digest(values if parent == display else value)
        mat = model.load(name)
        if mat:
            assert ASSETS.get_metadata_tag(mat, META), name
        else:
            mat = model.TOOLS.create_asset(name, BASE, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
        if ASSETS.get_metadata_tag(mat, META) != sig:
            MEL.set_material_instance_parent(mat, parent)
            if parent == display:
                for parameter, rgb in zip(("Street", "Window", "Sky"), values):
                    assert MEL.set_material_instance_vector_parameter_value(mat, parameter, u.LinearColor(*rgb, 1))
            else:
                assert MEL.set_material_instance_vector_parameter_value(mat, "Tint", u.LinearColor(*values[:3], 1))
            if parent == finish:
                for parameter, tex in zip(("Field", "Relief"), textures[value["finish"]]):
                    assert MEL.set_material_instance_texture_parameter_value(mat, parameter, tex)
            if parent in (surface, finish):
                assert MEL.set_material_instance_scalar_parameter_value(mat, "Rough", values[3])
                assert MEL.set_material_instance_scalar_parameter_value(mat, "Metal", values[4])
            MEL.update_material_instance(mat)
            model.save(mat, sig)
            changed.append(name)
        assert mat.get_editor_property("parent") == parent
        result[key] = mat
    return result


def place(row, asset, actor):
    east, north, elevation = row["position"]
    pos = model.local(east, north, elevation - 10)
    rot = u.Rotator(yaw=-row.get("yaw", 0))
    scale = u.Vector(*row.get("scale", [1, 1, 1]))
    changed = not actor
    if not actor:
        actor = model.ACTORS.spawn_actor_from_class(u.StaticMeshActor, pos, rot)
        actor.set_actor_label(row["name"])
        actor.set_editor_property("tags", [u.Name(TAG)])
        actor.set_folder_path("3L1/" + row["name"].split("_")[1])
    part = actor.static_mesh_component
    if (actor.get_actor_location() - pos).length() > .01 or not actor.get_actor_rotation().is_near_equal(rot, .001):
        actor.set_actor_location_and_rotation(pos, rot, False, True)
        changed = True
    if (actor.get_actor_scale3d() - scale).length() > .00001:
        actor.set_actor_scale3d(scale)
        changed = True
    if part.static_mesh != asset:
        part.set_static_mesh(asset)
        changed = True
    solid = row["name"] == "L_Site_Sidewalk"
    profile = "BlockAll" if solid else "NoCollision"
    if changed or actor.get_actor_enable_collision() != solid or str(part.get_collision_profile_name()) != profile:
        part.set_collision_profile_name(profile)
        actor.set_actor_enable_collision(solid)
        changed = True
    assert part.is_visible() and part.get_editor_property("cast_shadow") and not part.get_editor_property("hidden_in_game")
    assert (part.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION) == solid
    assert list(part.get_materials()) == [asset.get_material(k) for k in range(asset.get_num_sections(0))]
    return changed


def run(source=SOURCE, site_source=SITE):
    start = time.perf_counter()
    io = u.EditorLoadingAndSavingUtils
    if model.EDITOR.get_game_world() or io.get_dirty_map_packages() or io.get_dirty_content_packages():
        raise RuntimeError("Save your work and stop Play before updating the block.")
    payload = Path(source).read_bytes()
    data = json.loads(payload)
    grey = json.loads(GREY.read_bytes())
    eligible = validate(data, grey)
    site_payload = Path(site_source).read_bytes()
    site = json.loads(site_payload)
    eligible |= validate(site, grey, site=True)
    for key in ("meshes", "instances", "hide"):
        data[key].extend(site[key])
    for key, value in site["materials"].items():
        if data["materials"].setdefault(key, value) != value:
            raise ValueError("Conflicting shared finish " + key)
    if len({k.lower() for k in data["materials"]}) != len(data["materials"]):
        raise ValueError("Material names must be unique ignoring case.")
    for field in FINISHES:
        for suffix in ("_C.png", "_N.png"):
            assert (SURFACES / ("T_" + field + suffix)).is_file()
    hide = set(data["hide"])
    labels = {i["name"] for i in data["instances"]}
    if not ASSETS.does_asset_exist(MAP):
        assert model.LEVEL.new_level_from_template(MAP, TEMPLATE)
    elif model.EDITOR.get_editor_world().get_path_name().split(".")[0] != MAP:
        assert model.LEVEL.load_level(MAP, u.LevelEditorUnsavedChangesPolicy.FAIL)
    assert model.EDITOR.get_editor_world().get_path_name().split(".")[0] == MAP
    managed, proxies = {}, {}
    for a in model.ACTORS.get_all_level_actors():
        key = a.get_actor_label()
        if a.actor_has_tag(TAG):
            assert key.startswith("L_") and key not in managed and isinstance(a, u.StaticMeshActor), key
            managed[key] = a
        else:
            assert key not in labels, key
            if key in eligible:
                assert key not in proxies and isinstance(a, u.StaticMeshActor), key
                proxies[key] = a.static_mesh_component
                assert proxies[key].static_mesh.get_name() == key
    assert proxies.keys() == eligible, eligible - proxies.keys()
    builder.WALLS = {m["name"] for m in data["meshes"]}
    for name in builder.WALLS:
        mesh = model.load(name)
        if mesh:
            assert isinstance(mesh, u.StaticMesh) and ASSETS.get_metadata_tag(mesh, META), name
    changed, swatches, toggled, meshes = [], [], [], {}
    colors = palette(data["materials"], swatches)
    for m in data["meshes"]:
        # Include the resolved bindings so an alias change triggers a rebuild.
        record = dict(m, bindings=[colors[k].get_path_name() for k in m["materials"]])
        name = record["name"]
        meshes[name], updated = builder.wall(model, record, colors)
        if updated:
            changed.append(name)
    for name, part in proxies.items():
        visible = name not in hide
        if (part.is_visible() != visible or part.get_editor_property("hidden_in_game") == visible
                or part.get_editor_property("cast_shadow") != visible):
            collision = part.get_collision_enabled()
            part.modify()
            part.set_visibility(visible, True)
            part.set_hidden_in_game(not visible, True)
            part.set_cast_shadow(visible)
            assert part.get_collision_enabled() == collision
            toggled.append(name)
        if name == "SM_Sidewalk" and part.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION:
            actor = part.get_owner()
            part.modify()
            actor.modify()
            part.set_collision_profile_name("NoCollision")
            actor.set_actor_enable_collision(False)
    placed = [i["name"] for i in data["instances"] if place(i, meshes[i["mesh"]], managed.get(i["name"]))]
    retired = sorted(managed.keys() - labels)
    for key in retired:
        assert model.ACTORS.destroy_actor(managed[key])
    if io.get_dirty_map_packages() or placed or retired or toggled:
        model.ACTORS.select_nothing()
        assert model.LEVEL.save_current_level()
    return dict(map=MAP, source_sha256=hashlib.sha256(payload).hexdigest(), changed=changed,
                site_sha256=hashlib.sha256(site_payload).hexdigest(),
                swatches=swatches, placed=placed, retired=retired, toggled=toggled, hidden=len(hide),
                actors=len(labels), meshes=len(meshes), materials=len(colors),
                triangles=sum(meshes[i["mesh"]].get_num_triangles(0) for i in data["instances"]),
                sections=sum(meshes[i["mesh"]].get_num_sections(0) for i in data["instances"]),
                elapsed_s=time.perf_counter()-start)


if __name__ == "__main__":
    u.log("MS_3L_IMPORT_OK " + json.dumps(run()))
