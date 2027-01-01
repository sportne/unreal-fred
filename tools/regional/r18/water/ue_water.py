"""Called by the R18 PythonScript commandlet. No level or actor edits."""

from hashlib import sha256
from pathlib import Path
import sys

import unreal as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
import water_plan as plan

E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
DEST = "/Game/World/Regional/Corridors"
TAG = "R18Water"


def props(obj, **kw):
    for key, value in kw.items():
        obj.set_editor_property(key, value)
    return obj


def package(obj):
    return obj.get_path_name().split(".")[0]


def owned(path, cls, apply):
    assert path.startswith(DEST + "/")
    f = plan.ROOT / "Content" / (path[6:] + ".uasset")
    assert f.resolve() == f
    if not f.is_file():
        assert apply and not E.does_asset_exist(path)
        return None
    assert not apply or f.stat().st_nlink == 1
    obj = u.load_asset(path)
    assert isinstance(obj, cls) and package(obj) == path and E.get_metadata_tag(obj, TAG), path
    return obj


def save(obj, version):
    E.set_metadata_tag(obj, TAG, version)
    assert E.save_loaded_asset(obj, False), package(obj)


def texture(name, apply):
    src = plan.source(name)
    assert src.resolve() == src
    version = sha256(src.read_bytes()).hexdigest()
    path = DEST + "/" + src.stem
    tex = owned(path, u.Texture2D, apply)
    settings = dict(
        address_x=u.TextureAddress.TA_CLAMP,
        address_y=u.TextureAddress.TA_CLAMP,
        srgb=False,
        compression_no_alpha=name == "Ledges",
        compression_settings=u.TextureCompressionSettings.TC_BC7,
        virtual_texture_streaming=False,
        never_stream=True,
        mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
    )
    if not tex or E.get_metadata_tag(tex, TAG) != version:
        assert apply
        task = props(
            u.AssetImportTask(),
            filename=str(src),
            destination_path=DEST,
            automated=True,
            replace_existing=bool(tex),
            save=False,
            factory=u.TextureFactory(),
        )
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        (tex,) = task.get_objects()
        assert isinstance(tex, u.Texture2D) and package(tex) == path
        save(props(tex, **settings), version)
    assert E.get_metadata_tag(tex, TAG) == version
    for k, v in settings.items():
        assert tex.get_editor_property(k) == v, (name, k)
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == plan.SIZES[name], path
    return tex


