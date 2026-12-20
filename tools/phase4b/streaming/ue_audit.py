"""Inspect the saved project dependency graph, including all external actors."""

import os
import re

import unreal as u
from regional import ACTORS, BASE, CONTENT, MAP, OBJECTS, SOURCE, disk, read, sha, write
from regional import CUSTOM, DISTANT, ELM_KIT, GERMANIA_KIT, KITS, NEIGHBORS


def check():
    installed = os.environ.get("FRED_STREAM_HISTORICAL") != "1"
    folders = [BASE, ACTORS, OBJECTS]
    if installed:
        folders.extend(KITS)
    kit_paths = tuple(kit + "/" for kit in KITS)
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
    custom_far = set(DISTANT.values()) if installed else set()
    if installed:
        for k in CUSTOM:
            assert swaps[k]["proxy"] == DISTANT[k], ("Reload the installed level", k)
    actors = {r["package"] for r in swaps.values()}
    meshes = {r["proxy"] for r in swaps.values()}
    proxy = actors | meshes | {BASE + "/HLOD_Proxy", BASE + "/M_Far"}
    assert len(actors) == 178 and len(meshes) == 323 and len(proxy) == 503
    hard = {k: refs(k) for k in sorted(proxy)}
    for key, values in hard.items():
        assert not any(p.startswith(BASE + "/Source/") for p in values), key
        assert not any(
            p.startswith(kit_paths) and p not in custom_far for p in values
        ), key
        assert not any(
            p.startswith(BASE + "/Far/") and p not in meshes for p in values
        ), key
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
    # Retained template and superseded meshes must not seed the dependency walk.
    pending = {
        p for p in files
        if not p.startswith((BASE + "/Source/", BASE + "/Far/", *kit_paths))
    }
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
        mesh = NEIGHBORS[k] if installed and k in CUSTOM else BASE + "/Source/Meshes/" + k
        assert mesh in visited, mesh
    assert meshes <= visited.keys()
    if installed:
        assert GERMANIA_KIT + "/SM_Collision_0149" in visited
        assert ELM_KIT + "/sage" in visited
        for k in CUSTOM:
            assert ELM_KIT + "/SM_Collision_" + k[-4:] in visited
            assert BASE + "/Source/Meshes/" + k not in visited
            assert BASE + "/Far/SM_Far_" + k[-4:] not in visited
        assert GERMANIA_KIT + "/SM_Neighbors_0149" not in visited
        assert GERMANIA_KIT + "/SM_Far_0149" not in visited
    write("closure", visited)
    u.log(
        f"Checked {len(proxy)} proxy packages, {len(files)} regional files and {len(visited)} project references"
    )
