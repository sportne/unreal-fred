"""Install the R16 junctions in L_RegionalStream using UnrealEditor-Cmd.

Run FRED_TRAFFIC=assets, install, the short_post install, then verify
in separate PythonScript processes.
Only Traffic actors and the explicitly checked Charles correction may be saved.
"""
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "baseline")]
MODE = os.environ["FRED_TRAFFIC"]
os.environ["FRED_BLOCKS_MODE"] = MODE
import ue_blocks as b
from ue_blocks import d, dt, A, W, E
import signs_ue
import signals_materials
import signals_charles as charles
import short_post
import ue_patch


TAG = b.TAG = dt.TAG = "Traffic"
OUT = b.OUT = d.OUT = d.ROOT / "Saved/R16Traffic/pack"
d.DEST = signs_ue.DEST


def bind(plan, meshes, report):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    cells = {TAG + "_" + key: spec for key, spec in plan["cells"].items()}
    relevant = lambda label: label == charles.LABEL or label.startswith(TAG + "_")
    descs = [a for a in W.get_actor_descs() if relevant(str(a.label))]
    labels = {str(a.label): a for a in descs}
    assert len(labels)==len(descs) and charles.LABEL in labels
    assert labels.keys() - {charles.LABEL} <= cells.keys()
    if MODE == "verify":
        assert labels.keys() - {charles.LABEL} == cells.keys()
    W.load_actors([a.guid for a in descs])
    actors = [a for a in A.get_all_level_actors() if relevant(a.get_actor_label())]
    loaded = {a.get_actor_label(): a for a in actors}
    assert len(loaded)==len(actors) and loaded.keys()==labels.keys()
    save = []
    for label, spec in cells.items():
        actor, data = b.cell(loaded.get(label), label, spec, plan, meshes, report, save)
        package = actor.get_package().get_name()
        assert package.startswith(d.ACTORS)
        file = d.ROOT / d.filename(package)
        assert file.resolve() == file
        if label in labels:
            assert labels[label].is_spatially_loaded and str(labels[label].actor_package)==package
            assert file.stat().st_nlink==1
        else:
            assert MODE=="install" and not file.exists()
        report["actors"][label] = dict(package=package, **data)
    assert len(set(a["package"] for a in report["actors"].values()))==len(cells)
    report["retired"] = charles.correct(loaded[charles.LABEL], MODE=="install")
    if save:
        assert MODE=="install" and u.EditorLoadingAndSavingUtils.save_packages(save, False)


def main():
    assert __debug__ and MODE in ("assets", "install", "verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==d.ROOT
    raw = (OUT/"inputs.json").read_bytes()
    plan = json.loads(raw)
    report = dict(input_sha=d.digest(raw), actors={}, assets={})
    if MODE!="assets":
        assert d.read(OUT/"assets.json")["input_sha"]==report["input_sha"]
    stock = b.checked_stock(plan)
    stock[signs_ue.MATERIAL] = signs_ue.prepare(MODE=="assets")
    report["atlas"] = d.sha(signs_ue.PNG)
    report["display"] = signals_materials.prepare(MODE=="assets")
    meshes = dict(stock)
    if MODE=="verify":
        expected = d.read(OUT/"install.json")
        assert expected["input_sha"] == report["input_sha"]
    for key, row in sorted(plan["meshes"].items()):
        if MODE=="verify":
            package = ue_patch.installed_path(expected, key)
            meshes[key] = ue_patch.checked(b, key, row, stock, report["assets"], package)
            dt.readback(meshes[key], dt.read_faces(key, row))
        elif key in ue_patch.FIXED and not ue_patch.signature(row).startswith(ue_patch.FIXED[key][0]):
            # Prince Edward and the median keep their installed paths and actors.
            meshes[key] = ue_patch.checked(b, key, row, stock, report["assets"])
        else:
            meshes[key] = b.mesh(key, row, stock, report["assets"])
    if MODE!="assets":
        assert d.read(OUT/"assets.json")==report
        # The survey lists the original 4A kit. Standalone walk displays
        # receive the shorter shaft without changing the authored sockets.
        if MODE=="verify" or E.does_asset_exist(short_post.VARIANT):
            meshes[short_post.ORIGINAL] = short_post.checked()
        bind(plan, meshes, report)
        if MODE=="verify":
            source = stock[short_post.ORIGINAL].get_path_name()
            total = 0
            for actor in expected["actors"].values():
                for group in actor["groups"].values():
                    if group["mesh"] in (source, short_post.OBJECT):
                        total += len(group["placements"])
                        group["mesh"] = short_post.OBJECT
            assert total==44 and report==expected
    d.write(OUT/(MODE+".json"),report)
    u.log(f"R16 traffic {MODE} checked {len(plan['meshes'])} meshes and {len(report['actors'])} actors")


if __name__ == "__main__":
    main()
