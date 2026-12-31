"""R15B. Repack existing CityBlocks parts without touching an actor or solid.

Use sections_run.py for the Unreal commandlet. The planner also runs in
ordinary Python. Only combine entire sections using the same material asset.
"""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import math
import struct


@dataclass(frozen=True)
class Section:
    material: str
    count: int
    bounds: tuple  # min X/Y/Z followed by max X/Y/Z, cm, same owner pivot


def envelope(boxes):
    return tuple((min if i < 3 else max)(values) for i, values in enumerate(zip(*boxes)))


def area(box):
    return (box[3] - box[0]) * (box[4] - box[1])


def plan(parts):
    """Return each original section's destination part, preserving its triangles.

    Pick small repeats first. An existing receiving slot stays put. Bound
    *cumulative* expansion per part (10% footprint, 5 m on each side).
    Keep at least 1/4 of the original triangle count in every part. Allow
    50% headroom above the original 110k transfer batch size.
    """
    original = [envelope(s.bounds for s in part) for part in parts]
    boxes = original.copy()
    counts = [sum(s.count for s in part) for part in parts]
    minimum = [(n + 3) // 4 for n in counts]
    slots = [{s.material: j for j, s in enumerate(part)} for part in parts]
    dest = [[i] * len(part) for i, part in enumerate(parts)]
    pinned = set()
    for _, i, j in sorted((s.count, i, j) for i, part in enumerate(parts)
                          for j, s in enumerate(part)):
        s = parts[i][j]
        if (i, j) in pinned or counts[i] - s.count < minimum[i]:
            continue
        choices = []
        for k, mapping in enumerate(slots):
            target = mapping.get(s.material)
            if k == i or target is None or dest[k][target] != k or counts[k] + s.count > 165000:
                continue
            union = envelope((boxes[k], s.bounds))
            if (area(union) > 1.10 * area(original[k])
                    or any(abs(x-y) > 500 for x, y in zip(union, original[k]))):
                continue
            # Favor compact batches, accounting for extra coverage of existing faces.
            cost = area(union) * s.count + (area(union) - area(boxes[k])) * counts[k]
            choices.append((cost, k, union))
        if choices:
            _, k, boxes[k] = min(choices)
            pinned.add((k, slots[k][s.material]))
            dest[i][j] = k
            counts[k] += s.count
            counts[i] -= s.count
    return dest


def _read(sm):
    import unreal as u
    lod = u.GeometryScriptMeshReadLOD()
    lod.set_editor_property("lod_type", u.GeometryScriptLODType.SOURCE_MODEL)
    options = u.GeometryScriptCopyMeshFromAssetOptions()
    options.apply_build_settings = False
    options.request_tangents = False
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), options, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS and dm.get_num_uv_sets() == 3
    assert dm.get_triangle_count() == sm.get_num_triangles(0), sm.get_name()
    return dm


