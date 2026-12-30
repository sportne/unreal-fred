"""Read original Regional02 owner spans in the William Pilot coordinate frame."""

import hashlib
import json
import struct
import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ROLL = ROOT / "Saved/regional-rollout"
sys.path.insert(0, str(HERE.parents[1] / "buildings"))
from transfer import context
sys.path.append(str(ROOT / "tools"))
from phase4b.streaming import regional as stream


@cache
def elm():
    """Phase 2 spans omitted by R3a, validated against the Elm adoption receipts."""
    data = json.loads((HERE / "elm.json").read_bytes())
    expected = "1beeb80760f503ebb4fa4bb2caf411586c751eae8464d514211fc38e7471381c"
    if digest(json.dumps(data, sort_keys=True).encode()) != expected:
        raise ValueError("Changed Elm ownership")
    return data


@cache
def catalog():
    index, records, rows = context._sources()
    index = index.copy()  # Keep the cached R3a index intact for other callers.
    actors = json.loads((ROLL / "R1/actors.json").read_bytes())
    rows = {r["name"]: r for r in rows}
    # 0201 includes the edited 101 Amelia corner. Only use its current export.
    name = "SM_Regional02_0201"
    parts = json.loads((HERE / "sophia.json").read_bytes())
    expected = "dcf474deee580a540adc9fdbf8bcc84c2bf224246d9705880f9451f857100800"
    if (
        digest(json.dumps(parts, sort_keys=True).encode()) != expected
        or set(parts) != set(records[name]["ids"]) or set(parts).intersection(index)
    ):
        raise ValueError("Changed Sophia ownership")
    rows[name] = records[name]
    for k, near in parts.items():
        index[k] = {"batch": name, "near": near}
    for name, supplement in elm().items():
        parts = supplement["near"]
        if set(parts) != set(records[name]["ids"]) or set(parts).intersection(index):
            raise ValueError("Changed ownership of " + name)
        for k, near in parts.items():
            index[k] = {"batch": name, "near": near}
    return index, records, rows, actors


@cache
def packed(name):
    index, records, rows, actors = catalog()
    b = rows[name]
    n = b["count"]
    base = context.urban.PHASE2
    if name == "SM_Regional02_0201":
        base = ROOT / "Saved/stream03/buildings/published/export"
    data = context.urban._checked(base / b["file"], records[name]["digest"])
    paths = [p.split(".")[0] for p in actors[name]["materials"]]
    if len(data) != n * 64 or len(paths) != len(b["materials"]) or b["pivot"] != actors[name]["pos"]:
        raise ValueError("Unexpected regional buffers for " + name)
    return b, paths, data


def owner(k):
    return f"VGIN:{k}" if isinstance(k, int) else k


@cache
def source(k):
    span = catalog()[0][k]
    name = span["batch"]
    if name in elm() and k in installed(name)[1]:
        raise ValueError("Protected Germania or Elm owner " + k)
    b, paths, data = packed(name)
    n = b["count"]
    px, py, pz = b["pivot"]
    if k not in b["ids"]:
        raise ValueError(k)
    faces = []
    for a, z in span["near"]:
        if not 0 <= a < z <= n:
            raise ValueError((k, a, z))
        for i in range(a, z):
            slot, = struct.unpack_from("<i", data, n * 60 + i * 4)
            tri = tuple(((x + px)/100, -(y + py)/100, 10 + (h + pz)/100)
                        for x, y, h in struct.iter_unpack("<3f", data[36*i:36*i+36]))
            faces.append((b["materials"][slot], tri, paths[slot]))
    if not faces:
        raise ValueError("Missing near geometry " + k)
    return name, faces


def sources(ids):
    """Return requested sites only. The renderer handles their shared neighbors."""
    return {owner(k): source(owner(k)) for k in ids}


HIDE = []
_targets = {}


def digest(data):
    return hashlib.sha256(data).hexdigest()


@cache
def baseline():
    """R3a replacements and the later residential cuts."""
    return (
        json.loads((ROLL / "R3a/verify.json").read_bytes())["batches"],
        json.loads((HERE / "owners.json").read_bytes()),
    )


@cache
def r1_files():
    return json.loads(context.urban._checked(
        ROLL / "R1/manifest.json",
        "c1b4c0d0b4f863856d2e0f384403eea5c6478385e2277d55436e8d25602f8401",
    ))["files"]


