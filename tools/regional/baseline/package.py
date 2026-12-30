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
EXPANSION = "World/Regional/CityBlocks"
# Checked against the 170 saved street actor labels and external packages.
STREET_PARTITION = "db95a18236dd72a4d61fd9662ca33f82e146f9215b54f53df077db012e2bc40e"


def street_cell(label):
    return re.fullmatch(r"CityBlocks_X\d+Y\d+", label) is not None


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
    exterior = [r for r in rows.values() if street_cell(r[0])]
    assert len(rows) == 6447 + len(exterior) and len(grids) == 4
    assert len(exterior) == len(set(label for label, _, _ in exterior))
    assert all(cell for _, _, cell in exterior)
    return rows, sorted(grids)


def verified_partition(log):
    """Check every actor name, label, package, cell and grid against the original cook."""
    rows, grids = partition(log)
    previous = {k: v for k, v in rows.items() if not street_cell(v[0])}
    digest = stage.digest({"actors": previous, "grids": grids})
    if digest != R8I_PARTITION:
        raise ValueError(f"Actor assignments or grid settings differ from R8i in {log}: {digest}")
    return rows


def cell_keys(rows):
    keys = {cell[1] for _, _, cell in rows.values() if cell}
    old = [cell for label, _, cell in rows.values() if cell and not street_cell(label)]
    assert len({v[1] for v in old}) == 4645 and len(old) == 5339
    return keys


def assignments(log):
    return cell_keys(verified_partition(log))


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


def expansion_packages():
    """Include all new meshes and instance materials. Exclude superseded shells.

    Previous R12 roots still used for collision remain required. A new hidden
    mesh replaces the collision root only for groups with signed cuts.
    """
    content = stage.REPO / "Content"
    assets = {"/Game/" + p.relative_to(content).as_posix()
              for p in (content / EXPANSION).glob("*.uasset")}
    shells = set()
    for path in assets:
        name = Path(path).name
        res = re.fullmatch(r"SM_Z_Solid_(Near_\d+_\w{16})_\w{12}\.uasset", name)
        if res:
            shells.add("/Game/R12/SM_" + res[1] + ".uasset")
        res = re.fullmatch(r"SM_([ABC]_Base_\w{12})_Building00_\w{12}\.uasset", name)
        if res:
            shells.add("/Game/World/Regional/Downtown/SM_" + res[1] + ".uasset")
    old = installed_meshes()
    assert len(shells) == 16 and shells <= old
    assert sum(Path(path).name.startswith("SM_") for path in assets) == 705
    assets.update("/Game/Streetscape/SM_Fred_" + name + ".uasset"
                  for name in ("Hydrant", "RoadwayArm", "RoadwayPost"))
    assets.add("/Game/MarketSquare/StreetLife/SM_MSI_RibbonBench.uasset")
    return (old - shells) | assets


def check_files(files, keys, expanded=False):
    required = {MAIN + ".umap", CITY + ".umap"}
    required.update(f"{CITY}/_Generated_/{key}.umap" for key in keys)
    meshes = expansion_packages() if expanded else installed_meshes()
    required.update(meshes)
    missing = sorted(name for name in required if name.casefold() not in files)
    assert not missing, (len(missing), missing[:10])
    return sum(Path(p).name.startswith("SM_") for p in meshes)


def main():
    with playtest.exclusive():
        package = playtest.fingerprint()
        playtest.verify_city(stage.REPO / "Fredericksburg.uproject", package)
        assert package == stage.current_playtest().read_text().strip()
        log = latest(stage.REPO)
        assert log.stat().st_mtime_ns <= stage.current_playtest().stat().st_mtime_ns
        actors = verified_partition(log)
        keys = cell_keys(actors)
        expanded = (stage.REPO / "Content" / EXPANSION).is_dir()
        streets = {k: v for k, v in actors.items() if street_cell(v[0])}
        assert len(streets) == (170 if expanded else 0)
        if expanded:
            assert stage.digest(streets) == STREET_PARTITION, "Street actor assignments changed"
        count = check_files(listing(), keys, expanded)
        spatial = sum(bool(cell) for _, _, cell in actors.values())
        print(json.dumps(dict(package=package, log=log.name, maps=2, cells=len(keys),
                              spatial=spatial, persistent=len(actors) - spatial, meshes=count)))


if __name__ == "__main__":
    main()
