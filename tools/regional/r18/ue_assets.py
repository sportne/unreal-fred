"""UE-only corridor mesh assembly. Donor assets stay untouched."""

from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/R18"
DEST = "/Game/World/Regional/Corridors/"
TAG = "R18Source"
E = u.EditorAssetLibrary
V = u.Vector

sys.path.insert(0, str(HERE.parent / "baseline"))
os.environ["FRED_DOWNTOWN_PROJECT"] = str(ROOT / "Fredericksburg.uproject")
os.environ["FRED_DOWNTOWN_MODE"] = "assets"
import ue_downtown as dt


def read(row, folder=OUT):
    path = folder / row["file"]
    assert path.resolve().parent == folder
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == row["sha"]
    return raw


def light(dm, row):
    if "lighting" not in row:
        return
    raw = read(row["lighting"], ROOT / "Saved/R18Light")
    for face, *ns in struct.iter_unpack("<I9f", raw):
        tri, ok = dm.get_triangle_indices(face)
        assert ok
        for k, idx in enumerate(tri.to_tuple()):
            normal = ns[3 * k : 3 * k + 3]
            if any(normal):
                _, ok = dm.update_vertex_normal(idx, True, V(*normal), False, V(), V(), False, True)
                assert ok


def replace(dm, sm, build):
    options = u.GeometryScriptCopyMeshToAssetOptions()
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = True
    options.enable_remove_degenerates = build.get_editor_property("remove_degenerates")
    options.emit_transaction = False
    _, ok = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dm, sm, options, u.GeometryScriptMeshWriteLOD()
    )
    assert ok == u.GeometryScriptOutcomePins.SUCCESS, sm.get_name()
    dt.EDITOR.set_lod_build_settings(sm, 0, build)


def sculpt(row, donor, source, sm):
    """Change only addressed source corners. Shared grid edits must agree."""
    dm = source(donor)
    assert dm.get_triangle_count() == row["triangles"]
    visited = {}
    for face, z0, z1, z2, *ns in struct.iter_unpack("<I12f", read(row)):
        tri, ok = dm.get_triangle_indices(face)
        assert ok
        for k, (idx, z) in enumerate(zip(tri.to_tuple(), (z0, z1, z2))):
            normal = tuple(ns[k * 3 : k * 3 + 3])
            if idx in visited:
                assert visited[idx] == (z, normal), (row["file"], idx, visited[idx], z, normal)
                continue
            pos, ok = dm.get_vertex_position(idx)
            assert ok
            visited[idx] = (z, normal)
            if pos.z != z:
                pos.z = z
                _, ok = dm.set_vertex_position(idx, pos, True)
                assert ok
            if any(normal):
                _, ok = dm.update_vertex_normal(idx, True, V(*normal), False, V(), V(), False, True)
                assert ok
    path = row["asset"]
    if not sm:
        sm = u.AssetToolsHelpers.get_asset_tools().duplicate_asset(path.split("/")[-1], DEST[:-1], donor)
    assert sm and sm != donor and sm.get_path_name().split(".")[0] == path
    light(dm, row)
    replace(dm, sm, dt.EDITOR.get_lod_build_settings(donor, 0))
    assert sm.get_num_triangles(0) == donor.get_num_triangles(0), (
        path,
        sm.get_num_triangles(0),
        donor.get_num_triangles(0),
    )
    assert len(sm.get_editor_property("static_materials")) == len(
        donor.get_editor_property("static_materials")
    )
    return sm


