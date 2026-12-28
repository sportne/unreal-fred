"""Lightweight handoff checks shared by desktop Python and Unreal's embedded Python."""

import hashlib
import json
import re


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def seal(obj):
    return hashlib.sha256(json.dumps(obj, allow_nan=False, sort_keys=True).encode()).hexdigest()


def menu_files(source):
    paths = [source / "FredDevMenu.uplugin", *(source / "Source").rglob("*")]
    return {p.relative_to(source).as_posix(): sha(p) for p in paths if p.is_file()}


def playtest_menu(source):
    """Copy only the plug-in needed by the regional game from the working project."""
    files = menu_files(source)
    # This editor-only Slate regression runs against the checkout, never the trial.
    files.pop("Source/FredDevMenu/Private/FredMenuTest.cpp", None)
    return files


def check_build(cook, package, source):
    """Tie a completed cook to the actual code and geometry before accepting views."""
    assert cook["sha"] == package["sha"], "Another package replaced this cook"
    assert cook["input_sha"] == package["input_sha"], "House transfer changed"
    assert cook["menu_sha"] == seal(playtest_menu(source)), "Developer menu changed since cook"


def with_menu(original, checkout):
    """Only the explicit development plugin may differ from the pinned descriptor."""
    (plugin,) = [p for p in checkout["Plugins"] if p["Name"] == "FredDevMenu"]
    assert plugin["Enabled"] and set(plugin["TargetConfigurationDenyList"]) == {"Test", "Shipping"}
    assert all(p["Name"] != plugin["Name"] for p in original["Plugins"])
    return dict(original, Plugins=original["Plugins"] + [plugin])


def inputs(root, inventory, check_owners):
    if not __debug__:
        raise RuntimeError("Run with checks enabled")
    assert root.resolve() == root and inventory.resolve() == inventory
    receipt = read(root / "receipt.json")
    signature = receipt.pop("seal")
    assert signature == seal(receipt), "Transfer was edited"
    block = read(root / "block.json")
    names = receipt["batches"]
    assert names == block["batches"] and len(set(names)) == len(names)
    assert all(re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,39}", name) for name in names)
    assert set(receipt["sources"]) == {
        f"{name}/{file}.json" for name in names for file in ("batch", "readings", "decisions")
    }
    for name, expected in receipt["sources"].items():
        path = inventory / name
        assert path.resolve() == path and (sha(path) if path.is_file() else None) == expected, name

    manifest = read(root / "geometry/manifest.json")
    plans = read(root / "residual/plans.json")
    audit = read(root / "geometry/audit.json")
    rows = {s["ref"]: s["id"] for s in block["sites"]}
    assert len(rows) == len(block["sites"]) == len(set(rows.values()))
    assert rows == {k: v["id"] for k, v in audit["outcomes"].items()}
    assert set(manifest) == {k for k, v in audit["outcomes"].items() if v["stage"] == "export"}
    entries = read(root / "geometry/entries.json")
    assert entries.keys() == manifest.keys() == read(root / "geometry/contacts.json").keys()
    assert all(model["site"]["ref"] == ref and model["site"]["id"] == rows[ref]
               for ref, model in entries.items())
    assert set(rows.values()) == set(receipt["sites"])
    assert all(receipt["sites"][key]["ref"] == ref for ref, key in rows.items())
    if manifest or plans:
        check_owners(block["sites"], manifest, plans)
    files = receipt["files"]
    expected = {"block.json", "sites.json", "descriptions.json", "report.json", "run.json",
                "geometry/manifest.json", "geometry/entries.json", "geometry/contacts.json",
                "geometry/audit.json", "residual/plans.json"}
    expected.update("geometry/" + name + ".bin" for name in manifest)
    expected.update("residual/" + name + ".bin" for name in plans)
    assert expected == files.keys(), expected ^ files.keys()
    for name, digest in files.items():
        path = root / name
        assert path.resolve() == path and path.is_relative_to(root) and sha(path) == digest, name
    assert all(files[k] == v for k, v in audit["inputs"].items())
    assert all(files["geometry/" + k] == v for k, v in audit["files"].items())
    return manifest, plans, signature


def actor_inputs(manifest, plans):
    """A changed house can keep the exact same cut in its shared base mesh."""
    grouped = {key: {} for key in plans}
    for ref, site in manifest.items():
        grouped[site["batch"]][ref] = site
    return {key: seal([plan, grouped[key]]) for key, plan in plans.items()}
