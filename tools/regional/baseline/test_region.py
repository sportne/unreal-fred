"""Exercise the PowerShell transfer on a tiny disposable inventory."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import increment, region
else:
    import increment
    import region


HERE = Path(__file__).resolve().parent
MAP = "Content/World/Regional/L_RegionalStream.umap"
MAIN = "Content/MarketSquare/L_MarketSquare_Main.umap"


def write(root, name, data):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data)


def build_layer(root, layer, original):
    rollout = root / "Saved/regional-rollout"
    project = rollout / "R12C/region"
    if layer == "houses":
        shutil.copytree(rollout / "R8i/region", project)
        dest, numbers = rollout / "R12C", range(17)
    else:
        dest, numbers = rollout / "Baseline/downtown", range(17, 20)
    actors, sites = {}, {}
    for i in numbers:
        actor = increment.ACTORS + str(i)
        asset = increment.PREFIX[layer] + "Mesh_" + str(i)
        write(project, actor + ".uasset", layer)
        write(project, asset + ".uasset", layer)
        mesh = asset.replace("Content/", "/Game/")
        actors[str(i)] = dict(package=actor.replace("Content/", "/Game/"), mesh=mesh)
        sites[str(i)] = dict(id=i, batch=str(i), mesh=mesh)
    if layer == "houses":
        report = dict(level=region.stage.LEVEL, input_sha="abc", batches=actors, sites=sites)
        probe = dict(level=region.stage.LEVEL, input_sha="abc", failures=[],
                     doors={k: dict(ref=k) for k in sites})
        write(root, "tools/regional/buildings/production/Arc/outcomes.json",
              json.dumps(dict(frozen_transfer_seal="abc")))
        write(dest, "live/receipt.json", json.dumps(dict(seal="abc")))
        write(dest, "probe.json", json.dumps(probe))
    else:
        write(dest, "inputs.json", json.dumps(dict(actors=actors)))
        report = dict(input_sha=region.stage.sha(dest / "inputs.json"), actors=actors,
                      assets=[row["mesh"] for row in actors.values()])
        door = dict(stop=20, door_distance=54, threshold=0)
        plan = dict(inputs=report["input_sha"], routes={str(i): [] for i in range(117)},
                    walls={str(i): {} for i in range(96)}, blockers={str(i): {} for i in range(85)},
                    roofs={str(i): {} for i in range(7)})
        write(dest, "access-plan.json", json.dumps(plan))
        probe = dict(inputs=plan["inputs"], project=str(project), level=region.stage.LEVEL,
                     plan=region.stage.sha(dest / "access-plan.json"), failures={},
                     routes={k: door if k in plan["walls"] else {} for k in plan["routes"]},
                     blockers=plan["blockers"], roofs=plan["roofs"])
        write(dest, "access-trial.json", json.dumps(probe))
    for name in ("install.json", "verify.json"):
        write(dest, name, json.dumps(report))
    changes = region.delta(original, region.content(region.stage.inventory(project)))[1]
    write(dest, "changes.json", json.dumps(changes))
    return original | changes


class TestRegion(unittest.TestCase):
    def test_protected(self):
        with self.assertRaisesRegex(ValueError, "Protected"):
            region.delta({MAIN: "a"}, {MAIN: "b"})

    def test_unrelated_changes(self):
        old = {increment.ACTORS + f"{i}.uasset": "0" * 64 for i in range(3)}
        replaced = dict.fromkeys(old, "1" * 64)
        for path in (MAIN, "Content/R12/extra.uasset",
                     increment.PREFIX["downtown"] + "../escape.uasset"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                increment.apply_changes("downtown", old, replaced | {path: "2" * 64})

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            scripts = root / "tools/regional/baseline"
            rollout = root / "Saved/regional-rollout"
            reference = rollout / "R8i"
            for folder, label in ((root, "old"), (reference / "region", "new")):
                write(folder, MAIN, "unchanged")
                write(folder, MAP, label)
                write(folder, f"Content/{label}.uasset", label)
                write(folder, "Config/DefaultEngine.ini", label)
                write(folder, "Fredericksburg.uproject", label)
            for i in range(20):
                write(reference / "region", increment.ACTORS + str(i) + ".uasset", "actor")
            write(reference, "package/Windows/game", "game")
            old = region.stage.inventory(root)
            new = region.stage.inventory(reference / "region")
            game = region.stage.inventory(reference / "package/Windows", True)
            write(rollout, "R1/manifest.json", json.dumps({"files": old}))
            write(reference, "packaged.json", json.dumps(new))
            write(reference, "package_files.json", json.dumps(game))
            # The fixture supplies its own pinned inputs and a read-only fake Git index.
            setup = f"""
