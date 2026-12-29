"""Audit the shared Windows game after playtest.py cook --city and root verification."""
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import playtest

stage = playtest.stage
ROLL = stage.REPO / "Saved/regional-rollout"
OUT = ROLL / "Baseline"
CITY = playtest.CITY
MAIN = "/Game/MarketSquare/L_MarketSquare_Main"
R8I_LOG = "e45321a8b58c30d29ef8d1daa69af5e8bc066a12c6e3e89fd5ecc07108ca15ef"


def latest(project):
    logs = (project / "Saved/Logs/WorldPartition").glob("StreamingGeneration-Cook_L_RegionalStream-*.log")
    return max(logs, key=lambda p: p.stat().st_mtime_ns)


def partition(log):
    """Like stage.cells, but retain the actor package on streamed rows as well."""
    head, body = log.read_text(errors="replace").split("L_RegionalStream - Runtime Spatial Hash", 1)
    labels = dict(re.findall(r" Name:(\S+) Label:(\S+) SpatiallyLoaded:", head))
    fixed = head.split("[+] Content of L_RegionalStream Persistent Level")[1]
    rows = {}

    def add(text, cell):
        actors = re.findall(r"PersistentLevel\.(\w+)\s+[ |\-]+(?:Actor )?Package: (\S+)", text)
        assert len(actors) == int(re.search(r"Actor Count: (\d+)", text)[1])
        for name, package in actors:
            assert name not in rows
            rows[name] = (labels[name], package, cell)

    add(fixed, None)
    for entry in body.split("Content of Cell ")[1:]:
        assert "Always Loaded: False" in entry and "Spatially Loaded: True" in entry
        cell = re.fullmatch(r"(L_RegionalStream_\S+) \((\w+)\)", entry.splitlines()[0]).groups()
        add(entry, cell)
    grids = re.findall(r"\[\+\] (\w+)\s*\n .*?Origin: (.+)\n .*?Cell Size: (\d+)\n .*?\n .*?Loading Range: ([0-9.]+)", body)
    assert len(rows) == 6447 and len(grids) == 4
    return rows, sorted(grids)


def assignments(log, houses, downtown):
    original = latest(ROLL / "R8i/region")
    assert stage.sha(original) == R8I_LOG
    reference, settings = partition(original)
    rows, grids = partition(log)
    assert grids == settings, grids
    changed = [name for name in rows.keys() | reference.keys() if rows.get(name) != reference.get(name)]
    assert not changed, (len(changed), changed[:10])
    for group, count, spatial in ((houses["batches"], 17, True), (downtown["actors"], 3, False)):
        assert len(group) == count
        for label, actor in group.items():
            (match,) = [row for row in rows.values() if row[0] == label]
            assert match[1] == actor["package"] and bool(match[2]) == spatial, label
    keys = {cell[1] for _, _, cell in rows.values() if cell}
    assert len(keys) == 4645 and sum(bool(row[2]) for row in rows.values()) == 5339
    return keys


def listing():
    toc = stage.LOCAL_PLAYTEST / "Windows/Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc"
    with TemporaryDirectory(dir=OUT) as folder:
        csv = Path(folder) / "contents.csv"
        subprocess.run([stage.ENGINE / "Binaries/Win64/UnrealPak.exe", toc, "-List",
                        "-Csv=" + str(csv), "-abslog=" + str(csv.with_suffix(".log"))],
                       cwd=folder, stdout=subprocess.DEVNULL, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return stage.listing(csv)


def check_files(files, keys, houses, downtown):
    required = {MAIN + ".umap", CITY + ".umap"}
    required.update(f"{CITY}/_Generated_/{key}.umap" for key in keys)
    meshes = {r["mesh"] for kind in ("sites", "batches") for r in houses[kind].values()}
    assert len(houses["sites"]) == 134 and len(meshes) == 151
    for actor in downtown["actors"].values():
        meshes.add(actor["root"])
        meshes.update(g["mesh"] for g in actor["groups"].values())
    required.update(obj.split(".")[0] + ".uasset" for obj in meshes)
    missing = sorted(name for name in required if name.casefold() not in files)
    assert not missing, (len(missing), missing[:10])
    return len(meshes)


def main():
    with playtest.exclusive():
        package = playtest.fingerprint()
        playtest.verify_city(stage.REPO / "Fredericksburg.uproject", package)
        assert package == stage.current_playtest().read_text().strip()
        houses = stage.read(ROLL / "R12C/verify.json")
        downtown = stage.read(OUT / "downtown/checkout.json")
        assert downtown == stage.read(OUT / "downtown/verify.json")
        log = latest(stage.REPO)
        assert log.stat().st_mtime_ns <= stage.current_playtest().stat().st_mtime_ns
        keys = assignments(log, houses, downtown)
        count = check_files(listing(), keys, houses, downtown)
        print(json.dumps(dict(package=package, log=log.name, maps=2, cells=len(keys),
                              spatial=5339, persistent=1108, meshes=count)))


if __name__ == "__main__":
    main()
