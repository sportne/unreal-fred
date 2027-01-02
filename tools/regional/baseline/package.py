"""Audit the shared Windows game after playtest.py cook --city and root verification."""
import json
import re
import subprocess
import sys
from hashlib import sha256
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
FINISH = "World/Regional/StreetFinish"
TRAFFIC = "World/Regional/Traffic"
# 66 external actors checked against their installed labels and 23 shared streaming cells.
TRAFFIC_PARTITION = "bf121bc50966c92fa4042d443a1fc0c5e9bbb48fa5baa89c2fff19e4c9a5a9f4"
# Matched all 84 R16 labels and external packages to their streamed cells.
FINISH_PARTITION = "c1fdf6dee6d380f80c0612fef380f6773a9aa8bb724d06eb38cb2bf5ad88f396"
R16 = Path(__file__).resolve().parents[1] / "r16"
LANDMARKS = R16.parent / "r17/landmarks/release.json"
CORRIDORS = R16.parent / "r18/release.json"
BRIDGE_TILES = {"C1", "C2", "C315", "C320", "C321", "C326"}
BRIDGE_ROOT = "/Game/World/Regional/Bridges/"
TREE_LODS = {f"/Game/RegionalVegetation/Intermediate/SM_Mid_{name}.uasset"
             for name in ("BroadTree", "MatureShade", "StreetTree", "TallWood")}


def street_cell(label):
    return re.fullmatch(r"CityBlocks_X\d+Y\d+", label) is not None


def finish_cell(label):
    return re.fullmatch(r"StreetFinish_X\d{2,3}Y\d{2,3}", label) is not None


def traffic_cell(label):
    return re.fullmatch(r"Traffic_X\d{2,3}Y\d{2,3}", label) is not None


def added_cell(label):
    return street_cell(label) or finish_cell(label) or traffic_cell(label)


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
    exterior = [r for r in rows.values() if added_cell(r[0])]
    assert len(rows) == 6447 + len(exterior) and len(grids) == 4
    assert len(exterior) == len(set(label for label, _, _ in exterior))
    assert all(cell for _, _, cell in exterior)
    return rows, sorted(grids)


def verified_partition(log):
    """Check every actor name, label, package, cell and grid against the original cook."""
    rows, grids = partition(log)
    previous = {k: v for k, v in rows.items() if not added_cell(v[0])}
    digest = stage.digest({"actors": previous, "grids": grids})
    if digest != R8I_PARTITION:
        raise ValueError(f"Actor assignments or grid settings differ from R8i in {log}: {digest}")
    return rows


def cell_keys(rows):
    keys = {cell[1] for _, _, cell in rows.values() if cell}
    old = [cell for label, _, cell in rows.values() if cell and not added_cell(label)]
    assert len({v[1] for v in old}) == 4645 and len(old) == 5339
    return keys


def assignments(log):
    return cell_keys(verified_partition(log))


def listing(root=stage.LOCAL_PLAYTEST):
    toc = root / "Windows/Fredericksburg/Content/Paks/Fredericksburg-Windows.utoc"
    with TemporaryDirectory(dir=root) as folder:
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
    # The campus tile retains all its neighbours but drops the old tower shell.
    tile = "SM_Regional02_0116"
    visible = tile + "_Building00_844c402b812b"
    assets.remove(f"/Game/World/Regional/CityBlocks/{visible}.uasset")
    assets.update(f"/Game/World/Regional/Campanile/{name}.uasset" for name in (
        f"SM_{visible}_Retained", f"SM_{tile}_Retained",
        "SM_CentennialCampanile", "SM_CentennialCampanile_Collision",
        "SM_CentennialCourt", "SM_CentennialCourt_Collision"))
    # Keep the surrounding station tile and replace only the two shaft shells.
    elevator_root = "/Game/World/Regional/Elevators/"
    for name in ("SM_Near_0197_df3d858f45b2ca74_Building00_44a0c05b0d43",
                 "SM_Near_0197_df3d858f45b2ca74_Building01_f9118b896755",
                 "SM_Z_Solid_Near_0197_df3d858f45b2ca74_cd7c8770c4db"):
        assets.remove(f"/Game/{EXPANSION}/{name}.uasset")
        assets.add(elevator_root + name + "_Retained.uasset")
    assets.update(elevator_root + name + ".uasset" for name in (
        "SM_StationElevators", "SM_StationElevators_Collision"))
    # The civic actors retain their neighbours on two trimmed versions.
    for original in stage.read(LANDMARKS)["retired"]:
        assets.remove(original)
    assets.update("/Game/Streetscape/SM_Fred_" + name + ".uasset"
                  for name in ("Hydrant", "RoadwayArm", "RoadwayPost"))
    assets.add("/Game/MarketSquare/StreetLife/SM_MSI_RibbonBench.uasset")
    return (old - shells) | assets