import sys, json
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0, {str(HERE)!r})
import region as r
r.ROOT = Path({str(root)!r})
r.ROLLOUT = r.ROOT / 'Saved/regional-rollout'
r.REFERENCE = r.ROLLOUT / 'R8i'
r.RECOVERY = r.ROOT / 'Saved/R8i-promotion'
r.R1_CONTENT = {region.stage.digest(region.content(old))!r}
r.R8I_SOURCE = {region.stage.digest(new)!r}
r.R8I_PACKAGE = {region.stage.digest(game)!r}
r.subprocess = Mock()
r.subprocess.check_output.return_value = {b''.join(k.encode()+bytes(1) for k in region.content(old))!r}
"""
            write(scripts, "region.py", setup + "print(json.dumps(r.audit(sys.argv[1])))")
            write(scripts, "increment.py", setup + """
import increment
increment.HOUSE_IDS = r.stage.digest({str(i): i for i in range(17)})
print(json.dumps(increment.audit(*sys.argv[1:3])))
""")
            script = scripts / "region.ps1"
            shutil.copyfile(HERE / script.name, script)

            def transfer(mode, success=True, layer="R8i"):
                result = subprocess.run(["pwsh", "-NoProfile", "-File", script, mode, "-Layer", layer],
                                        cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stderr)

            transfer("install")
            settings = {k: v for k, v in old.items() if not k.startswith("Content/")}
            self.assertEqual(region.stage.inventory(root), settings | region.content(new))
            houses = build_layer(root, "houses", region.content(new))
            arc = root / "tools/regional/buildings/production/Arc/outcomes.json"
            arc.write_text(json.dumps(dict(frozen_transfer_seal="changed")))
            transfer("install", False, layer="houses")
            arc.write_text(json.dumps(dict(frozen_transfer_seal="abc")))
            transfer("install", layer="houses")
            downtown = build_layer(root, "downtown", houses)
            probe = rollout / "Baseline/downtown/access-trial.json"
            report = json.loads(probe.read_text())
            probe.write_text(json.dumps(report | dict(failures={"route": "blocked"})))
            transfer("install", False, layer="downtown")
            probe.write_text(json.dumps(report))
            transfer("install", layer="downtown")
            self.assertEqual(region.stage.inventory(root), settings | downtown)
            square = dict(files=1, sha256=region.stage.digest({MAIN: old[MAIN]}))
            with patch.multiple(region, ROOT=root, REFERENCE=reference, R8I_SOURCE=region.stage.digest(new)), \
                 patch.multiple(increment, RECEIPT=scripts / "content.json", MARKET_SQUARE=square,
                                HOUSES=rollout / "R12C", TRIAL=rollout / "R12C/region", ARC=arc,
                                DOWNTOWN=probe.parent, HOUSE_IDS=region.stage.digest({str(i): i for i in range(17)})):
                for name, label, error in ((MAIN, "unchanged", "MarketSquare"), (MAP, "new", "Content to record")):
                    write(root, name, "resaved")
                    with self.assertRaisesRegex(ValueError, error):
                        increment.final("record")
                    self.assertFalse(increment.RECEIPT.exists())
                    write(root, name, label)
                self.assertEqual(increment.final("record"), increment.final("check"))
                with self.assertRaises(FileExistsError):
                    increment.final("record")
                write(root, MAIN, "changed")
                with self.assertRaisesRegex(ValueError, "MarketSquare"):
                    increment.final("check")
                write(root, MAIN, "unchanged")
            transfer("restore", False, layer="houses")
            transfer("restore", layer="downtown")
            self.assertEqual(region.stage.inventory(root), settings | houses)
            transfer("restore", layer="houses")
            write(root, MAP, "local edit")
            transfer("restore", False)
            self.assertEqual((root / MAP).read_text(), "local edit")
            write(root, MAP, "new")
            transfer("restore")
            self.assertEqual(region.stage.inventory(root), old)
            self.assertEqual(region.stage.inventory(reference / "region"), new)


if __name__ == "__main__":
    unittest.main()
