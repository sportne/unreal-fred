"""Inspect the saved project dependency graph, including all external actors."""

import os
import re

import unreal as u
from regional import ACTORS, BASE, CONTENT, MAP, OBJECTS, SOURCE, disk, read, sha, write
from regional import DISTANT, GERMANIA, KIT, NEIGHBORS


def check():
    installed = os.environ.get("FRED_STREAM_HISTORICAL") != "1"
    folders = [BASE, ACTORS, OBJECTS]
    if installed:
        folders.append(KIT)
    registry = u.AssetRegistryHelpers.get_asset_registry()
    registry.search_all_assets(True)
    registry.wait_for_completion()
    registry.scan_paths_synchronous(folders, True)

    def refs(package, soft=False):
        options = u.AssetRegistryDependencyOptions()
        options.include_soft_package_references = soft
        options.include_hard_package_references = True
        options.include_searchable_names = False
        options.include_soft_management_references = False
        options.include_hard_management_references = False
        values = registry.get_dependencies(package, options)
        assert values is not None, package
        return sorted(str(p) for p in values)

    swaps = read("reload")
    if installed:
        assert swaps[GERMANIA]["proxy"] == DISTANT, "Reload the installed Germania level"
    actors = {r["package"] for r in swaps.values()}
    meshes = {r["proxy"] for r in swaps.values()}
    proxy = actors | meshes | {BASE + "/HLOD_Proxy", BASE + "/M_Far"}
    assert len(actors) == 178 and len(meshes) == 323 and len(proxy) == 503
    hard = {k: refs(k) for k in sorted(proxy)}
    for key, values in hard.items():
        assert not any(p.startswith(BASE + "/Source/") for p in values), key
        assert not any(p.startswith(KIT + "/") and p != DISTANT for p in values), key
        if key in actors:
            assert set(values) & meshes == {
                r["proxy"] for r in swaps.values() if r["package"] == key
            }
        if key in meshes:
            assert BASE + "/M_Far" in values
    write("hard", hard)

    files = {}
    for folder in folders:
        for path in disk(folder, "").rglob("*"):
            if path.suffix in (".uasset", ".umap"):
                key = "/Game/" + path.relative_to(CONTENT).with_suffix("").as_posix()
                files[key] = sha(path)
                raw = path.read_bytes().lower()
                # Native HLOD generation records its command line in the actor
                # history. Exclude only that single log argument from text checks.
                if key in actors:
                    raw = re.sub(
                        rb"-abslog=[^\r\n]*/saved/stream03/map/hlod\.log(?=\r?\n)",
                        b"",
                        raw,
                        count=1,
                    )
                for token in (
                    b"/game/review/",
                    b"/saved/",
                    b"/game/__externalactors__/review/",
                ):
                    assert (
                        token not in raw
                        and token.decode().encode("utf-16le") not in raw
                    ), (key, token)
    assert proxy <= files.keys() and MAP in files
    write("packages", files)
    pending = {p for p in files if not p.startswith((BASE + "/Source/", KIT + "/"))}
    visited = {}
    while pending:
        k = pending.pop()
        if k in visited:
            continue
        assert (
            "/review/" not in k.lower() and "/saved/" not in k.lower() and k != SOURCE
        ), k
        assert disk(k).exists() or disk(k, ".umap").exists(), k
        visited[k] = refs(k, soft=True)
        for v in visited[k]:
            if v.startswith("/Game/"):
                pending.add(v)
    for k in swaps:
        mesh = NEIGHBORS if installed and k == GERMANIA else BASE + "/Source/Meshes/" + k
        assert mesh in visited, mesh
    if installed:
        assert KIT + "/SM_Collision_0149" in visited
        assert DISTANT in visited
        assert BASE + "/Source/Meshes/" + GERMANIA not in visited
    write("closure", visited)
    u.log(
        f"Checked {len(proxy)} proxy packages, {len(files)} regional files and {len(visited)} project references"
    )
