"""R15A/D/D2/D3. UE Python commandlet, FRED_R15_LOD_MODE=apply or verify.

Optional FRED_R15_FIRST and FRED_R15_LAST select [first,last) among the
198 original CityBlocks building meshes in lexical order. Run in the main
project after checking the original content snapshot and backing it up.
FRED_R15_LOD_VARIANT defaults to A. Use D for the two-step reduction.
Use D2 on verified D assets, then D3 on verified D2 assets. Both apply
and verify require unchanged receipts for each preceding step under
Saved/R15/lod_D and, for D3, Saved/R15/lod_D2.
Use AB or BD after applying and verifying R15B on the original. Each
trial retains its own package receipts.
Use -AllowCommandletRendering -RenderOffscreen -d3d11 for reloads, as
-nullrhi can return uninitialized LOD screen sizes on a cached mesh.
"""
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
import lod

ROOT = HERE.parents[2]
DEST = "/Game/World/Regional/CityBlocks/"
PATTERN = re.compile(r"(SM_[A-Za-z0-9_-]+)_Building[0-9]{2}_([a-f0-9]{12})")


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def trial():
    variant = os.getenv("FRED_R15_LOD_VARIANT", "A")
    if variant not in lod.PROFILES:
        raise ValueError(f"Unknown R15 LOD variant {variant}")
    out = ROOT / "Saved/R15" / ("lod" if variant == "A" else "lod_" + variant)
    assert out.resolve() == out
    return variant, out


def prior_receipt(receipt, variant):
    """Trace any intermediate promotion back to the original D receipt."""
    parent = lod.PROMOTIONS[variant]
    path = receipt.parent.parent / ("lod_" + parent) / receipt.name
    assert path.resolve() == path
    prior = json.loads(path.read_bytes())
    assert all(re.fullmatch("[0-9a-f]{64}", prior[k]) for k in ("before", "after")), path
    if parent in lod.PROMOTIONS:
        original = prior_receipt(path, parent)
        assert prior["before"] == original["before"], path
        assert prior["from_" + lod.PROMOTIONS[parent]] == original["after"], path
        assert prior["result"] == lod.guarded_result(original["result"], parent), path
    return prior


def promote_guard(sm, file, digest, receipt, record, mode, variant="D2"):
    """Accept only the exact preceding input or an already promoted output."""
    prior = prior_receipt(receipt, variant)
    assert prior["result"]["source"]["path"] == sm.get_path_name(), file
    expected = lod.guarded_result(prior["result"], variant)
    from_key = "from_" + lod.PROMOTIONS[variant]
    if record is not None:
        assert record["before"] == prior["before"] and record[from_key] == prior["after"], file
        assert record["result"] == expected, file
        if record["after"] == digest:
            lod.verify(sm, expected, variant)
            return expected
    assert mode == "apply" and digest == prior["after"], file
    result = lod.promote(sm, prior["result"], variant)
    assert sha(file) == digest, file
    if result != prior["result"]:
        assert u.EditorAssetLibrary.save_loaded_asset(sm, False), file
    item = dict(before=prior["before"], after=sha(file), result=result)
    item[from_key] = digest
    assert (item["after"] == digest) == (result == prior["result"]), file
    receipt.write_text(json.dumps(item, allow_nan=False), encoding="utf-8")
    return result


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
    mode = os.environ["FRED_R15_LOD_MODE"]
    assert mode in ("apply", "verify")
    folder = ROOT / "Content" / DEST[6:]
    files = sorted(folder.glob("SM_*_Building??_*.uasset"), key=lambda f: f.stem)
    assert len(files) == 198 and len({PATTERN.fullmatch(f.stem)[1] for f in files}) == 98
    variant, out = trial()
    out.mkdir(parents=True, exist_ok=True)
    first = int(os.getenv("FRED_R15_FIRST", "0"))
    last = int(os.getenv("FRED_R15_LAST", str(len(files))))
    assert 0 <= first < last <= len(files)
    assets = u.EditorAssetLibrary
    totals = {"near": 0, **{k: 0 for k, _, _ in lod.PROFILES[variant]}}

    def count(result):
        for key in totals:
            totals[key] += (result[key] or result["near"])["triangles"]

    pending = []
    for i, file in enumerate(files[first:last], first):
        assert file.resolve() == file and file.stat().st_nlink == 1
        path = DEST + file.stem
        sm = u.load_asset(path)
        assert isinstance(sm, u.StaticMesh) and sm.get_path_name() == path + "." + file.stem
        tag = assets.get_metadata_tag(sm, "CityBlocks")
        assert len(tag) == 64 and tag.startswith(PATTERN.fullmatch(file.stem)[2]), path
        receipt = out / (file.stem + ".json")
        record = json.loads(receipt.read_bytes()) if receipt.exists() else None
        digest = sha(file)
        u.log(f"R15{variant} {mode} {i}/{len(files)} {file.stem}")
        if variant in lod.PROMOTIONS:
            count(promote_guard(sm, file, digest, receipt, record, mode, variant))
        elif mode == "apply" and (not record or record["before"] == digest != record["after"]):
            pending.append((sm, lod.begin(sm, variant), file, digest, receipt))
        else:
            assert record and record["after"] == digest, path
            result = record["result"]
            lod.verify(sm, result, variant)
            count(result)
        # Keep one asset writer, let Unreal compile independent meshes in
        # parallel. Finish and verify the group before releasing references.
        if len(pending) >= 4 or (i + 1) % 20 == 0 or i + 1 == last:
            for mesh, source, target, original, dest in pending:
                result = lod.finish(mesh, source, variant)
                assert sha(target) == original, target
                if result["far"]:
                    assert assets.save_loaded_asset(mesh, False), target
                item = dict(before=original, after=sha(target), result=result)
                dest.write_text(json.dumps(item, allow_nan=False), encoding="utf-8")
                count(result)
            pending.clear()
        if (i+1) % 20 == 0:
            u.SystemLibrary.collect_garbage()
    if first == 0 and last == len(files):
        assert totals["near"] == 16299871, totals
    summary = " ".join(f"{key}={value}" for key, value in totals.items())
    u.log(f"R15{variant} {mode} passed [{first},{last}) {summary}")


if __name__ == "__main__":
    main()
