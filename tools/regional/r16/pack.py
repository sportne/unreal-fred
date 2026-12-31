"""Pack R16 ground finishes for the existing city mesh importer.

Run after the offline roads, campus and Lee Avenue passes. Each generator
owns its evidence and surface fit. Only this step tiles the finished triangles.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "baseline"))
import downtown as d

sys.path.insert(0, str(d.ROLL / "R9/sites/lib"))
import numpy as np

ROOT = d.ROOT / "Saved/R16"
# Half the Buildings grid spacing, aligned on the existing origin. Keep a
# whole triangle in one tile even when its ends straddle the boundary.
CELL = 30_000
DEST = "/Game/World/Regional/StreetFinish"
YELLOW = DEST + "/MI_R16_Center"
WHITE = "/Game/MarketSquare/Streets/3M2/MI_3M_Stripe"


def tile(x, y):
    return f"X{x+100}Y{y+100}"


def area2(tri):
    a, b = tri[:, 1, :2] - tri[:, 0, :2], tri[:, 2, :2] - tri[:, 0, :2]
    return a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]


def read_surfaces(folder):
    paths = d.read(folder / "materials.json")
    with np.load(folder / "surfaces.npz", allow_pickle=False) as inputs:
        assert inputs.files and set(inputs.files) <= paths.keys()
        for key in sorted(inputs.files):
            arr = inputs[key]
            path = paths[key]
            assert path == "@yellow" or re.fullmatch(r"/Game/[\w/]+", path), path
            assert len(arr) and arr.shape[1:] == (3, 5) and np.isfinite(arr).all(), key
            assert np.max(np.abs(arr[:, :, 2])) < 25_000
            assert np.max(np.abs(arr[:, :, :2])) < 450_000
            assert np.all(area2(arr) < 0.), f"{key} winding must face up in Unreal"
            yield YELLOW if path == "@yellow" else path, arr


def pack(layers, root=ROOT):
    save = root / "pack"
    save.mkdir(exist_ok=True)
    assert save.resolve() == save
    plan = dict(meshes={}, stock={}, placements={}, cells={})
    stock = set()
    packed = defaultdict(lambda: defaultdict(list))
    total = 0
    for layer in layers:
        for path, surface in read_surfaces(root / layer):
            stock.add(WHITE if path == YELLOW else path)
            total += len(surface)
            xy = np.floor(surface[:, :, :2].mean(axis=1) / CELL).astype(int)
            groups, index = np.unique(xy, axis=0, return_inverse=True)
            for i, center in enumerate(groups):
                packed[tuple(center)][path].append(surface[index.reshape(-1) == i])

    for (x, y), arrays in sorted(packed.items()):
        label = tile(x, y)
        pivot = [int(x * CELL + CELL // 2), int(y * CELL + CELL // 2), 0]
        stream, slots = [], []
        for material, parts in sorted(arrays.items()):
            tri = np.concatenate(parts)
            part = np.zeros((len(tri), 3, 8), dtype="<f4")
            part[:, :, :3] = tri[:, :, :3] - pivot
            part[:, :, 3:5] = tri[:, :, 3:5]
            assert np.all(area2(part) < 0), (label, material, "winding after quantization")
            assert np.max(np.abs(part[:, :, :3] + pivot - tri[:, :, :3])) < .003
            stream.append(part.tobytes())
            slots.append([material, len(tri)])
        key = "Finish_" + label
        raw = b"".join(stream)
        n = sum(k for _, k in slots)
        assert n * 96 == len(raw)
        (save / (key + ".bin")).write_bytes(raw)
        plan["meshes"][key] = dict(triangles=n, slots=slots, sha=d.digest(raw))
        group = dict(mesh=key, ids=[], shadow=False, distance=55_000)
        plan["cells"][label] = dict(pivot=pivot, groups={key: group})
    assert sum(r["triangles"] for r in plan["meshes"].values()) == total > 0

    # A few planted beds can share a tile with the paint and path meshes.
    # Keep their transforms in world space like the other stock street props.
    if "lee" in layers and (root / "lee/placements.json").exists():
        groups = defaultdict(list)
        for key, row in sorted(d.read(root / "lee/placements.json").items()):
            path = row["mesh"]
            assert re.fullmatch(r"/Game/[\w/]+", path) and not key.startswith("Trunk_")
            assert all(len(row[f]) == 3 and np.isfinite(row[f]).all() for f in ("xyz_cm", "rotation", "scale"))
            x, y, _ = row["xyz_cm"]
            x, y = int(x // CELL), int(y // CELL)
            label = tile(x, y)
            pivot = [x * CELL + CELL // 2, y * CELL + CELL // 2, 0]
            plan["cells"].setdefault(label, dict(pivot=pivot, groups={}))
            stock.add(path)
            plan["placements"][key] = row
            groups[label, path].append(key)
            if "trunk_cm" in row:
                radius, height = row["trunk_cm"]
                assert 5 <= radius <= 50 and 150 <= height <= 400
                name = "Trunk_" + key
                xyz = list(row["xyz_cm"])
                xyz[2] += height / 2
                plan["placements"][name] = dict(mesh="/Engine/BasicShapes/Cylinder",
                    xyz_cm=xyz, rotation=[0, 0, 0], scale=[radius/50, radius/50, height/100])
                plan["cells"][label]["groups"][name] = dict(mesh="/Engine/BasicShapes/Cylinder",
                    ids=[name], shadow=False, distance=0)
        for i, ((label, path), ids) in enumerate(sorted(groups.items())):
            tree = any("trunk_cm" in plan["placements"][name] for name in ids)
            plan["cells"][label]["groups"][f"Plant_{i}"] = dict(
                mesh=path, ids=ids, shadow=True, distance=40_000 if tree else 18_000)
    plan["stock"] = {path: d.sha(d.ROOT / d.filename(path)) for path in sorted(stock)}
    print(f"{total:,} triangles, {len(plan['meshes'])} meshes, {len(plan['cells'])} cells, "
          f"{len(plan['placements'])} stock props, largest mesh {max(r['triangles'] for r in plan['meshes'].values()):,}")
    (save / "inputs.json").write_text(json.dumps(plan, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return plan


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layers", nargs="+", choices=("roads", "campus", "lee"),
                        default=["roads", "campus", "lee"])
    opts = parser.parse_args()
    assert len(set(opts.layers)) == len(opts.layers)
    pack(opts.layers)
