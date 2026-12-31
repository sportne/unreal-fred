"""R15B UE Python commandlet. Run on the original CityBlocks after backup.

FRED_R15_SECTIONS_MODE=apply or verify. Optional FRED_R15_FIRST/LAST select
a half-open range among the 54 multi-part owners in lexical order. Apply
before adding any generated LODs. Verify on a fresh reload after saving.
"""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sections

ROOT = HERE.parents[2]
DEST = "/Game/World/Regional/CityBlocks/"
OUT = ROOT / "Saved/R15/sections"
PATTERN = re.compile(r"(SM_[A-Za-z0-9_-]+)_Building([0-9]{2})_([a-f0-9]{12})")


def hashes(files):
    return {f.stem: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}


def load(file):
    path = DEST + file.stem
    assert file.resolve() == file and file.stat().st_nlink == 1
    sm = u.load_asset(path)
    assert isinstance(sm, u.StaticMesh) and sm.get_path_name() == path + "." + file.stem
    tag = u.EditorAssetLibrary.get_metadata_tag(sm, "CityBlocks")
    assert len(tag) == 64 and tag.startswith(PATTERN.fullmatch(file.stem)[3]), path
    return sm


def run(files, mode, receipt):
    # UE saves one asset at a time. A failed write must never turn a
    # partially consolidated owner into input for another consolidation.
    pending = receipt.with_suffix(".pending")
    record = json.loads(receipt.read_bytes()) if receipt.exists() else None
    meshes = [load(file) for file in files]
    digest = hashes(files)
    if pending.exists() and json.loads(pending.read_bytes()) != digest:
        raise RuntimeError(f"Interrupted save. Restore the entire owner from backup: {pending}")
    if mode == "apply" and (not record or record["before"] == digest != record["after"]):
        result = sections.apply(meshes)
        pending.write_text(json.dumps(digest), encoding="utf-8")
        for sm in meshes:
            if sm.get_name() in result["edits"]:
                assert u.EditorAssetLibrary.save_loaded_asset(sm, False), sm.get_path_name()
        record = dict(before=digest, after=hashes(files), result=result)
        assert {name for name in digest if digest[name] != record["after"][name]} == result["edits"].keys()
        receipt.write_text(json.dumps(record, allow_nan=False), encoding="utf-8")
        pending.unlink()
    else:
        assert record and record["after"] == digest, receipt
        result = record["result"]
        sections.verify(meshes, result)
    return result


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    mode = os.environ["FRED_R15_SECTIONS_MODE"]
    assert mode in ("apply", "verify")
    folder = ROOT / "Content" / DEST[6:]
    files = sorted(folder.glob("SM_*_Building??_*.uasset"), key=lambda f: f.stem)
    groups = defaultdict(list)
    for file in files:
        owner, index, _ = PATTERN.fullmatch(file.stem).groups()
        assert int(index) == len(groups[owner])
        groups[owner].append(file)
    owners = sorted(name for name, paths in groups.items() if len(paths) > 1)
    assert len(files) == 198 and len(groups) == 98 and len(owners) == 54
    assert OUT.resolve() == OUT
    OUT.mkdir(parents=True, exist_ok=True)
    first = int(os.getenv("FRED_R15_FIRST", "0"))
    last = int(os.getenv("FRED_R15_LAST", str(len(owners))))
    assert 0 <= first < last <= len(owners)
    before = after = triangles = moved = 0
    for i, owner in enumerate(owners[first:last], first):
        u.log(f"R15B {mode} {i}/{len(owners)} {owner}")
        result = run(groups[owner], mode, OUT / (owner + ".json"))
        before += result["before"]
        after += result["after"]
        triangles += result["triangles"]
        moved += result["moved"]
        u.log(f"R15B {owner} sections {result['before']} -> {result['after']}")
        u.SystemLibrary.collect_garbage()
    if first == 0 and last == len(owners):
        assert triangles == 13917564 and before == 3319
    u.log(f"R15B {mode} passed [{first},{last}) {before} -> {after}, {moved}/{triangles} faces moved")


if __name__ == "__main__":
    main()
