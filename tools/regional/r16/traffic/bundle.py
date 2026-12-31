"""Pack the R16 intersection additions into the Regional level's existing grid.

Rerun streets.py before this script. Keep all moving displays, supports and
associated signs for a junction together, including median-split approaches.
Only road paint uses the tile under its own centroid.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

import median
import signs
import signs_ue
import square_traffic
from layout import OUT, cm
from signs import np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pack


def barrier(base, radius):
    """Small hidden pin for collision. A player can walk under a blade or arm."""
    theta = np.arange(8) * (np.pi / 4)
    xy = radius * np.column_stack((np.cos(theta), np.sin(theta)))
    lo = np.column_stack((xy, np.full(8, -6.0)))
    hi = lo + [0, 0, 216]
    front = np.stack([lo, hi, np.roll(hi, -1, axis=0)], axis=1)
    back = np.stack([lo, np.roll(hi, -1, axis=0), np.roll(lo, -1, axis=0)], axis=1)
    tri = np.empty((16, 3, 5))
    tri[:, :, :3] = np.concatenate([front, back]) + base
    tri[:, :, 3:] = [[[0, 0], [0, 1], [1, 1]]] * 8 + [[[0, 0], [1, 1], [1, 0]]] * 8
    return tri


def tile(xy):
    return tuple(int(x // pack.CELL) for x in xy[:2])


def geometry(plan, data, folder, cell, layer, parts):
    pivot = data["pivot"]
    mesh = layer + "_" + pack.tile(*cell)
    raw = []
    slots = []
    for material, arrays in sorted(parts.items()):
        world = np.concatenate(arrays)
        block = np.zeros((len(world), 3, 8), dtype="<f4")
        block[:, :, :3] = world[:, :, :3] - pivot
        block[:, :, 3:5] = world[:, :, 3:5]
        assert np.isfinite(block).all()
        assert np.max(np.abs(block[:, :, :3] + pivot - world[:, :, :3])) < .003
        edges = block[:, 1:, :3] - block[:, :1, :3]
        area = np.cross(edges[:, 0], edges[:, 1])
        if layer == "Stripes":
            assert (area[:, 2] < 0).all(), mesh
        else:
            assert np.all(np.linalg.norm(area, axis=1) > .0001), mesh
        raw.append(block.tobytes())
        slots.append([material, len(block)])
    blob = b"".join(raw)
    n = sum(count for _, count in slots)
    assert len(blob) == 96*n and n > 0 and mesh not in plan["meshes"]
    (folder / (mesh + ".bin")).write_bytes(blob)
    plan["meshes"][mesh] = dict(sha=pack.d.digest(blob), triangles=n, slots=slots, hidden=layer=="Pins")
    data["groups"][mesh] = dict(mesh=mesh, ids=[], distance=0 if layer=="Pins" else 50_000,
                                 shadow=layer=="Signs")


def bundle(root=OUT, *, survey=OUT/"network/junctions.json"):
    """Allow a staged sign layout while retaining the installed road survey."""
    assert __debug__
    out = root / "pack"
    out.mkdir(exist_ok=True, parents=True)
    get = lambda file: json.loads(file.read_bytes())
    layout = get(root/"layout.json")
    assert not layout["issues"], layout["issues"]
    controls = get(root/"controls.json")
    coords = {j["id"]:j["xy"] for j in get(survey)["junctions"]}
    for ctrl in get(root/"signal/controllers.json")["controllers"]:
        coords[ctrl["id"]] = ctrl["xy"]
    tiles = {key: tile(cm([*coords[q["controller"] or key], 10])) for key,q in controls.items()}
    poles = layout["poles"]
    placements = {}
    # Keep the retired Rocky Ln legend so unchanged plates keep their atlas UVs.
    names = {p["key"] for p in layout["plates"] if not p["key"].startswith("@")}
    kit = signs.build(names | {"Rocky Ln"}, out=root/"sign")
    batches = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for p in poles.values():
        data = batches[tiles[p["junction"]]]
        base = cm(p["xyz"])
        if p["kind"] == "post":
            shape = signs.post(p["height_cm"])
            shape[:, :, :3] += base
            data["Signs"][signs_ue.MATERIAL].append(shape)
        if p["kind"] != "retained":
            r = {"mast":22, "pedestrian":16.5, "post":4.6}[p["kind"]]
            data["Pins"][pack.WHITE].append(barrier(base, r))
    for p in layout["plates"]:
        host = poles[p["host"]]
        assert p["xyz"] == host["xyz"] and p["junction"] == host["junction"]
        shape = signs.place(kit, p["key"], cm(p["xyz"]), p["facing"], p["center_cm"],
                            radius_cm=p["radius_cm"], side=p["side"], extension_cm=p.get("extension_cm", 0))
        batches[tiles[host["junction"]]]["Signs"][signs_ue.MATERIAL].append(shape)

    with np.load(OUT/"network/paint.npz", allow_pickle=False) as road:
        for material, tri in ((pack.WHITE, np.concatenate([road["white"], square_traffic.paint(), median.links()])),
                              (pack.YELLOW, road["yellow"]),
                              (median.SLAB, median.paint())):
            keys = np.floor(tri[:, :, :2].mean(axis=1) / pack.CELL).astype(int)
            for key in np.unique(keys, axis=0):
                batches[tuple(key)]["Stripes"][material].append(tri[(keys == key).all(1)])
    grouped = defaultdict(lambda: defaultdict(list))
    for row in layout["parts"]:
        name, path = row["id"], row["mesh"]
        assert name not in placements and re.fullmatch(r"/Game/Streetscape/SM_Fred_\w+", path)
        assert all(len(row[k])==3 and np.isfinite(row[k]).all() for k in ("xyz_cm","rotation","scale"))
        if name in layout["assigned"]:
            junction = layout["assigned"][name]["controller"]
        else:
            # Arms and fastening hardware have their pivot at the shaft.
            px,py = row["xyz_cm"][:2]
            nearest = lambda p: (px-100*p["xyz"][0])**2 + (py+100*p["xyz"][1])**2
            pole = min(poles.values(),key=nearest)
            assert nearest(pole)<120**2, name
            junction = pole["junction"]
        grouped[tiles[junction]][path].append(name)
        placements[name] = row

    plan = dict(cells={}, meshes={}, placements=placements)
    stock = {pack.WHITE, pack.YELLOW, median.SLAB}
    for x,y in sorted(set(batches)|set(grouped)):
        cell = pack.tile(x,y)
        pivot = [int((i+.5)*pack.CELL) for i in (x,y)] + [0]
        data = plan["cells"][cell] = dict(pivot=pivot,groups={})
        for layer, parts in batches[x,y].items():
            geometry(plan, data, out, (x,y), layer, parts)
        for path, names in sorted(grouped[x,y].items()):
            stock.add(path)
            key = path.split("SM_Fred_")[-1] + "_" + cell
            data["groups"][key] = dict(mesh=path, ids=sorted(names), shadow=True, distance=50_000)
    plan["stock"] = {p:pack.d.sha(pack.d.ROOT/pack.d.filename(p)) for p in sorted(stock)}
    (out/"inputs.json").write_text(json.dumps(plan, sort_keys=True, indent=1, allow_nan=False)+"\n")
    counts = Counter()
    for k,v in plan["meshes"].items():
        counts[k.split("_")[0]] += v["triangles"]
    print(len(plan["cells"]), "cells,", len(plan["meshes"]), "meshes,",
          len(placements), "hardware placements.", dict(counts))


if __name__ == "__main__":
    bundle()
