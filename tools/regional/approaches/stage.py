"""Build a local approach trial from the verified R11E package inputs.

Run under Windows desktop Python with -B. The stage command makes one independent
copy. The prepare command selects fitted non-controls from pilot.json. Inspect
selection.json before install, verify, package and audit. Use --second on each
invocation for the paths2 rollout or --control for its separate full-roster
comparison using the original fit. Both read their own local pilot.json.

Package and audit one trial at a time. The next cook replaces the verified
Saved/LocalPlaytest/Windows build. Pass --side-by-side to package only when
both builds must survive. Launch.cmd is written alongside the trial receipts
after audit. Replaying this historical pilot still requires the R11E inputs.
"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = REPO / "Saved/regional-rollout/R11"
ORIGINAL = BASE / "E/full"
LEVEL = "/Game/World/Regional/L_RegionalStream"
ENGINE = Path("C:/Program Files/Epic Games/UE_5.9/Engine")
LOCAL_PLAYTEST = REPO / "Saved/LocalPlaytest"
# Reduces background services. UE 5.9 can still listen for trace control.
STANDALONE_FLAGS = ("-NoTraceServer", "-UDPMESSAGING_TRANSPORT_ENABLE=false")
CONFIG = "Config/DefaultEngine.ini"
PINS = {
    "packaged.json": "3617e4f23df59d1a5ff7d0ea94454752a7dcb17955a3ebd5f60f507ec329df7f",
    "package_files.json": "3296e92ad9454a8360d325a64fb3ea92b0dece053e29087275607a0f1676da8d",
    "verify.json": "0ad2a09957ff70cf8113743464b9848865f88f4cb5d0953dc2748fc7755334ec",
    "plans.json": "18abb98c939cb32c9ecbedfa0af86d7c5bed080ce187c5f1adac21783df696e0",
    "Launch.cmd": "d8a2d0de4e09848cb6cdccc374437a058bd6b82072759032c31b78a0bcdcbad0",
    "contents.csv": "9512ecf1d7f1ad0ad787be0d21d4e1c6afe07ca33f7e8a870e2750248896dc37",
}


BUILD_NAMES = {"paths": "R11Paths", "paths2": "R11Paths2", "paths2/control": "R11Paths2Control"}
ORIGINAL_FIT_SHA = "f0e2baa353852e6fd2133b9af585820541aed987871e759841ef16ded486de78"


def select_trial(variant="paths"):
    """Only fixed output roots, each with its own inputs and receipts."""
    global OUT, REGION, PROJECT, FIT, PILOT, VARIANT
    assert variant in BUILD_NAMES
    VARIANT = variant
    OUT = BASE / variant / "engine"
    REGION = OUT / "region"
    PROJECT = REGION / "Fredericksburg.uproject"
    FIT = OUT.parent / "fit/paths.json"
    PILOT = (HERE if variant == "paths" else OUT.parent) / "pilot.json"


select_trial()


def read(path):
    return json.loads(path.read_bytes())


def save(name, data):
    with (OUT / (name + ".json")).open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def ordinary(path):
    st = path.lstat()
    assert not st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, path
    if (path.is_relative_to(OUT) or path.is_relative_to(LOCAL_PLAYTEST)) and path.is_file():
        assert st.st_nlink == 1, path


def inventory(root, package=False):
    """Only project inputs or the complete staged package. Never copy DDC or Saved."""
    def fail(error):
        raise error

    assert root.resolve() == root and root.is_dir()
    files = []
    for folder in (["."] if package else ["Config", "Content"]):
        assert (root / folder).is_dir()
        for parent, dirs, names in os.walk(root / folder, onerror=fail):
            ordinary(Path(parent))
            for name in dirs:
                ordinary(Path(parent) / name)
            files.extend(Path(parent) / name for name in names)
    if not package:
        files.append(root / PROJECT.name)

    def record(path):
        ordinary(path)
        return path.relative_to(root).as_posix(), sha(path)

    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(record, sorted(files)))


def check_original():
    assert inventory(ORIGINAL / "region") == read(ORIGINAL / "packaged.json")
    assert inventory(ORIGINAL / "package/Windows", True) == read(ORIGINAL / "package_files.json")


def stage():
    assert not OUT.exists() or list(OUT.iterdir()) == [REGION], "Existing stage left untouched."
    assert shutil.disk_usage(BASE).free > 8e9
    check_original()
    original = read(ORIGINAL / "packaged.json")
    real = inventory(REPO)
    REGION.mkdir(parents=True, exist_ok=True)
    for folder in sorted({(REGION / name).parent for name in original}):
        assert folder.is_relative_to(REGION) and ".." not in folder.parts
        folder.mkdir(parents=True, exist_ok=True)
        assert folder.resolve(strict=True) == folder, folder

    def copy(name):
        src, dst = ORIGINAL / "region" / name, REGION / name
        assert dst.is_relative_to(REGION) and ".." not in dst.parts
        if dst.exists():
            # Resume a partial copy only if every prior file still matches.
            ordinary(dst)
            assert sha(dst) == original[name], name
        else:
            with src.open("rb") as a, dst.open("xb") as b:
                shutil.copyfileobj(a, b)
        assert not src.samefile(dst) and dst.stat().st_nlink == 1

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(copy, original))
    assert inventory(REGION) == original
    receipt = dict(source="R11E", independent=True, files=len(original),
                   source_sha=digest(original), protected_files=len(real), protected_sha=digest(real))
    save("stage", receipt)
    print("Verified", receipt, flush=True)


def selection():
    roster, paths = read(PILOT), read(FIT)
    owners = read(ORIGINAL / "verify.json")["actors"]
    plans = read(ORIGINAL / "plans.json")
    assert roster and roster.keys() <= paths.keys()
    if VARIANT != "paths":
        all_sites = {site for actor in owners.values() for site in actor["sites"]}
        assert roster.keys() == paths.keys() == all_sites, "Incomplete R11E second-pass roster"
    if VARIANT == "paths2/control":
        assert sha(FIT) == ORIGINAL_FIT_SHA, "Comparison needs the original 114-site transfer"
        assert all(entry["control"] == (paths[site]["status"] == "hold") for site, entry in roster.items())
    chosen, skipped = {}, {}
    for site, entry in roster.items():
        row = paths[site]
        assert type(entry["control"]) is bool and re.fullmatch(r"VGIN:\d+", site)
        if VARIANT != "paths":
            assert entry["control"] or row["status"] == "fit", (site, "Unplaced non-control")
        if entry["control"] or row["status"] == "hold":
            skipped[site] = "control" if entry["control"] else row["reason"]
            continue
        assert row["status"] == "fit"
        if VARIANT == "paths2":
            # A walk, landing and steps may have different paving. Face tags
            # control UE slots, including on routes terminating at driveways.
            finishes = {"concrete", "brick", "joint"}
        else:
            assert row["material"] in ("concrete", "brick")
            finishes = {row["material"], "joint"}
        assert row["tri"] and all(len(t) == 16 and t[0] in finishes and
                                  all(map(math.isfinite, t[1:])) for t in row["tri"]), site
        if VARIANT != "paths":
            assert any(t[0] != "joint" for t in row["tri"]), site
        label, = [k for k, v in owners.items() if site in v["sites"]]
        assert re.fullmatch(r"SM_Regional02_\d{4}", label)
        assert owners[label]["sites"] == plans[label]["removed"]
        chosen.setdefault(label, []).append(site)
    assert chosen, "No non-control fits in the review set"
    return dict(fit_sha=sha(FIT), roster_sha=sha(PILOT), actors=chosen, excluded=skipped)


def prepare():
    assert not (OUT / "install.json").exists()
    plan = selection()
    save("selection", plan)
    print("Prepared", plan, flush=True)


def inputs():
    plan = read(OUT / "selection.json")
    assert plan == selection(), "Pilot or transfer changed. Review before continuing."
    return plan["actors"]


def run(cmd, log, **env):
    print("Running", log.name, flush=True)
    with log.open("wb") as output:
        proc = subprocess.run(cmd, cwd=OUT, env=os.environ | env, stdout=output,
                              stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    # UE 5.9 may add an editor-only Android File Server section when cooking.
    cfg = REGION / CONFIG
    expected = read(ORIGINAL / "packaged.json")[CONFIG]
    if sha(cfg) != expected:
        pin = ORIGINAL / "region" / CONFIG
        ordinary(cfg)
        assert cfg.resolve() == cfg and sha(pin) == expected
        before, extra = cfg.read_bytes().split(
            b"\r\n[/Script/AndroidFileServerEditor.AndroidFileServerRuntimeSettings]\r\n")
        assert before == pin.read_bytes()
        assert [s.split("=", 1)[0] for s in extra.decode().splitlines() if s] == [
            "bEnablePlugin", "bAllowNetworkConnection", "SecurityToken", "bIncludeInShipping",
            "bAllowExternalStartInShipping", "bCompileAFSProject", "bUseCompression", "bLogFiles",
            "bReportStats", "ConnectionType", "bUseManualIPAddress", "ManualIPAddress"]
        shutil.copyfile(pin, cfg)
        assert sha(cfg) == expected
    proc.check_returncode()


def audit_inputs():
    owners = inputs()
    prior = read(ORIGINAL / "verify.json")["actors"]
    original = read(ORIGINAL / "packaged.json")
    trial = inventory(REGION)
    changed = {k for k in original if trial[k] != original[k]}
    additions = trial.keys() - original.keys()
    expected = {prior[k]["package"].replace("/Game/", "Content/") + ".uasset" for k in owners}
    meshes = {"Content/R11Paths/SM_Path_" + k[-4:] + ".uasset" for k in owners}
    assert changed == expected, changed ^ expected
    assert additions == meshes, additions ^ meshes
    return trial


def commandlet(mode):
    inputs()
    assert not (OUT / "package").exists() and not (OUT / "uat.json").exists()
    if mode == "install":
        assert inventory(REGION) == read(ORIGINAL / "packaged.json")
    else:
        assert (OUT / "install.json").is_file()
    run([ENGINE / "Binaries/Win64/UnrealEditor-Cmd.exe", PROJECT, "-corelimit=6",
         "-nullRHI", "-run=PythonScript", "-script=" + str(HERE / "ue_paths.py"),
         "-ModelContextProtocolPort=8887",
         "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
         "-unattended", "-NoAnalytics", "-NoLiveCoding", "-NoAssetRegistryCache",
         "-nop4", "-NoSound", "-NoSplash", "-nosaveconfig", "-NoAutoSave",
         "-abslog=" + str(OUT / (mode + ".log"))], OUT / (mode + ".out"),
        PATH_TRIAL=mode, PATH_TRIAL_VARIANT=VARIANT)
    report = read(OUT / (mode + ".json"))
    assert report == read(OUT / "install.json")
    if mode == "verify":
        save("packaged", audit_inputs())
    print(mode, "verified", len(report), "batches", flush=True)


def playtest_command(project, level, *, separate=None):
    """BuildCookRun takes a parent and cleans its Windows subdirectory.

    This helper does not read R11E. For a shared cook mark current_playtest()
    pending before launch and publish digest(inventory(windows, True)) only
    after verification. Use separate only for a fresh comparison directory.
    """
    if not __debug__:
        raise RuntimeError("Safety checks require unoptimized Python.")
    parent = LOCAL_PLAYTEST if separate is None else separate
    windows = parent / "Windows"
    assert windows.resolve() == windows
    if separate is not None:
        assert not parent.exists(), "Comparison output must be fresh"
    else:
        # Refuse to let UAT clean an unknown, modified or incomplete build.
        marker = current_playtest()
        if windows.exists() or marker.exists():
            assert windows.is_dir() and marker.is_file(), "Unrecognized local playtest"
            assert digest(inventory(windows, True)) == marker.read_text().strip(), windows
    return [ENGINE / "Build/BatchFiles/RunUAT.bat", "BuildCookRun", "-project=" + str(project),
            "-platform=Win64", "-clientconfig=Development", "-nocompileeditor", "-installed",
            "-nop4", "-utf8output", "-unattended", "-cook", "-map=" + level, "-stage",
            "-stagingdirectory=" + str(parent), "-pak", "-iostore", "-package",
            "-nodebuginfo", "-nosign"]


def current_playtest():
    path = LOCAL_PLAYTEST / "current.sha256"
    assert path.resolve() == path
    if path.exists():
        ordinary(path)
    return path


def windows_for(trial):
    """Use the recorded UAT target. Historical packages retain their own paths."""
    prefix = "-stagingdirectory="
    parent, = [Path(s[len(prefix):]) for s in read(trial / "uat.json") if s.startswith(prefix)]
    windows = parent / "Windows"
    if parent not in (LOCAL_PLAYTEST, trial / "package") or windows.resolve() != windows:
        raise ValueError(f"Unexpected staging directory: {parent}")
    return windows


def launcher(windows, fingerprint):
    template = (ORIGINAL / "Launch.cmd").read_bytes()
    target = os.path.relpath(windows, OUT).encode("ascii")
    script = template.replace(b"package\\Windows", target)
    script = script.replace(b"R11E full", b"R11E " + OUT.parent.name.encode())
    flags = " ".join(STANDALONE_FLAGS).encode()
    script = script.replace(b"-windowed", flags + b" -windowed")
    if windows.parent == LOCAL_PLAYTEST:
        # An older trial's shortcut must never run a different playtest.
        marker = os.path.relpath(current_playtest(), OUT)
        guard = f'findstr /X /L "{fingerprint}" "%~dp0{marker}" >nul || exit /b 1\r\n'
        script = script.replace(b'set "APP=', guard.encode("ascii") + b'set "APP=')
    return script


def package(side_by_side=False):
    assert read(OUT / "install.json") == read(OUT / "verify.json")
    assert not (OUT / "package").exists()
    assert audit_inputs() == read(OUT / "packaged.json")
    cmd = playtest_command(PROJECT, LEVEL, separate=OUT / "package" if side_by_side else None)
    save("uat", list(map(str, cmd)))
    if not side_by_side:
        LOCAL_PLAYTEST.mkdir(parents=True, exist_ok=True)
        current_playtest().write_text("pending " + BUILD_NAMES[VARIANT] + "\n")
    run(cmd, OUT / "cook.log")
    assert (windows_for(OUT) / "Fredericksburg.exe").is_file()
    print("Cook completed", flush=True)


def cells(root):
    """Map cooked actor names to their runtime cells, retaining persistent actors."""
    log, = (root / "region/Saved/Logs/WorldPartition").glob("StreamingGeneration-Cook_L_RegionalStream-*.log")
    if root == ORIGINAL:
        assert sha(log) == "ae5856d809cb00a301ae0ebe2ad88064f7a84645c21a0a0dd6999fb8e3bf3f4e"
    head, body = log.read_text(errors="replace").split("L_RegionalStream - Runtime Spatial Hash", 1)
    labels = dict(re.findall(r" Name:(\S+) Label:(\S+) SpatiallyLoaded:", head))
    fixed = head.split("[+] Content of L_RegionalStream Persistent Level")[1]
    persistent = dict(re.findall(r"Actor Path: (\S+)\s+\|- Actor Package: (\S+)", fixed))
    assert len(persistent) == int(re.search(r"Always loaded Actor Count: (\d+)", fixed)[1])
    rows = {}
    for entry in body.split("Content of Cell ")[1:]:
        cell, key = re.fullmatch(r"(L_RegionalStream_.*?) \((\w+)\)", entry.splitlines()[0]).groups()
        actors = re.findall(r"\[\+\] /Game/World/Regional/L_RegionalStream.L_RegionalStream:PersistentLevel\.(\w+)", entry)
        assert len(actors) == int(re.search(r"Actor Count: (\d+)", entry)[1])
        for actor in actors:
            assert actor not in rows
            rows[actor] = (cell, key, "Always Loaded: True" in entry, labels.get(actor))
    return persistent, rows


def listing(path):
    prefix = "../../../Fredericksburg/Content/"
    files = {}
    with path.open(newline="") as f:
        for row in csv.reader(f):
            if not row[0].startswith(prefix):
                continue
            name = "/Game/" + row[0][len(prefix):]
            assert name.casefold() not in files, name
            files[name.casefold()] = (name, row[3].strip())
    return files


def check_cook(owners, rows):
    toc = windows_for(OUT) / "Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc"
    assert toc.is_file()
    run([ENGINE / "Binaries/Win64/UnrealPak.exe", toc, "-List", "-Csv=" + str(OUT / "contents.csv"),
         "-abslog=" + str(OUT / "list.log")], OUT / "list.out")
    for log in [OUT / "cook.log", REGION / "Saved/Logs/UnrealPak.log", OUT / "list.log"]:
        bad = [s for s in log.read_text(errors="replace").splitlines()
               if re.search(r"Warning:|Error:|Missing package|Failed to find|Can.t find file|"
                            r"Couldn.t find file|Could not find package", s, re.I)]
        assert not bad, (log, bad[:4])
    old, new = listing(ORIGINAL / "contents.csv"), listing(OUT / "contents.csv")
    expected = {"/game/r11paths/sm_path_" + label[-4:] + ext
                for label in owners for ext in (".uasset", ".ubulk")}
    assert old.keys() <= new.keys(), old.keys() - new.keys()
    assert new.keys()-old.keys() == expected, (new.keys()-old.keys()) ^ expected
    changed = {k for k in old if old[k][1] != new[k][1]}
    renamed = {k for k in old if old[k][0] != new[k][0]}
    assert not changed & renamed
    level = LEVEL.casefold()
    assigned = {label: key for _, key, _, label in rows.values() if label in owners}
    assert assigned.keys() == owners.keys()
    allowed = {f"{level}/_generated_/{key.casefold()}.umap" for key in assigned.values()}
    assert allowed <= changed <= allowed | {level + ".umap"}, changed ^ allowed
    return dict(added=sorted(expected), changed=sorted(changed), case_only=sorted(renamed),
                owner_cells=assigned, unchanged=len(old)-len(changed),
                market_square_unchanged=sum(k.startswith("/game/marketsquare/") for k in old))


def audit():
    windows = windows_for(OUT)
    if windows.parent == LOCAL_PLAYTEST:
        assert current_playtest().read_text().strip() == "pending " + BUILD_NAMES[VARIANT]
    owners = inputs()
    assert audit_inputs() == read(OUT / "packaged.json")
    persistent, rows = cells(OUT)
    assert (persistent, rows) == cells(ORIGINAL), "Unexpected change to World Partition assignment"
    delta = check_cook(owners, rows)
    package_files = inventory(windows, True)
    original_files = read(ORIGINAL / "package_files.json")
    assert original_files.keys() == package_files.keys()
    assert all(package_files[k] == v for k, v in original_files.items()
               if "/Paks/" not in k and not k.startswith("Manifest_"))
    check_original()
    assert digest(inventory(REPO)) == read(OUT / "stage.json")["protected_sha"]
    prefix = BUILD_NAMES[VARIANT] + "-"
    result = dict(build_id=prefix + digest(package_files)[:16], digest=digest(package_files),
                  files=len(package_files), size_bytes=sum((windows / k).stat().st_size
                                                          for k in package_files),
                  source_and_original_package_rechecked=True, streamed=len(rows),
                  persistent=len(persistent), cells=len({v[1] for v in rows.values()}), **delta)
    save("audit", result)
    save("package_files", package_files)
    with (OUT / "Launch.cmd").open("xb") as f:
        f.write(launcher(windows, result["digest"]))
    if windows.parent == LOCAL_PLAYTEST:
        current_playtest().write_text(result["digest"] + "\n")
    print("Verified", result["build_id"], len(owners), "batches,", len(delta["changed"]), "changed maps")


def main():
    if not __debug__:
        raise RuntimeError("Safety checks require unoptimized Python.")
    parser = argparse.ArgumentParser(description=__doc__)
    actions = dict(stage=stage, prepare=prepare, install=lambda: commandlet("install"),
                   verify=lambda: commandlet("verify"), package=lambda: package(args.side_by_side), audit=audit)
    parser.add_argument("steps", choices=list(actions), nargs="+")
    parser.add_argument("--side-by-side", action="store_true",
                        help="Keep a separate comparison package under this trial's engine folder")
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--second", dest="variant", action="store_const", const="paths2", default="paths",
                         help="Use the paths2 roster, transfer and isolated output")
    variant.add_argument("--control", dest="variant", action="store_const", const="paths2/control",
                         help="Use every original fit in a separate paths2/control build")
    args = parser.parse_args()
    select_trial(args.variant)
    assert OUT.resolve() == OUT and REGION.resolve() == REGION
    for name, value in PINS.items():
        assert sha(ORIGINAL / name) == value, name
    for step in args.steps:
        if step != "stage":
            receipt = read(OUT / "stage.json")
            assert receipt["independent"] and receipt["source_sha"] == digest(read(ORIGINAL / "packaged.json"))
        actions[step]()


if __name__ == "__main__":
    main()