def check_files(files, keys, expanded=False, extra=(), retired=()):
    required = {MAIN + ".umap", CITY + ".umap"}
    required.update(f"{CITY}/_Generated_/{key}.umap" for key in keys)
    meshes = expansion_packages() if expanded else installed_meshes()
    meshes = meshes.union(extra).difference(retired)
    required.update(meshes)
    missing = sorted(name for name in required if name.casefold() not in files)
    assert not missing, (len(missing), missing[:10])
    return sum(Path(p).name.startswith("SM_") for p in meshes)


def bridge_packages(actors):
    """Follow the seven fixed actors to the exact published meshes and material slots."""
    folder = R16 / "bridges"
    release = json.loads((folder / "release.json").read_bytes())
    access = json.loads((folder / "access.json").read_bytes())["actors"]
    cambridge = json.loads((R16 / "bridge_pins.json").read_bytes())
    plan = release["inputs"]
    assert release["actors"].keys() == plan["sources"].keys() == plan["meshes"].keys() == BRIDGE_TILES
    assert access.keys() == {"C399"} and cambridge.keys() == {"C320", "C326", "C399"}
    fixed = {(label, path) for label, path, cell in actors.values() if cell is None}
    required, retired, slots = set(), set(), set()
    for tile, row in (release["actors"] | access).items():
        if tile == "C399":
            label = "SM_WP_C399_barrier_block_hidden"
            assert re.fullmatch("[0-9a-f]{64}", row["target_shape"])
            name = "SM_R16_Access_C399_" + row["target_shape"][:12]
        else:
            label = f"SM_WP_{tile}_bridge_structure_pass"
            source = plan["sources"][tile]
            assert (source["label"], source["original"]) == (label, row["original"]), tile
            mesh = plan["meshes"][tile]
            # The UE installer names the asset from the full geometry and slot record.
            sig = sha256(json.dumps(mesh, sort_keys=True).encode()).hexdigest()
            name = f"SM_Bridge_{tile}_{sig[:12]}"
            assert sum(n for _, n in mesh["slots"]) == mesh["triangles"] > 0, tile
            slots.update(path for path, _ in mesh["slots"])
        assert (label, row["actor"]) in fixed, tile
        assert row["mesh"] == BRIDGE_ROOT + name, tile
        required.add(row["mesh"] + ".uasset")
        if tile in cambridge:
            pin = cambridge[tile]
            assert (row["original"], row["actor"]) == (pin["derived"], pin["actor"]), tile
            retired.add(pin["derived"] + ".uasset")
    assert release["materials"].keys() == plan["mix"].keys() and release["materials"]
    assert slots == plan["stock"].keys() | plan["mix"].keys()
    required.update(path + ".uasset" for path in slots)
    # The rail cut beneath Blue and Gray also depends on a coarse terrain patch.
    required.add("/Game/RegionalBatches/R8g/R8gDistant_C314_150_150.uasset")
    return required, retired


def station_packages(actors):
    """The existing C315 solid actor also carries a hidden station component."""
    row = json.loads((R16.parent / "r17/collision_release.json").read_bytes())
    label = "SM_WP_C315_bridge_structure_block"
    assert row["label"] == label and (label, row["actor"], None) in actors.values()
    assert row["component_tag"] == "R17StationCollision" and row["triangles"] > 0
    assert re.fullmatch("[0-9a-f]{64}", row["shape"])
    assert row["mesh"] == BRIDGE_ROOT + "SM_StationCollision_" + row["shape"][:12]
    return {row[k] + ".uasset" for k in ("original", "mesh")}


def landmark_packages(actors, files):
    """Follow the installed landmark actors through both distance ranges."""
    release = stage.read(LANDMARKS)
    owners, meshes = release["actors"], release["meshes"]
    assert len(release["retired"]) == len(set(release["retired"])) == 2
    retired = release["retired"] + release["distant_retired"]
    assert len(retired) == len(set(retired)) == 4
    stale = [path for path in retired if path.casefold() in files]
    assert not stale, ("Superseded landmark meshes still packaged", stale)
    assert len(owners) == 5 and set(owners) == {m["actor"] for m in meshes.values()}
    assert len(meshes) == 12 and sum(m["hidden"] for m in meshes.values()) == 3
    cooked = {(label, path + ".uasset") for label, path, _ in actors.values()}
    for name, actor in owners.items():
        assert (name, actor["path"]) in cooked, name
    for path, entry in list(meshes.items()) + [(a["path"], a) for a in owners.values()]:
        src = stage.REPO / "Content" / path.removeprefix("/Game/")
        assert stage.sha(src) == entry["sha256"], path
    return set(meshes)