@cache
def installed(name):
    """Check original → R3a → adopted city, including auxiliary parts of homes."""
    from wolfe.residual import residual

    index, _, _, actors = catalog()
    b, paths, raw = packed(name)
    number = name[-4:]
    prior, housing = baseline()
    if name in elm():
        # The older Germania 0149 mesh has the same short name. Check the
        # installed actor (including its child components) and full mesh path.
        actor = actors[name]
        custom = stream.CUSTOM[name]
        city = stream.NEIGHBORS[name]
        path = stream.disk(city)
        for package in [elm()[name]["actor"], city, *paths]:
            file = stream.disk(package)
            context.urban._checked(file, r1_files()[file.relative_to(ROOT).as_posix()])
        # All original owners absent from Elm's final neighbor set, including
        # the eleven previously replaced at Germania and the retired sites.
        removed = frozenset(elm()[name]["removed"])
        base, _ = residual(raw, index, b, removed, {})
        materials = [f"{stream.BASE}/Source/Materials/M_R02_{m}.M_R02_{m}" for m in b["materials"]]
        if (
            number in prior or number in housing
            or actor["mesh"] != city + "." + path.stem
            or actor["materials"] != materials
            or actor["tri"] != custom["near"]
            or len(base) != 64 * custom["near"]
            or digest(base) != custom["near_sha"]
        ):
            raise ValueError("Installed Elm neighbor mismatch for " + name)
        return path.stem, removed
    old = prior.get(number, {})
    original = old.get("near_check", actors[name])["mesh"]
    retired = set(old.get("removed", []))
    houses = set(housing.get(number, ()))
    city = original.split(".")[0]
    if houses:
        base, data = residual(raw, index, b, retired, spans(houses))
        if old and digest(base) != old["near_check"]["sha"]:
            raise ValueError(f"Stale R3a inputs for {name}")
        key = digest(json.dumps([digest(data), original], sort_keys=True, allow_nan=False).encode())
        city = f"/Game/R12/SM_Near_{number}_{key[:16]}"
    files = list((ROOT / "Content/R12").glob(f"SM_Near_{number}_*.uasset"))
    path = ROOT / "Content" / (city.removeprefix("/Game/") + ".uasset")
    if not path.is_file() or files != ([path] if houses else []):
        raise ValueError(f"Installed mesh mismatch for {name} → {path}")
    return path.stem, frozenset(retired | houses)


def spans(keys):
    index = catalog()[0]
    return {k: sum(end - start for start, end in index[k]["near"]) for k in keys}


def configure(keys):
    """Hide only shared meshes with an approved, represented replacement."""
    HIDE.clear()
    _targets.clear()
    targets = {}
    hide = []
    index = catalog()[0]
    for key in map(owner, keys):
        name = index[key]["batch"]
        if name == "SM_Regional02_0201" and key not in {
            "VGIN:2317499", "VGIN:2317492", "VGIN:2317463",
            "VGIN:2324641",  # HV, Chatham Lane
            # IJ, riverside of Sophia Street
            "VGIN:2317346", "VGIN:2317356", "VGIN:2317361", "VGIN:2317398",
            "VGIN:2317401", "VGIN:2317443", "VGIN:2317446", "VGIN:2317453",
            # IK, riverside of Sophia Street
            "VGIN:2317474", "VGIN:2317484", "VGIN:2317496", "VGIN:2317525",
            "VGIN:2317528", "VGIN:2317530", "VGIN:2317531", "VGIN:2317536",
            "VGIN:2317537",
        }:
            raise ValueError("Keep the edited 101 Amelia and other prior work")
        mesh, prior = installed(name)
        if key in prior or key in targets.get(name, set()):
            raise ValueError("Overlapping owner " + key)
        if name not in targets:
            hide.append(mesh)
        targets.setdefault(name, set()).add(key)
    HIDE.extend(hide)
    _targets.update(targets)
    return list(HIDE)


def placements():
    for name, keys in _targets.items():
        b = packed(name)[0]
        left = set(b["ids"]) - installed(name)[1] - keys
        if left:
            key = "Shared_" + name[-4:]
            yield {
                "id": key, "mesh": key, "xyz_cm": b["pivot"], "rotation": [0, 0, 0],
                "scale": [1, 1, 1], "role": "retained",
                "evidence": f"{len(left)} unchanged owners of {name}",
            }


def geometry():
    """Keep position, winding, UVs and material of every remaining face."""
    import numpy as np
    from wolfe.residual import residual

    result = {}
    for name, keys in _targets.items():
        b, paths, raw = packed(name)
        old = installed(name)[1]
        _, data = residual(raw, catalog()[0], b, old, spans(keys))
        n = len(data) // 64
        if n != b["count"] - sum(spans(old | keys).values()):
            raise ValueError("Unexpected number of retained faces " + name)
        if not n:
            continue
        xyz = np.frombuffer(data, "<f4", count=9*n).reshape(n, 3, 3)
        uv = np.frombuffer(data, "<f4", count=6*n, offset=36*n).reshape(n, 3, 2)
        slots = np.frombuffer(data, "<i4", count=n, offset=60*n)
        if slots.min() < 0 or slots.max() >= len(paths):
            raise ValueError(name)
        shape = {}
        for slot in np.unique(slots):
            mask = slots == slot
            color = np.zeros((int(mask.sum()), 3, 3), dtype="<f4")
            shape.setdefault(paths[slot], []).extend(zip(xyz[mask], uv[mask], color))
        result["Shared_" + name[-4:]] = shape
    return result
