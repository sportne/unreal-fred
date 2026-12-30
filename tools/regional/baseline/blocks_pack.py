"""Batch the approved expansion on the existing streamed shells and local street cells.

Run after blocks_source.py and the read-only actor probe. Each building stays
with its original owner. Pavement and fences use local pivots, repeated objects
use shared assets, and only the posts, trunks and furniture get proxy barriers.
"""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
ROLL = ROOT / "Saved/regional-rollout"
OUT = ROLL / "CityBlocks"
sys.path.insert(0, str(ROLL / "R9/sites/lib"))
import numpy as np

CELL = 25000  # cm
MAX_FACES = 110000
PROPS = {"low planting", "flowering crown", "street tree"}
WALLS = {"stone wall", "garden wall", "cemetery wall", "pool fence",
         "flagpole", "fountain", "grandstand", "billboard", "yard stock",
         "parking lights", "picnic table", "memorial"}
POSTS = {"lamp": (11, 210), "bin": (28, 74), "pole": (16, 220),
         "sign": (3, 255), "hydrant": (17, 76), "signal": (22, 210)}


def read(file):
    return json.loads(file.read_bytes())


def write(file, obj):
    file.write_text(json.dumps(obj, allow_nan=False, separators=(",", ":")), encoding="utf-8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cell(pos):
    i, j = (math.floor(x / CELL) for x in pos[:2])
    return f"X{i+100}Y{j+100}", [(i+.5)*CELL, (j+.5)*CELL, 0]


def split_site(parts, pos):
    """A site may span kilometres. Keep whole faces in their local street cell.

    Work in double precision to avoid rounding the centre at a grid boundary.
    This changes the pivot only. No clipping, UV changes or duplicate faces.
    """
    pos = np.asarray(pos, dtype=np.float64)
    fragments = defaultdict(list)
    for mat, buf in parts:
        xy = buf[:, :, :2].mean(axis=1, dtype=np.float64) + pos[:2]
        indices = np.floor(xy / CELL).astype(np.int32)
        if np.all(indices == indices[0]):
            fragments[cell(xy[0])[0]].append((mat, buf))
        else:
            codes = (indices[:, 0]+100)*1000 + indices[:, 1]+100
            for code in np.unique(codes):
                mask = codes == code
                fragments[cell(xy[mask][0])[0]].append((mat, buf[mask]))
    assert sum(len(b) for v in fragments.values() for _, b in v) == sum(len(b) for _, b in parts)
    for key, pieces in sorted(fragments.items()):
        centre = pieces[0][1][0, :, :2].mean(axis=0, dtype=np.float64) + pos[:2]
        label, pivot = cell(centre)
        assert label == key
        yield label, pivot, pieces, pos - pivot


def barrier(row, pivot):
    """Closed proxy in cm. The rack pivot is an end, the bench faces local X."""
    role = row["role"]
    if role == "rack":
        xy, h = [(-3, -89), (3, -89), (3, 0), (-3, 0)], 82
    elif role == "bench":
        xy, h = [(-27, -89), (28, -89), (28, 89), (-27, 89)], 79
    else:
        if role == "street tree":
            rad = 18.5 if row["mesh"].endswith("BroadTree") else 12
            h = 210
        elif role in POSTS:
            rad, h = POSTS[role]
        else:
            return None
        xy = [(rad*math.cos(i*math.tau/10), rad*math.sin(i*math.tau/10)) for i in range(10)]
    a = math.radians(row["rotation"][1])
    c, s = math.cos(a), math.sin(a)
    xy = (np.array(xy) * row["scale"][:2]) @ [[c, s], [-s, c]]
    origin = np.array(row["xyz_cm"]) - pivot
    lo, hi = [np.column_stack((xy, np.full(len(xy), z))) + origin for z in (-3, h)]
    tris = []
    for i in range(len(xy)):
        tris.extend([(lo[i-1], hi[i-1], hi[i]), (lo[i-1], hi[i], lo[i])])
    for i in range(2, len(xy)):
        tris.extend([(lo[0], lo[i-1], lo[i]), (hi[0], hi[i], hi[i-1])])
    buf = np.zeros((len(tris), 3, 8), dtype="<f4")
    buf[:, :, :3] = tris
    buf[:, :, 3:5] = [(0, 0), (1, 0), (1, 1)]
    return buf


def placement(row):
    role = row["role"]
    if role == "street tree":
        return 62000
    if role in PROPS:
        return 32000
    return 45000


def spans(file, data):
    """Validate the raw preview before retaining any slice of it."""
    raw = np.memmap(file, mode="r", dtype="<f4").reshape(-1, 3, 8)
    if digest(raw) != data["geometry_sha"]:
        raise ValueError(f"Preview data changed in {file}")
    for name, spec in data["bodies"].items():
        pieces = []
        for mat, offset, n in spec:
            a = offset // 96
            assert offset == 96*a and a >= 0 and n > 0 and a+n <= len(raw), name
            pieces.append((mat, raw[a:a+n]))
        yield name, pieces


def sections(items):
    """Bucket nearby objects together, with one draw section per material."""
    n, slots = 0, defaultdict(list)
    for _, key, parts, offset in sorted(items, key=lambda x: (x[0], x[1])):
        for mat, src in parts:
            while len(src):
                take = min(MAX_FACES-n, len(src))
                data = np.array(src[:take], copy=True)
                if offset is not None:
                    data[:, :, :3] += offset
                slots[mat].append(data)
                n += take
                src = src[take:]
                if n == MAX_FACES:
                    yield slots
                    n, slots = 0, defaultdict(list)
    if n:
        yield slots


def clean_surface(slots):
    """Drop zero-length edges at UE point precision after local float32 rebasing."""
    result, dropped = {}, 0
    for mat, blocks in slots.items():
        buf = np.concatenate(blocks)
        xyz = buf[:, :, :3]
        zero = (np.abs(xyz - np.roll(xyz, 1, axis=1)) <= .00002).all(axis=2).any(axis=1)
        dropped += int(zero.sum())
        if not zero.all():
            result[mat] = [buf[~zero]]
    return result, dropped


def prepare(source, out):
    index = read(source)
    prior = read(OUT / "probe/results.json")
    owners = sorted(index["hide"])
    plan = dict(stock={}, placements={}, cells={}, meshes={}, owners={}, labels={}, pivots={},
                input_sha=index["input_sha"], source_sha=digest(source.read_bytes()))
    for name in owners:
        (entry,) = prior[name]
        label, pivot, profile, distance, _, _, visible, rotation, overrides = entry
        assert visible and not overrides and distance == 0 and profile in ("BlockAll", "NoCollision")
        assert rotation == [0]*3 or (isinstance(rotation, str) and all(
            axis + ": 0.000000" in rotation for axis in ("pitch", "yaw", "roll")))
        plan["labels"][name] = label
        plan["pivots"][name] = pivot
        plan["owners"][name] = []
    assert len(plan["owners"]) == len(owners) == len(set(plan["labels"].values()))
    out.mkdir(exist_ok=True, parents=True)
    pending, instance_sets, library, kit = defaultdict(list), defaultdict(list), {}, {}
    processed, proxies, packages = {}, [], {}
    expected, counts = Counter(), Counter()

    def stock(path):
        assert path.startswith("/Game/") and path in packages, path
        plan["stock"][path] = packages[path]

    def mesh(key, parts, *, solid=False, hidden=False):
        assert key.isidentifier() and key not in plan["meshes"]
        slots, sha = [], hashlib.sha256()
        with (out / (key + ".bin")).open("wb") as target:
            for mat, blocks in sorted(parts.items()):
                stock(mat)
                slots.append([mat, sum(map(len, blocks))])
                for block in blocks:
                    assert block.shape == (len(block), 3, 8) and block.dtype == "<f4"
                    assert np.isfinite(block).all(), key
                    sha.update(block)
                    target.write(block)
        n = sum(v for _, v in slots)
        assert 0 < n <= MAX_FACES
        plan["meshes"][key] = dict(slots=slots, sha=sha.hexdigest(), triangles=n,
                                    hidden=hidden, solid=solid)

    def shared(path, parts):
        if parts is None:
            stock(path)
            return path
        if path not in library:
            stem = Path(path).stem.removeprefix("SM_")
            groups = defaultdict(list)
            for mat, block in parts:
                groups[mat].append(block)
            sig = tuple((mat, tuple(digest(block) for block in buffers))
                        for mat, buffers in sorted(groups.items()))
            if sig not in kit:
                # The three Lee meshes were previously shipped in Downtown.
                # Reuse only if its content-based package name agrees.
                old = dict(slots=[[m, sum(map(len, b))] for m, b in sorted(groups.items())],
                           triangles=sum(len(b) for _, b in parts), hidden=False,
                           sha=digest(b"".join(b.tobytes() for m in sorted(groups) for b in groups[m])))
                tag = digest(json.dumps(["Downtown01", old], sort_keys=True).encode())
                match = "/Game/World/Regional/Downtown/SM_" + stem + "_" + tag[:12]
                existing = ROOT / ("Content/" + match[6:] + ".uasset")
                if existing.is_file():
                    key = match
                    packages[key] = digest(existing.read_bytes())
                    stock(key)
                else:
                    key = "Kit_" + stem + "_" + tag[:8]
                    mesh(key, groups)
                kit[sig] = key
            key = kit[sig]
            library[path] = (key, parts)
        else:
            key, original = library[path]
            if original is not parts:
                assert len(original) == len(parts)
                assert all(a == b and np.array_equal(x, y)
                           for (a, x), (b, y) in zip(original, parts)), path
        return key

    for group in index["groups"]:
        folder = source.parent / group["path"]
        data = read(folder / "inputs.json")
        for path, value in data["packages"].items():
            assert packages.setdefault(path, value) == value
        slices = dict(spans(folder / "shapes.bin", data))
        for key, owner in group["keep"].items():
            row = data["placements"][key]
            path, role = row["mesh"], row["role"]
            pos = row["xyz_cm"]
            parts = slices.get(path)
            assert key == row["id"] and key not in processed, key
            assert all(math.isfinite(x) for x in pos + row["scale"] + row["rotation"])
            assert min(row["scale"]) > 0
            counts[role] += 1
            if owner:
                assert parts and role in {"exterior", "retained"}, (key, role)
                pivot = plan["pivots"][owner]
                tag = "Building"
            else:
                assert role != "retained", key
                if role in PROPS or not parts:
                    owner, pivot = cell(pos)
                    plan["cells"].setdefault(owner, dict(pivot=pivot, groups={}))
                    model = shared(path, parts)
                    plan["placements"][key] = dict(mesh=model, xyz_cm=pos,
                        rotation=row["rotation"], scale=row["scale"], role=role)
                    instance_sets[owner, model, placement(row)].append(key)
                    processed[key] = [role, owner, model]
                    proxy = barrier(row, pivot)
                    if proxy is not None:
                        proxies.append((owner, key, proxy))
                    continue
                tag = ("Infill" if role == "exterior" else "Wall" if role in WALLS else
                       "Apron" if role in {"curb apron", "threshold return"} else "Surface")
            assert row["rotation"] == [0]*3 and row["scale"] == [1]*3, key
            # The survey infill at William and Willis has no original mesh owner.
            pieces = ([(owner, pivot, parts, np.subtract(pos, pivot))] if owner else split_site(parts, pos))
            assigned = []
            for group_id, origin, blocks, offset in pieces:
                if not owner:
                    plan["cells"].setdefault(group_id, dict(pivot=origin, groups={}))
                centre = tuple(np.floor((blocks[0][1][0, 0, :2]+offset[:2])/6000).astype(int))
                pending[group_id, tag].append((centre, key, blocks, offset))
                assigned.append(group_id)
            processed[key] = [role, assigned, tag]
            expected[tag] += sum(len(b) for m, b in parts)
    material = next(p for p in sorted(packages) if p.endswith("/M_R02_Stone"))
    for owner, key, proxy in proxies:
        pending[owner, "Proxy"].append(((0, 0), key, [(material, proxy)], None))
        expected["Proxy"] += len(proxy)
    batch, collapsed = Counter(), Counter()
    for (owner, tag), items in sorted(pending.items()):
        for i, slots in enumerate(sections(items)):
            name = f"{owner.removeprefix('SM_')}_{tag}{i:02}"
            if tag in ("Surface", "Apron"):
                slots, dropped = clean_surface(slots)
                collapsed[tag] += dropped
            mesh(name, slots, solid=tag in ("Wall", "Apron", "Infill"), hidden=tag == "Proxy")
            batch[tag] += plan["meshes"][name]["triangles"]
            if tag == "Building":
                plan["owners"][owner].append(name)
            else:
                plan["cells"][owner]["groups"][name] = dict(mesh=name, ids=[], distance=120000,
                                                           shadow=tag in ("Wall", "Infill"))
    for (owner, model, distance), ids in sorted(instance_sets.items()):
        tag = Path(model).stem + "_" + str(distance)
        groups = plan["cells"][owner]["groups"]
        assert tag not in groups
        groups[tag] = dict(mesh=model, ids=sorted(ids), distance=distance, shadow=True)
    assert expected == batch + collapsed and all(plan["owners"].values())
    assert sum(counts.values()) == len(processed) == sum(len(g["keep"]) for g in index["groups"])
    summary = dict(roles=counts, faces=batch, collapsed=collapsed, owners=len(owners), cells=len(plan["cells"]),
                   components=sum(len(c["groups"]) for c in plan["cells"].values()),
                   proxies=len(proxies), meshes=len(plan["meshes"]), instances=len(plan["placements"]))
    write(out / "assignments.json", processed)
    write(out / "counts.json", summary)
    write(out / "inputs.json", plan)
    print(json.dumps(summary))


def attach_collision(out):
    """Bind verified collision cuts after the source and original owner audit."""
    folder = OUT / "collision"
    manifest = read(folder / "manifest.json")
    plan = read(out / "inputs.json")
    counts = read(out / "counts.json")
    assert plan["source_sha"] == digest((OUT / "source/index.json").read_bytes())
    assert manifest and manifest.keys() <= plan["owners"].keys()
    plan["collision"] = {}
    for owner, row in sorted(manifest.items()):
        src = folder / (owner + ".bin")
        assert row["hidden"] and digest(src.read_bytes()) == row["sha"]
        assert row["triangles"]*96 == src.stat().st_size
        assert all(mat in plan["stock"] for mat, _ in row["slots"])
        name = "Z_Solid_" + owner.removeprefix("SM_")
        plan["collision"][owner] = name
        plan["meshes"][name] = row
        shutil.copyfile(src, out / (name + ".bin"))
    counts["faces"]["Shell"] = sum(row["triangles"] for row in manifest.values())
    counts["meshes"] = len(plan["meshes"])
    write(out / "counts.json", counts)
    write(out / "inputs.json", plan)
    print(len(manifest), "collision overrides", counts["meshes"], "static meshes")


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Enable assertions for source checks")
    if sys.argv[1:] == ["--collision"]:
        attach_collision(OUT)
    elif not sys.argv[1:]:
        prepare(OUT / "source/index.json", OUT)
    else:
        raise ValueError("Expected no arguments or --collision")
