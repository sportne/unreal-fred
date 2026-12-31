"""Install or independently check the R16 surface maps in a fresh UE commandlet.

FRED_R16_SURFACE_MODE=apply or verify. Run surface.py and surface_test.py
offline first. No maps, meshes, original textures or graph topology are saved.
"""
import json
import os
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from surface_plan import BINDINGS, DEST, EXTERIORS, OUT, ROOT, SIZE, filename, manifest, original

MODE = os.environ["FRED_R16_SURFACE_MODE"]
APPLY = MODE == "apply"
TAG = "R16Surface"
E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
PARAMS = ("Field", "Relief")
MASTER = EXTERIORS + "/M_3L_Finish"
PAINT = EXTERIORS + "/M_3L_PaintedBrick"
# Original RGB and scalar roughness, read from the six shared instances.
SWATCHES = {"MI_3M_Asphalt": (.098, .108, .118, .86), "MI_3M_SiteSlab": (.37, .324, .273, .87),
            "MI_3M_Concrete": (.42, .385, .338, .86), "MI_3L_pale": (.63, .58, .497, .79),
            "MI_3L_Limestone": (.386, .368, .311, .89), "MI_3L_Stone": (.47, .427, .36, .86)}


def package(asset):
    return asset.get_path_name().split(".")[0]


def writable(path):
    file = ROOT / "Content" / (path.removeprefix("/Game/") + ".uasset")
    assert file.resolve() == file and (not file.exists() or file.stat().st_nlink == 1), path
    return file


def pair(mat):
    """Read the two actual graph inputs or effective instance parameters."""
    if isinstance(mat, u.MaterialInstanceConstant):
        assert package(mat.get_editor_property("parent")) == MASTER
        swatch = SWATCHES[mat.get_name()]
        assert max(abs(x-y) for x, y in zip(tint(mat), (*swatch[:3], 1.))) < .0001
        assert abs(M.get_material_instance_scalar_parameter_value(mat, "Rough") - swatch[3]) < .0001
        assert abs(M.get_material_instance_scalar_parameter_value(mat, "Metal")) < .0001
        return tuple(package(M.get_material_instance_texture_parameter_value(mat, k)) for k in PARAMS)
    return tuple(package(e.get_editor_property("texture")) for e in samples(mat))


def samples(mat):
    assert isinstance(mat, u.Material)
    color = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    normal = M.get_material_property_input_node(mat, MP.MP_NORMAL)
    assert all(isinstance(n, u.MaterialExpressionTextureSample) for n in (color, normal))
    assert str(M.get_material_property_input_node_output_name(mat, MP.MP_ROUGHNESS)) == "A"
    assert str(M.get_material_property_input_node_output_name(mat, MP.MP_NORMAL)) == "RGB"
    rgb = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    if package(mat) == PAINT:
        # PaintedBrick derives the painted variation from red. Keep the tint math.
        assert isinstance(rgb, u.MaterialExpressionMultiply)
        assert M.get_num_material_expressions(mat) == 6
        for kind in (u.MaterialExpressionAdd, u.MaterialExpressionMultiply, u.MaterialExpressionTextureSample):
            rgb, = [i for i in M.get_inputs_for_material_expression(mat, rgb) if isinstance(i, kind)]
    else:
        assert M.get_num_material_expressions(mat) == 2
        assert str(M.get_material_property_input_node_output_name(mat, MP.MP_BASE_COLOR)) == "RGB"
    assert rgb == color
    return color, normal


