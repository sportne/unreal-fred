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
CITY = playtest.CITY
MAIN = "/Game/MarketSquare/L_MarketSquare_Main"
# From the R8i World Partition cook log, SHA-256
# e45321a8b58c30d29ef8d1daa69af5e8bc066a12c6e3e89fd5ecc07108ca15ef.
R8I_PARTITION = "7b411036b6e946891a5bacbd449d2e2553f729597a905fa24e161ac8b5cc7633"
# Mesh package names from the installed 17 residential and three downtown actors.
CITY_MESHES = "72f0fee87bec227bc47204a2f33428c4961b7ecfcb96b658cab2c5d671536b01"


def latest(project):
    logs = (project / "Saved/Logs/WorldPartition").glob("StreamingGeneration-Cook_L_RegionalStream-*.log")
    log = max(logs, key=lambda p: p.stat().st_mtime_ns, default=None)
    if log is None:
        raise FileNotFoundError(f"No city cook log for {project}")
    return log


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


def verified_partition(log):
    """Check every actor name, label, package, cell and grid against the original cook."""
    rows, grids = partition(log)
    digest = stage.digest({"actors": rows, "grids": grids})
    if digest != R8I_PARTITION:
        raise ValueError(f"Actor assignments or grid settings differ from R8i in {log}: {digest}")
    return rows


def assignments(log):
    rows = verified_partition(log)
    keys = {cell[1] for _, _, cell in rows.values() if cell}
    assert len(keys) == 4645 and sum(bool(row[2]) for row in rows.values()) == 5339
    return keys


def listing():
    toc = stage.LOCAL_PLAYTEST / "Windows/Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc"
    with TemporaryDirectory(dir=stage.LOCAL_PLAYTEST) as folder:
        csv = Path(folder) / "contents.csv"
        subprocess.run([stage.ENGINE / "Binaries/Win64/UnrealPak.exe", toc, "-List",
                        "-Csv=" + str(csv), "-abslog=" + str(csv.with_suffix(".log"))],
                       cwd=folder, stdout=subprocess.DEVNULL, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return stage.listing(csv)


def installed_meshes():
    """Use the installed assets and the shared street kit without scratch transfer reports."""
    content = stage.REPO / "Content"
    meshes = {"/Game/" + path.relative_to(content).as_posix()
              for folder in ("R12", "World/Regional/Downtown")
              for path in (content / folder).glob("SM_*.uasset")}
    meshes.update(f"/Game/MarketSquare/StreetLife/SM_MSI_{name}.uasset"
                  for name in ("FlutedWastebasket", "LoopRack"))
    meshes.update(f"/Game/Streetscape/SM_Fred_{name}.uasset" for name in (
        "BroadTree", "CurbLantern", "PlazaShoe", "SignBlank", "SignPost", "SignPostBracket",
        "SignalArm", "SignalGreen", "SignalHead", "SignalMast", "SignalRed", "StreetTree", "TimberPole"))
    assert len(meshes) == 253 and stage.digest(sorted(meshes)) == CITY_MESHES, "City mesh set changed"
    return meshes


def check_files(files, keys):
    required = {MAIN + ".umap", CITY + ".umap"}
    required.update(f"{CITY}/_Generated_/{key}.umap" for key in keys)
    meshes = installed_meshes()
    required.update(meshes)
    missing = sorted(name for name in required if name.casefold() not in files)
    assert not missing, (len(missing), missing[:10])
    return len(meshes)


def main():
    with playtest.exclusive():
        package = playtest.fingerprint()
        playtest.verify_city(stage.REPO / "Fredericksburg.uproject", package)
        assert package == stage.current_playtest().read_text().strip()
        log = latest(stage.REPO)
        assert log.stat().st_mtime_ns <= stage.current_playtest().stat().st_mtime_ns
        keys = assignments(log)
        count = check_files(listing(), keys)
        print(json.dumps(dict(package=package, log=log.name, maps=2, cells=len(keys),
                              spatial=5339, persistent=1108, meshes=count)))


if __name__ == "__main__":
    main()
