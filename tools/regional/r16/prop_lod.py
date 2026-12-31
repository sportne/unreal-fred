"""R16 shared tree and streetlamp distance models. Desktop Python: prepare or restore. UE PythonScript: apply then verify.

See prop_lod.md. Never save an actor, map, material or R5 handoff asset.
"""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "tools/regional/r15")]
from lod import PLAYER_PROJECTION
from prop_shape import measure, check_shape

BASE = "/Game/Streetscape/"
TREES = ("SM_Fred_StreetTree", "SM_Fred_BroadTree")
LAMP = ("SM_Fred_CurbLantern",)
PROFILE = os.getenv("FRED_R16_PROP_SET", "all")
NAMES = {"trees": TREES, "lamp": LAMP, "all": TREES + LAMP}[PROFILE]
OUT = ROOT / "Saved/R16/proplod" / ("trial_" + PROFILE)
COUNTS = dict(zip(TREES + LAMP, ([7188, 7548], [15438, 15984], [8228, 8, 476])))
ALPHA = "f6628eea545a44603078432b68e95102b93d788a499687df2e9efdf71265c661"


def digest(path):
    assert path.resolve() == path and path.stat().st_nlink == 1, path
    return sha256(path.read_bytes()).hexdigest()


def package(name):
    path = ROOT / "Content/Streetscape" / (name + ".uasset")
    assert list(path.parent.glob(name + ".*")) == [path], path
    return path


def originals():
    src = ROOT / "tools/phase4a"
    published = json.loads((src / "published.json").read_bytes())["packages"]
    base = json.loads((src / "junction_base.json").read_bytes())
    pins = {k: published[k + ".uasset"] for k in NAMES}
    for k in NAMES:
        assert pins[k] == base["Content/Streetscape/" + k + ".uasset"]
    return pins


def write(file, data):
    assert file.resolve() == file
    with file.open("xb") as f:
        f.write(data)


def report(name, data):
    write(OUT / (name + ".json"), json.dumps(data, indent=2, allow_nan=False).encode())


def prepare(pins):
    for k in NAMES:
        assert digest(package(k)) == pins[k], k
    if NAMES != LAMP:
        from PIL import Image
        with Image.open(ROOT / "Art/MarketSquare/3I/T_MSG_Sprays.png") as image:
            alpha = image.getchannel("A").tobytes()
        assert sha256(alpha).hexdigest() == ALPHA
    OUT.mkdir(parents=True)
    if NAMES != LAMP:
        write(OUT / "alpha.bin", alpha)
    for k in NAMES:
        backup = OUT / package(k).name
        write(backup, package(k).read_bytes())
        assert digest(backup) == pins[k]
    report("originals", {BASE+k: pins[k] for k in NAMES})


def restore(pins):
    # No unknown successor may be overwritten. Check the whole set first.
    pending = {}
    for k in NAMES:
        path = package(k)
        current = digest(path)
        if current != pins[k]:
            row = json.loads((OUT / (k+".json")).read_bytes())
            assert row["before"] == pins[k] and row["after"] == current, path
            pending[path] = current
    for path, current in pending.items():
        temp = OUT / (path.stem + ".restore")
        write(temp, (OUT / path.name).read_bytes())
        assert digest(temp) == pins[path.stem] and digest(path) == current
        temp.replace(path)
    assert {k: digest(package(k)) for k in NAMES} == pins


def levels(tree, bounds):
    """Margin from the placement pivot. Use the rebuilt bounds as in R15D3."""
    radius, offset = bounds["radius"], math.hypot(*bounds["origin"])
    assert radius > 0 and offset <= radius + 1
    # Protect both the player and narrower benchmark. Round down to the
    # 1/1024 ISM comparison grid. Reserve 75% scale for the small trees.
    targets = ((.46, 7600, .75), (.18, 17500, 1)) if tree else ((.30, 2400, 1), (.12, 7000, 1))
    result = [(1., 2.)]
    for fraction, distance, scale in targets:
        size = math.floor(1024 * PLAYER_PROJECTION * radius / (distance/scale + offset + 1)) / 1024
        assert 0 < size < result[-1][1]
        assert scale*(PLAYER_PROJECTION*radius/size - offset) >= distance
        result.append((fraction, size))
    return result


