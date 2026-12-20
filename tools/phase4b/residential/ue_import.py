"""UE Python commandlet for a revision of the isolated residential pilot.

Launch via ue_review.py. Runs without an editor viewport. This creates new
packages only. A second process loads and checks the finished assembly.
"""

import hashlib
import json
import os
from pathlib import Path
import re
from collections import defaultdict

import unreal as u

ROOT = Path(__file__).resolve().parents[3]
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
REV = os.environ["RESIDENTIAL_REV"]
assert re.fullmatch("R_[a-f0-9]{16}", REV)
VERIFY = {"verify": True, "build": False}[os.environ["RESIDENTIAL_TASK"]]
BASE = "/Game/Review/ResidentialPilot/" + REV
MAP = BASE + "/L_Residential"
OUT = ROOT / "Saved/residential/ue" / REV
PANELS = {"wall_unit", "gable"}
E = u.EditorAssetLibrary
A = u.get_editor_subsystem(u.EditorActorSubsystem)
L = u.get_editor_subsystem(u.LevelEditorSubsystem)
S = u.get_engine_subsystem(u.SubobjectDataSubsystem)
B = u.SubobjectDataBlueprintFunctionLibrary
V = u.Vector
R = u.Rotator
M = u.MaterialEditingLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()


def spawn(cls, key, loc=V(), rot=R()):
    a = A.spawn_actor_from_class(cls, loc, rot)
    assert a, key
    a.set_actor_label(key)
    a.set_editor_property("tags", [u.Name("Residential")])
    return a


