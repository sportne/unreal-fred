"""Install or verify the R16 window and lamp materials. No levels are loaded."""

import json
import os
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import light_plan as p
from light_pins import PRE, digest, file
from light_stock import STOCK

E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
MODE = os.environ["FRED_R16_LIGHT_MODE"]
APPLY = MODE == "apply"
TAG = "R16Lighting"
BASE = {**PRE, **STOCK}
EMIT = MP.MP_EMISSIVE_COLOR
SOURCE = M.get_material_property_input_node


def package(obj):
    return obj.get_path_name().split(".")[0]


def props(obj, **kw):
    for k, v in kw.items():
        obj.set_editor_property(k, v)
    return obj


def save(obj, value):
    assert APPLY
    E.set_metadata_tag(obj, TAG, value)
    assert E.save_loaded_asset(obj, False), package(obj)


def inspect():
    """Check every target before the first write. Allow interrupted runs to resume."""
    assert set(BASE) == p.packages() - {p.TEXTURE}
    mats = {}
    for path, original in BASE.items():
        target = file(path)
        assert target.is_file() and (not APPLY or target.stat().st_nlink == 1), path
        mat = u.load_asset(path)
        cls = u.Material if path in p.MASTERS else u.MaterialInstanceConstant
        assert isinstance(mat, cls) and package(mat) == path, path
        tag = E.get_metadata_tag(mat, TAG)
        if not tag:
            assert APPLY and digest(target) == original, (path, digest(target))
        else:
            assert tag == original, path
        if "_ISM_" in path:
            assert mat.get_editor_property("used_with_instanced_static_meshes"), path
        if path in p.INSTANCES:
            assert package(mat.get_editor_property("parent")) == p.INSTANCES[path][0], path
        mats[path] = mat
    return mats


