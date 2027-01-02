"""Check the regional cloud light function with UnrealEditor-Cmd.

Use -run=PythonScript -script=<this file> -AllowCommandletRendering
-RenderOffscreen -d3d11 -unattended. Add -WriteCloudShade to regenerate.
"""
from pathlib import Path

import unreal as u


ROOT = Path(__file__).resolve().parents[2]
DEST = "/Game/World/Regional/Lighting"
NAME = "M_R20_CloudShade"
PACKAGE = DEST + "/" + NAME
TAG = "R20CloudShade"
M = u.MaterialEditingLibrary
E = u.EditorAssetLibrary

# The sky in import_sky.py is camera-relative. Anchor the same bank at William
# and Caroline and project along the sun ray so roofs and streets agree.
# One 4 km repeat gives 5.8 m/s east and 2.16 m/s south at fixed solar angle.
# Mip 3 averages ~31 m per texel, omitting the sky's fine wisps and stars.
SHADE = """
float3 sun = normalize(Solar.xyz);
float2 uv = (Place.xy - Place.z * sun.xy / max(sun.z, .08)) / 400000.;
uv += sun.xy * (.18 / (max(sun.z, 0.) + .12));
uv -= Seconds * float2(.00145, .00054);
float density = Texture2DSampleLevel(Field, FieldSampler, uv, 3.).r;
float cover = saturate(Coverage);
float threshold = .52 + (.5 - cover) * .92;
float bank = smoothstep(threshold - .19, threshold + .19, density);
float broken = smoothstep(0., .38, cover) * (1. - smoothstep(.57, 1., cover));
return 1. - .28 * bank * broken * smoothstep(.08, .38, sun.z);
"""


def props(obj, **settings):
    for key, value in settings.items():
        obj.set_editor_property(key, value)
    return obj


def run():
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not __debug__ or project != ROOT or "-run=pythonscript" not in flags:
        raise RuntimeError("Run the project PythonScript commandlet with assertions enabled")
    write = "-writecloudshade" in flags
    field = u.load_asset("/Game/MarketSquare/Sky/T_MS_Clouds")
    sky = u.load_asset("/Game/MarketSquare/Sky/MPC_MS_Sky")
    assert isinstance(field, u.Texture2D) and not field.srgb
    assert isinstance(sky, u.MaterialParameterCollection)
    target = ROOT / "Content" / (PACKAGE[6:] + ".uasset")
    assert target.resolve() == target
    if target.exists():
        mat = u.load_asset(PACKAGE)
        assert E.get_metadata_tag(mat, TAG) == "1"
        assert not write or target.stat().st_nlink == 1
    else:
        assert write and not E.does_asset_exist(PACKAGE)
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(NAME, DEST, u.Material, u.MaterialFactoryNew())
    assert isinstance(mat, u.Material) and mat.get_path_name() == PACKAGE + "." + NAME
    domain = u.MaterialDomain.MD_LIGHT_FUNCTION
    inputs = {
        "Place": ("WorldPosition", {}),
        "Seconds": ("Time", {}),
        "Field": ("TextureObject", dict(texture=field, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)),
        "Solar": ("CollectionParameter", dict(collection=sky, parameter_name="Solar")),
        "Coverage": ("CollectionParameter", dict(collection=sky, parameter_name="Coverage")),
    }
    if write:
        M.delete_all_material_expressions(mat)
        props(mat, material_domain=domain, shading_model=u.MaterialShadingModel.MSM_UNLIT)
        shade = props(
            M.create_material_expression(mat, u.MaterialExpressionCustom, -380, 0),
            description="Broken cloud transmission", code=SHADE,
            output_type=u.CustomMaterialOutputType.CMOT_FLOAT1,
            inputs=[props(u.CustomInput(), input_name=k) for k in inputs],
        )
        for i, (key, (kind, settings)) in enumerate(inputs.items()):
            cls = getattr(u, "MaterialExpression" + kind)
            expr = props(M.create_material_expression(mat, cls, -820, i * 260 - 540), **settings)
            assert M.connect_material_expressions(expr, "", shade, key), key
        assert M.connect_material_property(shade, "", u.MaterialProperty.MP_EMISSIVE_COLOR)

    assert mat.get_editor_property("material_domain") == domain
    shade = M.get_material_property_input_node(mat, u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert shade.get_editor_property("code").replace("\r\n", "\n") == SHADE
    names = [str(i.get_editor_property("input_name")) for i in shade.get_editor_property("inputs")]
    assert names == list(inputs)
    for key, expr in zip(names, M.get_inputs_for_material_expression(mat, shade), strict=True):
        kind, settings = inputs[key]
        assert isinstance(expr, getattr(u, "MaterialExpression" + kind))
        for prop, expected in settings.items():
            actual = expr.get_editor_property(prop)
            assert (str(actual) if prop == "parameter_name" else actual) == expected, key
    errors = M.recompile_material(mat)
    assert not errors, errors
    if write:
        E.set_metadata_tag(mat, TAG, "1")
        assert E.save_loaded_asset(mat, False)
    u.log(f"R20 cloud shade checked {PACKAGE} write={write}")


if __name__ == "__main__":
    run()
