"""Rehearse new houses in a private copy of the city without the installed R12 homes.

Run from the checkout with desktop Python -B: seed, menu, install, verify, probe.
Cook the verified region with tools/regional/playtest.py cook --city --project <trial>, then snapshot.
Restore only the changed actor packages before another install. Audit the
reference and production project after the trial.
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent))
from production import receipt
from approaches import stage as common

ROLL = common.REPO / "Saved/regional-rollout"
BASE = ROLL / "R8i"
# Lafayette exports share M9. Each neighborhood starts from its own city copy.
PRODUCTION = "FRED_NEIGHBORHOOD" in os.environ
if PRODUCTION:
    PROFILE = os.environ["FRED_NEIGHBORHOOD"]
    if PROFILE not in ("R12A", "R12B", "R12C"):
        raise ValueError("Unknown neighborhood trial")
else:
    PROFILE = os.environ.get("FRED_LAFAYETTE", "M9")
    if PROFILE not in ("M9", "M10"):
        raise ValueError("Unknown Lafayette trial")
OUT = ROLL / PROFILE
SHARED = OUT if PRODUCTION else ROLL / "M9"
TRIAL = SHARED / "region"
PROJECT = TRIAL / "Fredericksburg.uproject"
LEVEL = common.LEVEL
TRANSFER = OUT / "live" if PRODUCTION else OUT
GEOMETRY = TRANSFER / "geometry"
RESIDUAL = TRANSFER / "residual"
DEST = "/Game/R12" if PRODUCTION else "/Game/M9"
LOCK = (TRANSFER if PRODUCTION else HERE) / "block.json"
BASELINE = HERE.parents[1] / "baseline/content.json"
PLUGIN = Path("Plugins/FredDevMenu")
R8I_MANIFEST = "37a6480527fc8b2f1feded8972f31f8dfd1e3670913405beb56c3c823c98c94d"
# The 17 original external actor packages replaced by the 134-house Arc transfer.
HOUSE_ACTORS = "725d6a3a28286fffe2df314eb7c9a318c9586572032a992945a3304d078fd890"
PROTECTED = {"0122", "0123", "0149", "0201"}
read = common.read


def write(path, data):
    assert path.resolve() == path and path.is_relative_to(OUT)
    if path.exists():
        assert path.stat().st_nlink == 1
    path.write_text(
        json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def pins():
    path = BASE / "packaged.json"
    assert common.sha(path) == R8I_MANIFEST
    return read(path)


def house_actors(original):
    actors = common.inventory(BASE / "house-seed", True)
    assert common.digest(actors) == HOUSE_ACTORS, "Expected the 17 pre-R12 actor packages"
    assert all(original[name] == sha for name, sha in actors.items())
    return actors


def seed_plan():
    """Keep the integrated downtown, both maps and current project settings."""
    original = pins()
    actors = house_actors(original)
    checkout = common.inventory(common.REPO)
    content = {k: v for k, v in checkout.items() if k.startswith("Content/")}
    assert dict(files=len(content), sha256=common.digest(content)) == read(BASELINE)["Content/"], (
        "Expected the installed city baseline before resetting the houses"
    )
    files = {k: v for k, v in checkout.items() if not k.startswith("Content/R12/")} | actors
    # Keep a small delta against the old manifest for subsequent trial audits.
    overlay = {k: v for k, v in files.items() if original.get(k) != v}
    assert original | overlay == files
    record = dict(protected=common.digest(checkout), reference=common.digest(files), overlay=overlay)
    return files, actors, record


def source(name, actors):
    return (BASE / "house-seed" if name in actors else common.REPO) / name


def check_owners(sites, manifest, plans):
    """A draft may claim its own parts only. Unselected IDs retain the old mesh."""
    rows = {s["ref"]: s for s in sites}
    main = {s["id"] for s in sites}
    assert len(rows) == len(sites) == len(main)
    assert manifest and manifest.keys() <= rows.keys() and plans
    assigned, protected = {}, set()
    for label, p in plans.items():
        assert re.fullmatch(r"SM_Regional02_[0-9]{4}", label) and label[-4:] not in PROTECTED
        removed = set(p["removed"])
        retained = set(p["retained"])
        upgraded = set(p["preserved_assemblies"])
        assert removed and removed == p["triangles_by_site"].keys()
        assert len(removed) == len(p["removed"]) and not removed.intersection(assigned)
        assert not (removed & retained or removed & upgraded or retained & upgraded)
        assert len(retained) == len(p["retained"])
        protected.update(retained | upgraded)
        assert all(type(n) is int and n > 0 for n in p["triangles_by_site"].values())
        assert p["near_before"] - sum(p["triangles_by_site"].values()) == p["near_after"] > 0
        assigned.update(dict.fromkeys(removed, label))
    claimed = set()
    for ref, row in manifest.items():
        assert re.fullmatch(r"[A-Za-z0-9_]+", ref)
        site = rows[ref]
        key = site["id"]
        assert row["id"] == key and row["batch"] == assigned[key]
        owners = set(row["owners"])
        assert key in owners and len(owners) == len(row["owners"]) and not owners & claimed
        assert owners - {key} <= set(site.get("auxiliary_ids", [])) - main
        claimed.update(owners)
        assert row["tier"] == "economy" and row["triangles"] > 0
        assert len(row["pivot"]) == 3 and all(map(math.isfinite, row["pivot"]))
        assert math.dist(row["pivot"], plans[row["batch"]]["pivot"]) < 50000
    assert claimed == assigned.keys() and not claimed & protected


def inputs():
    assert __debug__
    if PRODUCTION:
        return receipt.inputs(TRANSFER, OUT / "inventory", check_owners)
    block = read(LOCK)
    manifest, plans = read(GEOMETRY / "manifest.json"), read(RESIDUAL / "plans.json")
    check_owners(block["sites"], manifest, plans)

    def signatures(paths):
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

    audit = read(GEOMETRY / "audit.json")
    assert audit["inputs"] == signatures(
        [
            LOCK,
            OUT / "sites.json",
            OUT / "descriptions.json",
            OUT / "report.json",
            OUT / "run.json",
            HERE / "observations.json",
        ]
    )
    if PROFILE == "M10":
        run = read(OUT / "run.json")
        cues = HERE.parent / "combinations" / "cues.json"
        assert run["cues"] == hashlib.sha256(cues.read_bytes()).hexdigest()
        assert run["baseline"] == read(SHARED / "geometry/audit.json")["inputs"]
    assert audit["files"] == signatures(
        [GEOMETRY / n for n in ("manifest.json", "contacts.json", "entries.json")]
    )
    assert {s["ref"]: s["id"] for s in block["sites"]} == {
        ref: row["id"] for ref, row in audit["outcomes"].items()
    }
    assert manifest.keys() == {k for k, row in audit["outcomes"].items() if not row.get("hold")}
    signature = common.digest(signatures([GEOMETRY / "audit.json", RESIDUAL / "plans.json"]))
    return manifest, plans, signature


def actor_file(package):
    assert package.startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
    name = "Content/" + package.removeprefix("/Game/") + ".uasset"
    path = TRIAL / name
    assert path.resolve() == path and path.is_relative_to(TRIAL)
    assert path.stat().st_nlink == 1 and path.is_file()
    return name


def seed():
    assert (PRODUCTION or PROFILE == "M9") and TRIAL.resolve() == TRIAL and not (SHARED / "seed.json").exists()
    original, actors, record = seed_plan()
    TRIAL.mkdir(parents=True, exist_ok=True)
    # Resume a partial copy only when every existing file is a pinned input.
    assert all(p.relative_to(TRIAL).as_posix() in original for p in TRIAL.rglob("*") if p.is_file())
    for folder in sorted({(TRIAL / name).parent for name in original}):
        assert folder.is_relative_to(TRIAL) and ".." not in folder.parts
        folder.mkdir(exist_ok=True, parents=True)
        assert folder.resolve(strict=True) == folder, folder

    def copy(name):
        src, dst = source(name, actors), TRIAL / name
        assert dst.resolve() == dst and dst.is_relative_to(TRIAL), dst
        if dst.exists():
            assert common.sha(dst) == original[name], dst
        else:
            with src.open("rb") as reader, dst.open("xb") as writer:
                shutil.copyfileobj(reader, writer)
        assert dst.stat().st_nlink == 1 and not src.samefile(dst)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(copy, original))
    assert common.inventory(TRIAL) == original
    write(SHARED / "seed.json", record)
    print("Independent copy verified", len(original), "files", PROJECT)


def allowed_config(original, saved):
    # UE may append one generated editor-only block. Preserve the exact prefix.
    if not saved.startswith(original):
        return False
    tail = saved[len(original) :].replace(b"\r\n", b"\n").strip(b"\n")
    return bool(
        re.fullmatch(
            rb"\[/Script/AndroidFileServerEditor\.AndroidFileServerRuntimeSettings\]\n"
            rb"bEnablePlugin=True\nbAllowNetworkConnection=True\nSecurityToken=[A-F0-9]{32}\n"
            rb"bIncludeInShipping=False\nbAllowExternalStartInShipping=False\nbCompileAFSProject=False\n"
            rb"bUseCompression=False\nbLogFiles=False\nbReportStats=False\nConnectionType=USBOnly\n"
            rb"bUseManualIPAddress=False\nManualIPAddress=",
            tail,
        )
    )


def audit_trial(installed=None):
    record = read(SHARED / "seed.json")
    original = pins() | record["overlay"]
    assert record["reference"] == common.digest(original)
    current = common.inventory(TRIAL)
    assert original.keys() <= current.keys()
    changed = {key for key in original if original[key] != current[key]}
    config = common.CONFIG
    if config in changed:
        assert common.sha(common.REPO / config) == original[config]
        assert allowed_config((common.REPO / config).read_bytes(), (TRIAL / config).read_bytes())
        changed.remove(config)
    expected = {actor_file(b["package"]) for b in installed["batches"].values()} if installed else set()
    assert changed == expected, changed ^ expected
    added = current.keys() - original.keys()
    prefix = "Content/" + DEST.removeprefix("/Game/") + "/"
    assert all(k.startswith(prefix) and k.endswith(".uasset") for k in added)
    assert all((TRIAL / k).stat().st_nlink == 1 for k in added)
    return {name: current[name] for name in changed | added}


def menu_inputs():
    files = receipt.playtest_menu(common.REPO / PLUGIN)
    assert "FredDevMenu.uplugin" in files and any(k.startswith("Source/") for k in files)
    return files


def check_project():
    assert common.sha(PROJECT) == common.sha(common.REPO / PROJECT.name)
    (plugin,) = [p for p in read(PROJECT)["Plugins"] if p["Name"] == "FredDevMenu"]
    assert plugin["Enabled"] and set(plugin["TargetConfigurationDenyList"]) == {"Test", "Shipping"}


def check_menu():
    files = menu_inputs()
    assert receipt.read(SHARED / "menu.json") == files, "Stage the current menu first"
    check_project()
    staged = receipt.menu_files(TRIAL / PLUGIN)
    assert staged == files, "Unexpected or outdated source in the staged developer menu"


def menu():
    """Sync source only, touching changed files so the local build sees every update."""
    assert SHARED == OUT, "Compile the shared Lafayette menu under M9"
    source = common.REPO / PLUGIN
    target = TRIAL / PLUGIN
    assert PROJECT.is_file() and target.resolve() == target
    check_project()
    files = menu_inputs()
    for name in files:
        path = source / name
        dest = target / path.relative_to(source)
        assert dest.resolve() == dest and dest.is_relative_to(target)
        assert not dest.exists() or dest.stat().st_nlink == 1
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists() or receipt.sha(dest) != receipt.sha(path):
            shutil.copyfile(path, dest)
        assert receipt.sha(dest) == files[name]
    assert receipt.menu_files(target) == files, "Unrecognized plug-in source"
    cmd = [common.ENGINE / "Build/BatchFiles/Build.bat",
           "FredericksburgEditor", "Win64", "Development", "-Project=" + str(PROJECT),
           "-WaitMutex", "-NoHotReloadFromIDE", "-NoUBA", "-MaxParallelActions=6",
           "-Log=" + str(SHARED / "editor-build.log")]
    subprocess.run(cmd, cwd=common.REPO, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    write(SHARED / "menu.json", files)


def commandlet(mode, retained=None):
    check_menu()
    _, _, signature = inputs()
    assert PROJECT.is_file() and PROJECT.resolve() == PROJECT
    verify = mode != "install"
    if verify:
        install = read(OUT / "install.json")
        assert install["input_sha"] == signature
        assert audit_trial(install) == read(OUT / "changes.json")
    else:
        audit_trial(retained)
    script = HERE / ("ue_probe.py" if mode == "probe" else "ue_install.py")
    report = OUT / (mode + ".json")
    if report.exists():
        assert report.resolve() == report and report.stat().st_nlink == 1
        report.unlink()
    cmd = [
        common.ENGINE / "Binaries/Win64/UnrealEditor-Cmd.exe",
        PROJECT,
        "-corelimit=6",
        "-nullRHI",
        "-run=PythonScript",
        "-script=" + str(script),
        "-ModelContextProtocolPort=8887",
        "-NoAnalytics",
        "-NoLiveCoding",
        "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
        "-NoAssetRegistryCache",
        "-unattended",
        "-nop4",
        "-NoSound",
        "-NoSplash",
        "-nosaveconfig",
        "-NoAutoSave",
        "-abslog=" + str(OUT / (mode + ".log")),
    ]
    print("Starting", PROFILE, mode, flush=True)
    with (OUT / (mode + ".out")).open("wb") as stream:
        subprocess.run(
            cmd,
            cwd=OUT,
            env=os.environ | {"M9_MODE": mode},
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    result = read(report)
    assert result["input_sha"] == signature and result["level"] == LEVEL
    if mode == "install":
        write(OUT / "changes.json", audit_trial(result))
    elif mode == "verify":
        assert install == result
    else:
        assert not result["failures"], result["failures"]
        print(
            "Verified",
            len(result["doors"]),
            "doors,",
            len(result["trunks"]),
            "trunks,",
            len(result["neighbours"]),
            "neighbours",
        )
    print("Completed", PROFILE, mode, signature[:16])


def restore():
    installed = read(OUT / "install.json")
    changes = audit_trial(installed)
    assert changes == read(OUT / "changes.json")
    original = pins()
    actors = house_actors(original)
    for batch in installed["batches"].values():
        name = actor_file(batch["package"])
        src, dst = source(name, actors), TRIAL / name
        assert common.sha(src) == original[name] and common.sha(dst) == changes[name]
        shutil.copyfile(src, dst)
    audit_trial()
    print("Restored", len(installed["batches"]), PROFILE, "actor packages")


def checked_trial():
    install, probe = read(OUT / "install.json"), read(OUT / "probe.json")
    assert install == read(OUT / "verify.json")
    assert inputs()[2] == install["input_sha"] == probe["input_sha"] and not probe["failures"]
    assert audit_trial(install) == read(OUT / "changes.json")
    return install, probe


def cooked(install):
    """A valid playtest marker alone can refer to a different trial."""
    from baseline import package

    rows = package.verified_partition(package.latest(TRIAL))
    owners = {}
    for label, actor, cell in rows.values():
        if label in install["batches"]:
            assert cell and actor == install["batches"][label]["package"] and label not in owners
            owners[label] = f"{cell[0]} ({cell[1]})"
    assert owners.keys() == install["batches"].keys()
    files = package.listing()
    meshes = {item["mesh"] for kind in ("sites", "batches") for item in install[kind].values()}
    materials = {m for row in install["sites"].values() for m in row["materials"].values()}
    required = {obj.split(".")[0].casefold() + ".uasset" for obj in meshes | materials}
    required.update(level.casefold() + ".umap" for level in (LEVEL, package.MAIN))
    assert required <= files.keys(), required - files.keys()
    actual = {f for f in files if f.startswith(DEST.casefold() + "/sm_") and f.endswith(".uasset")}
    assert actual == {m.split(".")[0].casefold() + ".uasset" for m in meshes}
    return dict(spatial_actors=sum(bool(row[2]) for row in rows.values()),
                owner_cells=owners, checked_assets=len(required))


def snapshot():
    from playtest import exclusive, fingerprint, verify_city

    with exclusive():
        check_menu()
        install, probe = checked_trial()
        root = common.LOCAL_PLAYTEST / "Windows"
        files = common.inventory(root, True)
        digest = common.digest(files)
        assert digest == common.current_playtest().read_text().strip()
        assert fingerprint() == digest
        verify_city(PROJECT, digest)
        record = dict(
            profile=PROFILE,
            input_sha=install["input_sha"],
            sha=digest,
            doors=len(probe["doors"]),
            sites=len(install["sites"]),
            bytes=sum((root / k).stat().st_size for k in files),
            **cooked(install),
        )
        write(OUT / "package_files.json", files)
        write(OUT / "snapshot.json", record)
        print(record)


def audit():
    assert seed_plan()[2] == read(SHARED / "seed.json")
    check_menu()
    print("City, developer menu and original house actors verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks must be enabled")
    actions = {"seed": seed, "menu": menu, "snapshot": snapshot, "restore": restore, "audit": audit}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[*actions, "install", "verify", "probe"])
    action = parser.parse_args().action
    if action in actions:
        actions[action]()
    else:
        commandlet(action)
