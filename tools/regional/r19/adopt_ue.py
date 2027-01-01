"""R19 adoption commandlet. Only the towpath mask requires a new UE package."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R19/adopt"
sys.path[:0] = [str(HERE), str(HERE.parent / "r18")]
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if not __debug__ or project != ROOT or "-run=pythonscript" not in u.SystemLibrary.get_command_line().lower().split():
    raise RuntimeError("Use the production PythonScript commandlet with assertions enabled")
import ue_detail as d
import ue_transitions as paths

MASK = OUT / "T_R19_Shoulders.png"
TEXTURE = d.DEST + "/" + MASK.stem
DIGEST = "711bbd7f40fb12415ca117d6a3b9c80060f7dd0def588fdfd0c613e4425fccd1"


def mask(install=False):
    assert MASK.resolve() == MASK and sha256(MASK.read_bytes()).hexdigest() == DIGEST
    settings = dict(compression_settings=u.TextureCompressionSettings.TC_BC7,
                    srgb=False, compression_no_alpha=True, flip_green_channel=False,
                    address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP,
                    virtual_texture_streaming=False, never_stream=True,
                    mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    if install:
        target = ROOT / "Content" / (TEXTURE[6:] + ".uasset")
        assert target.resolve() == target and not target.exists() and not d.E.does_asset_exist(TEXTURE)
        task = d.props(u.AssetImportTask(), filename=str(MASK), destination_path=d.DEST,
                       automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and tex.get_path_name().split(".")[0] == TEXTURE
        d.E.set_metadata_tag(d.props(tex, **settings), paths.TAG, DIGEST)
        assert d.E.save_loaded_asset(tex, False)
    tex = u.load_asset(TEXTURE)
    assert d.E.get_metadata_tag(tex, paths.TAG) == DIGEST
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (2048, 2048)
    assert all(tex.get_editor_property(k) == v for k, v in settings.items())
    return tex


def verify():
    import struct
    import adopt as a
    import ue_finishes as brick
    import ue_shore as shore
    import ue_margins as margins
    os.environ["FRED_CORRIDORS"] = "probe"
    from ue_corridors import source, pkg

    pilot = a.ADDED | {TEXTURE}
    registry = u.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    options = u.AssetRegistryDependencyOptions()
    refs = set()
    for k in sorted(a.selection() | pilot):
        value = u.load_asset(k)
        assert value and pkg(value) == k, k
        deps = {str(p) for p in registry.get_dependencies(k, options) if str(p).startswith("/Game/")}
        refs.update(deps)
    assert {p for p in refs if p.startswith(a.PILOT)} == pilot, refs
    missing = {p for p in refs if not d.E.does_asset_exist(p)}
    assert not missing, missing
    u.log(f"R19 adoption verified {len(refs)} unique direct game dependencies")

    tex = mask()
    ground = u.load_asset(a.GROUND)
    for k in a.INSTANCES:
        assert u.load_asset(k).get_editor_property("parent") == ground
    assert u.load_asset(a.INSTANCE).get_editor_property("parent") == u.load_asset(a.PARENT)
    assert brick.pair(u, a.BRICK, u.load_asset(a.BRICK)) == a.BRICKS
    for tag, code in [(d.TAG, d.CODE), (margins.TAG, margins.SOFT), (paths.TAG, paths.CODE)]:
        assert d.E.get_metadata_tag(ground, tag) == sha256(code.encode()).hexdigest(), tag
    base = d.M.get_material_property_input_node(ground, d.MP.MP_BASE_COLOR)
    assert base.get_editor_property("code").replace("\r\n", "\n") == paths.CODE
    soft, _, relief, edge = d.M.get_inputs_for_material_expression(ground, base)
    assert soft.get_editor_property("code").replace("\r\n", "\n") == margins.SOFT
    assert edge.get_editor_property("texture") == tex
    assert pkg(relief.get_editor_property("texture")) == a.RELIEF
    pool = u.load_asset(a.POOL)
    assert pool.get_num_triangles(0) == 29182 and pkg(pool.get_material(3)) == a.INSTANCE
    _, slots, ok = source(pool).get_all_triangle_material_i_ds()
    assert ok and list(u.GeometryScript_List.convert_index_list_to_array(slots)).count(3) == 5120
    join = d.M.get_material_property_input_node(u.load_asset(a.PARENT), d.MP.MP_BASE_COLOR)
    assert isinstance(join, u.MaterialExpressionLinearInterpolate)
    _, blend, _ = d.M.get_inputs_for_material_expression(u.load_asset(a.PARENT), join)
    assert blend.get_editor_property("code").replace("\r\n", "\n") == shore.CODE
    u.log("R19 adoption graph and pool checks passed")

    pack = struct.Struct("<I18f").pack
    for folder in (OUT.parent, OUT.parent / "bank"):
        report = json.loads((folder / "study.json").read_bytes())
        checked = 0
        for name, row in report["meshes"].items():
            mesh = u.load_asset(row["mesh"])
            assert mesh.get_num_triangles(0) == row["count"]
            dm = source(mesh)
            _, ids, ok = dm.get_all_triangle_material_i_ds()
            slots = list(u.GeometryScript_List.convert_index_list_to_array(ids)) if ok else [0]*dm.get_triangle_count()
            data = bytearray()
            for face, slot in enumerate(slots):
                if slot != row.get("slot", 0):
                    continue
                valid, *xyz = dm.get_triangle_positions(face)
                _, *ns, good = dm.get_triangle_normals(face)
                assert valid and good
                data.extend(pack(face, *(v for vec in xyz + ns for v in vec.to_tuple())))
                checked += 1
            assert data == (folder / (name + "-after.bin")).read_bytes(), name
        assert checked == report["summary"]["faces"]
        u.log(f"R19 adoption {checked} ground faces match study coordinates and normals")


mode = os.environ["FRED_R19_ADOPT"]
if mode == "mask":
    mask(True)
elif mode == "verify":
    verify()
else:
    raise ValueError(mode)
u.log(f"R19 adoption {mode} complete")
