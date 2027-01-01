"""Swap three R16 material texture pairs in the isolated R19 study only."""
import json
from pathlib import Path

if __package__:
    from . import finishes as f
else:
    import finishes as f

STUDY = f.ROOT / "Saved/R19/Study"
DEST = "/Game/R19Pilot/Finishes"
BRICK = f.plan.CAROLINE + "/M_BrickField"
SLAB = f.plan.STREETS + "/3M4/MI_3M_SiteSlab"
FORMED = f.plan.STREETS + "/3M4/MI_3M_Concrete"
PARENT = f.plan.EXTERIORS + "/M_3L_Finish"
PARAMS = ("Field", "Relief")


def targets():
    return [BRICK, SLAB, FORMED]


def package(obj):
    return obj.get_path_name().split(".")[0]


def samples(u, mat):
    m, prop = u.MaterialEditingLibrary, u.MaterialProperty
    assert isinstance(mat, u.Material) and m.get_num_material_expressions(mat) == 2
    color, normal = [m.get_material_property_input_node(mat, p)
                     for p in (prop.MP_ROUGHNESS, prop.MP_NORMAL)]
    assert all(isinstance(node, u.MaterialExpressionTextureSample) for node in (color, normal))
    assert m.get_material_property_input_node(mat, prop.MP_BASE_COLOR) == color
    for p, channel in ((prop.MP_ROUGHNESS, "A"), (prop.MP_NORMAL, "RGB"), (prop.MP_BASE_COLOR, "RGB")):
        assert str(m.get_material_property_input_node_output_name(mat, p)) == channel
    return color, normal


def pair(u, path, mat):
    m = u.MaterialEditingLibrary
    if path == BRICK:
        return tuple(package(node.get_editor_property("texture")) for node in samples(u, mat))
    assert isinstance(mat, u.MaterialInstanceConstant) and package(mat.get_editor_property("parent")) == PARENT
    expected = (.37, .324, .273, .87) if path == SLAB else (.42, .385, .338, .86)
    tint = m.get_material_instance_vector_parameter_value(mat, "Tint")
    rough = m.get_material_instance_scalar_parameter_value(mat, "Rough")
    assert max(abs(x-y) for x, y in zip((tint.r, tint.g, tint.b, rough), expected)) < .0001
    assert abs(m.get_material_instance_scalar_parameter_value(mat, "Metal")) < .0001
    return tuple(package(m.get_material_instance_texture_parameter_value(mat, k)) for k in PARAMS)


def texture(u, name, digest, first):
    e = u.EditorAssetLibrary
    src = f.filename(name, first)
    path = DEST + "/" + src.stem
    file = STUDY / "Content" / (path[6:] + ".uasset")
    assert src.resolve() == src and file.resolve() == file
    normal = name.endswith("_N")
    tc = u.TextureCompressionSettings
    settings = dict(compression_settings=tc.TC_NORMALMAP if normal else tc.TC_BC7,
                    srgb=not normal, flip_green_channel=False, compression_no_alpha=False,
                    virtual_texture_streaming=False, never_stream=False,
                    address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP)
    if file.exists():
        # The runner restores the three R16 materials between comparisons.
        # Reuse only our own unchanged textures, including the shared brick.
        assert file.stat().st_nlink == 1
        tex = u.load_asset(path)
    else:
        assert not e.does_asset_exist(path)
        task = u.AssetImportTask()
        for k, value in dict(filename=str(src), destination_path=DEST, automated=True,
                             replace_existing=False, save=False, factory=u.TextureFactory()).items():
            task.set_editor_property(k, value)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and package(tex) == path
        for k, value in settings.items():
            tex.set_editor_property(k, value)
        e.set_metadata_tag(tex, "R19Finishes", digest)
        assert e.save_loaded_asset(tex, False)
    assert isinstance(tex, u.Texture2D) and package(tex) == path
    assert e.get_metadata_tag(tex, "R19Finishes") == digest
    for k, value in settings.items():
        assert tex.get_editor_property(k) == value, (path, k)
    return tex


def apply():
    import unreal as u

    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Finish study requires the isolated rendering commandlet")
    dest = STUDY / "Content/R19Pilot/Finishes"
    assert dest.resolve() == dest
    report = json.loads((f.OUT / "manifest.json").read_bytes())
    first = report["first"]
    assert type(first) is bool and report == f.manifest(first)
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    mats = {}
    for path in targets():
        file = STUDY / "Content" / (path[6:] + ".uasset")
        assert file.resolve() == file and file.stat().st_nlink == 1
        mat = u.load_asset(path)
        key = f.plan.BINDINGS[path][0]
        assert mat and package(mat) == path and e.get_metadata_tag(mat, "R16Surface") == key
        assert pair(u, path, mat) == f.plan.textures(key), path
        mats[path] = mat, key
    textures = {k: texture(u, k, digest, first) for k, digest in report["textures"].items()}
    u.SystemLibrary.execute_console_command(mats[BRICK][0], "Editor.AsyncTextureCompilationFinishAll")
    for tex in textures.values():
        assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (1024, 1024)
    report["materials"] = {}
    for path, (mat, key) in mats.items():
        replacement = textures[key + "_C"], textures[key + "_N"]
        if path == BRICK:
            for node, tex in zip(samples(u, mat), replacement):
                node.set_editor_property("texture", tex)
            errors = m.recompile_material(mat)
            assert not errors, errors
        else:
            for param, tex in zip(PARAMS, replacement):
                assert m.set_material_instance_texture_parameter_value(mat, param, tex)
            m.update_material_instance(mat)
        assert pair(u, path, mat) == tuple(map(package, replacement))
        e.set_metadata_tag(mat, "R19Finishes", key)
        assert e.save_loaded_asset(mat, False), path
        report["materials"][path] = pair(u, path, mat)
    (f.OUT / "apply.json").write_text(json.dumps(report, indent=2) + "\n")
    u.log(f"R19 finishes checked {len(mats)} materials and {len(textures)} maps")