def start():
    if VERIFY:
        assert L.load_level(MAP)
        return
    assert not E.does_asset_exist(MAP) and L.new_level(MAP, False)
    spawn(u.PlayerStart, "Start", V(-180, 1420, 165), R(yaw=-64, pitch=0.85))
    sun = spawn(u.DirectionalLight, "Sun", V(0, 0, 2100), R(yaw=-129, pitch=-37)).light_component
    sun.set_mobility(u.ComponentMobility.MOVABLE)
    sun.set_intensity(6.6)
    sun.set_atmosphere_sun_light(True)
    sun.set_editor_property("use_temperature", True)
    sun.set_editor_property("temperature", 5400.0)
    sun.set_editor_property("dynamic_shadow_distance_movable_light", 23000.0)
    sun.set_editor_property("dynamic_shadow_cascades", 4)
    spawn(u.SkyAtmosphere, "Day")
    fog = spawn(u.ExponentialHeightFog, "Mist")
    fog.get_component_by_class(u.ExponentialHeightFogComponent).set_editor_property("fog_density", 0.008)
    sky = spawn(u.SkyLight, "Light", V(0, 0, 2200)).light_component
    sky.set_mobility(u.ComponentMobility.MOVABLE)
    sky.set_editor_property("source_type", u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    sky.set_editor_property("cubemap", u.load_asset("/Engine/EngineResources/GrayLightTextureCube"))
    sky.set_intensity(1.23)
    sky.set_light_color(u.LinearColor(0.78, 0.87, 1, 1))
    sky.recapture_sky()
    post = spawn(u.PostProcessVolume, "Exposure")
    settings = post.get_editor_property("settings")
    for k, v in dict(
        auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
        auto_exposure_apply_physical_camera_exposure=False,
        auto_exposure_bias=0.35,
        motion_blur_amount=0.0,
        ambient_occlusion_intensity=1.25,
        bloom_intensity=0.15,
    ).items():
        settings.set_editor_property("override_" + k, True)
        settings.set_editor_property(k, v)
    post.set_editor_property("settings", settings)
    post.set_editor_property("unbound", True)


def place(key, sm, transforms, overrides, uv=None):
    if len(transforms) == 1 and not uv:
        t = transforms[0]
        a = spawn(u.StaticMeshActor, key, t.translation, t.rotation.rotator())
        a.set_actor_scale3d(t.scale3d)
        c = a.static_mesh_component
        c.set_static_mesh(sm)
    else:
        a = spawn(u.Actor, key)
        handle = S.k2_gather_subobject_data_for_instance(a)[0]
        h, err = S.add_new_subobject(
            u.AddNewSubobjectParams(parent_handle=handle, new_class=u.InstancedStaticMeshComponent)
        )
        assert not str(err), str(err)
        c = B.get_associated_object(B.get_data(h))
        assert isinstance(c, u.InstancedStaticMeshComponent)
        c.set_static_mesh(sm)
        if uv:
            c.set_editor_property("num_custom_data_floats", 4)
        c.add_instances(transforms, True, True, False)
        if uv:
            c.set_editor_property("per_instance_sm_custom_data", uv)
        assert c.get_instance_count() == len(transforms)
    for i, m in overrides.items():
        c.set_material(i, m)
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("ld_max_draw_distance", 16000.0)
    a.set_actor_enable_collision(False)
    return a


def tf(x, y, z, s=(1, 1, 1), yaw=0):
    return u.Transform(location=V(x, y, z), rotation=R(yaw=yaw), scale=V(*s))


def save(a):
    assert a.get_path_name().startswith(BASE + "/")
    assert E.save_loaded_asset(a, False)
    return a


def fetch(name):
    assert re.fullmatch(r"\w+", name) and name.isascii()
    path = BASE + "/" + name
    return u.load_asset(path) if E.does_asset_exist(path) else None


textures = {}


def tex(name, normal):
    if name in textures:
        return textures[name]
    src = ROOT / name
    sig = hashlib.sha256(name.encode() + src.read_bytes()).hexdigest()
    img = fetch(src.stem)
    if VERIFY:
        assert img and E.get_metadata_tag(img, "KitSource") == sig, name
    else:
        assert not img
        task = u.AssetImportTask()
        for key, v in dict(
            filename=str(src), destination_path=BASE, automated=True, replace_existing=False, save=False
        ).items():
            task.set_editor_property(key, v)
        TOOLS.import_asset_tasks([task])
        (img,) = task.get_objects()
        assert img == fetch(src.stem)
        img.set_editor_property(
            "compression_settings",
            (
                u.TextureCompressionSettings.TC_NORMALMAP
                if normal
                else u.TextureCompressionSettings.TC_DEFAULT
            ),
        )
        img.set_editor_property("srgb", not normal)
        img.set_editor_property("never_stream", True)
        E.set_metadata_tag(img, "KitSource", sig)
        save(img)
    textures[name] = img
    return img


def master(t, n, grade=False, panel=False):
    name = "M_Relief" if n else "M_ColorTexture" if t else "M_Color"
    if grade:
        name = "M_Ground"
    if panel:
        name = "M_Panel"
    mat = fetch(name)
    if VERIFY:
        assert mat, name
    if mat:
        return mat
    mat = TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())

    def node(cls, y, **values):
        e = M.create_material_expression(mat, cls, -500, y)
        for k, v in values.items():
            e.set_editor_property(k, v)
        return e

    mat.set_editor_property("used_with_instanced_static_meshes", True)
    st, mp = u.MaterialSamplerType, u.MaterialProperty
    if t:
        c = node(
            u.MaterialExpressionTextureSampleParameter2D,
            -300,
            parameter_name="Image",
            texture=t,
            sampler_type=st.SAMPLERTYPE_COLOR,
        )
    else:
        c = node(
            u.MaterialExpressionVectorParameter,
            -300,
            parameter_name="Pigment",
            default_value=u.LinearColor(0.4, 0.4, 0.4, 1),
        )
    if grade:
        tint = node(
            u.MaterialExpressionVectorParameter,
            -520,
            parameter_name="Tint",
            default_value=u.LinearColor(1, 1, 1, 1),
        )
        combine = M.create_material_expression(mat, u.MaterialExpressionMultiply, -182, -158)
        assert M.connect_material_expressions(c, "RGB", combine, "A")
        assert M.connect_material_expressions(tint, "", combine, "B")
        assert M.connect_material_property(combine, "", mp.MP_BASE_COLOR)
    else:
        assert M.connect_material_property(c, "RGB" if t else "", mp.MP_BASE_COLOR)
    r = node(u.MaterialExpressionScalarParameter, 90, parameter_name="Rough", default_value=0.7)
    assert M.connect_material_property(r, "", mp.MP_ROUGHNESS)
    if n:
        nn = node(
            u.MaterialExpressionTextureSampleParameter2D,
            280,
            parameter_name="Normal",
            texture=n,
            sampler_type=st.SAMPLERTYPE_NORMAL,
        )
        assert M.connect_material_property(nn, "RGB", mp.MP_NORMAL)
    if panel:

        def expr(cls, x, y, **kwargs):
            e = M.create_material_expression(mat, getattr(u, "MaterialExpression" + cls), x, y)
            for k, v in kwargs.items():
                e.set_editor_property(k, v)
            return e

        def op(cls, x, y, a, b):
            e = expr(cls, x, y)
            assert M.connect_material_expressions(a, "", e, "A")
            assert M.connect_material_expressions(b, "", e, "B")
            return e

        uv = expr("TextureCoordinate", -1600, -450)
        props = [
            expr(
                "PerInstanceCustomData",
                -2050,
                -200 + 150 * i,
                data_index=i,
                const_default_value=float(i < 2),
            )
            for i in range(4)
        ]
        scale = op("AppendVector", -1700, -170, *props[:2])
        offset = op("AppendVector", -1700, 170, *props[2:])
        size = op("Multiply", -1410, -320, scale, uv)
        shift = op("Add", -1200, -250, size, offset)
        inter = expr("VertexInterpolator", -950, -200)
        assert M.connect_material_expressions(shift, "", inter, "")
        for sample in (c, nn):
            assert M.connect_material_expressions(inter, "", sample, "UVs")
    return save(mat)