def assemble(row, sm, source):
    raw = read(row)
    assert len(raw) == row["triangles"] * 96
    vertices = list(struct.iter_unpack("<8f", raw))
    ids = [i for i, (_, n) in enumerate(row["slots"]) for _ in range(n)]
    materials = [u.load_asset(k) for k, _ in row["slots"]]
    assert all(materials), row["slots"]
    if not sm:
        sm = dt.make(row["asset"], (vertices, ids), materials, row["solid"])
        if "lighting" in row:
            dm = source(sm)
            light(dm, row)
            replace(dm, sm, dt.EDITOR.get_lod_build_settings(sm, 0))
    else:
        b = u.GeometryScriptSimpleMeshBuffers()
        b.vertices = [V(*p[:3]) for p in vertices]
        b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(vertices), 3)]
        b.uv0 = [u.Vector2D(*p[3:5]) for p in vertices]
        b.uv1 = [u.Vector2D(*p[5:7]) for p in vertices]
        b.uv2 = [u.Vector2D(p[7], 0.84) for p in vertices]
        dm = u.DynamicMesh()
        dm.append_buffers_to_mesh(b)
        assert dm.get_triangle_count() == len(ids)
        dm.enable_material_i_ds()
        dm.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(ids))
        dm.set_per_face_normals()
        light(dm, row)
        slots = []
        for i, mat in enumerate(materials):
            slot = u.StaticMaterial()
            slot.set_editor_property("material_interface", mat)
            slot.set_editor_property("material_slot_name", u.Name(f"S{i}_{mat.get_name()}"))
            slots.append(slot)
        sm.set_editor_property("static_materials", slots)
        replace(dm, sm, dt.EDITOR.get_lod_build_settings(sm, 0))
    build = dt.EDITOR.get_lod_build_settings(sm, 0)
    build.set_editor_property("distance_field_resolution_scale", 0.0)
    dt.EDITOR.set_lod_build_settings(sm, 0, build)
    return sm


def readback(sm, row, source):
    """Match saved topology and per-face materials even if UE reorders triangles."""
    dm = source(sm)
    assert dm.get_triangle_count() == row["triangles"]
    vertices = struct.iter_unpack("<8f", read(row))
    expected = Counter()
    for slot, (_, count) in enumerate(row["slots"]):
        for _ in range(count):
            tri = tuple(next(vertices)[:3] for _ in range(3))
            expected[dt.canonical(slot, tri)] += 1
    assert next(vertices, None) is None
    for face in range(dm.get_triangle_count()):
        valid, a, b, c = dm.get_triangle_positions(face)
        slot, mapped = dm.get_triangle_material_id(face)
        assert valid and mapped
        key = dt.canonical(slot, (a.to_tuple(), b.to_tuple(), c.to_tuple()))
        assert expected[key] > 0, (row["asset"], face, slot, key)
        expected[key] -= 1
    assert not any(expected.values())


def publish(plan, source, apply, skip_water=False):
    report = {}
    for label, row in (plan["changes"] | plan["meshes"]).items():
        if skip_water and label.startswith("Canal_Pool_"):
            continue
        path = row["asset"]
        assert path.startswith(DEST + "SM_R18_")
        changed = label in plan["changes"]
        sm = u.load_asset(path) if E.does_asset_exist(path) else None
        if not sm or E.get_metadata_tag(sm, TAG) != row["signature"]:
            assert apply, path
            if sm:
                # Only update a previously installed corridor asset, never a donor.
                previous = json.loads((OUT / "install.json").read_bytes())["meshes"][path]
                disk = ROOT / "Content" / (path[6:] + ".uasset")
                assert E.get_metadata_tag(sm, TAG) and sha256(disk.read_bytes()).hexdigest() == previous, path
            if changed:
                donor = u.load_asset(plan["owners"][label]["mesh"])
                sm = sculpt(row, donor, source, sm)
            else:
                sm = assemble(row, sm, source)
            E.set_metadata_tag(sm, TAG, row["signature"])
            assert E.save_loaded_asset(sm, False), path
        assert E.get_metadata_tag(sm, TAG) == row["signature"], ("Changed input", path)
        assert sm.get_num_lods() == 1 and sm.get_num_triangles(0) == row["triangles"], (
            path,
            sm.get_num_triangles(0),
            row["triangles"],
        )
        if changed:
            donor = u.load_asset(plan["owners"][label]["mesh"])
            assert all(
                sm.get_material(i) == donor.get_material(i)
                for i in range(len(sm.get_editor_property("static_materials")))
            )
            assert (
                dt.EDITOR.get_lod_build_settings(sm, 0).export_text()
                == dt.EDITOR.get_lod_build_settings(donor, 0).export_text()
            )
            solid = plan["owners"][label]["profile"] == "BlockAll"
        else:
            assert all(sm.get_material(i) == u.load_asset(k) for i, (k, _) in enumerate(row["slots"]))
            solid = row["solid"]
            if os.environ["FRED_CORRIDORS"] in ("verify", "update"):
                readback(sm, row, source)
        if solid:
            assert sm.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == dt.CM
        report[label] = sm
        u.log(f"R18 asset {label} {row['triangles']} triangles")
    return report