def texture():
    path = p.TEXTURE
    target = file(path)
    requested = digest(p.FIELD)
    tex = None
    if E.does_asset_exist(path):
        tex = u.load_asset(path)
        assert isinstance(tex, u.Texture2D) and package(tex) == path and E.get_metadata_tag(tex, TAG)
        assert not APPLY or target.stat().st_nlink == 1
    else:
        assert APPLY and not target.exists()
    if APPLY and (not tex or E.get_metadata_tag(tex, TAG) != requested):
        assert p.FIELD.resolve() == p.FIELD and p.FIELD.stem == path.split("/")[-1]
        task = props(u.AssetImportTask(), filename=str(p.FIELD), destination_path=p.DEST,
                     automated=True, replace_existing=bool(tex), save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and package(tex) == path
        props(tex, srgb=False, compression_settings=u.TextureCompressionSettings.TC_BC7,
              compression_no_alpha=False, never_stream=False)
        save(tex, requested)
    assert E.get_metadata_tag(tex, TAG) == requested and not tex.srgb and not tex.compression_no_alpha
    assert tex.compression_settings == u.TextureCompressionSettings.TC_BC7
    assert tex.address_x == tex.address_y == u.TextureAddress.TA_WRAP
    assert not tex.never_stream and not tex.virtual_texture_streaming
    # Wait for platform data before checking the dimensions in a fresh process.
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    dims = (tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
    assert dims == (1024, 1024), (path, dims)
    return tex


def node(mat, name, x, y, **settings):
    cls = getattr(u, "MaterialExpression" + name)
    return props(M.create_material_expression(mat, cls, x, y), **settings)


def connect(expr, inputs):
    for key, source in inputs.items():
        assert M.connect_material_expressions(source, "", expr, key), key
    return expr


def custom(mat, kind, inputs, x=-920, y=630):
    source = p.LAMP[kind] if kind in p.LAMP else p.glass(kind)
    expr = node(mat, "Custom", x, y, description=TAG + "_" + kind, code=source,
                output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                inputs=[props(u.CustomInput(), input_name=key) for key in inputs])
    return connect(expr, inputs)


def switch(mat, name, yes, no, x):
    expr = node(mat, "StaticSwitchParameter", x, 630, parameter_name=name, default_value=False)
    return connect(expr, {"True": yes, "False": no})


def build(mat, kind, tex, mpc):
    sun = node(mat, "CollectionParameter", -1520, 420, collection=mpc, parameter_name="Solar")
    if kind in p.LAMP:
        old = SOURCE(mat, EMIT)
        assert isinstance(old, u.MaterialExpressionConstant3Vector)
        if kind == "pane":
            assert mat.get_editor_property("blend_mode") == u.BlendMode.BLEND_TRANSLUCENT
            assert mat.get_editor_property("shading_model") == u.MaterialShadingModel.MSM_UNLIT
        emit = custom(mat, kind, {"Solar": sun}, -690, 420)
        M.delete_material_expression(mat, old)
    else:
        args = {"Solar": sun}
        if kind == "display":
            # Retain the actual vector parameter nodes and their expression GUIDs.
            colors = {}
            for expr in list(M.get_material_expressions(mat)):
                if isinstance(expr, u.MaterialExpressionVectorParameter):
                    colors[str(expr.get_editor_property("parameter_name"))] = expr
                elif expr != sun:
                    M.delete_material_expression(mat, expr)
            assert set(colors) == {"Street", "Window", "Sky"}
            base = node(mat, "Multiply", -280, -260, const_b=.66)
            connect(base, {"A": colors["Street"]})
            assert M.connect_material_property(base, "", MP.MP_BASE_COLOR)
            assert M.connect_material_property(node(mat, "Constant", -280, -90, r=.22), "", MP.MP_ROUGHNESS)
            args.update(ShopTint=colors["Window"], SkyTint=colors["Sky"])
        else:
            assert not SOURCE(mat, EMIT)
        args.update(
            Coverage=node(mat, "CollectionParameter", -1520, 600,
                          collection=mpc, parameter_name="Coverage"),
            Eye=node(mat, "CameraVectorWS", -1520, 790),
            Face=node(mat, "PixelNormalWS", -1520, 940),
            Wall=node(mat, "WorldPosition", -1520, 1100),
            Field=node(mat, "TextureObject", -1520, 1270, texture=tex,
                       sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
        )
        if kind == "palette":
            args.update(Paint=SOURCE(mat, MP.MP_BASE_COLOR), Finish=SOURCE(mat, MP.MP_ROUGHNESS))
        emit = custom(mat, kind, args)
        if kind in ("color", "surface"):
            off = node(mat, "Constant3Vector", -880, 1150, constant=u.LinearColor(0, 0, 0, 1))
            emit = switch(mat, p.GLASS, emit, off, -570)
            if kind == "surface":
                bulb = custom(mat, "bulb", {"Solar": sun}, -850, 300)
                emit = switch(mat, p.BULB, bulb, emit, -300)
    assert M.connect_material_property(emit, "", EMIT)


def verify_switch(mat, expr, name):
    assert isinstance(expr, u.MaterialExpressionStaticSwitchParameter)
    assert str(expr.get_editor_property("parameter_name")) == name
    assert not expr.get_editor_property("default_value")
    yes, no = M.get_inputs_for_material_expression(mat, expr)
    return yes, no


def check(mat, kind, tex, mpc):
    """Walk back from the actual output on reload. Permit shader body tuning on apply."""
    emit = SOURCE(mat, EMIT)
    checks = {}
    if kind == "surface":
        checks["bulb"], emit = verify_switch(mat, emit, p.BULB)
    if kind in ("surface", "color"):
        emit, off = verify_switch(mat, emit, p.GLASS)
        black = off.get_editor_property("constant")
        assert black.r == black.g == black.b == 0.
    checks[kind] = emit
    changed = False
    for branch, expr in checks.items():
        assert isinstance(expr, u.MaterialExpressionCustom)
        assert expr.get_editor_property("description") == TAG + "_" + branch
        code = p.LAMP[branch] if branch in p.LAMP else p.glass(branch)
        if expr.get_editor_property("code").replace("\r\n", "\n") != code:
            assert APPLY, package(mat)
            props(expr, code=code)
            changed = True
        pins = dict(zip((str(a.get_editor_property("input_name")) for a in expr.get_editor_property("inputs")),
                        M.get_inputs_for_material_expression(mat, expr), strict=True))
        assert all(pins.values())
        for param in ("Solar",) if branch in p.LAMP else ("Solar", "Coverage"):
            assert pins[param].get_editor_property("collection") == mpc
            assert str(pins[param].get_editor_property("parameter_name")) == param
        if branch in p.LAMP:
            assert set(pins) == {"Solar"}
            if branch == "pane":
                assert abs(SOURCE(mat, MP.MP_OPACITY).get_editor_property("r") - .2) < .001
            continue
        assert pins["Field"].get_editor_property("texture") == tex
        assert isinstance(pins["Eye"], u.MaterialExpressionCameraVectorWS)
        assert isinstance(pins["Face"], u.MaterialExpressionPixelNormalWS)
        assert isinstance(pins["Wall"], u.MaterialExpressionWorldPosition)
        if branch == "palette":
            assert pins["Paint"] == SOURCE(mat, MP.MP_BASE_COLOR)
            assert pins["Finish"] == SOURCE(mat, MP.MP_ROUGHNESS)
            assert isinstance(pins["Paint"], u.MaterialExpressionAppendVector)
            assert isinstance(pins["Finish"], u.MaterialExpressionComponentMask)
        if branch == "display":
            assert str(pins["ShopTint"].get_editor_property("parameter_name")) == "Window"
            assert str(pins["SkyTint"].get_editor_property("parameter_name")) == "Sky"
    return changed


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    assert MODE in ("apply", "verify")
    flags = u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in flags
    if APPLY:
        assert "-allowcommandletrendering" in flags and "-nullrhi" not in flags, "Material compilation needs rendering"
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == p.ROOT
    inputs = p.inputs()
    assert inputs == json.loads((p.OUT / "inputs.json").read_bytes())
    mats = inspect()
    mpc = u.load_asset(p.MPC)
    assert isinstance(mpc, u.MaterialParameterCollection)
    tex = texture()
    for path, kind in p.MASTERS.items():
        mat = mats[path]
        new = not E.get_metadata_tag(mat, TAG)
        if new:
            assert APPLY
            build(mat, kind, tex, mpc)
        if check(mat, kind, tex, mpc) or new:
            errors = M.recompile_material(mat)
            assert not errors, (path, errors)
            save(mat, BASE[path])
    for path, (parent, active) in p.INSTANCES.items():
        mat = mats[path]
        if APPLY and not E.get_metadata_tag(mat, TAG):
            assert M.set_material_instance_static_switch_parameter_value(mat, active, True)
            save(mat, BASE[path])
        for key in (p.GLASS, p.BULB) if parent == p.SURFACE else (p.GLASS,):
            assert M.get_material_instance_static_switch_parameter_value(mat, key) == (key == active), path
    report = dict(inputs=inputs, originals=PRE, packages={k: digest(file(k)) for k in p.packages()})
    target = p.OUT / (MODE + ".json")
    assert target.resolve() == target and (not target.exists() or target.stat().st_nlink == 1)
    target.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf8")
    u.log(f"R16 lighting {MODE} checked {len(p.MASTERS)} materials and {len(p.INSTANCES)} instances")


if __name__ == "__main__":
    main()
