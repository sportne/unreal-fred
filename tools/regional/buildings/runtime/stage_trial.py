"""One isolated R8i copy for all profiles. Restore only our two changed actors."""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "approaches"))
import stage

WORK = stage.REPO / "Saved/regional-rollout"
BASE = WORK / "R8i"
TRIAL = WORK / "Wolfe6/region"
OUT = WORK / "M7"


def read(path):
    return json.loads(path.read_bytes())


def write(path, records):
    path.write_text(json.dumps(records, sort_keys=True, indent=2) + "\n")


def seed():
    if TRIAL.exists() or TRIAL.resolve() != TRIAL:
        raise ValueError(TRIAL)
    inputs = read(BASE / "packaged.json")
    assert len(inputs) == 9378
    for rel, sha in inputs.items():
        src = BASE / "region" / rel
        dst = TRIAL / rel
        assert src.resolve().is_relative_to(BASE / "region") and src.resolve() == src
        assert dst.resolve().is_relative_to(TRIAL) and dst.resolve() == dst
        assert stage.sha(src) == sha and not dst.exists()
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dst)
    assert stage.inventory(TRIAL) == inputs


def changed():
    pins = read(BASE / "packaged.json")
    batches = read(WORK / "R3a/verify.json")["batches"]
    expected = {"Content/" + batches[b]["near"].removeprefix("/Game/") + ".uasset"
                for b in ("0196", "0127")}
    current = stage.inventory(TRIAL)
    delta = {k: current.get(k) for k in pins if pins[k] != current.get(k)}
    # On first commandlet startup UE appends an Android file server section with
    # a per-project token. Only accept this exact non-Windows settings block.
    config = "Config/DefaultEngine.ini"
    if config in delta:
        original = (BASE / "region" / config).read_text().rstrip()
        saved = (TRIAL / config).read_text()
        assert saved.startswith(original + "\n")
        generated = saved[len(original):].strip()
        assert re.fullmatch(
            r"\[/Script/AndroidFileServerEditor\.AndroidFileServerRuntimeSettings\]\n"
            r"bEnablePlugin=True\nbAllowNetworkConnection=True\nSecurityToken=[A-F0-9]{32}\n"
            r"bIncludeInShipping=False\nbAllowExternalStartInShipping=False\nbCompileAFSProject=False\n"
            r"bUseCompression=False\nbLogFiles=False\nbReportStats=False\nConnectionType=USBOnly\n"
            r"bUseManualIPAddress=False\nManualIPAddress=", generated)
        del delta[config]
    assert set(delta) == expected and all(delta.values())
    extra = set(current) - set(pins)
    assert extra and all(f.startswith("Content/Wolfe6/") and f.endswith(".uasset") for f in extra)
    return delta


def snapshot(label):
    trial = WORK / "Wolfe6" / label
    assert read(trial/"verify.json") == read(trial/"install.json")
    package = stage.LOCAL_PLAYTEST / "Windows"
    files = stage.inventory(package, True)
    digest = stage.digest(files)
    assert digest == stage.current_playtest().read_text().strip()
    summary = {
        "profile": label, "sha": digest, "actors": changed(),
        "bytes": sum((package/name).stat().st_size for name in files),
    }
    write(OUT / (label + "_files.json"), files)
    write(OUT / (label + "_stage.json"), summary)
    print(label, digest[:16], summary["bytes"], "bytes, 2 edited packages")


def restore(label):
    old = read(OUT / (label + "_stage.json"))
    assert old["profile"] == label and old["actors"] == changed()
    pins = read(BASE / "packaged.json")
    for rel, digest in old["actors"].items():
        src, dst = BASE / "region" / rel, TRIAL / rel
        assert dst.resolve().is_relative_to(TRIAL) and dst.resolve() == dst
        assert dst.stat().st_nlink == 1 and stage.sha(dst) == digest
        assert stage.sha(src) == pins[rel]
        shutil.copyfile(src, dst)
        assert stage.sha(dst) == pins[rel]
    print("Restored two trial actors to R8i from", label)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["seed", "snapshot", "restore", "audit"])
    parser.add_argument("profile", nargs="?", choices=["light", "palette", "pairs", "lod", "pairlod", "empty"])
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Checks must be enabled")
    OUT.mkdir(parents=True, exist_ok=True)
    if args.action == "seed":
        seed()
    elif args.action == "audit":
        source = stage.inventory(BASE/"region")
        assert source == read(BASE/"packaged.json")
        assert stage.inventory(BASE/"package/Windows", True) == read(BASE/"package_files.json")
        print("R8i unchanged", len(source))
    elif args.profile is None:
        parser.error("Missing profile")
    elif args.action == "snapshot":
        snapshot(args.profile)
    else:
        restore(args.profile)