def finish(k, d):
    name = "MI_" + k
    mi = fetch(name)
    t = tex(d["texture"], False) if d.get("texture") else None
    n = tex(d["normal"], True) if d.get("normal") else None
    tones = {
        "GradeLawn": (0.19, 0.245, 0.125),
        "GradeRoad": (0.125, 0.15, 0.175),
        "GradeWalk": (0.52, 0.52, 0.49),
        "GradeCurb": (0.42, 0.42, 0.42),
    }
    mat = master(t, n, k in tones, k.startswith("d_"))
    if VERIFY:
        assert mi and mi.get_editor_property("parent") == mat, k
        for label, texture in (("Image", t), ("Normal", n)):
            if texture:
                assert M.get_material_instance_texture_parameter_value(mi, label) == texture, k
        return mi
    assert not mi
    mi = TOOLS.create_asset(
        name, BASE, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()
    )
    M.set_material_instance_parent(mi, mat)
    if k in tones:
        assert M.set_material_instance_vector_parameter_value(mi, "Tint", u.LinearColor(*tones[k], 1.0))
    if t:
        assert M.set_material_instance_texture_parameter_value(mi, "Image", t)
    else:

        def linear(c):
            return ((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 3294.6

        color = u.LinearColor(*map(linear, d["color"]), 1.0)
        assert M.set_material_instance_vector_parameter_value(mi, "Pigment", color)
    if n:
        assert M.set_material_instance_texture_parameter_value(mi, "Normal", n)
    assert M.set_material_instance_scalar_parameter_value(mi, "Rough", float(d.get("rough", 0.7)))
    return save(mi)


def mesh(key, tris, mats, slots):
    name = "SM_" + key
    sm = fetch(name)
    sig = hashlib.sha256(json.dumps(tris, separators=(",", ":")).encode()).hexdigest()
    if VERIFY:
        assert sm and E.get_metadata_tag(sm, "KitSig") == sig, key
    else:
        assert not sm
        # Preserve authored UVs, including the panel UVs before instance scale and offset.
        vs = [p[i : i + 5] for p in tris for i in (1, 6, 11)]
        b = u.GeometryScriptSimpleMeshBuffers()
        b.vertices = [V(x * 100, -y * 100, z * 100) for x, y, z, _, _ in vs]
        b.uv0 = [u.Vector2D(s, 1 - t) for _, _, _, s, t in vs]
        b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(vs), 3)]
        dyn = u.DynamicMesh()
        dyn.append_buffers_to_mesh(b)
        assert dyn.get_triangle_count() == len(tris)
        dyn.enable_material_i_ds()
        idx = [slots.index(p[0]) for p in tris]
        if hasattr(dyn, "set_all_triangle_material_i_ds"):
            dyn.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(idx))
        else:
            for i, m in enumerate(idx):
                if m:
                    assert dyn.set_triangle_material_id(i, m, True)[1]
        dyn.set_per_face_normals()

        opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        opts.enable_collision = False
        sm, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
            dyn, BASE + "/" + name, opts
        )
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        static_mats = []
        for item in slots:
            m = u.StaticMaterial()
            m.set_editor_property("material_interface", mats[item])
            m.set_editor_property("material_slot_name", u.Name(item))
            static_mats.append(m)
        sm.set_editor_property("static_materials", static_mats)
        E.set_metadata_tag(sm, "KitSig", sig)
        save(sm)
    assert sm.get_num_triangles(0) == len(tris), key
    assert sm.get_num_sections(0) == len(slots), key
    assert all(sm.get_material(i) == mats[k] for i, k in enumerate(slots)), key
    return sm


