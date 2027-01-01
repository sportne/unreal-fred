"""Compare an R18 install with the city captured before any corridor writes."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R18"
sys.path.insert(0, str(HERE.parent / "baseline"))
import increment as base
import package

stage = base.stage
FOLDER = "Content/World/Regional/Corridors/"


def inventory():
    return {"Content/" + k: v for k, v in stage.inventory(ROOT / "Content", True).items()}


def name(pkg):
    assert pkg.startswith("/Game/") and ".." not in pkg
    return "Content/" + pkg[6:] + ".uasset"


def pin(files, prefix):
    found = {k: v for k, v in files.items() if k.startswith(prefix)}
    assert found, prefix
    return dict(files=len(found), sha256=stage.digest(found))


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf8", newline="\n")


def before():
    receipt = stage.read(base.RECEIPT)
    current = inventory()
    assert pin(current, "Content/") == receipt["Content/"]
    assert not any(k.startswith(FOLDER) for k in current)
    OUT.mkdir(exist_ok=True)
    write(OUT / "before.json", current)
    write(OUT / "partition.json", package.verified_partition(package.latest(ROOT)))


def audit(record):
    original = stage.read(OUT / "before.json")
    files = inventory()
    install = stage.read(OUT / "install.json")
    assert install == stage.read(OUT / "verify.json")
    owners = install["actors"]
    owners_expected = {name(v["path"]): v["sha"] for v in owners.values()}
    added = {name(k): v for k, v in install["meshes"].items()}
    water = stage.read(OUT / "water.json")
    checked = stage.read(OUT / "checked_water.json")
    assert checked.keys() == set(water) and len(checked) == 5
    added.update({name(k): sha for k, sha in checked.items()})
    assert all(k.startswith(FOLDER) for k in added) and len(added) == 56
    assert all(k.startswith(base.ACTORS) for k in owners_expected) and len(owners_expected) == 196
    assert all(k in original and original[k] != v for k, v in owners_expected.items())
    assert not original.keys() & added.keys()
    expected = original | owners_expected | added
    assert files == expected, [k for k in files.keys() | expected.keys() if files.get(k) != expected.get(k)][
        :8
    ]
    prior = stage.read(base.RECEIPT)
    values = {k: pin(files, k) for k in prior}
    values[FOLDER] = pin(files, FOLDER)
    square = "Content/MarketSquare/"
    # increment.MARKET_SQUARE predates the R16 plaza edits. Pin the R17 baseline.
    assert (
        values[square]
        == prior[square]
        == pin(original, square)
        == dict(files=487, sha256="afe5809bddb173a09ef27674c98c2b8edfa3a4db7859aa020ed82ef124357223")
    )
    for key in prior.keys() - {"Content/", base.ACTORS, FOLDER}:
        assert values[key] == prior[key], key
    rows = package.verified_partition(package.latest(ROOT))
    assert stage.digest(rows) == stage.digest(stage.read(OUT / "partition.json"))
    published = {(k, p) for k, p, _ in rows.values()}
    assert all((k, v["path"]) in published for k, v in owners.items())
    trees = [v["trees"] for v in owners.values() if "trees" in v]
    release = dict(
        source=pin(original, "Content/")["sha256"],
        assets=values[FOLDER],
        meshes=len(install["meshes"]),
        owners=len(owners),
        cut=sum(t["cut"] for t in trees) // 3,
        moved=sum(t["moved"] for t in trees) // 3,
        retired=[k + ".uasset" for k in install["retired"]]
        + ["/Game/World/Regional/StreetFinish/M_R16_River.uasset"],
    )
    if record:
        assert stage.read(OUT / "water_mode.json") == "final"
        if prior["Content/"]["sha256"] not in (release["source"], values["Content/"]["sha256"]):
            # Permit a new finish over the same installed actors and donors.
            previous = stage.read(HERE / "release.json")
            assert previous["source"] == release["source"] and previous["retired"] == release["retired"]
            assert prior[base.ACTORS] == values[base.ACTORS] and previous["assets"] == prior[FOLDER]
        write(HERE / "release.json", release)
        write(base.RECEIPT, values)
    print({k: v for k, v in release.items() if k != "retired"})
    print(len(files), "Content files,", len(rows), "unchanged actor assignments")


if __name__ == "__main__":
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("before", "check", "record"))
    args = parser.parse_args()
    if args.mode == "before":
        before()
    else:
        audit(args.mode == "record")
