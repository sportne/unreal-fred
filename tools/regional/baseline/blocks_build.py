"""Run the checked city integration in the main project with UE closed.

Use probe before packing. Build assets in batches before changing any actor.
Install binds the completed meshes. Verify reopens the level in a fresh
process. Sample reads the source models separately in bounded batches.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/regional-rollout/CityBlocks"
ENGINE = Path(os.environ.get("UE_ROOT", "C:/Program Files/Epic Games/UE_5.9")) / "Engine"
PROJECT = ROOT / "Fredericksburg.uproject"


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def store(file, data):
    file.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")


def snapshot():
    sys.path.insert(0, str(HERE.parent))
    import playtest
    stage = playtest.stage
    files = {"Content/"+k: v for k, v in stage.inventory(ROOT / "Content", True).items()}
    assert stage.digest(files) == read(HERE / "content.json")["Content/"]["sha256"]
    store(OUT / "pre.json", files)


def audit():
    before = read(OUT / "pre.json")
    installed = read(OUT / "verify.json")
    assert installed == read(OUT / "install.json")
    assert installed["input_sha"] == sha(OUT / "inputs.json")
    samples = {}
    for first, last in batches(read(OUT / "inputs.json"), 0, None):
        part = read(OUT / f"sample_{first}_{last}.json")
        assert part["input_sha"] == installed["input_sha"] and not part["actors"]
        assert len(part["assets"]) == last - first and not samples.keys() & part["assets"].keys()
        samples.update(part["assets"])
    assert samples == {k: v for k, v in installed["assets"].items() if Path(k).name.startswith("SM_")}
    touched = {"Content/" + a["package"][6:] + ".uasset" for a in installed["actors"].values()}
    added = {"Content/" + path[6:] + ".uasset" for path in installed["assets"]}
    assert all(p.startswith("Content/World/Regional/CityBlocks/") for p in added)
    assert all(p.startswith("Content/__ExternalActors__/World/Regional/L_RegionalStream/") for p in touched)
    assert not added.intersection(before)
    sys.path.insert(0, str(HERE.parent))
    import playtest
    stage = playtest.stage
    after = {"Content/"+k: v for k, v in stage.inventory(ROOT / "Content", True).items()}
    assert set(before) | touched | added == set(after)
    changed = {key for key, value in after.items() if value != before.get(key)}
    assert changed == touched | added, sorted(changed ^ (touched | added))[:20]
    prior = read(HERE / "content.json")
    assert stage.digest(before) == prior["Content/"]["sha256"]
    receipt = {}
    for prefix in [*prior, "Content/World/Regional/CityBlocks/"]:
        group = {k: v for k, v in after.items() if k.startswith(prefix)}
        assert group
        receipt[prefix] = dict(files=len(group), sha256=stage.digest(group))
        if prefix in ("Content/MarketSquare/", "Content/R12/", "Content/World/Regional/Downtown/"):
            assert receipt[prefix] == prior[prefix]
    (OUT / "content.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
    store(OUT / "post.json", after)
    print(len(after), "content files,", len(added), "new assets,", len(touched & before.keys()),
          "changed actors,", len(touched - before.keys()), "new actors,",
          sum((ROOT / k).stat().st_size for k in changed) // (1024**2), "MiB touched")


def launch(mode, first=None, last=None):
    batched = mode in ("assets", "sample")
    name = f"{mode}_{first}_{last}" if batched else mode
    env = dict(os.environ, FRED_BLOCKS_MODE=mode)
    if batched:
        env.update(FRED_BLOCKS_FIRST=str(first), FRED_BLOCKS_LAST=str(last))
    command = [
        ENGINE / "Binaries/Win64/UnrealEditor-Cmd.exe", PROJECT,
        "-run=PythonScript", "-script=" + str(HERE / "ue_blocks.py"),
        # Screen sizes for fresh building LODs need the rendered bounds.
        *(["-AllowCommandletRendering", "-RenderOffscreen", "-d3d11"] if batched else ["-nullRHI"]),
        "-corelimit=8", "-NoTraceServer", "-UDPMESSAGING_TRANSPORT_ENABLE=false",
        "-ModelContextProtocolPort=8887", "-NoAnalytics", "-NoLiveCoding",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        "-NoAssetRegistryCache", "-unattended", "-nop4", "-NoSound", "-NoSplash", "-nosaveconfig",
        "-NoAutoSave", "-abslog=" + str(OUT / (name + ".log")),
    ]
    print(time.strftime("%H:%M:%S"), name, flush=True)
    start = time.time()
    with (OUT / (name + ".out")).open("wb") as out:
        completed = subprocess.run(command, cwd=ROOT, env=env, creationflags=subprocess.CREATE_NO_WINDOW,
                                   stdout=out, stderr=subprocess.STDOUT)
    if completed.returncode:
        print("Inspect", OUT / (name + ".log"))
        raise SystemExit(completed.returncode)
    if mode != "probe":
        report = OUT / (name + ".json")
        assert report.stat().st_mtime >= start and read(report)["input_sha"] == sha(OUT / "inputs.json")
    print(name, "passed in", round(time.time()-start, 2), "seconds", flush=True)


def batches(plan, first, last, limit=1750000):
    meshes = plan["meshes"]
    keys = sorted(meshes)
    if last is None:
        last = len(keys)
    assert 0 <= first < last <= len(keys)
    count = 0
    for i in range(first, last):
        n = meshes[keys[i]]["triangles"]
        if count and count+n > limit:
            yield first, i
            first, count = i, 0
        count += n
    yield first, last


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["probe", "assets", "install", "verify", "sample", "audit"])
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--last", type=int)
    opt = parser.parse_args()
    if not __debug__ or OUT.resolve() != OUT:
        raise ValueError("Use assertions and an ordinary local working folder")
    OUT.mkdir(exist_ok=True, parents=True)
    if opt.mode == "probe":
        if (OUT / "owners.json").exists():
            raise ValueError("The original owner journal already exists")
        snapshot()
        launch("probe")
    elif opt.mode in ("assets", "sample"):
        for first, last in batches(read(OUT / "inputs.json"), opt.first, opt.last):
            launch(opt.mode, first, last)
    elif opt.mode == "audit":
        audit()
    else:
        if opt.mode == "install":
            before = read(OUT / "pre.json")
            plan = read(OUT / "inputs.json")
            original = read(OUT / "probe/descs.json")
            if not (OUT / "owners.json").exists():
                for label in plan["labels"].values():
                    key = "Content/" + original[label][0][6:] + ".uasset"
                    assert sha(ROOT / key) == before[key], label
        launch(opt.mode)


if __name__ == "__main__":
    main()
