"""Check packaged component names at each untimed GetAll checkpoint."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4] / "Saved/regional-rollout"
NAMES = ("Odd", "FarGate", "HomeAgain", "Field", "Rejoin")
MESH = re.compile(r"\.StaticMesh = /Script/Engine.StaticMesh'/Game/Wolfe6/([^\.]+)\.")


def read_snapshots(path):
    snapshots = []
    with path.open(encoding="utf-8-sig", errors="replace") as log:
        for line in log:
            if 'CSVEvent "CsvExecCommand : GetAll StaticMeshComponent StaticMesh"' in line:
                snapshots.append([])
            elif snapshots and (m := MESH.search(line)):
                snapshots[-1].append(m.group(1))
    return snapshots


def check(label):
    manifest = json.loads((ROOT/"Wolfe6"/label/"verify.json").read_bytes())
    expected = {s["mesh"].rsplit(".", 1)[-1] for s in manifest["sites"].values()}
    pad = {row["name"] for row in manifest["field"]["items"]}
    assert manifest["profile"] == label
    assert len(expected) == (2 if label in ("pairs", "pairlod") else 4)
    assert len(pad) == len(manifest["field"]["items"]) == manifest["field"]["count"]
    if label == "empty":
        assert not pad
    else:
        assert len(pad) == len(expected)*36
        assert {k.split("_", 2)[2] for k in pad} == expected
    path = ROOT/"M7"/(label+"_gtx")
    snapshots = read_snapshots(path/"views.log")
    names = ("Odd", "Field") if label == "empty" else NAMES
    assert len(snapshots) == len(names)
    seen = {}
    for pose, assets in zip(names, snapshots):
        houses = [a for a in assets if not a.startswith(("SM_Near_", "SM_Grid_"))]
        assert len(houses) == len(set(houses))
        resident = set(houses)
        assert resident <= (expected | pad), (pose, resident - expected - pad)
        if pose == "Field":
            assert sum(a.startswith("SM_Grid_") for a in assets) == 1
            assert resident & pad == pad
        elif pose in ("Odd", "HomeAgain", "Rejoin"):
            assert resident & expected == expected
        if pose == "Odd":
            assert not resident & pad
        # An object can survive after unloading until the next garbage collection.
        # GetAll reports object existence, not visibility or actual draw count.
        seen[pose] = (len(resident & expected), len(resident & pad))
    print(label, "street and field components", seen)
    return seen


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks must be enabled")
    for name in sys.argv[1:]:
        check(name)
