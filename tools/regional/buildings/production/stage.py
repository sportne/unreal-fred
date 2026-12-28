"""Apply a cumulative Light transfer to FRED_NEIGHBORHOOD (default R12A)."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("FRED_NEIGHBORHOOD", "R12A")
from production import receipt
from rehearsal import stage as engine

ROOT = engine.OUT
PLUGIN = Path("Plugins/FredDevMenu")
assert engine.PRODUCTION and ROOT == engine.ROLL / os.environ["FRED_NEIGHBORHOOD"]


def menu_inputs():
    return receipt.playtest_menu(engine.common.REPO / PLUGIN)


def registration():
    name = engine.PROJECT.name
    return receipt.with_menu(receipt.read(engine.BASE / "region" / name),
                             receipt.read(engine.common.REPO / name))


def check_menu():
    files = menu_inputs()
    assert receipt.read(ROOT / "menu.json") == files, "Stage the current menu first"
    assert receipt.read(engine.PROJECT) == registration()
    staged = receipt.menu_files(engine.TRIAL / PLUGIN)
    assert staged == files, "Unexpected or outdated source in the staged developer menu"


def menu():
    """Sync source only, touching changed files so the local build sees every update."""
    source = engine.common.REPO / PLUGIN
    target = engine.TRIAL / PLUGIN
    assert engine.PROJECT.is_file() and target.resolve() == target
    desired = registration()
    if receipt.read(engine.PROJECT) != desired:
        assert receipt.sha(engine.PROJECT) == engine.pins()[engine.PROJECT.name]
        engine.write(engine.PROJECT, desired)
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
    assert all(p.relative_to(target).as_posix() in files
               for p in (target / "Source").rglob("*") if p.is_file()), "Unrecognized plug-in source"
    cmd = [engine.common.ENGINE / "Build/BatchFiles/Build.bat",
           "FredericksburgEditor", "Win64", "Development", "-Project=" + str(engine.PROJECT),
           "-WaitMutex", "-NoHotReloadFromIDE", "-NoUBA", "-MaxParallelActions=6",
           "-Log=" + str(ROOT / "editor-build.log")]
    subprocess.run(cmd, cwd=engine.common.REPO, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    engine.write(ROOT / "menu.json", files)


def snapshot():
    check_menu()
    cook_record = engine.read(ROOT / "cook.json")
    current = dict(sha=engine.common.current_playtest().read_text().strip(),
                   input_sha=engine.read(ROOT / "install.json")["input_sha"])
    receipt.check_build(cook_record, current, engine.common.REPO / PLUGIN)
    assert (engine.common.LOCAL_PLAYTEST /
            "Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe").is_file()
    engine.snapshot()
    receipt.check_build(cook_record, engine.read(ROOT / "snapshot.json"), engine.common.REPO / PLUGIN)


def cook():
    from playtest import cook as package

    check_menu()
    install, _ = engine.checked_trial()
    menu_sha = receipt.seal(menu_inputs())
    digest = package(engine.PROJECT)
    engine.write(ROOT / "cook.json", dict(sha=digest, menu_sha=menu_sha, input_sha=install["input_sha"]))
    snapshot()


def sync():
    """Verify the previous installation before resetting any affected shared actor."""
    manifest, plans, signature = engine.inputs()
    active = receipt.actor_inputs(manifest, plans)
    status = ROOT / "active.json"
    before, kept = {}, {}
    if status.exists():
        prior = engine.read(status)
        before = engine.read(ROOT / "install.json")
        assert prior["install"] == receipt.seal(before)
        changes = engine.audit_trial(before)
        assert changes == engine.read(ROOT / "changes.json")
        assert prior["actors"].keys() == before["batches"].keys()
        if before["input_sha"] == signature:
            assert prior["actors"] == active
            print("Verified identical installation", len(manifest), "Light houses")
            return
        pins = engine.pins()
        for label, batch in before["batches"].items():
            if active.get(label) == prior["actors"][label]:
                kept[label] = batch
                continue
            name = engine.actor_file(batch["package"])
            src, dest = engine.BASE / "region" / name, engine.TRIAL / name
            assert receipt.sha(src) == pins[name] and receipt.sha(dest) == changes[name]
            shutil.copyfile(src, dest)
    else:
        engine.audit_trial()
    pending = {"input_sha": signature, "batches": kept}
    engine.write(ROOT / "pending.json", pending)
    if plans:
        engine.commandlet("install", pending)
        report = engine.read(ROOT / "install.json")
    else:
        report = dict(pending, level=engine.LEVEL, sites={})
        engine.write(ROOT / "install.json", report)
        engine.write(ROOT / "changes.json", engine.audit_trial())
    after = engine.read(ROOT / "changes.json")
    for label, batch in kept.items():
        name = engine.actor_file(batch["package"])
        assert changes[name] == after[name], label
    reused = 0
    for ref, old in before.get("sites", {}).items():
        if report["sites"].get(ref, {}).get("mesh") == old["mesh"]:
            path = "Content/" + old["mesh"].split(".")[0].removeprefix("/Game/") + ".uasset"
            assert changes[path] == after[path], ref
            reused += 1
    engine.write(status, {"install": receipt.seal(report), "actors": active,
                          "kept_actors": sorted(kept), "reused_meshes": reused})
    print(f"Staged {len(active)} actors, {len(kept)} untouched, {reused} prior meshes reused")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with checks enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    actions = dict(seed=engine.seed, menu=menu, sync=sync, cook=cook, snapshot=snapshot, audit=engine.audit)
    parser.add_argument("action", choices=[*actions, "verify", "probe"])
    action = parser.parse_args().action
    if action in actions:
        actions[action]()
    else:
        engine.commandlet(action)
