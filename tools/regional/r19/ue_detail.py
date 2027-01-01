"""Add R19A detail to a temporary copy of the R16 ground graph in the study project."""
from hashlib import sha256
from pathlib import Path

import unreal as u

import detail

E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
ORIGINAL = "/Game/RegionalGround/M_GroundPage"
DEST = "/Game/R19Pilot"
PARENT = DEST + "/M_R19_GroundPage"
TEXTURE = DEST + "/" + detail.SOURCE.stem
TAG = "R19GroundDetail"

# Match R16 Land's weighting on the unmodified ground color. As in R16 Deck,
# interpolate the geometric normal instead of relying on the UV tangent basis.
# Rotate the second sample's local slopes back into the east/south frame.
CODE = f"""
float2 p = Place.xy * .01;
float2 u = float2(.8, .6);
float2 v = float2(-.6, .8);
float2 q = float2(dot(p, u), dot(p, v));
float3 a = Texture2DSample(Field,FieldSampler,p / {detail.SIZE * detail.PITCH_MM / 1000.}).rgb * 2. - 1.;
float3 b = Texture2DSample(Field,FieldSampler,q / 7.31 + float2(.31, .73)).rgb * 2. - 1.;
float3 n = normalize(GradeWS);
float earth = saturate((max(Stock.r,Stock.g) - Stock.b) * 48.);
float amount = earth * saturate((n.z - .5) * 2.5);
float2 dxy = {detail.SLOPE_RANGE} * (.72 * a.rg + .44 * (u * b.r + v * b.g));
float3 d = float3(dxy, 0.);
d -= n * dot(n,d);
float rough = Dry + amount * .085 * (.62 * a.b + .38 * b.b);
return float4(normalize(n + amount * d), rough);
"""


def props(obj, **settings):
    for key, value in settings.items():
        obj.set_editor_property(key, value)
    return obj


def save(obj, version):
    assert obj.get_path_name().split(".")[0] in (PARENT, TEXTURE)
    E.set_metadata_tag(obj, TAG, version)
    assert E.save_loaded_asset(obj, False)


def texture():
    version = sha256(detail.SOURCE.read_bytes()).hexdigest()
    settings = dict(
        compression_settings=u.TextureCompressionSettings.TC_BC7,
        srgb=False, compression_no_alpha=True, flip_green_channel=False,
        address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP,
        virtual_texture_streaming=False, never_stream=True,
        mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
    )
    if E.does_asset_exist(TEXTURE):
        tex = u.load_asset(TEXTURE)
        assert E.get_metadata_tag(tex, TAG) == version, "Stale study texture"
    else:
        task = props(u.AssetImportTask(), filename=str(detail.SOURCE), destination_path=DEST,
                     automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and tex.get_path_name().split(".")[0] == TEXTURE
        save(props(tex, **settings), version)
    for k, v in settings.items():
        assert tex.get_editor_property(k) == v, k
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (detail.SIZE, detail.SIZE)
    return tex


def apply():
    """Return the saved pilot parent. The caller chooses the ground instances."""
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not __debug__ or project != detail.ROOT / "Saved/R19/Study":
        raise RuntimeError("Run only in the R19 study project with assertions enabled")
    tex = texture()
    new = not E.does_asset_exist(PARENT)
    mat = E.duplicate_asset(ORIGINAL, PARENT) if new else u.load_asset(PARENT)
    assert isinstance(mat, u.Material) and mat.get_path_name().split(".")[0] == PARENT
    base = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    assert base.get_editor_property("description") == "R16RiverLand"
    stock, place, _, _ = M.get_inputs_for_material_expression(mat, base)
    assert isinstance(stock, u.MaterialExpressionMultiply) and isinstance(place, u.MaterialExpressionWorldPosition)

    def node(kind, x, y, **opts):
        return props(M.create_material_expression(mat, getattr(u, "MaterialExpression" + kind), x, y), **opts)

    def link(src, dst, pin=""):
        assert M.connect_material_expressions(src, "", dst, pin), pin

    version = sha256(CODE.encode()).hexdigest()
    if new:
        dry = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
        assert abs(dry.get_editor_property("r") - .87) < .001
        assert not M.get_material_property_input_node(mat, MP.MP_NORMAL)
        props(mat, tangent_space_normal=False)
        grade = node("VertexInterpolator", -1210, 1990)
        link(node("VertexNormalWS", -1520, 1990), grade)
        field = node("TextureObject", -1200, 2210, texture=tex,
                     sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        pins = dict(Stock=stock, Place=place, GradeWS=grade, Field=field, Dry=dry)
        expr = node("Custom", -850, 1890, code=CODE, description=TAG,
                    output_type=u.CustomMaterialOutputType.CMOT_FLOAT4,
                    inputs=[props(u.CustomInput(), input_name=k) for k in pins])
        for k, value in pins.items():
            link(value, expr, k)
        for normal, prop in ((True, MP.MP_NORMAL), (False, MP.MP_ROUGHNESS)):
            mask = node("ComponentMask", -420, 1850 if normal else 2040,
                        r=normal, g=normal, b=normal, a=not normal)
            link(expr, mask)
            assert M.connect_material_property(mask, "", prop)
        errors = M.recompile_material(mat)
        assert not errors, errors
    else:
        assert E.get_metadata_tag(mat, TAG) == version, "Stale study parent"
    assert not mat.get_editor_property("tangent_space_normal")
    assert M.get_material_property_input_node(mat, MP.MP_BASE_COLOR) == base
    normal = M.get_material_property_input_node(mat, MP.MP_NORMAL)
    rough = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    branch, = M.get_inputs_for_material_expression(mat, normal)
    assert list(M.get_inputs_for_material_expression(mat, rough)) == [branch]
    assert branch.get_editor_property("code").replace("\r\n", "\n") == CODE
    pigment, pos, grade, field, dry = M.get_inputs_for_material_expression(mat, branch)
    assert pigment == stock and pos == place and field.get_editor_property("texture") == tex
    assert isinstance(grade, u.MaterialExpressionVertexInterpolator) and abs(dry.get_editor_property("r") - .87) < .001
    if new:
        save(mat, version)
    return mat
