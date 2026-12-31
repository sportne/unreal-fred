"""R16B opaque street sign material. Call prepare(True) to author, False to verify."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
DEST = "/Game/World/Regional/Traffic"
PNG = ROOT / "Saved/R16Traffic/sign/T_R16_Signs.png"
TEXTURE = DEST + "/" + PNG.stem
MATERIAL = DEST + "/M_Faces"
TAG = "R16SignFaces"
VERSION = "matte-v1"


def _source():
    data = json.loads(PNG.with_name("atlas.json").read_bytes())
    digest = hashlib.sha256(PNG.read_bytes()).hexdigest()
    assert digest == data["sha256"] and data["size"] == [4096, 2048]
    return digest


def _props(obj, **values):
    for name, value in values.items():
        obj.set_editor_property(name, value)
    return obj


def prepare(apply: bool):
    """Return the UE Material for UV0 signage batches. Existing 4A assets are separate."""
    import unreal as u
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    digest = _source()
    e, m, mp = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
    tools = u.AssetToolsHelpers.get_asset_tools()

    def existing(path, kind):
        file = ROOT / "Content" / (path[6:] + ".uasset")
        assert file.resolve() == file
        if file.exists():
            assert not apply or file.stat().st_nlink == 1
            obj = u.load_asset(path)
            assert isinstance(obj, kind) and obj.get_path_name().split(".")[0] == path
            previous = e.get_metadata_tag(obj, TAG)
            assert previous, f"Unexpected existing asset {path}"
            return obj, previous
        assert apply and not e.does_asset_exist(path), path
        return None, None

    def save(obj, signature):
        assert apply
        e.set_metadata_tag(obj, TAG, signature)
        assert e.save_loaded_asset(obj, False)

    tex, previous = existing(TEXTURE, u.Texture2D)
    mat, version = existing(MATERIAL, u.Material)
    assert version in (None, VERSION)
    # Keep the World group's anisotropic min/mag filter under device profile control.
    options = dict(srgb=True, compression_no_alpha=True, virtual_texture_streaming=False,
                   compression_settings=u.TextureCompressionSettings.TC_BC7,
                   lod_group=u.TextureGroup.TEXTUREGROUP_WORLD, filter=u.TextureFilter.TF_DEFAULT,
                   mip_gen_settings=u.TextureMipGenSettings.TMGS_SHARPEN2,
                   never_stream=True, lod_bias=0, address_x=u.TextureAddress.TA_CLAMP,
                   address_y=u.TextureAddress.TA_CLAMP)
    if previous != digest:
        assert apply and (not previous or re.fullmatch("[0-9a-f]{64}", previous))
        task = _props(u.AssetImportTask(), filename=str(PNG), destination_path=DEST,
                      replace_existing=tex is not None, automated=True, save=False,
                      factory=u.TextureFactory())
        tools.import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and tex.get_path_name().split(".")[0] == TEXTURE
        save(_props(tex, **options), digest)
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (4096, 2048)
    assert e.get_metadata_tag(tex, TAG) == digest
    for name, expected in options.items():
        assert tex.get_editor_property(name) == expected, (TEXTURE, name)

    flags = dict(two_sided=False, blend_mode=u.BlendMode.BLEND_OPAQUE,
                 shading_model=u.MaterialShadingModel.MSM_DEFAULT_LIT)
    constants = {mp.MP_ROUGHNESS: .49, mp.MP_METALLIC: .045, mp.MP_SPECULAR: .36}
    if mat is None:
        assert apply
        mat = tools.create_asset("M_Faces", DEST, u.Material, u.MaterialFactoryNew())
        assert isinstance(mat, u.Material) and mat.get_path_name().split(".")[0] == MATERIAL
        _props(mat, **flags)
        sample = m.create_material_expression(mat, u.MaterialExpressionTextureSample, -490, -250)
        _props(sample, texture=tex, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        assert m.connect_material_property(sample, "RGB", mp.MP_BASE_COLOR)
        for i, (prop, value) in enumerate(constants.items()):
            expr = m.create_material_expression(mat, u.MaterialExpressionConstant, -380, 120*i+100)
            assert m.connect_material_property(_props(expr, r=value), "", prop)
        errors = m.recompile_material(mat)
        assert not errors, errors
        save(mat, VERSION)
    assert e.get_metadata_tag(mat, TAG) == VERSION
    for name, expected in flags.items():
        assert mat.get_editor_property(name) == expected, (MATERIAL, name)
    sample = m.get_material_property_input_node(mat, mp.MP_BASE_COLOR)
    assert isinstance(sample, u.MaterialExpressionTextureSample)
    assert sample.get_editor_property("texture") == tex
    assert sample.get_editor_property("sampler_type") == u.MaterialSamplerType.SAMPLERTYPE_COLOR
    for prop, expected in constants.items():
        expr = m.get_material_property_input_node(mat, prop)
        assert isinstance(expr, u.MaterialExpressionConstant)
        assert abs(expr.get_editor_property("r") - expected) < .0001
    return mat
