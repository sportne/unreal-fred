"""M6 near meshes for UE 5.9. Assets are immutable within the trial project."""

import hashlib
import json
import math
import struct
from collections import Counter

import unreal as u

DEST = "/Game/Wolfe6"
TAG = "Wolfe6"
E = u.EditorAssetLibrary
M = u.MaterialEditingLibrary
EDITOR = u.get_default_object(u.StaticMeshEditorSubsystem)
COMPLEX = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
SUCCESS = u.GeometryScriptOutcomePins.SUCCESS

# The UVs from the per-instance panels are baked into the house buffers. Use
# the fixed-UV version of each finish. Keep stock textures and normal maps.
STOCK = {"brass", "brick", "cream", "iron", "slate", "stone", "white"}
# Estimated sRGB from urban/render_urban.py and storefronts/studio_scene.py.
# UE provides reflections. The comparison omits the Blender procedural noise
# and the simulated skyline on the opaque glass.
PAINT = {
    "barn_fascia": "71392e",
    "barn_red": "994e43",
    "cast": "c7bfb1",
    "espresso": "4b3934",
    "fired": "82462e",
    "ink": "202729",
    "lead": "45505e",
    "step_edge": "987c6b",
    "street_glass": "253d46",
    "warm_white": "f3efe4",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(data):
    return sha(json.dumps(data, sort_keys=True, allow_nan=False).encode())


def linear(c):
    return ((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 3294.6


def finish(key, install):
    if key in STOCK:
        mi = u.load_asset("/Game/Germania/MI_" + key)
        parent = "M_Color" if key in ("brass", "iron", "stone") else "M_Relief"
        assert mi and mi.get_editor_property("parent") == u.load_asset(
            "/Game/Germania/" + parent
        ), key
        return mi
    rgb = list(map(linear, bytes.fromhex(PAINT[key])))
    rough = 0.115 if key == "street_glass" else 0.65
    parent = u.load_asset("/Game/Germania/M_Color")
    sig = digest([rgb, rough, parent.get_path_name()])
    name = "MI_" + key + "_" + sig[:12]
    path = DEST + "/" + name
    if install and not E.does_asset_exist(path):
        mi = u.AssetToolsHelpers.get_asset_tools().create_asset(
            name,
            DEST,
            u.MaterialInstanceConstant,
            u.MaterialInstanceConstantFactoryNew(),
        )
        M.set_material_instance_parent(mi, parent)
        assert M.set_material_instance_vector_parameter_value(
            mi, "Pigment", u.LinearColor(*rgb, 1.0)
        )
        assert M.set_material_instance_scalar_parameter_value(mi, "Rough", rough)
        E.set_metadata_tag(mi, TAG, sig)
        assert E.save_loaded_asset(mi, False)
    mi = u.load_asset(path)
    assert (
        mi
        and E.get_metadata_tag(mi, TAG) == sig
        and mi.get_editor_property("parent") == parent
    )
    actual = M.get_material_instance_vector_parameter_value(mi, "Pigment")
    assert math.dist((actual.r, actual.g, actual.b), rgb) < 1e-5, key
    assert (
        abs(M.get_material_instance_scalar_parameter_value(mi, "Rough") - rough) < 1e-5
    ), key
    return mi


def read_buffer(path, count, signature):
    raw = path.read_bytes()
    assert count > 0 and len(raw) == 64 * count and sha(raw) == signature, path
    points = list(struct.iter_unpack("<3f", raw[: 36 * count]))
    uv = list(struct.iter_unpack("<2f", raw[36 * count : 60 * count]))
    ids = list(struct.unpack_from(f"<{count}i", raw, 60 * count))
    assert all(math.isfinite(x) for data in (points, uv) for p in data for x in p), path
    return points, uv, ids


def dynamic(data):
    points, uv, ids = data
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = [u.Vector(*p) for p in points]
    b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(points), 3)]
    b.uv0 = [u.Vector2D(*v) for v in uv]
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(b)
    assert dm.get_triangle_count() == len(ids)
    dm.enable_material_i_ds()
    dm.set_all_triangle_material_i_ds(
        u.GeometryScript_List.convert_array_to_index_list(ids)
    )
    dm.set_per_face_normals()
    return dm


def settings(sm):
    return EDITOR.get_lod_build_settings(sm, 0)


def residual(dm, path, original, signature):
    """Duplicate instead of writing to the original. Keep even unused slots."""
    sm = E.duplicate_asset(original.get_path_name().split(".")[0], path)
    assert sm
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.emit_transaction = False
    opts.replace_materials = False
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dm, sm, opts, u.GeometryScriptMeshWriteLOD()
    )
    assert status == SUCCESS
    EDITOR.set_lod_build_settings(sm, 0, settings(original))
    E.set_metadata_tag(sm, "Regional02", signature)
    return sm


def house(dm, path, materials):
    opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.enable_nanite = False
    opts.enable_collision = True
    opts.collision_mode = COMPLEX
    sm, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        dm, path, opts
    )
    assert status == SUCCESS and sm
    slots = []
    for name, material in materials.items():
        slot = u.StaticMaterial()
        slot.set_editor_property("material_interface", material)
        slot.set_editor_property("material_slot_name", u.Name(name))
        slots.append(slot)
    sm.set_editor_property("static_materials", slots)
    sm.get_editor_property("body_setup").set_editor_property(
        "double_sided_geometry", True
    )
    build = settings(sm)
    build.set_editor_property("use_full_precision_u_vs", True)
    EDITOR.set_lod_build_settings(sm, 0, build)
    return sm


