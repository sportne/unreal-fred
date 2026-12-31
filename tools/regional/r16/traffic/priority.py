"""Stage a STOP-only edit from a verified R16Traffic layout and pack.

Run with the explicit junction IDs, e.g. python -B priority.py J353707e J353119s.
Use a fresh Saved/R16Priority/integration folder for each separate installation.
Next run this file in two UE PythonScript commandlets (-AllowCommandletRendering),
first FRED_PRIORITY=apply, then FRED_PRIORITY=verify. Only verify refreshes the
Saved/R16Traffic receipts. The original pack/patch.json is historical.

For the one-time blade and link correction use --connections instead of IDs,
then FRED_CONNECTIONS=apply and verify. See connections.py for prerequisites.

Interrupted save: close UE and retain the staging folder. If every planned
mesh saved and the old receipts are intact, retry verify. After a partial
save, check the actor hashes and backup/*.uasset against plan.json. Restore
only the changed mesh paths in that plan from the corresponding backup,
after confirming no intervening edits. If receipt publication was interrupted,
revert only candidate-matching receipt files to prior/ before retrying.
Stop on any unexplained mismatch. Recheck all original hashes before retiring
the failed backup and restarting apply. Never restore actor or shared assets.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inventory
from ue_patch import digest, installed_path, read, signature

OUT = inventory.OUT
CONNECTIONS = sys.argv[1:] == ["--connections"] or "FRED_CONNECTIONS" in os.environ
WORK = OUT.parent / ("R16Connections/install" if CONNECTIONS else "R16Priority/integration")
OLD, NEW = WORK/"prior", WORK/"candidate"
BACKUP = WORK/"backup"
INPUTS = ("layout.json", "controls.json", "signal/controllers.json", "sign/atlas.json",
          "pack/inputs.json", "pack/assets.json", "pack/install.json", "pack/verify.json")
if CONNECTIONS:
    import connections
    INPUTS += ("network/junctions.json",)


def sha(file):
    return digest(file.read_bytes())


def packages(keys, install):
    """Pin the affected owners and their meshes between planning and saving."""
    files = {}
    for key in keys:
        actor = install["actors"]["Traffic_" + key.split("_")[1]]["package"]
        assert actor.startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
        for path in (actor, installed_path(install, key)):
            file = HERE.parents[3]/"Content"/(path[6:] + ".uasset")
            assert file.resolve() == file and file.stat().st_nlink == 1
            files[path] = sha(file)
    return files


def clearance(layout):
    """Recover installed cuts including their along-curb shifts, without old UE readbacks."""
    import ramp_extended as r
    sites = r.inventory(r.roads.sources()[0], True)[0]
    completed = read(r.CORE/"output", "results")["completed"]
    cuts = []
    for key, row in completed.items():
        site = sites[key]
        center = site.center + row.get("shift", 0) * site.along
        cuts.append(replace(site, center=center, extent=row["extent"]).footprint())
    assert len(cuts) == 205
    tree = r.sh.STRtree(cuts)
    for key, pole in layout["poles"].items():
        point = r.sh.Point(pole["xyz"][:2])
        margin = .15 if pole["kind"] == "post" else .41
        assert not tree.query(point, predicate="dwithin", distance=margin).size, key


def check_plates(node, controls, old, new):
    """Only STOPs, their plaques and the observed S04 warning pairs can change."""
    jid = node["id"]
    arms = {a["id"]: a for a in node["arms"] if a["incoming"]}
    stops = set(controls["stops"])
    assert len(stops) == len(controls["stops"]) and stops <= arms.keys(), jid
    all_way = len(stops) >= 3 and stops == arms.keys()
    assert controls["all_way"] == all_way, jid
    expected = {"Control_"+a: ["@stop", "@allway"] if all_way else ["@stop"] for a in stops}
    changed = {"@stop", "@allway"}
    if jid == "J353707e":
        changed.update(("@ped", "@down_left", "@down_right"))
        for aid, arm in arms.items():
            if arm["name"] == "Germania St":
                assert aid not in stops and aid in controls["crossings"]
                expected["Cross_"+aid] = ["@ped", "@down_left"]

    def retained(layout):
        return Counter((p["key"], tuple(p["facing"])) for p in layout["plates"]
                       if p["junction"] == jid and p["key"] not in changed)

    assert retained(old) == retained(new), jid
    plates = [p for p in new["plates"] if p["junction"] == jid and p["key"] in changed]
    assert Counter((p["host"], p["key"]) for p in plates) == Counter(
        (host, key) for host, keys in expected.items() for key in keys), jid
    for p in plates:
        post = new["poles"][p["host"]]
        aid = p["host"].split("_")[1]
        assert post["junction"] == jid and post["arm"] == aid and post["xyz"] == p["xyz"]
        arm = arms[aid]
        seats = arm["right"] if p["host"].startswith("Cross_") else arm["right"] + arm["left"]
        assert any(s["xyz"] == p["xyz"] and s["out"] == p["facing"] for s in seats), p


def changes(sites):
    """Refuse to transfer unrelated control, hardware, paint, stock or cell changes."""
    before, after = (read(p, "controls") for p in (OLD, NEW))
    assert before.keys() == after.keys()
    changed = {k for k in before if before[k] != after[k]}
    assert changed == set(sites) and changed, changed
    old, new = (read(p, "layout") for p in (OLD, NEW))
    assert old["parts"] == new["parts"] and old["assigned"] == new["assigned"]
    assert not old["issues"] and not new["issues"]
    if CONNECTIONS:
        connections.check(OLD, NEW, before, after, old, new)
    else:
        check_priority(changed, before, after, old, new)
    a, b = (read(p/"pack", "inputs") for p in (OLD, NEW))
    assert a | {"meshes": b["meshes"]} == b and a["meshes"].keys() == b["meshes"].keys()
    keys = []
    for key, prev in a["meshes"].items():
        row = b["meshes"][key]
        if row != prev:
            assert key.startswith(("Signs_", "Pins_")) and prev["hidden"] == row["hidden"], key
            assert [m for m, n in prev["slots"]] == [m for m, n in row["slots"]], key
            keys.append(key)
    assert keys
    if CONNECTIONS:
        assert {k for k in keys if k.startswith("Pins_")} == {"Pins_X95Y95", "Pins_X101Y102"}
    return keys


def check_priority(changed, before, after, old, new):
    for k in changed:
        assert not before[k]["controller"]
        assert after[k] == before[k] | {f: after[k][f] for f in ("stops", "basis", "all_way")}, k
    for field in ("poles", "plates"):
        def neighbors(plan):
            rows = plan[field].values() if field == "poles" else plan[field]
            return [p for p in rows if p["junction"] not in changed or
                    (field == "poles" and p["kind"] != "post")]
        assert neighbors(old) == neighbors(new), field
    nodes = {j["id"]: j for j in read(OUT/"network", "junctions")["junctions"]}
    for k in changed:
        check_plates(nodes[k], after[k], old, new)


def stage(sites):
    import bundle
    import signals
    import streets
    import short_post
    assert sites and not BACKUP.exists()
    for name in INPUTS:
        (OLD/name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OUT/name, OLD/name)
    NEW.mkdir(exist_ok=True)
    evidence = inventory.EVIDENCE.read_bytes()
    survey = OUT/"network/junctions.json"
    if CONNECTIONS:
        survey = NEW/"network/junctions.json"
        survey.parent.mkdir(exist_ok=True)
        shutil.copyfile(WORK.parent/"links/network/junctions.json", survey)
    controls = inventory.build(json.loads(survey.read_bytes()), json.loads(evidence))
    (NEW/"controls.json").write_text(json.dumps(controls, indent=1, sort_keys=True))
    if CONNECTIONS:
        assert controls == read(WORK.parent/"links", "controls")
    streets.Placements(NEW, survey=survey).arrange().write(NEW/signals.TABLE.name)
    assert sha(NEW/signals.TABLE.name) == sha(signals.TABLE)
    assert sha(NEW/"signal/controllers.json") == sha(OLD/"signal/controllers.json")
    for folder in (OLD, NEW):
        bundle.bundle(folder, survey=survey if folder == NEW else OUT/"network/junctions.json")
        assert sha(folder/"sign/atlas.json") == sha(OUT/"sign/atlas.json")
        short_post.targets(read(folder/"pack", "inputs"), read(folder, "layout"))
    assert all(sha(OLD/name) == sha(OUT/name) for name in INPUTS)
    clearance(read(NEW, "layout"))
    keys = changes(sites)
    prior, candidate = (read(p/"pack", "inputs")["meshes"] for p in (OLD, NEW))
    install = read(OLD/"pack", "install")
    for name in ("assets", "install", "verify"):
        report = read(OLD/"pack", name)
        assert report["input_sha"] == sha(OLD/"pack/inputs.json")
        report["input_sha"] = sha(NEW/"pack/inputs.json")
        for key in keys:
            path = installed_path(install, key)
            assert report["assets"][path] == signature(prior[key])
            report["assets"][path] = signature(candidate[key])
        (NEW/"pack"/(name+".json")).write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
    manifest = dict(sites=sites, keys=keys, evidence=digest(evidence), packages=packages(keys, install),
                    files={n:sha(NEW/n) for n in INPUTS})
    (WORK/"plan.json").write_text(json.dumps(manifest, indent=2))
    print("Staged", sites, keys)


def verify(t, folder):
    t.OUT = t.b.OUT = t.d.OUT = folder/"pack"
    t.signs_ue.PNG = folder/"sign"/t.signs_ue.PNG.name
    expected = read(t.OUT, "verify")
    t.main()
    assert read(t.OUT, "verify") == expected


def updates(keys):
    """Match both plans and retain the current cache policy, including absent binaries."""
    names = [n for n in INPUTS if sha(OLD/n) != sha(NEW/n)]
    assert not {"sign/atlas.json", "signal/controllers.json"}.intersection(names)
    for folder in (OLD, NEW):
        pack = folder/"pack"
        rows = read(pack, "inputs")["meshes"]
        install = read(pack, "install")
        for key in keys:
            assert sha(pack/(key+".bin")) == rows[key]["sha"], key
        for report in (install, read(pack, "assets"), read(pack, "verify")):
            assert report["input_sha"] == sha(pack/"inputs.json")
            for key in keys:
                assert report["assets"][installed_path(install, key)] == signature(rows[key])
    names += [f"pack/{key}.bin" for key in keys if os.path.lexists(OUT/"pack"/(key+".bin"))]
    for name in names:
        dest = OUT/name
        assert dest.resolve() == dest and dest.stat().st_nlink == 1
        assert sha(dest) == sha(OLD/name), dest
    return names


def publish(names):
    """Replace only staged files. Preserve the old copies until review completes."""
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        pending = Path(tmp)
        for name in names:
            for folder in (OLD, NEW):
                file = pending/folder.name/name
                file.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(folder/name, file)
                assert sha(file) == sha(folder/name)
        replaced = []
        try:
            for name in names:
                assert sha(OUT/name) == sha(OLD/name), name
                (pending/NEW.name/name).replace(OUT/name)
                replaced.append(name)
        except BaseException:
            for name in reversed(replaced):
                (pending/OLD.name/name).replace(OUT/name)
            raise


def apply(t, keys, original):
    import ue_curb
    import ue_patch
    verify(t, OLD)
    install = read(OLD/"pack", "install")
    plan = read(NEW/"pack", "inputs")
    stock = t.b.checked_stock(plan)
    stock[t.signs_ue.MATERIAL] = t.signs_ue.prepare(False)
    pending = []
    for key in keys:
        path = installed_path(install, key)
        actor = install["actors"]["Traffic_" + key.split("_")[1]]["package"]
        assert list(map(str, t.E.find_package_referencers_for_asset(path, False))) == [actor]
        file = ue_curb.package(path)
        assert file.stat().st_nlink == 1
        sm = t.u.load_asset(path)
        row = plan["meshes"][key]
        sm.modify()
        ue_patch.update(t, sm, ue_patch.geometry(NEW/"pack", key, row),
                        [stock[name] for name, _ in row["slots"]])
        t.E.set_metadata_tag(sm, "Traffic", signature(row))
        ue_patch.checked(t.b, key, row, stock, {}, path)
        pending.append((file, sm))
    assert packages(keys, install) == original
    BACKUP.mkdir()
    for file, sm in pending:
        shutil.copyfile(file, BACKUP/file.name)
        assert sha(file) == sha(BACKUP/file.name)
    for file, sm in pending:
        assert t.E.save_loaded_asset(sm, False) and sha(file) != sha(BACKUP/file.name)
    t.u.log(f"R16 priority saved only {keys}")


def commandlet(mode):
    os.environ["FRED_TRAFFIC"] = "verify"
    import ue_traffic as t
    assert mode in ("apply", "verify")
    plan = read(WORK, "plan")
    assert plan["evidence"] == sha(inventory.EVIDENCE)
    assert plan["files"] == {n:sha(NEW/n) for n in INPUTS}
    assert all(sha(OLD/n) == sha(OUT/n) for n in INPUTS)
    assert changes(plan["sites"]) == plan["keys"]
    install = read(OLD/"pack", "install")
    current = packages(plan["keys"], install)
    modified = {k for k in current if current[k] != plan["packages"][k]}
    if mode == "apply":
        assert not BACKUP.exists() and not modified
        updates(plan["keys"])
        apply(t, plan["keys"], plan["packages"])
    else:
        assert BACKUP.is_dir()
        assert modified == {installed_path(install, key) for key in plan["keys"]}
        for path in modified:
            assert sha(BACKUP/(path.split("/")[-1]+".uasset")) == plan["packages"][path]
        verify(t, NEW)
        publish(updates(plan["keys"]))
        t.u.log(f"R16 priority verified {plan['keys']} and refreshed traffic receipts")


if __name__ == "__main__":
    if not __debug__ or WORK.resolve() != WORK:
        raise RuntimeError("Use assertions and a local staging directory")
    if CONNECTIONS:
        assert "FRED_PRIORITY" not in os.environ
        if "FRED_CONNECTIONS" in os.environ:
            commandlet(os.environ["FRED_CONNECTIONS"])
        else:
            stage(sorted(connections.SITES))
    elif "FRED_PRIORITY" in os.environ:
        commandlet(os.environ["FRED_PRIORITY"])
    else:
        stage(sys.argv[1:])
