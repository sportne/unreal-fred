"""Promote the revised R19 study from a clean R18 baseline with the editor closed.

Run transitions.py --towpath-only after the final study, then adopt.py promote.
Both promote and verify need the temporary study readbacks in Saved/R19.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from trial import HERE, EDITOR, ROOT, SANDBOX
from ue_finishes import BRICK
from ue_shore import POOL, INSTANCE, PARENT

OUT = ROOT / "Saved/R19/adopt"
PILOT = "/Game/R19Pilot/"
GROUND = PILOT + "M_R19_GroundPage"
RELIEF = PILOT + "T_R19_GroundRelief"
MASK = PILOT + "T_R19_Shoulders"
BRICKS = tuple(PILOT + "Finishes/T_R19_BrickField_" + k for k in "CN")
ADDED = {PARENT, INSTANCE, GROUND, RELIEF, *BRICKS}
INSTANCES = {"/Game/RegionalGround/MI_Ground_" + k for k in ("Core", "C314", "C315", "C320", "C321")}
BANK = "/Game/World/Regional/Corridors/SM_R18_Canal_Banks_C320"
BASE = "133dff1042401830feaf7625a65a7fa8f5f8925c"
SELECTION_SHA = "7e8ebb084b1764c6b43422e9cff5b2bd8742ff399feeaa51565247f244e6d407"


def command(mode):
    log = OUT / (mode + ".log")
    flags = ["-run=PythonScript", "-script=" + str(HERE / "adopt_ue.py"), "-AllowCommandletRendering",
             "-RenderOffscreen", "-d3d11", "-NoTraceServer", "-UDPMESSAGING_TRANSPORT_ENABLE=false",
             "-ModelContextProtocolPort=8887", "-NoLiveCoding", "-NoAnalytics", "-NoAssetRegistryCache",
             "-unattended", "-nop4", "-nosound", "-nosplash", "-nosaveconfig", "-NoAutoSave",
             "-corelimit=10", "-abslog=" + str(log)]
    with log.with_suffix(".out").open("wb") as f:
        subprocess.run([EDITOR, ROOT / "Fredericksburg.uproject", *flags], cwd=ROOT,
                       env=dict(os.environ, FRED_R19_ADOPT=mode), timeout=900,
                       stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
                       check=True)
    assert "R19 adoption " + mode + " complete" in log.read_text(errors="replace")


def selection():
    rows = json.loads((OUT.parent / "study.json").read_bytes())["meshes"]
    terrain = {row["mesh"] for row in rows.values()}
    assert len(rows) == len(terrain) == 94
    assert {row["materials"][0] for row in rows.values()} == INSTANCES
    packages = terrain | INSTANCES | {BRICK, POOL, BANK} | ADDED
    assert sha256("\n".join(sorted(packages)).encode()).hexdigest() == SELECTION_SHA
    return packages


def asset(package):
    assert package.startswith("/Game/") and ".." not in package
    return Path("Content") / (package[6:] + ".uasset")


def digest(path):
    assert path.resolve() == path and path.stat().st_nlink == 1 and path.stat().st_size > 1024, path
    return sha256(path.read_bytes()).hexdigest()


def promote():
    if not __debug__:
        raise RuntimeError("Adoption requires assertions")
    selected = sorted(selection())
    originals = sorted(set(selected) - ADDED)
    specs = "".join(f"{BASE}:{asset(p).as_posix()}\n" for p in originals)
    pointers = subprocess.check_output(["git", "cat-file", "--batch"], cwd=ROOT, input=specs.encode())
    hashes = re.findall(r"^oid sha256:([a-f0-9]{64})$", pointers.decode(), re.M)
    prior = dict(zip(originals, hashes, strict=True))
    study = {k: digest(SANDBOX / asset(k)) for k in selected}
    assert SANDBOX.resolve() == SANDBOX and OUT.resolve() == OUT
    for k in selected:
        target = ROOT / asset(k)
        assert target.resolve() == target
        if k in prior:
            assert digest(target) == prior[k] and prior[k] != study[k], k
        else:
            assert not target.exists()
    # Never copy the combined UMW/towpath mask, even temporarily.
    assert not (ROOT / asset(MASK)).exists()
    command("mask")
    mask = digest(ROOT / asset(MASK))
    assert mask != digest(SANDBOX / asset(MASK))
    for k in selected:
        target = ROOT / asset(k)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SANDBOX / asset(k), target)
        assert digest(target) == study[k]
    report = dict(before=prior, after=study | {MASK: mask})
    (OUT / "changes.json").write_text(json.dumps(report, indent=2) + "\n")
    print(len(prior), "replacements,", len(ADDED) + 1, "new packages")


if __name__ == "__main__":
    assert __debug__ and sys.argv[1:] in (["promote"], ["verify"])
    if sys.argv[1] == "promote":
        promote()
    command("verify")
