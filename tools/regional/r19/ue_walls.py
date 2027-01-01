"""Bind R19A wall maps in the isolated Study. The trial runner owns restoration."""
import json
from pathlib import Path

if __package__:
    from . import walls
else:
    import walls

STUDY = walls.ROOT / "Saved/R19/Study"
DEST = "/Game/R19Pilot/Walls"
FLAT = "/Game/World/WilliamPilot/Materials/M_WP_Flat"
WOOD = "/Game/Germania/M_Relief"
GROOVES = "/Game/Germania/siding_N"
FINISH = "/Game/MarketSquare/Exteriors_3L1/M_3L_Finish"
CONTEXT = "/Game/World/MarketStreets/Context/Materials/MI_WP_"
PAINT = (CONTEXT + "ChCream_a431860de1f36f5e", CONTEXT + "SoBlock_8eb6379bbdea6a22",
         CONTEXT + "NpBuff_bb59d426a5c415c1")
SIDING = {
    "/Game/Germania/MI_white": "white",
    "/Game/Germania/MI_cream": "cream",
    "/Game/R12/MI_mist_a614132ce4b7": "mist",
    "/Game/R12/MI_sage_085b00e0cb3d": "sage",
    "/Game/R12/MI_navy_9d11d8be0b6e": "navy",
    "/Game/R12/MI_taupe_4484d63228c7": "taupe",
}


def targets():
    """Complete list of existing packages changed. Available outside Unreal."""
    return [*PAINT, *SIDING]


def package(obj):
    return obj.get_path_name().split(".")[0]


def texture(u, key, digest):
    src = walls.filename(key)
    path = DEST + "/" + src.stem
    assert src.resolve() == src and not u.EditorAssetLibrary.does_asset_exist(path)
    task = u.AssetImportTask()
    for k, v in dict(filename=str(src), destination_path=DEST, automated=True, replace_existing=False,
                     save=False, factory=u.TextureFactory()).items():
        task.set_editor_property(k, v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex, u.Texture2D) and package(tex) == path, path
    normal = key == "Paint_N"
    tc = u.TextureCompressionSettings
    options = dict(compression_settings=tc.TC_NORMALMAP if normal else tc.TC_BC7,
                   srgb=not normal, compression_no_alpha=False, flip_green_channel=False,
                   virtual_texture_streaming=False, never_stream=False,
                   address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP)
    for k, v in options.items():
        tex.set_editor_property(k, v)
    u.EditorAssetLibrary.set_metadata_tag(tex, "R19Walls", digest)
    assert u.EditorAssetLibrary.save_loaded_asset(tex, False)
    for k, v in options.items():
        assert tex.get_editor_property(k) == v, (key, k)
    return tex


def apply():
    _apply(False)


def soft():
    """After restoring the nine instances, change only the three paint tints."""
    _apply(True)


def _apply(soft):
    import unreal as u

    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Wall study requires the isolated rendering commandlet")
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    report = walls.manifest(soft)
    plan = "soft_manifest.json" if soft else "manifest.json"
    assert report == json.loads((walls.OUT / plan).read_bytes())
    assert set(SIDING.values()) == set(walls.WOOD)
    dest = STUDY / "Content/R19Pilot/Walls"
    assert dest.resolve() == dest and dest.exists() == soft, "Unexpected study texture state"
    parent, grooves = u.load_asset(FINISH), u.load_asset(GROOVES)
    assert package(parent) == FINISH and package(grooves) == GROOVES
    mats = {}
    for path in (PAINT if soft else targets()):
        file = STUDY / "Content" / (path.removeprefix("/Game/") + ".uasset")
        assert file.resolve() == file and file.stat().st_nlink == 1
        mi = u.load_asset(path)
        assert isinstance(mi, u.MaterialInstanceConstant) and package(mi) == path
        key = SIDING.get(path)
        assert package(mi.get_editor_property("parent")) == (WOOD if key else FLAT), path
        rough = m.get_material_instance_scalar_parameter_value(mi, "Rough")
        assert abs(rough - (.84 if key else .87)) < .0001, path
        if key:
            image = ("/Game/Elm/" if key == "sage" else "/Game/Germania/") + key
            assert package(m.get_material_instance_texture_parameter_value(mi, "Image")) == image
            assert m.get_material_instance_texture_parameter_value(mi, "Normal") == grooves
            tint = u.LinearColor(.5, .5, .5, 1)
        else:
            assert abs(m.get_material_instance_scalar_parameter_value(mi, "Metal")) < .0001
            tint = m.get_material_instance_vector_parameter_value(mi, "Color")
            assert min(tint.r, tint.g, tint.b) > 0, path
        mats[path] = mi, key, tint, rough

    textures = {k: texture(u, k, h) for k, h in report["textures"].items()}
    if soft:
        normal_path = DEST + "/" + walls.filename("Paint_N").stem
        textures["Paint_N"] = u.load_asset(normal_path)
        assert package(textures["Paint_N"]) == normal_path
        assert e.get_metadata_tag(textures["Paint_N"], "R19Walls") == report["sources"]["Paint_N"]
    u.SystemLibrary.execute_console_command(parent, "Editor.AsyncTextureCompilationFinishAll")
    for key, tex in textures.items():
        size = 512 if key in walls.WOOD else 1024
        assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (size, size)
    report["instances"] = {}
    for path, (mi, key, tint, rough) in mats.items():
        paint = ("SoftCream_C" if path == PAINT[0] else "SoftTint_C") if soft else "Paint_C"
        color = textures[key or paint]
        normal = grooves if key else textures["Paint_N"]
        m.clear_all_material_instance_parameters(mi)
        m.set_material_instance_parent(mi, parent)
        assert m.set_material_instance_vector_parameter_value(mi, "Tint", tint)
        assert m.set_material_instance_scalar_parameter_value(mi, "Rough", rough)
        assert m.set_material_instance_texture_parameter_value(mi, "Field", color)
        assert m.set_material_instance_texture_parameter_value(mi, "Relief", normal)
        m.update_material_instance(mi)
        assert mi.get_editor_property("parent") == parent
        assert m.get_material_instance_vector_parameter_value(mi, "Tint") == tint
        assert abs(m.get_material_instance_scalar_parameter_value(mi, "Rough") - rough) < .0001
        assert abs(m.get_material_instance_scalar_parameter_value(mi, "Metal")) < .0001
        assert m.get_material_instance_texture_parameter_value(mi, "Field") == color
        assert m.get_material_instance_texture_parameter_value(mi, "Relief") == normal
        assert e.save_loaded_asset(mi, False), path
        report["instances"][path] = dict(tint=[tint.r, tint.g, tint.b], rough=rough,
                                          field=package(color), relief=package(normal))
    output = "soft.json" if soft else "apply.json"
    (walls.OUT / output).write_text(json.dumps(report, indent=2) + "\n")
    u.log(f"R19 walls checked {len(mats)} instances and {len(textures)} maps")