def scenery(data):
    for name, src in dict(
        GradeLawn="3L/Surfaces/T_Turf",
        GradeWalk="3M4/Surfaces/T_Slab",
        GradeCurb="3M/Surfaces/T_Curb",
        GradeRoad="3M/Surfaces/T_Asphalt",
    ).items():
        data["materials"][name] = {
            "texture": "Art/MarketSquare/" + src + "_C.png",
            "normal": "Art/MarketSquare/" + src + "_N.png",
            "rough": 0.91,
        }
    tri = []

    def quad(m, t, *p):
        for face in [(0, 1, 2), (0, 2, 3)]:
            row = [m]
            for i in face:
                x, y, z = p[i]
                row += [x, y, z, x / t, (y + z) / t]
            tri.append(row)

    def plane(m, t, y0, y1, z):
        quad(m, t, (-100, y0, z), (100, y0, z), (100, y1, z), (-100, y1, z))

    # Flat, estimated test grade for 311 Germania only. The two porch pads and
    # a 1.42 m approach to the recessed porch replace strips of lawn at grade.
    if {p["site"] for p in data["scenes"][0]["placements"]} == {"VGIN:2321969"}:
        for y0, y1, paving in [
            (0.28, 1.80, [(-0.08, 8.08), (12.40, 13.82)]),
            (1.80, 3.11, [(12.40, 13.82)]),
            (3.11, 6.51, [(11.72, 16.75)]),
        ]:
            x0 = -100
            for left, right in paving:
                quad("GradeLawn", 3, (x0, y0, 0), (left, y0, 0), (left, y1, 0), (x0, y1, 0))
                quad("GradeWalk", 2.5, (left, y0, 0), (right, y0, 0), (right, y1, 0), (left, y1, 0))
                x0 = right
            quad("GradeLawn", 3, (x0, y0, 0), (100, y0, 0), (100, y1, 0), (x0, y1, 0))
        plane("GradeLawn", 3.0, 6.51, 100, 0.0)
    else:
        plane("GradeLawn", 3.0, 0.28, 100, 0.0)
    plane("GradeWalk", 2.5, -3.0, 0.28, 0.0)
    plane("GradeCurb", 1.8, -3.2, -3.0, 0.0)
    quad("GradeCurb", 1.8, (-100, -3.2, -0.15), (100, -3.2, -0.15), (100, -3.2, 0), (-100, -3.2, 0))
    plane("GradeRoad", 3.2, -200, -3.2, -0.149)
    data["meshes"]["Grade"] = {"tri": tri}


