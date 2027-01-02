"""Check two R20F rain packages with UnrealEditor-Cmd. Add -WriteRain to author.

Use -run=PythonScript -script=<this file> -AllowCommandletRendering
-RenderOffscreen -d3d11 -unattended.
"""
import os
from pathlib import Path
import sys

import unreal as u


ROOT = Path(__file__).resolve().parents[2]
DEST = "/Game/World/Regional/Lighting"
MATERIAL = DEST + "/M_R20_Rain"
MESH = DEST + "/SM_R20_Rain"
TAG = "R20Rain"
M = u.MaterialEditingLibrary
E = u.EditorAssetLibrary

# UV0 runs from the broad leading end at the bottom to the fine trailing end.
# Retain a cool glint at night without a white daytime streak in dark streets.
COLOR = """
float daylight = smoothstep(-.17, .23, Solar.z);
return lerp(float3(.18,.215,.265), float3(.66,.79,.92), daylight);
"""
MASK = """
float across = abs(UV.x * 2. - 1.);
float taper = lerp(1., .53, UV.y);
float beam = 1. - smoothstep(.07, taper, across);
float ends = smoothstep(0., .12, UV.y) * (1. - smoothstep(.45, 1., UV.y));
float focus = smoothstep(95., 225., Range) * (1. - smoothstep(780., 1100., Range));
return beam * ends * focus * lerp(.48, .34, saturate(Range / 900.));
"""


def props(obj, **settings):
    for key, value in settings.items():
        obj.set_editor_property(key, value)
    return obj


def existing(package, write):
    target = ROOT / "Content" / (package[6:] + ".uasset")
    assert target.resolve() == target
    if not target.exists():
        assert write and not E.does_asset_exist(package), package
        return None
    obj = u.load_asset(package)
    assert obj and obj.get_path_name() == package + "." + package.rsplit("/", 1)[1]
    assert E.get_metadata_tag(obj, TAG) == "1"
    assert not write or target.stat().st_nlink == 1
    return obj


def save(obj):
    E.set_metadata_tag(obj, TAG, "1")
    assert E.save_loaded_asset(obj, False)


def material(write):
    mat = existing(MATERIAL, write)
    if not mat:
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
            MATERIAL.rsplit("/", 1)[1], DEST, u.Material, u.MaterialFactoryNew())
    assert isinstance(mat, u.Material)
    sky = u.load_asset("/Game/MarketSquare/Sky/MPC_MS_Sky")
    assert isinstance(sky, u.MaterialParameterCollection)
    settings = dict(used_with_instanced_static_meshes=True, two_sided=True,
                    shading_model=u.MaterialShadingModel.MSM_UNLIT,
                    blend_mode=u.BlendMode.BLEND_TRANSLUCENT, enable_responsive_aa=True)
    emission = u.MaterialProperty.MP_EMISSIVE_COLOR
    opacity = u.MaterialProperty.MP_OPACITY

    def node(kind, x, y, **kw):
        cls = getattr(u, "MaterialExpression" + kind)
        return props(M.create_material_expression(mat, cls, x, y), **kw)

    def shader(label, code, y, count, **inputs):
        expr = node("Custom", -560, y, code=code, description=label, output_type=count,
                    inputs=[props(u.CustomInput(), input_name=k) for k in inputs])
        for key, src in inputs.items():
            assert M.connect_material_expressions(src, "", expr, key), key
        return expr

    if write:
        M.delete_all_material_expressions(mat)
        props(mat, **settings)
        tint = shader("Sky reflection", COLOR, -210, u.CustomMaterialOutputType.CMOT_FLOAT3,
                      Solar=node("CollectionParameter", -1040, -240, collection=sky, parameter_name="Solar"))
        dist = node("Distance", -820, 340)
        assert M.connect_material_expressions(node("WorldPosition", -1170, 290), "", dist, "A")
        assert M.connect_material_expressions(node("CameraPositionWS", -1170, 510), "", dist, "B")
        mask = shader("Streak profile", MASK, 180, u.CustomMaterialOutputType.CMOT_FLOAT1,
                      UV=node("TextureCoordinate", -1040, 90), Range=dist)
        fade = node("DepthFade", -265, 210, fade_distance_default=14.)
        assert M.connect_material_expressions(mask, "", fade, "Opacity")
        assert M.connect_material_property(fade, "", opacity)
        assert M.connect_material_property(tint, "", emission)

    for key, value in settings.items():
        assert mat.get_editor_property(key) == value, key
    tint = M.get_material_property_input_node(mat, emission)
    assert tint.get_editor_property("code").replace("\r\n", "\n") == COLOR
    sun, = M.get_inputs_for_material_expression(mat, tint)
    assert sun.get_editor_property("collection") == sky and str(sun.get_editor_property("parameter_name")) == "Solar"
    fade = M.get_material_property_input_node(mat, opacity)
    assert isinstance(fade, u.MaterialExpressionDepthFade) and fade.get_editor_property("fade_distance_default") == 14.
    mask = M.get_inputs_for_material_expression(mat, fade)[0]
    assert mask.get_editor_property("code").replace("\r\n", "\n") == MASK
    errors = M.recompile_material(mat)
    assert not errors, errors
    if write:
        save(mat)
    return mat


def run():
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not __debug__ or project != ROOT or "-run=pythonscript" not in flags:
        raise RuntimeError("Run the project PythonScript commandlet with assertions enabled")
    write = "-writerain" in flags
    # Reuse the regional mesh writer and its source and render-buffer checks.
    os.environ.setdefault("FRED_DOWNTOWN_MODE", "verify")
    os.environ.setdefault("FRED_DOWNTOWN_PROJECT", str(ROOT / "Fredericksburg.uproject"))
    sys.path.append(str(ROOT / "tools/regional/baseline"))
    import ue_downtown as dt
    mat = material(write)
    mesh = existing(MESH, write)
    corners = [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]
    data = ([(100*x-50, 100*y-50, 0, x, y, 0, 0, 0) for x, y in corners], [0, 0])
    if not mesh:
        mesh = dt.make(MESH, data, [mat], False)
        save(mesh)
    assert isinstance(mesh, u.StaticMesh) and mesh.get_material(0) == mat
    assert mesh.get_num_triangles(0) == 2 and mesh.get_num_sections(0) == 1
    if not write:
        dt.readback(mesh, data)
    u.log(f"R20F rain checked {MATERIAL} {MESH} write={write}")


if __name__ == "__main__":
    run()
