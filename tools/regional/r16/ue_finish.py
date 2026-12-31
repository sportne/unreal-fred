"""R16 native streamed finish cells. Run with -run=PythonScript.

FRED_R16_MODE=assets, install, verify in separate sessions. Use packaged
maps directly after installation. Nothing in Saved is read by the game.

For a geometry-only revision, copy the verified pack/inputs.json to
pack/previous_inputs.json before repacking. Keep install.json, verify.json
and the old assets in place through the next install and clean verification.
To extend coverage, also copy the original Finish_*.bin to pack/previous_faces/
before repacking and set FRED_R16_ADD_PAINT=1 for assets and install. This
allows new paint slots and cells only when all old faces survive unchanged.
"""
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "baseline"))
MODE = os.environ["FRED_R16_MODE"]
os.environ["FRED_BLOCKS_MODE"] = MODE
import ue_blocks as b
from ue_blocks import d, dt, A, W, E

# Same native mesh writer, instance transforms and reload checks as CityBlocks,
# with a disjoint directory, component tag and World Partition actor prefix.
TAG = "StreetFinish"
b.TAG = dt.TAG = TAG
OUT = b.OUT = d.OUT = d.ROOT / "Saved/R16/pack"
d.DEST = "/Game/World/Regional/StreetFinish"
WHITE = "/Game/MarketSquare/Streets/3M2/MI_3M_Stripe"
YELLOW = d.DEST + "/MI_R16_Center"


def paint(stock):
    """Matte yellow with the existing stripe's aggregate, normals and UV scale."""
    m = u.MaterialEditingLibrary
    tint = u.LinearColor(.84, .48, .046, 1)
    if MODE == "assets" and not E.does_asset_exist(YELLOW):
        assert not (d.ROOT / d.filename(YELLOW)).exists()
        mat = E.duplicate_asset(WHITE, YELLOW)
        assert mat and m.set_material_instance_vector_parameter_value(mat, "Tint", tint)
        m.update_material_instance(mat)
        E.set_metadata_tag(mat, TAG, WHITE)
        assert E.save_loaded_asset(mat, False)
    mat = u.load_asset(YELLOW)
    assert mat and E.get_metadata_tag(mat, TAG) == WHITE
    assert mat.get_editor_property("parent") == stock[WHITE].get_editor_property("parent")
    actual = m.get_material_instance_vector_parameter_value(mat, "Tint")
    assert max(abs(getattr(actual, k) - getattr(tint, k)) for k in ("r", "g", "b")) < .001
    stock[YELLOW] = mat


def faces(folder, key, row):
    """Material path, not slot number, identifies a face across two packs."""
    assert row.keys() == {"sha", "slots", "triangles"}
    raw = (folder / (key + ".bin")).read_bytes()
    assert d.digest(raw) == row["sha"] and len(raw) == row["triangles"] * 96, key
    names = [m for m, _ in row["slots"]]
    assert names == sorted(set(names)) and names, key
    result = Counter()
    start = 0
    for material, count in row["slots"]:
        assert count > 0
        end = start + 96 * count
        result.update((material, raw[i:i+96]) for i in range(start, end, 96))
        start = end
    assert start == len(raw)
    return result


def check_additions(previous, plan):
    assert dict(previous, cells=plan["cells"], meshes=plan["meshes"]) == plan
    assert previous["meshes"].keys() <= plan["meshes"].keys()
    for cell, spec in previous["cells"].items():
        assert plan["cells"][cell] == spec, cell
    added = plan["cells"].keys() - previous["cells"].keys()
    assert plan["meshes"].keys() - previous["meshes"].keys() == {"Finish_" + c for c in added}
    for cell in added:
        match = re.fullmatch(r"X([1-9][0-9]*)Y([1-9][0-9]*)", cell)
        assert match, cell
        pivot = [(int(v) - 100) * 30_000 + 15_000 for v in match.groups()] + [0]
        key = "Finish_" + cell
        group = dict(mesh=key, ids=[], shadow=False, distance=55_000)
        assert plan["cells"][cell] == dict(pivot=pivot, groups={key: group}), cell
    for key, new in plan["meshes"].items():
        old = previous["meshes"].get(key)
        if old == new:
            continue
        before = faces(OUT / "previous_faces", key, old) if old else Counter()
        after = faces(OUT, key, new)
        assert not before - after, (key, "Removed, altered or reassigned a face")
        extra = after - before
        assert extra and all(m in (WHITE, YELLOW) for m, _ in extra), key
        assert all(after[face] == 1 for face in extra), (key, "Repeated paint")


def revision_inputs(plan, digest):
    """Validate the entire extension before creating assets or touching actors."""
    adding = os.environ.get("FRED_R16_ADD_PAINT", "0")
    assert adding in ("0", "1")
    if MODE == "verify" or (MODE == "assets" and adding == "0"):
        return None, None
    receipt = OUT / "install.json"
    if not receipt.exists():
        assert adding == "0", "Paint extension needs a verified installation"
        return None, None
    expected = d.read(receipt)
    if digest == expected["input_sha"]:
        return expected, None
    assert expected == d.read(OUT / "verify.json"), "Previous installation was not verified"
    raw = (OUT / "previous_inputs.json").read_bytes()
    assert d.digest(raw) == expected["input_sha"], "Wrong previous R16 inputs"
    previous = json.loads(raw)
    assert expected["actors"].keys() == {TAG + "_" + c for c in previous["cells"]}
    assert all(a["package"] for a in expected["actors"].values())
    if adding == "1":
        check_additions(previous, plan)
    else:
        assert previous["meshes"].keys() == plan["meshes"].keys()
        assert dict(previous, meshes=plan["meshes"]) == plan, "Only surface geometry can change"
        for key, old in previous["meshes"].items():
            new = plan["meshes"][key]
            assert [m for m, _ in old["slots"]] == [m for m, _ in new["slots"]], key
    return expected, previous


