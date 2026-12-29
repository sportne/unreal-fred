"""Install the reviewed Blocks01 group on the R12C stage, then verify on stage and checkout.

Usage: python -B tools/regional/baseline/downtown.py prepare|install|verify|access [Fredericksburg.uproject]
The project defaults to Saved/regional-rollout/R12C/region. Only install can
save assets, and only on the stage. Preparation reads desktop transfers.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROLL = ROOT / "Saved/regional-rollout"
STAGE = ROLL / "R12C/region"
OUT = ROLL / "Baseline/downtown"
LEVEL = "/Game/World/Regional/L_RegionalStream"
DEST = "/Game/World/Regional/Downtown"
ACTORS = "/Game/__ExternalActors__/World/Regional/L_RegionalStream/"
PROJECT = "Fredericksburg.uproject"
HOUSES = ROLL / "R12C/live/geometry/manifest.json"
PIVOT = [0, 0, -1000]


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def write(path, data):
    assert path.parent == OUT and path.resolve() == path
    assert not path.exists() or path.stat().st_nlink == 1
    path.write_text(json.dumps(data, sort_keys=True, allow_nan=False, indent=2) + "\n", encoding="utf8")


def filename(package):
    assert package.startswith("/Game/") and ".." not in package and "." not in package
    return "Content/" + package[6:] + ".uasset"


def pins():
    path = ROLL / "R8i/packaged.json"
    assert sha(path) == "37a6480527fc8b2f1feded8972f31f8dfd1e3670913405beb56c3c823c98c94d"
    return read(path)


def check_project(project, mode):
    assert __debug__ and mode in {"prepare", "install", "verify", "access"}
    assert OUT.resolve() == OUT and project.resolve() == project
    assert project in {STAGE / PROJECT, ROOT / PROJECT}
    if mode != "prepare":
        assert project.is_file()
    assert mode != "install" or project.parent == STAGE, "Install only on the staged R12C"
    folder = project.parent / "Content" / DEST[6:]
    assert folder.resolve() == folder


def inputs(project):
    plan = read(OUT / "inputs.json")
    assert plan["houses"] == sha(HOUSES)
    report = read(ROLL / "R12C/verify.json")
    assert report == read(ROLL / "R12C/install.json")
    houses_delta = read(ROLL / "R12C/changes.json")
    homes = read(HOUSES)
    assert homes.keys() == report["sites"].keys() and len(homes) == 134
    for key, house in homes.items():
        assert house["sha"] == report["sites"][key]["sha"]
    assert plan["actors"].keys().isdisjoint(report["batches"])
    for name, signature in houses_delta.items():
        file = project.parent / name
        assert file.is_relative_to(project.parent / "Content") and file.resolve() == file
        assert sha(file) == signature, name
    reference = pins()
    for package in plan["stock"]:
        name = filename(package)
        file = project.parent / name
        assert file.resolve() == file and file.is_file()
        if name in reference:
            assert sha(file) == reference[name], package
        else:
            assert package == "/Game/R12/M_Palette_f89342a41022", package
            assert sha(file) == houses_delta[name]
    for key, shape in plan["meshes"].items():
        assert key.isidentifier() and sha(OUT / (key + ".bin")) == shape["sha"]
    return plan


def changes(project, report):
    """Exactly the loaded output meshes, instancing materials and three C1 actors."""
    packages = set(report["assets"])
    assert len(report["actors"]) == 3 and all(p.startswith(DEST + "/") for p in packages)
    for actor in report["actors"].values():
        assert actor["package"].startswith(ACTORS)
        packages.add(actor["package"])
    delta = {}
    for package in packages:
        name = filename(package)
        file = project.parent / name
        assert file.resolve() == file and file.is_file() and file.stat().st_nlink == 1
        delta[name] = sha(file)
    folder = project.parent / "Content" / DEST[6:]
    assert {p.relative_to(project.parent).as_posix() for p in folder.rglob("*.uasset")} == {
        filename(p) for p in report["assets"]
    }
    return delta


def commandlet(project, mode):
    inputs(project)
    from_stage = project.parent == STAGE
    name = mode if from_stage else "checkout"
    script = "ue_downtown.py"
    if mode == "access":
        script = "ue_access.py"
        name = "access-trial" if from_stage else "access-root"
        assert read(OUT / "access-plan.json")["inputs"] == sha(OUT / "inputs.json")
    engine = Path(os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")) / "Engine"
    run = [
        engine / "Binaries/Win64/UnrealEditor-Cmd.exe", project,
        "-corelimit=6", "-nullRHI", "-run=PythonScript", "-script=" + str(HERE / script),
        "-NoTraceServer", "-UDPMESSAGING_TRANSPORT_ENABLE=false",
        "-ModelContextProtocolPort=8887", "-NoAnalytics", "-NoLiveCoding",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        "-NoAssetRegistryCache", "-unattended", "-nop4", "-NoSound", "-NoSplash", "-nosaveconfig",
        "-NoAutoSave", "-abslog=" + str(OUT / (name + ".log")),
    ]
    receipt = OUT / (name + ".json")
    if receipt.exists():
        assert receipt.resolve() == receipt and receipt.stat().st_nlink == 1
        receipt.unlink()
    print("Starting downtown", mode, project, flush=True)
    with (OUT / (name + ".out")).open("wb") as log:
        subprocess.run(run, check=True, cwd=OUT, stdout=log, stderr=subprocess.STDOUT,
                       env=os.environ | {"FRED_DOWNTOWN_MODE": mode, "FRED_DOWNTOWN_PROJECT": str(project)},
                       creationflags=subprocess.CREATE_NO_WINDOW)
    report = read(receipt)
    if mode == "access":
        assert report["project"] == str(project.parent) and report["level"] == LEVEL
        assert report["inputs"] == sha(OUT / "inputs.json") and not report["failures"]
        assert report["plan"] == sha(OUT / "access-plan.json")
        plan = read(OUT / "access-plan.json")
        for key in ("routes", "blockers", "roofs"):
            assert report[key].keys() == plan[key].keys()
        print(f"Downtown {name} passed", *(f"{len(report[k])} {k}" for k in ("routes", "blockers", "roofs")))
        return
    assert report["input_sha"] == sha(OUT / "inputs.json")
    delta = changes(project, report)
    if mode == "verify":
        assert read(OUT / "install.json") == report
        if from_stage:
            write(OUT / "changes.json", delta)
        else:
            assert read(OUT / "changes.json") == delta
    print(f"Downtown {name} passed, {len(delta)} packages")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "install", "verify", "access"))
    parser.add_argument("project", nargs="?", type=Path, default=STAGE / PROJECT)
    args = parser.parse_args()
    project = args.project.absolute()
    check_project(project, args.mode)
    if args.mode == "prepare":
        from downtown_shapes import prepare

        OUT.mkdir(parents=True, exist_ok=True)
        prepare()
    else:
        commandlet(project, args.mode)


if __name__ == "__main__":
    main()
