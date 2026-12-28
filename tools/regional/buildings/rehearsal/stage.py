"""Milestone 9. Use an independent, pinned R8i project for the block only.

Run from the checkout with desktop Python -B: seed, install, verify, probe.
Cook the verified region with tools/regional/playtest.py, then use snapshot.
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
from approaches import stage as common

ROLL = common.REPO / "Saved/regional-rollout"
BASE = ROLL / "R8i"
# Lafayette exports share M9. Each neighborhood starts from its own R8i copy.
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
PINS = {
    "packaged.json": "37a6480527fc8b2f1feded8972f31f8dfd1e3670913405beb56c3c823c98c94d",
    "package_files.json": "2a5c68318f518d8e38ef91af233342057685bb850abe5ebe92d92a1285a2bb94",
}
PROTECTED = {"0122", "0123", "0149", "0201"}
read = common.read


def write(path, data):
    assert path.resolve() == path and path.is_relative_to(OUT)
    if path.exists():
        assert path.stat().st_nlink == 1
    path.write_text(
        json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def pins(name="packaged.json"):
    path = BASE / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == PINS[name]
    return read(path)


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
        from production import receipt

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
    original = pins()
    assert common.inventory(BASE / "region") == original
    protected = common.digest(common.inventory(common.REPO))
    TRIAL.mkdir(parents=True, exist_ok=True)
    # Resume a partial copy only when every existing file is a pinned input.
    assert all(p.relative_to(TRIAL).as_posix() in original for p in TRIAL.rglob("*") if p.is_file())
    for folder in sorted({(TRIAL / name).parent for name in original}):
        assert folder.is_relative_to(TRIAL) and ".." not in folder.parts
        folder.mkdir(exist_ok=True, parents=True)
        assert folder.resolve(strict=True) == folder, folder

    def copy(name):
        src, dst = BASE / "region" / name, TRIAL / name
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
    write(SHARED / "seed.json", {"protected": protected, "reference": common.digest(original)})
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
    original = pins()
    assert read(SHARED / "seed.json")["reference"] == common.digest(original)
    current = common.inventory(TRIAL)
    assert original.keys() <= current.keys()
    changed = {key for key in original if original[key] != current[key]}
    if PRODUCTION and PROJECT.name in changed:
        from production.receipt import with_menu

        assert read(PROJECT) == with_menu(
            read(BASE / "region" / PROJECT.name), read(common.REPO / PROJECT.name)
        )
        changed.remove(PROJECT.name)
    config = common.CONFIG
    if config in changed:
        assert allowed_config((BASE / "region" / config).read_bytes(), (TRIAL / config).read_bytes())
        changed.remove(config)
    expected = {actor_file(b["package"]) for b in installed["batches"].values()} if installed else set()
    assert changed == expected, changed ^ expected
    added = current.keys() - original.keys()
    prefix = "Content/" + DEST.removeprefix("/Game/") + "/"
    assert all(k.startswith(prefix) and k.endswith(".uasset") for k in added)
    assert all((TRIAL / k).stat().st_nlink == 1 for k in added)
    return {name: current[name] for name in changed | added}


def commandlet(mode, retained=None):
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
    for batch in installed["batches"].values():
        name = actor_file(batch["package"])
        src, dst = BASE / "region" / name, TRIAL / name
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


def assignments(root):
    """Read the latest cook in a reused scratch world. Keep actor-to-cell identity."""
    logs = (root / "region/Saved/Logs/WorldPartition").glob(
        "StreamingGeneration-Cook_L_RegionalStream-*.log"
    )
    log = max(logs, key=lambda p: p.stat().st_mtime_ns)
    header, body = log.read_text(errors="replace").split("L_RegionalStream - Runtime Spatial Hash", 1)
    labels = dict(re.findall(r" Name:(\S+) Label:(\S+) SpatiallyLoaded:", header))
    rows = {}
    for entry in body.split("Content of Cell ")[1:]:
        cell = entry.splitlines()[0]
        names = re.findall(
            r"\[\+\] /Game/World/Regional/L_RegionalStream.L_RegionalStream:PersistentLevel\.(\w+)",
            entry,
        )
        assert len(names) == int(re.search(r"Actor Count: (\d+)", entry)[1])
        for name in names:
            assert name not in rows
            rows[name] = (labels.get(name), cell, "Always Loaded: True" in entry)
    assert rows
    return rows


def cooked(root, install):
    """A valid playtest marker alone can refer to a different trial."""
    original, rows = assignments(BASE), assignments(SHARED)
    assert original == rows, "Unexpected world partition changes"
    owners = {label: cell for label, cell, _ in rows.values() if label in install["batches"]}
    assert owners.keys() == install["batches"].keys()
    toc = root / "Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc"
    path = OUT / "contents.csv"
    if path.exists():
        assert path.resolve() == path and path.stat().st_nlink == 1
        path.unlink()
    cmd = [
        common.ENGINE / "Binaries/Win64/UnrealPak.exe",
        toc,
        "-List",
        "-Csv=" + str(path),
        "-abslog=" + str(OUT / "list.log"),
    ]
    with (OUT / "list.out").open("wb") as stream:
        subprocess.run(
            cmd,
            cwd=OUT,
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    files = common.listing(path)
    meshes = {item["mesh"] for kind in ("sites", "batches") for item in install[kind].values()}
    materials = {m for row in install["sites"].values() for m in row["materials"].values()}
    required = {obj.split(".")[0].casefold() + ".uasset" for obj in meshes | materials}
    assert required <= files.keys(), required - files.keys()
    actual = {f for f in files if f.startswith(DEST.casefold() + "/sm_") and f.endswith(".uasset")}
    assert actual == {m.split(".")[0].casefold() + ".uasset" for m in meshes}
    return {"spatial_actors": len(rows), "owner_cells": owners, "checked_assets": len(required)}


def snapshot():
    from playtest import exclusive

    with exclusive():
        install, probe = checked_trial()
        root = common.LOCAL_PLAYTEST / "Windows"
        files = common.inventory(root, True)
        digest = common.digest(files)
        assert digest == common.current_playtest().read_text().strip()
        if PRODUCTION:
            from playtest import fingerprint

            assert fingerprint() == digest
        else:
            assert files.keys() == pins("package_files.json").keys()
        record = dict(
            profile=PROFILE,
            input_sha=install["input_sha"],
            sha=digest,
            doors=len(probe["doors"]),
            sites=len(install["sites"]),
            bytes=sum((root / k).stat().st_size for k in files),
            **cooked(root, install),
        )
        write(OUT / "package_files.json", files)
        write(OUT / "snapshot.json", record)
        print(record)


def audit():
    assert common.inventory(BASE / "region") == pins()
    assert common.inventory(BASE / "package/Windows", True) == pins("package_files.json")
    assert common.digest(common.inventory(common.REPO)) == read(SHARED / "seed.json")["protected"]
    print("R8i source, package and production inputs unchanged")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks must be enabled")
    actions = {"seed": seed, "snapshot": snapshot, "restore": restore, "audit": audit}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[*actions, "install", "verify", "probe"])
    action = parser.parse_args().action
    if action in actions:
        actions[action]()
    else:
        commandlet(action)