def bounds(sm):
    b = sm.get_bounds()
    return dict(radius=b.sphere_radius, origin=list(b.origin.to_tuple()), extent=list(b.box_extent.to_tuple()))


def faces(sm, index):
    import unreal as u
    read = u.GeometryScriptMeshReadLOD()
    read.set_editor_property("lod_type", u.GeometryScriptLODType.RENDER_DATA)
    read.set_editor_property("lod_index", index)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    assert dm.get_triangle_count() == sm.get_num_triangles(index)
    channels = dm.get_num_uv_sets()
    assert channels
    for i in range(dm.get_triangle_count()):
        slot, valid = dm.get_triangle_material_id(i)
        ok, *xyz = dm.get_triangle_positions(i)
        _, *normals, good = dm.get_triangle_normals(i)
        assert valid and ok and good and 0 <= slot < sm.get_num_sections(0)
        uv = []
        for channel in range(channels):
            *coords, valid = dm.get_triangle_u_vs(channel, i)
            assert valid
            uv.extend(p.to_tuple() for p in coords)
        yield slot, [p.to_tuple() for p in xyz], uv, [p.to_tuple() for p in normals]


def near(sm, editor, tree, alpha):
    assert sm.get_editor_property("lod_for_collision") == 0
    assert editor.get_lod_reduction_settings(sm, 0).get_editor_property("percent_triangles") == 1.
    slots = sm.get_editor_property("static_materials")
    expected = (["M_MSG_Bark", "M_MSG_Leaf"] if tree else
                ["M_Fred_LanternCast", "M_Fred_LanternGlass", "M_Fred_LanternOpal"])
    assert len(slots) == len(expected) == sm.get_num_sections(0)
    assert [sm.get_material(i).get_name() for i in range(len(slots))] == expected
    body = sm.get_editor_property("body_setup")
    collision = None if not body else dict(
        trace=str(body.get_editor_property("collision_trace_flag")),
        double_sided=body.get_editor_property("double_sided_geometry"),
        simple=editor.get_simple_collision_count(sm), convex=editor.get_convex_collision_count(sm))
    signature, masks = measure(faces(sm, 0), tree, alpha)
    assert signature["triangles"] == COUNTS[sm.get_name()], signature
    signature.update(collision=collision, sections=[editor.is_section_collision_enabled(sm, 0, i)
                                                  for i in range(len(slots))],
                     materials=[sm.get_material(i).get_path_name() for i in range(len(slots))])
    return signature, masks


def build(sm, editor, tree):
    import unreal as u
    options = u.StaticMeshReductionOptions()
    options.set_editor_property("auto_compute_lod_screen_size", False)
    rows = []
    for fraction, size in levels(tree, bounds(sm)):
        row = u.StaticMeshReductionSettings()
        row.set_editor_property("percent_triangles", fraction)
        row.set_editor_property("screen_size", size)
        rows.append(row)
    options.set_editor_property("reduction_settings", rows)
    assert editor.set_lods(sm, options) == 3 and sm.get_num_triangles(2) > 0
    assert editor.set_lod_screen_sizes(sm, [size for _, size in levels(tree, bounds(sm))])