def revisions(plan, meshes, report, expected, previous):
    changes = {}
    if previous is None:
        return changes
    for key, new in plan["meshes"].items():
        old = previous["meshes"].get(key)
        if new == old:
            continue
        assert key.startswith("Finish_")
        cell = key.removeprefix("Finish_")
        label = TAG + "_" + cell
        group = plan["cells"][cell]["groups"][key]
        assert group["mesh"] == key and not group["ids"]
        assert new.keys() == {"sha", "slots", "triangles"}
        if old is not None:
            # Reuse the native asset check for the old signature, metadata and slots.
            assert old.keys() == new.keys()
            checked = {}
            before = b.mesh(key, old, meshes, checked)
            (path, signature), = checked.items()
            assert expected["assets"].pop(path) == signature
            binding = expected["actors"][label]["groups"][key]
            assert binding["mesh"] == before.get_path_name()
            assert binding["materials"] == [meshes[m].get_path_name() for m, _ in old["slots"]]
            changes[label] = (key, before)
        else:
            assert label not in expected["actors"]
            binding = dict(collision="NoCollision", distance=group["distance"], placements=[])
            expected["actors"][label] = dict(package=None, groups={key: binding})
        after = meshes[key]
        dt.readback(after, dt.read_faces(key, new))
        path = after.get_path_name().split(".")[0]
        assert path not in expected["assets"]
        expected["assets"][path] = report["assets"][path]
        binding["mesh"] = after.get_path_name()
        binding["materials"] = [meshes[m].get_path_name() for m, _ in new["slots"]]
    expected["input_sha"] = report["input_sha"]
    return changes


def bind(plan, meshes, report, expected, changes):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    cells = {TAG + "_" + key: spec for key, spec in plan["cells"].items()}
    descs = [a for a in W.get_actor_descs() if str(a.label).startswith(TAG + "_")]
    labels = {str(a.label): a for a in descs}
    assert len(labels) == len(descs) and labels.keys() <= cells.keys()
    if descs:
        W.load_actors([a.guid for a in descs])
    actors = [a for a in A.get_all_level_actors() if a.get_actor_label().startswith(TAG + "_")]
    loaded = {a.get_actor_label(): a for a in actors}
    assert len(loaded) == len(actors) and loaded.keys() == labels.keys()
    if expected is not None:
        assert cells.keys() == expected["actors"].keys()
        existing = {k: a["package"] for k, a in expected["actors"].items() if a["package"] is not None}
        assert {k: str(a.actor_package) for k, a in labels.items()} == existing
    save = []
    for label, spec in cells.items():
        if label in changes:
            key, before = changes[label]
            actor = loaded[label]
            c, = [c for c in actor.get_components_by_class(u.StaticMeshComponent) if c.component_has_tag(key)]
            assert not isinstance(c, dt.ISM) and not c.get_editor_property("override_materials")
            if c.static_mesh != meshes[key]:
                # Check the original actor, pivot, component and every sibling before editing.
                assert c.static_mesh == before, label
                b.cell(actor, label, spec, plan, {**meshes, key: before}, report, save)
                actor.modify()
                c.modify()
                assert c.set_static_mesh(meshes[key]), label
                save.append(actor.get_package())
        actor, data = b.cell(loaded.get(label), label, spec, plan, meshes, report, save)
        package = actor.get_package().get_name()
        assert package.startswith(d.ACTORS)
        file = d.ROOT / d.filename(package)
        assert file.resolve() == file
        if label in labels:
            assert labels[label].is_spatially_loaded and str(labels[label].actor_package) == package
            assert file.stat().st_nlink == 1
        else:
            assert MODE == "install" and not file.exists()
            if expected is not None:
                assert expected["actors"][label]["package"] is None
                expected["actors"][label]["package"] = package
        report["actors"][label] = dict(package=package, **data)
    assert len(set(a["package"] for a in report["actors"].values())) == len(cells)
    if expected is not None:
        assert report == expected, "Unexpected R16 package, asset or component change"
    if save:
        assert MODE == "install" and u.EditorLoadingAndSavingUtils.save_packages(save, False)


def main():
    assert __debug__ and MODE in ("assets", "install", "verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == d.ROOT
    raw = (OUT / "inputs.json").read_bytes()
    plan = json.loads(raw)
    report = dict(input_sha=d.digest(raw), actors={}, assets={})
    expected, previous = revision_inputs(plan, report["input_sha"])
    stock = b.checked_stock(plan)
    if any(s == YELLOW for r in plan["meshes"].values() for s, n in r["slots"]):
        paint(stock)
    meshes = dict(stock)
    for key, row in sorted(plan["meshes"].items()):
        meshes[key] = b.mesh(key, row, stock, report["assets"])
        if MODE == "verify":
            # Small enough to check every source and rendered face, including
            # the center paint, campus walk and verge material assignments.
            dt.readback(meshes[key], dt.read_faces(key, row))
    if MODE != "assets":
        changes = revisions(plan, meshes, report, expected, previous)
        cylinder = "/Engine/BasicShapes/Cylinder"
        if any(r["mesh"] == cylinder for r in plan["placements"].values()):
            meshes[cylinder] = u.load_asset(cylinder)
            assert meshes[cylinder]
            plan["meshes"][cylinder] = dict(hidden=True)
        bind(plan, meshes, report, expected, changes)
        if MODE == "verify":
            assert report == d.read(OUT / "install.json")
    d.write(OUT / (MODE + ".json"), report)
    u.log(f"R16 finishes {MODE} checked {len(plan['meshes'])} meshes and {len(report['actors'])} actors")


if __name__ == "__main__":
    main()