def texture(path, digest):
    normal = path.endswith("_N")
    compression = u.TextureCompressionSettings
    setting = compression.TC_NORMALMAP if normal else compression.TC_DEFAULT
    tex = u.load_asset(path) if E.does_asset_exist(path) else None
    if APPLY and (not tex or E.get_metadata_tag(tex, TAG) != digest):
        task = u.AssetImportTask()
        source = filename(path)
        assert source.resolve() == source and source.stem == path.split("/")[-1]
        for k, v in dict(filename=str(source), destination_path=DEST, automated=True,
                         replace_existing=bool(tex), save=False, factory=u.TextureFactory()).items():
            task.set_editor_property(k, v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and package(tex) == path
        for k, v in dict(compression_settings=setting, srgb=not normal, flip_green_channel=False,
                         never_stream=False, compression_no_alpha=False).items():
            tex.set_editor_property(k, v)
        E.set_metadata_tag(tex, TAG, digest)
        assert E.save_loaded_asset(tex, False), path
    assert isinstance(tex, u.Texture2D) and package(tex) == path, path
    assert E.get_metadata_tag(tex, TAG) == digest, path
    assert tex.compression_settings == setting and tex.srgb == (not normal), path
    assert not tex.flip_green_channel and not tex.never_stream and not tex.virtual_texture_streaming
    assert normal or not tex.compression_no_alpha
    assert tex.address_x == tex.address_y == u.TextureAddress.TA_WRAP
    return tex


def tint(mat):
    if isinstance(mat, u.MaterialInstanceConstant):
        value = M.get_material_instance_vector_parameter_value(mat, "Tint")
        return [getattr(value, k) for k in ("r", "g", "b", "a")]


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    assert MODE in ("apply", "verify")
    flags = u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in flags
    if APPLY:
        assert "-allowcommandletrendering" in flags and "-nullrhi" not in flags, "Material compilation needs rendering"
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    plan = json.loads((OUT / "manifest.json").read_bytes())
    assert plan == manifest() and len(plan["textures"]) == 27 and len(plan["materials"]) == 17
    # Resolve all affected packages before the first write. Never overwrite a
    # colliding project asset or silently replace a custom material binding.
    mats = {}
    for path, target in plan["materials"].items():
        if APPLY:
            assert writable(path).is_file()
        mat = u.load_asset(path)
        assert mat and package(mat) == path, path
        assert pair(mat) in (original(path), tuple(target)), (path, pair(mat))
        mats[path] = mat
    for path in plan["textures"]:
        assert path.startswith(DEST + "/T_R16_")
        if E.does_asset_exist(path):
            obj = u.load_asset(path)
            assert isinstance(obj, u.Texture2D) and E.get_metadata_tag(obj, TAG), path
            if APPLY:
                assert writable(path).is_file()
        else:
            assert APPLY and not writable(path).exists(), path
    assets = {p: texture(p, digest) for p, digest in plan["textures"].items()}
    # UE 5.9 GetSizeX/Y can return the default texture's dimensions while
    # platform data is compiling. Finish the loaded batch on the game thread.
    # The console manager handles this command without a world or player.
    u.SystemLibrary.execute_console_command(next(iter(assets.values())), "Editor.AsyncTextureCompilationFinishAll")
    for path, tex in assets.items():
        dims = (tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
        assert dims == (SIZE, SIZE), (path, dims)
    report = dict(textures=plan["textures"], materials={})
    for path, mat in mats.items():
        before = tint(mat)
        target = tuple(plan["materials"][path])
        if APPLY and pair(mat) != target:
            if isinstance(mat, u.MaterialInstanceConstant):
                for k, p in zip(PARAMS, target):
                    assert M.set_material_instance_texture_parameter_value(mat, k, assets[p])
                M.update_material_instance(mat)
            else:
                for node, p in zip(samples(mat), target):
                    node.set_editor_property("texture", assets[p])
                errors = M.recompile_material(mat)
                assert not errors, (path, errors)
            assert pair(mat) == target and tint(mat) == before, path
            E.set_metadata_tag(mat, TAG, BINDINGS[path][0])
            assert E.save_loaded_asset(mat, False), path
        assert pair(mat) == target, path
        assert E.get_metadata_tag(mat, TAG) == BINDINGS[path][0], path
        report["materials"][path] = dict(textures=list(pair(mat)), tint=tint(mat))
    (OUT / (MODE + ".json")).write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    u.log(f"R16 surfaces {MODE} checked {len(assets)} maps, {len(mats)} materials and instances")


if __name__ == "__main__":
    main()
