"""Apply a cumulative Light transfer to FRED_NEIGHBORHOOD (default R12A)."""

import argparse
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("FRED_NEIGHBORHOOD", "R12A")
from production import receipt
from rehearsal import stage as engine

ROOT = engine.OUT
PLUGIN = engine.PLUGIN
assert engine.PRODUCTION and ROOT == engine.ROLL / os.environ["FRED_NEIGHBORHOOD"]


def snapshot():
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

    engine.check_menu()
    install, _ = engine.checked_trial()
    menu_sha = receipt.seal(engine.menu_inputs())
    digest = package(engine.PROJECT, city=True)
    engine.write(ROOT / "cook.json", dict(sha=digest, menu_sha=menu_sha, input_sha=install["input_sha"]))
    snapshot()


def sync():
    """Verify the previous installation before resetting any affected shared actor."""
    engine.check_menu()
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
        actors = engine.house_actors(pins)
        for label, batch in before["batches"].items():
            if active.get(label) == prior["actors"][label]:
                kept[label] = batch
                continue
            name = engine.actor_file(batch["package"])
            src, dest = engine.source(name, actors), engine.TRIAL / name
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
    actions = dict(seed=engine.seed, menu=engine.menu, sync=sync, cook=cook, snapshot=snapshot, audit=engine.audit)
    parser.add_argument("action", choices=[*actions, "verify", "probe"])
    action = parser.parse_args().action
    if action in actions:
        actions[action]()
    else:
        engine.commandlet(action)