def checked_folder(prefix):
    """Use the installed inventory. R19 reshaded some of the original R18 meshes."""
    receipt = stage.read(Path(__file__).with_name("content.json"))
    folder = stage.REPO / prefix
    hashes = {prefix + name: sha for name, sha in stage.inventory(folder, True).items()}
    assert receipt[prefix] == dict(files=len(hashes), sha256=stage.digest(hashes)), prefix
    return {"/Game/" + k.removeprefix("Content/") for k in hashes}


def corridor_packages(files):
    """Keep R18 mesh counts and exclusions, including after surface revisions."""
    release = stage.read(CORRIDORS)
    active = checked_folder("Content/World/Regional/Corridors/")
    assert sum(Path(p).name.startswith("SM_") for p in active) == release["meshes"]
    retired = set(release["retired"])
    assert len(retired) == len(release["retired"]) and not active & retired
    stale = [p for p in retired if p.casefold() in files]
    assert not stale, ("Superseded corridor assets still packaged", sorted(stale))
    return active, retired


def finishes(actors):
    rows = {k: v for k, v in actors.items() if finish_cell(v[0])}
    assets = {"/Game/" + p.relative_to(stage.REPO / "Content").as_posix()
              for p in (stage.REPO / "Content" / FINISH).rglob("*.uasset")}
    assert rows and assets and stage.digest(rows) == FINISH_PARTITION, (
        "Street finish assignments changed", len(rows), stage.digest(rows))
    bridges, retired = bridge_packages(actors)
    return (assets - retired) | bridges | TREE_LODS


def traffic_packages(actors):
    """Check authored junction cells and the native controller's soft references."""
    rows = {k: v for k, v in actors.items() if traffic_cell(v[0])}
    content = stage.REPO / "Content"
    assets = {"/Game/" + p.relative_to(content).as_posix()
              for p in (content / TRAFFIC).rglob("*.uasset")}
    assert rows and assets and stage.digest(rows) == TRAFFIC_PARTITION, (
        "Junction cell assignments changed", len(rows), stage.digest(rows))
    assert all(cell for _, _, cell in rows.values())
    # Editor-only strings in C++ cannot by themselves put an asset in the cook.
    displays = {"M_Signal", "SM_SignalLens", "SM_SignalWalk", "SM_SignalHand", "SM_SignalBar"}
    assert {f"/Game/{TRAFFIC}/Displays/{name}.uasset" for name in displays} <= assets
    assert {f"/Game/{TRAFFIC}/{name}.uasset" for name in ("M_Faces", "T_R16_Signs", "SM_PedestrianPost4m")} <= assets
    hardware = ("WalkBracket", "WalkBracketMast", "WalkHead", "PedestrianPost",
                "SignalHead", "SignalArm", "SignalMast")
    return assets | {f"/Game/Streetscape/SM_Fred_{m}.uasset" for m in hardware}


def check_contents(log, files):
    actors = verified_partition(log)
    keys = cell_keys(actors)
    expanded = (stage.REPO / "Content" / EXPANSION).is_dir()
    streets = {k: v for k, v in actors.items() if street_cell(v[0])}
    assert len(streets) == (170 if expanded else 0)
    if expanded:
        assert stage.digest(streets) == STREET_PARTITION, "Street actor assignments changed"
    extra = finishes(actors) | traffic_packages(actors) | station_packages(actors) | landmark_packages(actors, files)
    surfaces = checked_folder("Content/R19Pilot/")
    cooked = {p for p in files if p.startswith("/game/r19pilot/") and p.endswith(".uasset")}
    assert cooked == {p.casefold() for p in surfaces}, ("Unexpected R19 surface selection", cooked)
    extra |= surfaces
    # Native rain and wet-surface lookups are soft references.
    extra |= checked_folder("Content/World/Regional/Lighting/")
    corridors, retired = corridor_packages(files)
    count = check_files(files, keys, expanded, extra | corridors, retired)
    spatial = sum(bool(cell) for _, _, cell in actors.values())
    return dict(log=log.name, maps=2, cells=len(keys),
                spatial=spatial, persistent=len(actors) - spatial, meshes=count)


def main():
    with playtest.exclusive():
        package = playtest.fingerprint()
        playtest.verify_city(stage.REPO / "Fredericksburg.uproject", package)
        assert package == stage.current_playtest().read_text().strip()
        log = latest(stage.REPO)
        assert log.stat().st_mtime_ns <= stage.current_playtest().stat().st_mtime_ns
        print(json.dumps(dict(package=package, **check_contents(log, listing()))))


if __name__ == "__main__":
    main()