def _sample(dm, start, n, slot):
    """Hash winding, positions and all UVs at each original slice's endpoints and middle."""
    h = sha256()
    normals = []
    for i in (start, start + n//2, start + n-1):
        actual, valid = dm.get_triangle_material_id(i)
        assert valid and actual == slot, (i, slot, actual)
        valid, *xyz = dm.get_triangle_positions(i)
        assert valid
        for p in xyz:
            h.update(struct.pack("<3f", *p.to_tuple()))
        _, a, b, c, valid = dm.get_triangle_normals(i)
        assert valid
        normals.extend(a.to_tuple() + b.to_tuple() + c.to_tuple())
        for channel in range(3):
            *uv, valid = dm.get_triangle_u_vs(channel, i)
            assert valid
            for p in uv:
                h.update(struct.pack("<2f", *p.to_tuple()))
    return [h.hexdigest(), normals]


def _matches(a, b):
    return a[0] == b[0] and math.dist(a[1], b[1]) <= 1e-5


def _materials(sm):
    assert sm.get_num_sections(0) == len(sm.get_editor_property("static_materials"))
    return [sm.get_material(j) for j in range(sm.get_num_sections(0))]


def _split(sm):
    dm = _read(sm)
    mats = _materials(sm)
    assert len(set(m.get_path_name() for m in mats)) == len(mats)
    _, pieces, indices = dm.split_mesh_by_material_i_ds(None)
    if len(mats) == len(pieces) == 1 and not indices:
        indices = [0]
    assert list(indices) == list(range(len(mats)))
    result = []
    start = 0
    for slot, (m, piece) in enumerate(zip(mats, pieces)):
        b = piece.get_mesh_bounding_box()
        n = piece.get_triangle_count()
        assert n and piece.get_num_uv_sets() == 3
        s = Section(m.get_path_name(), n, b.min.to_tuple() + b.max.to_tuple())
        sig = _sample(dm, start, n, slot)
        assert _matches(_sample(piece, 0, n, slot), sig)
        result.append((s, piece, sig))
        start += n
    assert start == dm.get_triangle_count()
    return result


def _write(sm, pieces):
    import unreal as u
    materials = {m.get_path_name(): m for m in _materials(sm)}
    slots = sorted({s.material for s, _, _ in pieces})
    dm = None
    slices = []
    for s, piece, sig in sorted(pieces, key=lambda p: p[0].material):
        slot = slots.index(s.material)
        piece.clear_material_i_ds(slot)
        if dm is None:
            dm = piece
        else:
            dm.append_mesh(piece, u.Transform())
        slices.append([slot, s.count, sig])
    assert dm.get_triangle_count() == sum(row[1] for row in slices)
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.enable_remove_degenerates = False
    opts.emit_transaction = False
    opts.replace_materials = True
    opts.new_materials = [materials[m] for m in slots]
    opts.new_material_slot_names = [u.Name(f"S{i}_{materials[m].get_name()}") for i, m in enumerate(slots)]
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dm, sm, opts, u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dict(materials=slots, slices=slices)


def apply(meshes):
    """Repack one owner in memory. The caller checks the asset scope and handles saving."""
    assert __debug__ and len(meshes) > 1 and all(sm.get_num_lods() == 1 for sm in meshes)
    source = [_split(sm) for sm in meshes]
    parts = [[s for s, _, _ in rows] for rows in source]
    dest = plan(parts)
    moved = [(i, j, k) for i, row in enumerate(dest) for j, k in enumerate(row) if i != k]
    targets = [[] for _ in source]
    for pieces, row in zip(source, dest):
        for piece, k in zip(pieces, row):
            targets[k].append(piece)
    changed = {i for i, _, _ in moved} | {k for _, _, k in moved}
    before = sum(map(len, source))
    result = dict(before=before, after=before-len(moved), triangles=sum(
        s.count for part in parts for s in part), moved=sum(parts[i][j].count for i, j, _ in moved),
        edits={meshes[i].get_name(): _write(meshes[i], targets[i]) for i in sorted(changed)})
    verify(meshes, result)
    return result


def verify(meshes, receipt):
    import unreal as u
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    assert sum(sm.get_num_triangles(0) for sm in meshes) == receipt["triangles"]
    assert sum(sm.get_num_sections(0) for sm in meshes) == receipt["after"]
    assert receipt["edits"].keys() <= {sm.get_name() for sm in meshes}
    for sm in meshes:
        edit = receipt["edits"].get(sm.get_name())
        if edit is None:
            continue
        settings = editor.get_lod_build_settings(sm, 0)
        assert settings.get_editor_property("use_full_precision_u_vs")
        assert not settings.get_editor_property("generate_lightmap_u_vs")
        assert not settings.get_editor_property("remove_degenerates")
        assert [m.get_path_name() for m in _materials(sm)] == edit["materials"]
        dm = _read(sm)
        _, ids, valid = dm.get_all_triangle_material_i_ds()
        assert valid
        expected = Counter()
        start = 0
        for slot, n, sig in edit["slices"]:
            assert _matches(_sample(dm, start, n, slot), sig), (sm.get_name(), slot, start, n)
            expected[slot] += n
            start += n
        assert start == dm.get_triangle_count()
        assert Counter(u.GeometryScript_List.convert_index_list_to_array(ids)) == expected