def assembly():
    raw = (Path(os.environ["RESIDENTIAL_GEO"]) / "transfer.json").read_bytes()
    data = json.loads(raw)
    (scene,) = data["scenes"]
    assert scene["id"] in {"residential_D", "residential_B"}
    parts = scene["placements"]
    assert parts and len({p["id"] for p in parts}) == len(parts)
    scenery(data)
    triangles = {k: data["meshes"][k]["tri"] for k in {p["mesh"] for p in parts} | {"Grade"}}
    slots = {k: sorted({r[0] for r in rows}) for k, rows in triangles.items()}
    groups = defaultdict(list)
    for p in parts:
        key = p["mesh"]
        overrides = p.get("overrides", {})
        assert set(overrides) <= set(slots[key]), p
        finishes = tuple(overrides.get(k, k) for k in slots[key])
        panel = key in PANELS
        assert ("wall_uv" in p) == panel, p
        assert all(k.startswith("d_") == panel for k in finishes), p
        groups[key, finishes].append(p)
    used = {k for names in slots.values() for k in names} | {k for _, names in groups for k in names}
    materials = {k: finish(k, data["materials"][k]) for k in sorted(used)}
    meshes = {k: mesh(k, triangles[k], materials, slots[k]) for k in sorted(slots)}
    start()
    report = dict(
        map=MAP,
        scene=scene["id"],
        transfer=hashlib.sha256(raw).hexdigest(),
        groups={},
        placements=len(parts),
        triangles=0,
        sections=0,
    )
    if VERIFY:
        existing = [a for a in A.get_all_level_actors() if a.actor_has_tag("Residential")]
        actors = {a.get_actor_label(): a for a in existing}
        assert len(existing) == len(actors) == len(groups) + 7
        assert actors["Ground"].static_mesh_component.static_mesh == meshes["Grade"]
    else:
        place("Ground", meshes["Grade"], [tf(0, 0, 0)], {})
    for index, ((key, finishes), items) in enumerate(sorted(groups.items())):
        label = f"Part_{index}_{key}"
        transforms = []
        uv = []
        for p in items:
            x, y, z = p.get("loc", [0, 0, 0])
            transforms.append(tf(100 * x, -100 * y, 100 * z, p.get("scale", [1] * 3), -p.get("yaw", 0)))
            if key in PANELS:
                # V runs down in Unreal. Convert the Blender origin and scale together.
                du, dv, s, t = p["wall_uv"]
                uv.extend([du, dv, s, 1 - t - dv])
        overrides = {j: materials[k] for j, k in enumerate(finishes) if k != slots[key][j]}
        actor = actors[label] if VERIFY else place(label, meshes[key], transforms, overrides, uv)
        (c,) = actor.get_components_by_class(u.StaticMeshComponent)
        assert c.static_mesh == meshes[key] and c.is_visible()
        assert all(c.get_material(j) == materials[k] for j, k in enumerate(finishes))
        many = bool(uv) or len(items) > 1
        if many:
            assert c.get_instance_count() == len(items)
        if uv:
            live_uv = c.get_editor_property("per_instance_sm_custom_data")
            assert c.get_editor_property("num_custom_data_floats") == 4
            assert len(live_uv) == len(uv) and all(abs(a - b) < 0.0001 for a, b in zip(live_uv, uv))
        for j, t in enumerate(transforms):
            live = c.get_instance_transform(j, True) if many else actor.get_actor_transform()
            assert (t.translation - live.translation).length() < 0.05, label
            assert (t.scale3d - live.scale3d).length() < 0.0001, label
            assert t.rotation.rotator().is_near_equal(live.rotation.rotator(), 0.01), label
        report["triangles"] += len(items) * c.static_mesh.get_num_triangles(0)
        report["sections"] += c.static_mesh.get_num_sections(0)
        report["groups"][label] = dict(
            mesh=key, finishes=finishes, instanced=many, ids=[p["id"] for p in items], uv_floats=len(uv)
        )
    if not VERIFY:
        A.select_nothing()
        assert L.save_current_level()
    (OUT / ("reload.json" if VERIFY else "build.json")).write_text(json.dumps(report, indent=2))


assembly()
