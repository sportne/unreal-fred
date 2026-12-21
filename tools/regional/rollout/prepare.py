"""Restore regional rollout scripts to a new scratch project or audit the local release."""

import argparse
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = HERE / "source"
WORK = ROOT / "Saved/regional-rollout"

# Each receipt also lists the specific source files and intermediate transfers it used.
RECEIPTS = (
    "R3/mask/manifest.json",
    "R3/handoff.json",
    "R3a/buildings/evidence.json",
    "R3a/inventory/mask/manifest.json",
    "R3a/inventory/handoff.json",
    "R4/ground/handoff.json",
    "R4a/ground/handoff.json",
    "R5/trees/handoff.json",
    "R5a/trees/handoff.json",
)
# Each of these is a map of path to digest, rooted at the indicated subfolder.
TRANSFERS = (
    ("R3a/work/inputs.json", "R3a", None),
    ("R4/ground/textures.json", "R4/ground", "hashes"),
    ("R4a/ground/textures.json", "R4a/ground", "hashes"),
    ("R3a/manifest.json", "world/region", "files"),
    ("R5a/manifest.json", "R5a/region", "files"),
    ("R6/package_files.json", "R6/package/Windows", None),
)


def sources():
    files = {}
    for path in sorted(SOURCE.rglob("*.in")):
        name = path.relative_to(SOURCE).with_suffix("")
        data = path.read_bytes()
        if name.suffix == ".py":
            compile(data, str(name), "exec")
        files[name] = data
    if not files:
        raise SystemExit("Missing rollout source directory")
    return files


def stage(files):
    # Never merge into an existing release, including a partly populated directory.
    if WORK.resolve() != WORK or WORK.exists():
        raise SystemExit(f"Refusing existing or redirected workspace {WORK}")
    WORK.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        target = WORK / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    (WORK / "R3/grade").mkdir()
    print(f"Staged {len(files)} scripts in {WORK}")


def verify(files):
    failures = []
    for name, data in files.items():
        path = WORK / name
        if not path.is_file() or path.read_bytes() != data:
            failures.append(f"Missing or changed script {name}")

    for line in (HERE / "inputs.txt").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#") and not (ROOT / line).is_file():
            failures.append(f"Missing prerequisite {line}")

    pins = set()
    for name in RECEIPTS:
        path = WORK / name
        if not path.is_file():
            failures.append(f"Missing receipt {name}")
            continue
        doc = json.loads(path.read_bytes())
        for field, base in (("pins", ROOT), ("supporting_code", ROOT),
                            ("code", path.parent), ("files", path.parent)):
            for filename, digest in doc.get(field, {}).items():
                pins.add((base / filename, digest))
        if "database_sha256" in doc:
            pins.add((path.parent / "geometry.db", doc["database_sha256"]))
            pins.add((path.parent / "sources.json", doc["sources_sha256"]))
        if "inventory_sha256" in doc:
            pins.add((path.parent / "inventory.json", doc["inventory_sha256"]))
    for name, folder, key in TRANSFERS:
        path = WORK / name
        if not path.is_file():
            failures.append(f"Missing transfer {name}")
            continue
        doc = json.loads(path.read_bytes())
        for filename, value in (doc[key] if key else doc).items():
            digest = value["sha256"] if isinstance(value, dict) else value
            pins.add((WORK / folder / filename, digest))

    prepared = WORK / "R3a/work/prepared.json"
    if prepared.is_file():
        for batch, entry in json.loads(prepared.read_bytes()).items():
            pins.add((ROOT / "Saved/stream03/map" / (batch + ".far"), entry["far_sha"]))
            directory = prepared.parent / batch[-4:]
            for kind, field in (("neighbor", "new_near_sha"), ("proxy", "new_far_sha"),
                                ("collision", "collision_sha")):
                pins.add((directory / (kind + ".bin"), entry[field]))
            if not (directory / "owners.npz").is_file():
                failures.append(f"Missing owner index for {batch}")

    for path, digest in sorted(pins):
        if not path.resolve().is_relative_to(ROOT) or not path.is_file():
            failures.append(f"Missing or external input {path}")
            continue
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                failures.append(f"Changed input {path}")

    if failures:
        raise SystemExit("\n".join(failures) + f"\n{len(failures)} failures. See README.md.")
    print(f"Matched {len(files)} scripts and {len(pins)} local SHA-256 checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "stage", "verify"))
    command = parser.parse_args().command
    files = sources()
    if command == "check":
        print(f"Found {len(files)} sources. Compiled Python in memory.")
    elif command == "stage":
        stage(files)
    else:
        verify(files)
