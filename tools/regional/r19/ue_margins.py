"""Optional R19C/D color trial. Run after ue_detail in the isolated study."""
from hashlib import sha256
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ue_detail as d

E, M, MP = d.E, d.M, d.MP
TAG = "R19GroundMargins"

# R4a's baked colors are continuous estimates. Use the page before the grain
# multiplier so individual bright flecks cannot turn a neutral drive into turf.
# For turf, rough, woodland and bare, linear G-R is .064, .019, -.009, -.066.
# Reuse R19A's roughness signal for fine clumps and sample the same periodic
# field once more for half-metre patches. No shift of the page UVs or mips.
CODE = """
float earth = smoothstep(.031, .049, max(Tint.r,Tint.g) - Tint.b);
float grass = smoothstep(-.015, .045, Tint.g - Tint.r);
float2 p = Place.xy * .01;
float2 q = float2(.6*p.x - .8*p.y, .8*p.x + .6*p.y);
float broad = Texture2DSample(Field,FieldSampler,q / 17.63).b * 2. - 1.;
float fine = clamp((Dry - .87) / .085, -1., 1.);
float patchiness = .56 * broad - .44 * fine;
// Break up the soft olive transition with alternating straw and green.
// The shift vanishes on either pure finish and has no fixed dark rim.
float fringe = 4. * grass * (1. - grass) * patchiness;
float3 shift = fringe * float3(.35,-.09,.08);
float3 flecks = lerp(float3(.57,.43,.30), float3(.30,.23,.17), grass);
return Land * (1. + earth * (shift + fine * flecks + .18 * broad));
"""


def apply():
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not __debug__ or "-run=pythonscript" not in flags or project != d.detail.ROOT / "Saved/R19/Study":
        raise RuntimeError("R19 study commandlet only")
    path = project / "Content" / (d.PARENT.removeprefix("/Game/") + ".uasset")
    assert path.resolve() == path and path.stat().st_nlink == 1
    mat = u.load_asset(d.PARENT)
    assert isinstance(mat, u.Material) and mat.get_path_name().split(".")[0] == d.PARENT
    assert E.get_metadata_tag(mat, d.TAG) == sha256(d.CODE.encode()).hexdigest()
    version = sha256(CODE.encode()).hexdigest()
    base = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    if base.get_editor_property("description") == TAG:
        assert E.get_metadata_tag(mat, TAG) == version
        assert base.get_editor_property("code").replace("\r\n", "\n") == CODE
        return mat

    assert base.get_editor_property("description") == "R16RiverLand"
    stock, place, _, _ = M.get_inputs_for_material_expression(mat, base)
    _, page = M.get_inputs_for_material_expression(mat, stock)
    assert isinstance(page, u.MaterialExpressionTextureSampleParameter2D)
    assert str(page.get_editor_property("parameter_name")) == "Page"
    dry = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    branch, = M.get_inputs_for_material_expression(mat, dry)
    assert branch.get_editor_property("code").replace("\r\n", "\n") == d.CODE
    pigment, pos, _, field, _ = M.get_inputs_for_material_expression(mat, branch)
    assert pigment == stock and pos == place
    assert field.get_editor_property("texture").get_path_name().split(".")[0] == d.TEXTURE
    pins = dict(Land=base, Tint=page, Place=place, Field=field, Dry=dry)
    expr = d.props(M.create_material_expression(mat, u.MaterialExpressionCustom, 60, 820),
                   description=TAG, code=CODE, output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                   inputs=[d.props(u.CustomInput(), input_name=k) for k in pins])
    for key, src in pins.items():
        assert M.connect_material_expressions(src, "RGB" if key == "Tint" else "", expr, key), key
    assert M.connect_material_property(expr, "", MP.MP_BASE_COLOR)
    errors = M.recompile_material(mat)
    assert not errors, errors
    assert M.get_material_property_input_node(mat, MP.MP_BASE_COLOR) == expr
    assert M.get_material_property_input_node(mat, MP.MP_ROUGHNESS) == dry
    E.set_metadata_tag(mat, TAG, version)
    assert E.save_loaded_asset(mat, False)
    return mat


# Keep the first trial intact. Ease the contrast on litter and bare ground,
# warming only the darker flecks. Full-strength lawn and neutral paving stay put.
SOFT = CODE.split("return Land", 1)[0] + """
float3 variation = shift + fine * flecks + .18 * broad;
float litter = 1. - grass;
float dark = max(0., -variation.g) * litter;
variation += dark * float3(.16,.015,-.325);
return Land * (1. + earth * (1. - .27 * litter) * variation);
"""


def soft():
    """Patch the existing margins trial only. The caller handles instances."""
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not __debug__ or "-run=pythonscript" not in flags or project != d.detail.ROOT / "Saved/R19/Study":
        raise RuntimeError("R19 study commandlet only")
    path = project / "Content" / (d.PARENT.removeprefix("/Game/") + ".uasset")
    assert path.resolve() == path and path.stat().st_nlink == 1
    mat = u.load_asset(d.PARENT)
    assert isinstance(mat, u.Material) and mat.get_path_name().split(".")[0] == d.PARENT
    assert E.get_metadata_tag(mat, d.TAG) == sha256(d.CODE.encode()).hexdigest()
    expr = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    assert expr.get_editor_property("description") == TAG
    current = expr.get_editor_property("code").replace("\r\n", "\n")
    assert current in (CODE, SOFT) and E.get_metadata_tag(mat, TAG) == sha256(current.encode()).hexdigest()
    if current == SOFT:
        return mat
    expr.set_editor_property("code", SOFT)
    errors = M.recompile_material(mat)
    assert not errors, errors
    assert expr.get_editor_property("code").replace("\r\n", "\n") == SOFT
    E.set_metadata_tag(mat, TAG, sha256(SOFT.encode()).hexdigest())
    assert E.save_loaded_asset(mat, False)
    return mat


if __name__ == "__main__":
    apply()
    u.log("R19 complete margins")
