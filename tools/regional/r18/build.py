"""Join the three R18 surveys to the installed city. No editor or Content writes."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R18"
GEO = OUT / "geo"
RIVER = ROOT / "Saved/R18River"
CANAL = ROOT / "Saved/R18Canal/revised"
RAIL = ROOT / "Saved/R18Rail"
DEST = "/Game/World/Regional/Corridors/"
LEDGES = "SM_WP_C320_water_pass"
STONE_CROWNS = ("_Ballast", "_Asphalt", "_Joint")
STONE_SLOTS = STONE_CROWNS + ("_Waterline",)
sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    assert OUT in path.resolve().parents
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")


def digest(raw):
    return sha256(raw).hexdigest()


def binary(key, data):
    assert re.fullmatch(r"\w+", key)
    path = OUT / (key + ".bin")
    assert path.resolve() == path
    data.tofile(path)
    return dict(file=path.name, sha=digest(data.tobytes()))


def enu(folder, row):
    path = folder / row["file"]
    assert path.resolve().parent == folder
    raw = path.read_bytes()
    if "sha" in row:
        assert digest(raw) == row["sha"], path
    faces = np.frombuffer(raw, "<f8").reshape(-1, 3, 3)
    assert len(faces) == row.get("triangles", len(faces)) and np.isfinite(faces).all()
    return faces


def local(faces, origin):
    # A single Y reflection maps CCW geographic faces to Unreal winding.
    return (faces * [100.0, -100.0, 100.0] - [0.0, 0.0, 1000.0] - origin).astype("<f4")


def projected(faces, origin):
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    axes = np.array([[1, 2], [0, 2], [0, 1]])[np.abs(normal).argmax(1)]
    data = np.zeros((*faces.shape[:2], 8), dtype="<f4")
    data[:, :, :3] = local(faces, origin)
    data[:, :, 3:5] = np.take_along_axis(faces, axes[:, None, :], axis=2) * [1.0, -1.0] / 1.5
    return data


def stone_uv(uv, points):
    # One projection over each crown. Switching axis on a steep triangle
    # exposes its edges even after smoothing. Keep half-float UVs local.
    uv[:] = (points[:, :, :2] - [-900, 1800]) * [1.0, -1.0] / 1.5


def patches(key, source, target, backdrop=None):
    """Transfer indexed edits. Preserve all donor UV channels and sections."""
    assert target.shape == source.shape and np.array_equal(source[:, :, :2], target[:, :, :2]), key
    changed = np.any(source[:, :, 2] != target[:, :, 2], axis=1)
    ids = np.flatnonzero(changed)
    assert len(ids), key
    subset = target[ids].astype(float)
    # These triangles are clockwise when viewed from the lit side in Unreal.
    normals = np.cross(subset[:, 2] - subset[:, 0], subset[:, 1] - subset[:, 0])
    length = np.linalg.norm(normals, axis=1)
    assert np.all(length > 0.0), (key, length.min())
    normals /= length[:, None]
    flat = np.repeat(normals[:, None, :], 3, axis=1)
    if key.startswith("R8gDistant_"):
        # The coarse sheets share vertices. Use the original central differences
        # outside this edit and the edited height stencil within it.
        cells = np.rint((source[:, :, :2] + 100000) / 1000).astype(int)
        assert np.array_equal(source[:, :, :2], cells * 1000 - 100000)
        i, j = cells.reshape(-1, 2).T
        z = np.full((201, 201), np.nan)
        z[i, j] = target[:, :, 2].ravel()
        assert np.array_equal(z[i, j], target[:, :, 2].ravel())
        if backdrop:
            table = {(x, y): v for x, y, *v in backdrop["normals"]}
        else:
            table = {}
            for x, y in set(map(tuple, cells[changed].reshape(-1, 2))):
                if not (0 < x < 200 and 0 < y < 200):
                    continue
                v = np.array([z[x - 1, y] - z[x + 1, y], z[x, y - 1] - z[x, y + 1], 2000.0])
                if np.isfinite(v).all():
                    table[x, y] = v / np.linalg.norm(v)
        touch = np.array([tuple(k) in table for k in cells.reshape(-1, 2)]).reshape(-1, 3)
        ids = np.flatnonzero(changed | touch.any(1))
        flat = np.asarray([table.get(tuple(k), (0.0, 0.0, 0.0)) for k in cells[ids].reshape(-1, 2)]).reshape(
            -1, 3, 3
        )
    edits = np.empty(len(ids), dtype=[("index", "<u4"), ("z", "<f4", 3), ("n", "<f4", (3, 3))])
    edits["index"], edits["z"], edits["n"] = ids, target[ids, :, 2], flat
    return dict(**binary(key, edits), triangles=len(source), changes=len(ids))


def rail_cut(label, source, row):
    i, j = np.rint((source[:, :, :2].reshape(-1, 2) + 100000) / 1000).astype(int).T
    xi, yj = i - i.min(), j - j.min()
    field = np.full((51, 51), np.nan, dtype="<f4")
    field[xi, yj] = source[:, :, 2].ravel()
    assert digest(field.tobytes()) == row["before"]
    for x, y, z in row["heights"]:
        field[x - i.min(), y - j.min()] = z
    assert digest(field.tobytes()) == row["after"]
    result = source.copy()
    result[:, :, 2] = field[xi, yj].reshape(-1, 3)
    return patches(label, source, result, row)


def compile_plan():
    actors = read(GEO / "actors.json")
    inputs = read(GEO / "index.json")
    changes, meshes = {}, {}
    lighting = read(ROOT / "Saved/R18Light/index.json")
    charles = RAIL / "Charles"
    street = read(GEO / "street.json")
    edits = read(charles / "index.json")
    street_keys = sorted(edits.keys() & street.keys())
    assert len(street_keys) == 2 and set(edits) - set(street_keys) == {"SM_WP_C315_terrain_block"}

    def mesh(key, label, slots, data, solid=False, mode="attach", hidden=False, hide_original=False):
        assert key not in meshes and label in actors
        assert mode in ("attach", "replace")
        assert data.dtype == np.dtype("<f4") and data.shape[1:] == (3, 8)
        assert sum(n for _, n in slots) == len(data) and np.isfinite(data).all()
        assert not solid or actors[label]["enabled"], label
        position = data[:, :, :3].astype(float)
        area = np.linalg.norm(
            np.cross(position[:, 1] - position[:, 0], position[:, 2] - position[:, 0]), axis=1
        )
        assert area.min() > 0, (key, np.count_nonzero(area == 0))
        meshes[key] = dict(
            **binary(key, data),
            label=label,
            triangles=len(data),
            slots=slots,
            solid=solid,
            mode=mode,
            hidden=hidden,
            hide_original=hide_original,
        )

    for label, row in read(RIVER / "geo/index.json").items():
        donor = inputs[label]
        new = enu(RIVER / "geo", row)
        if row.get("remesh"):
            assert label.endswith("_riverbed_block") and row["slots"][0][0] == donor["materials"][0]
            mesh(label, label, row["slots"], projected(new, donor["origin"]), True, "replace")
        else:
            old = enu(GEO, donor)
            if label in edits:
                cut = enu(charles, edits[label])
                assert cut.shape == old.shape and np.array_equal(cut[:, :, :2], old[:, :, :2])
                # Charles begins with the revised river surface. Do not roll back the bank.
                bank = new[:, :, 2] != old[:, :, 2]
                assert np.array_equal(cut[bank], new[bank]), "Rail and bank edits overlap"
                new = cut
            changes[label] = patches(label, local(old, donor["origin"]), local(new, donor["origin"]))
    for key in street_keys:
        donor = street[key]
        actors[key] = {
            k: donor[k]
            for k in ("asset", "actor", "label", "mesh", "origin", "owner", "materials", "profile")
        }
        old = enu(GEO, donor)
        new = enu(charles, edits[key])
        changes[key] = patches(key, local(old, donor["origin"]), local(new, donor["origin"]))
    for label, row in read(RAIL / "backdrop.json").items():
        donor = inputs[label]
        changes[label] = rail_cut(label, local(enu(GEO, donor), donor["origin"]), row)

    for folder in (RIVER / "extra", CANAL):
        for key, row in read(folder / "index.json").items():
            label = row.get("label", key)
            slots = [[DEST + "M_R18_Canal" if k == "CanalWater" else k, n] for k, n in row["slots"]]
            ident = "Shore_" + key if folder != CANAL else key
            coords = enu(folder, row)
            if ident == "Shore_" + LEDGES:
                # The sparse normal records index faces in the exported order.
                if lighting.get(ident, {}).get("geometry") != digest(coords.tobytes()):
                    raise ValueError("Rebuild bank_light.py after changing Falmouth ledges")
            data = projected(coords, actors[label]["origin"])
            # T_MS_Soil_C includes the brick rim of a tree pit. Use only its soil centre.
            offset = 0
            for material, count in slots:
                if folder != CANAL and key == LEDGES and material.endswith(STONE_CROWNS):
                    stone_uv(data[offset : offset + count, :, 3:5], coords[offset : offset + count])
                if material.endswith("/M_MS_Soil"):
                    xy = coords[offset : offset + count, :, :2]
                    uv = data[offset : offset + count, :, 3:5]
                    if folder == CANAL:
                        # Short, irregular triangles can straddle a mirror fold. Keep one
                        # affine projection per face with the same scale on both axes.
                        uv64 = uv.astype(float)
                        span = np.ptp(uv64, axis=1, keepdims=True)
                        size = np.maximum(span.max(axis=2, keepdims=True), 0.55)
                        uv[:] = 0.5 + 0.62 * (uv64 - uv64.min(axis=1, keepdims=True) - 0.5 * span) / size
                        a, b, c = uv.astype(float).transpose(1, 0, 2)
                        assert (np.abs(np.linalg.det(np.stack((b - a, c - a), axis=1))) > 1e-10).all()
                    else:
                        # The Old Mill patch is split at the mirror folds.
                        uv[:] = 0.18 + 0.64 * np.abs((xy * 0.84) % 2 - 1)
                offset += count
            mesh(ident, label, slots, data, row.get("collision", False))
    for key, row in read(RAIL / "plan.json")["meshes"].items():
        assert actors[row["label"]]["origin"] == row["origin"]
        raw = (RAIL / row["file"]).read_bytes()
        assert digest(raw) == row["sha"]
        mesh(
            "Rail_" + key,
            row["label"],
            row["slots"],
            np.frombuffer(raw, "<f4").reshape(-1, 3, 8),
            row["hidden"],
            hidden=row["hidden"],
            hide_original=row["hide_original"],
        )
    water = sorted(k for k in actors if k.endswith("_water_pass"))
    assert len(water) == 12
    labels = set(water) | {r["label"] for r in meshes.values()} | changes.keys()
    assert lighting.keys() <= meshes.keys() | changes.keys()
    for group in (meshes, changes):
        for key, row in group.items():
            row["asset"] = DEST + "SM_R18_" + key.removeprefix("SM_WP_")
            if key in lighting:
                row["lighting"] = lighting[key]
            row["signature"] = digest(
                json.dumps([row, actors[row.get("label", key)]["asset"]], sort_keys=True).encode()
            )
    trees = read(CANAL / "trees.json") + read(RIVER / "roots.json")
    assert len({tree["id"] for tree in trees}) == len(trees)
    plan = dict(
        owners={k: actors[k] for k in sorted(labels)},
        changes=changes,
        meshes=meshes,
        water=water,
        trees=trees,
        street=street_keys,
    )
    save(OUT / "plan.json", plan)
    print(
        len(changes),
        "height patches,",
        len(meshes),
        "meshes,",
        len(labels),
        "geometry owners,",
        len(trees),
        "trees",
    )


if __name__ == "__main__":
    assert __debug__
    compile_plan()
