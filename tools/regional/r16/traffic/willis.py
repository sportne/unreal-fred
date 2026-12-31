"""Remove the misplaced FMW_Willis ladder after the completed core curb pass.

Run this file with the same UE PythonScript commandlet and rendering flags
as ue_curb.py, FRED_CURB_PLAN=core, no FRED_CURB_KEYS and FRED_CURB set to
willis_apply then willis_verify in a fresh process. Core verification also
checks the corrected mesh once the separate receipt exists.
"""
from collections import Counter
import json
import os
from pathlib import Path
import sys


KEY = "X97Y105"
ASSET = "/Game/World/Regional/CityBlocks/SM_X97Y105_Surface00_af0bae61067e"
STRIPE = "/Game/MarketSquare/Streets/3M2/MI_3M_Stripe"
DROP_HASH = "8be0f5b4b966d5de0d7e9a42c7b8756e54bc199c13a2fb2b991b31482ab67756"
FINAL_HASH = "ab122b2a101c00b3be8ca184a8b6ad69c56be14a79c5929ae6bbf4543d080398"


def selection(curb, data, prior):
    # J778614e (VGIN 2025) supports the crossing across Young, not this
    # older six-rung ladder through the junction at EN (-669.929, -1383.935).
    # Indices apply only to the original export. Match complete rows in UE.
    before, dropped, _, current = data
    assert before["asset"] == ASSET == prior["mesh"] and before["origin_cm"] == [-62500, 137500, 0]
    assert before["labels"][2] == STRIPE and before["uv_count"] == 3
    assert len(current) == prior["count"] == 17868 and curb.digest(b"".join(current)) == prior["stamp"]
    source = (curb.OUT / "input" / (KEY + ".bin")).read_bytes()
    assert curb.digest(source) == before["sha256"]
    fmt = curb.row(3)
    ids = range(5122, 5180)
    assert dropped.isdisjoint(ids)
    rows = [source[i*fmt.size:(i+1)*fmt.size] for i in ids]
    assert curb.digest(b"".join(rows)) == DROP_HASH
    removed = Counter(rows)
    assert len(removed) == 58 and all(fmt.unpack(r)[0] == 2 for r in removed)
    assert Counter(r for r in current if r in removed) == removed
    final = [r for r in current if r not in removed]
    assert len(final) == 17810 and curb.digest(b"".join(final)) == FINAL_HASH
    return removed, final


def publish(path, raw):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(raw)
    assert temp.read_bytes() == raw
    temp.replace(path)


def correct(spec, pin, owner, apply=False):
    import ue_curb as curb

    assert curb.PLAN == "core" and spec["asset"] == pin["mesh"] == ASSET
    curb.validate_owner(KEY, spec, pin, *owner)
    sm = owner[1].static_mesh
    prior = json.loads((curb.CORE / "applied" / (KEY + ".json")).read_bytes())
    data = curb.changes(KEY, spec)
    removed, final = selection(curb, data, prior)
    directory = curb.OUT.parent / "triage"
    receipt = directory / "willis.json"
    backup = directory / "willis_before.uasset"
    mesh = curb.package(ASSET)
    actor = curb.package(pin["owner"]["actor"])

    def check(rows):
        assert sm.get_path_name().split(".")[0] == ASSET
        assert str(curb.E.get_metadata_tag(sm, "R16_Curb")) == prior["stamp"]
        assert curb.digest(actor.read_bytes()) == prior["actor_sha256"] == pin["actor_sha256"]
        assert curb.section_info(sm) == prior["sections"] and curb.settings(sm) == pin["settings"]
        assert sm.get_num_triangles(0) == len(rows) and not curb.EDITOR.has_vertex_colors(sm)
        curb.check_faces(sm, rows, 3)
        curb.check_faces(sm, rows, 3, True)

    original = prior["mesh_sha256"]
    if curb.digest(mesh.read_bytes()) == original:
        assert apply and not receipt.exists() and mesh.stat().st_nlink == 1
        curb.extension_preflight(KEY, spec, pin, sm, data)
        check(data[3])
        directory.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            publish(backup, mesh.read_bytes())
        assert curb.digest(backup.read_bytes()) == original
        dm = curb.read(sm)
        indices = curb.live_indices(bytes(curb.triangles(dm, 3)), curb.row(3).size, removed)
        assert len(indices) == 58
        curb.revise(dm, indices, {}, 3)
        assert dm.get_triangle_count() == len(final)
        curb.write(sm, dm, pin["settings"]["build"])
        check(final)
        assert curb.digest(mesh.read_bytes()) == original
        assert curb.E.save_loaded_asset(sm, False)
    else:
        # Includes a retry interrupted between the package save and receipt.
        check(final)
    current = curb.digest(mesh.read_bytes())
    assert current != original and curb.digest(actor.read_bytes()) == prior["actor_sha256"]
    result = dict(mesh=ASSET, original_sha256=original, mesh_sha256=current, actor_sha256=prior["actor_sha256"],
                  core_stamp=prior["stamp"], drop_sha256=DROP_HASH, dropped=58, stamp=FINAL_HASH, count=len(final))
    if not receipt.exists():
        assert apply and curb.digest(backup.read_bytes()) == original
        publish(receipt, json.dumps(result, indent=2).encode())
    assert json.loads(receipt.read_bytes()) == result
    curb.u.log(f"R16 Willis {KEY} checked source and render, 58 removed, {len(final)} retained, {current}")


def run():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import ue_curb as curb

    u = curb.u
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == curb.ROOT
    mode = os.environ.get("FRED_CURB")
    assert mode in ("willis_apply", "willis_verify") and not os.environ.get("FRED_CURB_KEYS")
    assert curb.PLAN == "core"
    spec = json.loads((curb.CORE / "all_inputs.json").read_bytes())[KEY]
    pin = json.loads((curb.EXT / "inventory.json").read_bytes())[KEY]
    correct(spec, pin, curb.scene({KEY: spec})[KEY], apply=mode == "willis_apply")


if __name__ == "__main__":
    run()
