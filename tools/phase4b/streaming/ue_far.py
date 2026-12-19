"""Create vertex-coloured static meshes and a shared instancing material."""

import hashlib
import struct

import unreal as u
from regional import BASE, OUT, read

E = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
pathmat = BASE + "/M_Far"


def save(a):
    assert a.get_path_name().startswith(BASE + "/")
    assert E.save_loaded_asset(a, False)
    return a


def material():
    if E.does_asset_exist(pathmat):
        return u.load_asset(pathmat)
    m = TOOLS.create_asset("M_Far", BASE, u.Material, u.MaterialFactoryNew())
    rgb = mel.create_material_expression(m, u.MaterialExpressionVertexColor, -450, -10)
    assert mel.connect_material_property(rgb, "", u.MaterialProperty.MP_BASE_COLOR)
    rough = mel.create_material_expression(m, u.MaterialExpressionConstant, -450, 140)
    rough.set_editor_property("r", 0.78)
    assert mel.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    # Cold shader compilation is deferred until rendered testing.
    return save(m)


def mesh(row, mat, previous=None):
    k = row["name"]
    dst = BASE + "/Far/" + k.replace("Regional02", "Far")
    sm = None
    if previous:
        assert (
            k == "SM_Regional02_0201"
            and row["geometry_sha"] == previous["geometry_sha"]
        )
        sm = u.load_asset(dst)
        current = E.get_metadata_tag(sm, "ProxyInput")
        if current == row["sha"]:
            return
        assert current == previous["sha"]
    else:
        assert not E.does_asset_exist(dst)
    data = (OUT / (k + ".far")).read_bytes()
    assert hashlib.sha256(data).hexdigest() == row["sha"]
    n = row["tri"]
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.vertices = [u.Vector(*p) for p in struct.iter_unpack("<3f", data[: 36 * n])]
    buf.uv0 = [u.Vector2D(0, 0), u.Vector2D(1, 0), u.Vector2D(0, 1)] * n
    buf.vertex_colors = [
        u.LinearColor(*rgb, 1)
        for rgb in struct.iter_unpack("<3f", data[36 * n :])
        for _ in range(3)
    ]
    buf.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, 3 * n, 3)]
    dyn = u.DynamicMesh()
    dyn.append_buffers_to_mesh(buf)
    assert dyn.get_triangle_count() == n
    dyn.set_per_face_normals()
    opts = (
        u.GeometryScriptCopyMeshToAssetOptions()
        if sm
        else u.GeometryScriptCreateNewStaticMeshAssetOptions()
    )
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    if sm:
        _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dyn, sm, opts, u.GeometryScriptMeshWriteLOD()
        )
    else:
        opts.enable_collision = False
        sm, status = (
            u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                dyn, dst, opts
            )
        )
    assert status == u.GeometryScriptOutcomePins.SUCCESS, k
    sm.set_material(0, mat)
    assert sm.get_material(0) == mat
    E.set_metadata_tag(sm, "ProxyInput", row["sha"])
    assert sm.get_num_sections(0) == 1
    assert 0 < sm.get_num_triangles(0) <= n
    return save(sm)


def create():
    assert not E.does_asset_exist(pathmat)
    mat = material()
    for r in read("offline")["rows"]:
        mesh(r, mat)


def refresh():
    old = {row["name"]: row for row in read("prepared")["rows"]}
    new = {row["name"]: row for row in read("offline")["rows"]}
    key = "SM_Regional02_0201"
    assert old.keys() == new.keys()
    assert all(row == old[name] for name, row in new.items() if name != key)
    assert E.does_asset_exist(pathmat)
    mesh(new[key], material(), old[key])