def material(name, images, mpc, apply, review):
    canal = name == "Canal"
    path = DEST + "/M_R18_" + name
    mat = owned(path, u.Material, apply)
    code = plan.code(canal, review)
    version = sha256(("R18.1" + "".join(code.values())).encode()).hexdigest()
    edit = not mat or E.get_metadata_tag(mat, TAG) != version
    if edit:
        assert apply
        if mat:
            M.delete_all_material_expressions(mat)
        else:
            mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
                path.split("/")[-1], DEST, u.Material, u.MaterialFactoryNew()
            )
        assert isinstance(mat, u.Material) and package(mat) == path
        props(mat, two_sided=True, tangent_space_normal=False)

    def node(kind, x, y, **settings):
        return props(
            M.create_material_expression(mat, getattr(u, "MaterialExpression" + kind), x, y), **settings
        )

    def custom(key, x, y, **inputs):
        expr = node(
            "Custom",
            x,
            y,
            code=code[key],
            description=TAG + key,
            output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
            inputs=[props(u.CustomInput(), input_name=k) for k in inputs],
        )
        for k, v in inputs.items():
            assert M.connect_material_expressions(v, "", expr, k), k
        return expr

    fields = {"Grain": "Ripples", "Shore": "Shore", "Field": name + "Flow"}
    if not canal:
        fields["Ledges"] = "Ledges"
    if edit:
        tex = {
            key: node(
                "TextureObject",
                -1880,
                280 + i * 320,
                texture=images[value],
                sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
            )
            for i, (key, value) in enumerate(fields.items())
        }
        place = node("WorldPosition", -1880, 20)
        solar = node("CollectionParameter", -1360, -800, collection=mpc, parameter_name="Solar")
        coverage = node("CollectionParameter", -1360, -560, collection=mpc, parameter_name="Coverage")
        local = custom("Flow", -1350, 880, Place=place, Field=tex["Field"])
        waves = custom(
            "Waves", -950, 500, Place=place, Local=local, Grain=tex["Grain"], Clock=node("Time", -1380, 120)
        )
        base = custom(
            "Water",
            -470,
            120,
            Place=place,
            Local=local,
            Waves=waves,
            Eye=node("CameraVectorWS", -930, -160),
            Solar=solar,
            Coverage=coverage,
            **{k: v for k, v in tex.items() if k != "Grain"},
        )
        fill = custom("Fill", -470, -770, Solar=solar, Side=node("TwoSidedSign", -1360, -1050))
        assert M.connect_material_property(base, "", MP.MP_BASE_COLOR)
        assert M.connect_material_property(waves, "", MP.MP_NORMAL)
        assert M.connect_material_property(fill, "", MP.MP_EMISSIVE_COLOR)
        assert M.connect_material_property(node("Constant", -480, -360, r=0.37), "", MP.MP_ROUGHNESS)
        errors = M.recompile_material(mat)
        assert not errors, errors

    def verify(expr, key, pins):
        assert expr.get_editor_property("description") == TAG + key
        assert expr.get_editor_property("code").replace("\r\n", "\n") == code[key]
        names = [str(i.get_editor_property("input_name")) for i in expr.get_editor_property("inputs")]
        links = dict(zip(names, M.get_inputs_for_material_expression(mat, expr), strict=True))
        assert links.keys() == set(pins.split()) and all(links.values()), (key, links)
        for k, v in links.items():
            if k in fields:
                assert v.get_editor_property("texture") == images[fields[k]], k
            if k in ("Solar", "Coverage"):
                assert v.get_editor_property("collection") == mpc
                assert str(v.get_editor_property("parameter_name")) == k
        return links

    assert mat.get_editor_property("two_sided") and not mat.get_editor_property("tangent_space_normal")
    assert mat.get_editor_property("blend_mode") == u.BlendMode.BLEND_OPAQUE
    get = M.get_material_property_input_node
    assert abs(get(mat, MP.MP_ROUGHNESS).get_editor_property("r") - 0.37) < 0.001
    water = verify(
        get(mat, MP.MP_BASE_COLOR),
        "Water",
        "Place Local Waves Eye Solar Coverage Shore Field" + ("" if canal else " Ledges"),
    )
    assert isinstance(water["Eye"], u.MaterialExpressionCameraVectorWS)
    assert water["Waves"] == get(mat, MP.MP_NORMAL)
    waves = verify(water["Waves"], "Waves", "Place Local Grain Clock")
    assert waves["Local"] == water["Local"] and isinstance(waves["Clock"], u.MaterialExpressionTime)
    local = verify(water["Local"], "Flow", "Place Field")
    assert local["Place"] == waves["Place"] == water["Place"]
    assert isinstance(local["Place"], u.MaterialExpressionWorldPosition)
    fill = verify(get(mat, MP.MP_EMISSIVE_COLOR), "Fill", "Solar Side")
    assert isinstance(fill["Side"], u.MaterialExpressionTwoSidedSign)
    if edit:
        save(mat, version)
    return mat


def publish(apply: bool, review: bool = False):
    """Create or check three textures and two opaque materials. Return new paths."""
    assert __debug__ and isinstance(apply, bool) and isinstance(review, bool)
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == plan.ROOT
    mpc = u.load_asset("/Game/MarketSquare/Sky/MPC_MS_Sky")
    assert isinstance(mpc, u.MaterialParameterCollection)
    images = {k: u.load_asset("/Game/World/Regional/StreetFinish/T_R16_" + k) for k in ("Shore", "Ripples")}
    assert all(isinstance(t, u.Texture2D) and not t.srgb for t in images.values())
    images.update({k: texture(k, apply) for k in plan.SIZES})
    assets = [images[k] for k in plan.SIZES]
    assets.extend(material(k, images, mpc, apply, review) for k in ("River", "Canal"))
    return [package(a) for a in assets]