def inspect(sm, editor, tree, alpha, original):
    import unreal as u
    assert editor.get_lod_count(sm) == 3 and not sm.is_lod_screen_size_auto_computed()
    source = near(sm, editor, tree, alpha)
    assert source[0] == original["near"], (sm.get_name(), "LOD0 or collision changed")
    rendered = bounds(sm)
    for attr in ("origin", "extent"):
        assert math.dist(rendered[attr], original["bounds"][attr]) < 15, rendered
    profile = levels(tree, rendered)
    sizes = list(editor.get_lod_screen_sizes(sm))
    assert sizes == [size for _, size in profile], sizes
    result = dict(source=original, rendered=rendered, screen_sizes=sizes, reduced=[])
    for i, (fraction, _) in enumerate(profile):
        mapping = [editor.get_lod_material_slot(sm, i, j) for j in range(sm.get_num_sections(i))]
        assert mapping == list(range(len(source[0]["materials"]))), mapping
        if i:
            reduction = editor.get_lod_reduction_settings(sm, i)
            assert reduction.get_editor_property("base_lod_model") == 0
            assert abs(reduction.get_editor_property("percent_triangles") - fraction) < 1e-6
            assert abs(sm.get_num_triangles(i) - fraction * sm.get_num_triangles(0)) < 10
            candidate = measure(faces(sm, i), tree, alpha)
            u.log(f"R16 prop {sm.get_name()} LOD{i} {candidate[0]}")
            check_shape(source, i, candidate)
            if tree:
                u.log(f"R16 leaf {sm.get_name()} LOD{i} mass {candidate[0]['leaf_ratio']} overlap {candidate[0]['leaf_overlap']}")
            result["reduced"].append(candidate[0])
    return result


def commandlet(pins):
    import unreal as u
    args = u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in args and "-allowcommandletrendering" in args and "-nullrhi" not in args
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    mode = os.environ["FRED_R16_PROP_MODE"]
    assert mode in ("apply", "verify")
    alpha = None
    if NAMES != LAMP:
        assert digest(OUT / "alpha.bin") == ALPHA
        alpha = (OUT / "alpha.bin").read_bytes()
    apply = mode == "apply"
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    if apply:
        assert all(digest(package(k)) == pins[k] and not (OUT / (k+".json")).exists() for k in NAMES)
    else:
        prior = json.loads((OUT / "apply.json").read_bytes())
        assert prior["pid"] != os.getpid()
    pending = {}
    for k in NAMES:
        u.log(f"R16 prop {mode} {k}")
        sm = u.load_asset(BASE+k)
        assert isinstance(sm, u.StaticMesh) and sm.get_path_name() == BASE+k+"."+k
        tree = k in TREES
        if apply:
            assert editor.get_lod_count(sm) == 1
            original = dict(near=near(sm, editor, tree, alpha)[0], bounds=bounds(sm))
            build(sm, editor, tree)
        else:
            record = json.loads((OUT / (k+".json")).read_bytes())
            assert record["before"] == pins[k] and record["after"] == digest(package(k)) == prior["packages"][BASE+k]
            original = record["result"]["source"]
        result = inspect(sm, editor, tree, alpha, original)
        if not apply:
            assert result == record["result"], k
        pending[k] = sm, result
    # All geometry and material checks finish before the first write.
    if apply:
        for k, (sm, result) in pending.items():
            assert digest(package(k)) == pins[k]
            assert u.EditorAssetLibrary.save_loaded_asset(sm, False)
            after = digest(package(k))
            assert after != pins[k]
            report(k, dict(before=pins[k], after=after, result=result))
    packages = {BASE+k: digest(package(k)) for k in NAMES}
    if not apply:
        assert packages == prior["packages"]
    report(mode, dict(pid=os.getpid(), packages=packages))
    u.log(f"R16 prop {mode} passed {packages}")


if __name__ == "__main__":
    if not __debug__ or OUT.resolve() != OUT:
        raise RuntimeError("Enable assertions and use an unlinked trial folder")
    pins = originals()
    if sys.argv[1:] == ["prepare"]:
        prepare(pins)
    else:
        for k in NAMES:
            assert digest(OUT / package(k).name) == pins[k], k
        if sys.argv[1:] == ["restore"]:
            restore(pins)
        else:
            commandlet(pins)