def canonical(mat, positions, uv):
    # Render LOD optimization can reorder faces and rotate corners. Preserve
    # winding, multiplicity and the pairing of each corner with its own UV.
    row = tuple((*xyz, *st) for xyz, st in zip(positions, uv))
    return mat, min(row[i:] + row[:i] for i in range(3))


def triangles(sm, render):
    lod = u.GeometryScriptMeshReadLOD()
    if render:
        lod.set_editor_property("lod_type", u.GeometryScriptLODType.RENDER_DATA)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod
    )
    assert status == SUCCESS and dm.get_triangle_count() == sm.get_num_triangles(0)
    for i in range(dm.get_triangle_count()):
        ok, *vs = dm.get_triangle_positions(i)
        *uv, valid = dm.get_triangle_u_vs(0, i)
        mat, mapped = dm.get_triangle_material_id(i)
        assert ok and valid and mapped, (sm, i)
        yield mat, [p.to_tuple() for p in vs], [v.to_tuple() for v in uv]


def check_welds(sm, expected, actual):
    """Allow only reuse of an actual, nearly coincident uploaded corner.

    Render vertex welding at the wall joints can map a 4.5e-8 cm offset
    onto zero or select the adjacent float32 UV. Never round the whole mesh.
    """
    absent = list((expected - actual).elements())
    extra = list((actual - expected).elements())
    assert len(absent) == len(extra), sm
    corners = {(m, p) for m, row in expected for p in row}
    max_xyz = max_uv = 0.0
    for material, row in extra:
        assert all((material, p) in corners for p in row), (sm, material, row)
        for j, (m, source) in enumerate(absent):
            if m != material:
                continue
            for i in range(3):
                pairs = list(zip(source, row[i:] + row[:i]))
                xyz = max(math.dist(a[:3], b[:3]) for a, b in pairs)
                uv = max(math.dist(a[3:], b[3:]) for a, b in pairs)
                if xyz <= 1e-7 and uv <= 2e-7:
                    max_xyz, max_uv = max(max_xyz, xyz), max(max_uv, uv)
                    absent.pop(j)
                    break
            else:
                continue
            break
        else:
            raise AssertionError((sm, material, row, absent[:3]))
    assert not absent, sm
    u.log(
        f"Wolfe6 {sm.get_name()} welded faces={len(extra)} max_cm={max_xyz:.9g} max_uv={max_uv:.9g}"
    )


def verify_mesh(sm, data, original):
    points, uv, ids = data
    if original:
        # Source LOD preserves order, including section numbers with holes.
        for i, (mat, vs, st) in enumerate(triangles(sm, False)):
            assert (mat, vs, st) == (
                ids[i],
                points[3 * i : 3 * i + 3],
                uv[3 * i : 3 * i + 3],
            ), (sm, i)
        # Source precision can differ from render precision. Test every
        # surviving rendered triangle against the pre-existing render LOD.
        old = Counter(canonical(*row) for row in triangles(original, True))
        for i, row in enumerate(triangles(sm, True)):
            key = canonical(*row)
            assert old[key] > 0, (sm, i, key)
            old[key] -= 1
        assert sum(old.values()) == original.get_num_triangles(0) - len(ids)
    else:
        expected = Counter(
            canonical(m, points[3 * i : 3 * i + 3], uv[3 * i : 3 * i + 3])
            for i, m in enumerate(ids)
        )
        source = Counter(canonical(*row) for row in triangles(sm, False))
        assert source == expected, (sm, len(expected - source), len(source - expected))
        actual = Counter(canonical(*row) for row in triangles(sm, True))
        if expected != actual:
            check_welds(sm, expected, actual)


def mesh(key, data, signature, install, *, materials=None, original=None):
    """Content addressing allows a changed site to be staged without overwriting an earlier mesh."""
    ids = data[2]
    if original:
        slots = list(original.get_editor_property("static_materials"))
        assert min(ids) >= 0 and max(ids) < len(slots)
        source = original.get_path_name()
    else:
        assert set(ids) == set(range(len(materials))) and materials
        source = [(k, m.get_path_name()) for k, m in materials.items()]
    sig = digest([signature, source])
    path = DEST + "/SM_" + key + "_" + sig[:16]
    if install and not E.does_asset_exist(path):
        dm = dynamic(data)
        sm = (
            residual(dm, path, original, signature)
            if original
            else house(dm, path, materials)
        )
        E.set_metadata_tag(sm, TAG, sig)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, TAG) == sig, path
    assert sm.get_num_triangles(0) == len(ids), (
        path,
        sm.get_num_triangles(0),
        len(ids),
    )
    body = sm.get_editor_property("body_setup")
    assert body.get_editor_property("collision_trace_flag") == COMPLEX
    if original:
        assert E.get_metadata_tag(sm, "Regional02") == signature
        assert settings(original).export_text() == settings(sm).export_text()
        assert len(sm.get_editor_property("static_materials")) == len(slots)
        assert all(
            sm.get_material(i) == original.get_material(i) for i in range(len(slots))
        )
    else:
        assert body.get_editor_property("double_sided_geometry")
        assert settings(sm).get_editor_property("use_full_precision_u_vs")
        assert sm.get_num_sections(0) == len(materials)
        assert all(sm.get_material(i) == m for i, m in enumerate(materials.values()))
    if not install:
        verify_mesh(sm, data, original)
    return sm
