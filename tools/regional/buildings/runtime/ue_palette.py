"""M7 static houses. Call from the staged installer with wolfe.ue_assets.

UV0 is the fixed mapping used by the original normal-mapped materials.
UV1 and UV2 carry linear RG and B/roughness, constant on all three corners
of a face. The R19 finish adds a texture after this original decode.
"""

from hashlib import sha256
import math
from collections import Counter

import unreal as u

if __package__:
    from . import palette
else:
    import palette

M = u.MaterialEditingLibrary
E = u.EditorAssetLibrary
MP = u.MaterialProperty
VERSION = "M7-UV1-RG-UV2-BRough-v1"


def _master(assets, install):
    sig = assets.digest(VERSION)
    name = "M_Palette_" + sig[:12]
    path = assets.DEST + "/" + name
    if install and not E.does_asset_exist(path):
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
            name, assets.DEST, u.Material, u.MaterialFactoryNew()
        )

        def channel(index, y):
            node = M.create_material_expression(
                mat, u.MaterialExpressionTextureCoordinate, -780, y
            )
            node.set_editor_property("coordinate_index", index)
            return node

        rg = channel(1, -280)
        br = channel(2, 20)
        masks = []
        for source, y in (("r", -80), ("g", 120)):
            mask = M.create_material_expression(
                mat, u.MaterialExpressionComponentMask, -540, y
            )
            for k in "rgba":
                mask.set_editor_property(k, k == source)
            assert M.connect_material_expressions(br, "", mask, "")
            masks.append(mask)
        rgb = M.create_material_expression(
            mat, u.MaterialExpressionAppendVector, -280, -225
        )
        assert M.connect_material_expressions(rg, "", rgb, "A")
        assert M.connect_material_expressions(masks[0], "", rgb, "B")
        assert M.connect_material_property(rgb, "", MP.MP_BASE_COLOR)
        assert M.connect_material_property(masks[1], "", MP.MP_ROUGHNESS)
        E.set_metadata_tag(mat, assets.TAG, sig)
        assert E.save_loaded_asset(mat, False)

    mat = u.load_asset(path)
    assert mat and E.get_metadata_tag(mat, assets.TAG) == sig, path
    assert mat.get_editor_property("blend_mode") == u.BlendMode.BLEND_OPAQUE

    def inputs(node):
        return [n for n in M.get_inputs_for_material_expression(mat, node) if n]

    rgb = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    rough = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    # R19 changes only the final shading. Verify the tagged finish first,
    # then follow its Paint and Finish inputs through the original UV checks.
    tag = E.get_metadata_tag(mat, "R19Fronts")
    if tag:
        assert path == "/Game/R12/M_Palette_f89342a41022"
        assert tag == "151d8609e1be4746c3b19b9809f9e03e2b455a462a81d646e58f989678f86d08"
        for mask, channels in ((rgb, "rgb"), (rough, "a")):
            assert isinstance(mask, u.MaterialExpressionComponentMask)
            assert all(mask.get_editor_property(k) == (k in channels) for k in "rgba")
        (finish,) = inputs(rgb)
        assert inputs(rough) == [finish] and isinstance(finish, u.MaterialExpressionCustom)
        assert finish.get_editor_property("description") == "R19Fronts"
        assert finish.get_editor_property("output_type") == u.CustomMaterialOutputType.CMOT_FLOAT4
        code = finish.get_editor_property("code").replace("\r\n", "\n")
        assert sha256(code.encode()).hexdigest() == tag
        names = [str(pin.get_editor_property("input_name")) for pin in finish.get_editor_property("inputs")]
        assert names == ["Paint", "Finish", "Face", "Place", "Panel", "Field"]
        rgb, rough, face, place, panel, field = inputs(finish)
        assert isinstance(face, u.MaterialExpressionPixelNormalWS)
        assert isinstance(place, u.MaterialExpressionWorldPosition)
        assert isinstance(panel, u.MaterialExpressionTextureCoordinate)
        assert panel.get_editor_property("coordinate_index") == 0
        assert isinstance(field, u.MaterialExpressionTextureObject)
        tex = field.get_editor_property("texture")
        assert tex.get_path_name().split(".")[0] == "/Game/R19Pilot/Fronts/T_R19_SoftCream_C"
        assert E.get_metadata_tag(tex, "R19Fronts") == "789d781c76d0e849f4664cecfb8f0999ac8756aaa4b08d03615733b91f749f71"
    assert isinstance(rgb, u.MaterialExpressionAppendVector)
    rg, blue = inputs(rgb)
    (br,) = inputs(blue)
    assert inputs(rough) == [br]
    for node, index in ((rg, 1), (br, 2)):
        assert isinstance(node, u.MaterialExpressionTextureCoordinate)
        assert node.get_editor_property("coordinate_index") == index
    for mask, source in ((blue, "r"), (rough, "g")):
        assert isinstance(mask, u.MaterialExpressionComponentMask)
        assert all(mask.get_editor_property(k) == (k == source) for k in "rgba")
    return mat


def _parameters(mi):
    p = M.get_material_instance_vector_parameter_value(mi, "Pigment")
    rough = M.get_material_instance_scalar_parameter_value(mi, "Rough")
    return p.r, p.g, p.b, rough


def _pigments(assets, keys):
    pigments = {}
    for k in keys:
        if k in palette.SOLIDS:
            # Read actual stock MI parameters. Do not approximate their sRGB
            # or use the gloss of the painted surfaces on metal and stone.
            pigments[k] = _parameters(assets.finish(k, False))
        elif k not in palette.RELIEF:
            pigments[k] = palette.paint(k, assets.PAINT[k], assets.linear)
    return pigments


def _dynamic(data, faces):
    points, uv, _ = data
    b = u.GeometryScriptSimpleMeshBuffers()
    b.vertices = [u.Vector(*p) for p in points]
    b.triangles = [u.IntVector(i, i + 1, i + 2) for i in range(0, len(points), 3)]
    b.uv0 = [u.Vector2D(*v) for v in uv]
    b.uv1 = [u.Vector2D(*color[:2]) for _, color in faces for _ in range(3)]
    b.uv2 = [u.Vector2D(*color[2:]) for _, color in faces for _ in range(3)]
    dm = u.DynamicMesh()
    dm.append_buffers_to_mesh(b)
    assert dm.get_triangle_count() == len(faces)
    dm.enable_material_i_ds()
    dm.set_all_triangle_material_i_ds(
        u.GeometryScript_List.convert_array_to_index_list([m for m, _ in faces])
    )
    dm.set_per_face_normals()
    return dm


def packed(assets, data, row, install, slots=None):
    """Build the dynamic mesh and its complete material table, including LOD0 slots."""
    xyz, uv, ids = data
    assert len(xyz) == len(uv) == 3 * len(ids) == 3 * row["triangles"]
    keys = row["slots"]
    active = palette.slots(keys)
    pigments = _pigments(assets, keys)
    faces = palette.encode(keys, ids, pigments, slots)
    materials = {
        k: _master(assets, install) if k == "palette" else assets.finish(k, False)
        for k in (slots if slots is not None else active)
    }
    paths = [(k, m.get_path_name()) for k, m in materials.items()]
    sig = assets.digest([VERSION, row["sha"], keys, pigments, paths])
    return _dynamic(data, faces), materials, dict(row, slots=active, palette_sha=sig)


def _read(assets, sm, lod, render):
    read = u.GeometryScriptMeshReadLOD()
    kind = u.GeometryScriptLODType
    read.set_editor_property(
        "lod_type", kind.RENDER_DATA if render else kind.SOURCE_MODEL
    )
    read.set_editor_property("lod_index", lod)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read
    )
    assert status == assets.SUCCESS and dm.get_triangle_count() == sm.get_num_triangles(
        lod
    )
    for i in range(dm.get_triangle_count()):
        ok, *vs = dm.get_triangle_positions(i)
        material, mapped = dm.get_triangle_material_id(i)
        assert ok and mapped
        uv = []
        for layer in range(3):
            *st, valid = dm.get_triangle_u_vs(layer, i)
            assert valid, (sm, lod, layer, i)
            uv.append([p.to_tuple() for p in st])
        # Put color in the exact material key. Only UV0 and position may
        # use M6's tightly bounded render-weld allowance.
        assert all(a == b == c for a, b, c in uv[1:]), (sm, lod, i, uv)
        finish = (material, uv[1][0] + uv[2][0])
        normal, valid = dm.get_triangle_face_normal(i)
        _, *ns, has_normals = dm.get_triangle_normals(i)
        assert valid and has_normals
        # Render normals use the same 8-bit signed components as M6.
        assert all((normal - n).length() < (0.01 if render else 1e-5) for n in ns), (
            sm,
            lod,
            i,
            normal,
            ns,
        )
        yield assets.canonical(finish, [v.to_tuple() for v in vs], uv[0])


def verify(assets, sm, data, row, lod=0, slots=None):
    """Verify every face of an imported LOD against the unmodified M6-style input."""
    xyz, uv, ids = data
    keys = row["slots"]
    names = slots if slots is not None else palette.slots(keys)
    # The staged installer prepares M6 first. Compare with those real MIs,
    # independently of the offline color conversion and section remapping.
    original = []
    for key in keys:
        mi = assets.finish(key, False)
        if key in palette.RELIEF:
            index = names.index(key)
            assert sm.get_material(index) == mi
            original.append((index, palette.EMPTY))
        else:
            original.append((names.index("palette"), palette.floats(_parameters(mi))))
    expected = Counter(
        assets.canonical(original[idx], xyz[i * 3 : i * 3 + 3], uv[i * 3 : i * 3 + 3])
        for i, idx in enumerate(ids)
    )
    source = Counter(_read(assets, sm, lod, False))
    assert expected == source, (sm, lod, (expected - source).most_common(1))
    actual = Counter(_read(assets, sm, lod, True))
    if expected != actual:
        assets.check_welds(sm, expected, actual)


def _create(assets, path, levels, materials, screen_size):
    opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.enable_nanite = False
    opts.enable_collision = True
    opts.collision_mode = assets.COMPLEX
    create = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh_lods
    sm, status = create(levels, path, opts)
    assert status == assets.SUCCESS and sm
    slots = []
    for key, mi in materials.items():
        slot = u.StaticMaterial()
        slot.set_editor_property("material_interface", mi)
        slot.set_editor_property("material_slot_name", u.Name(key))
        slots.append(slot)
    sm.set_editor_property("static_materials", slots)
    sm.get_editor_property("body_setup").set_editor_property(
        "double_sided_geometry", True
    )
    for i in range(len(levels)):
        build = assets.EDITOR.get_lod_build_settings(sm, i)
        build.set_editor_property("use_full_precision_u_vs", True)
        build.set_editor_property("generate_lightmap_u_vs", False)
        assets.EDITOR.set_lod_build_settings(sm, i, build)
    if len(levels) > 1:
        # UE 5.9 SetNumSourceModels seeds LOD1 with a 50% reduction of LOD0
        # before Geometry Script supplies our authored second mesh.
        reduction = assets.EDITOR.get_lod_reduction_settings(sm, 1)
        reduction.set_editor_property("base_lod_model", 1)
        reduction.set_editor_property("percent_triangles", 1.0)
        assets.EDITOR.set_lod_reduction_settings(sm, 1, reduction)
        assert assets.EDITOR.set_lod_screen_sizes(sm, [1.0, screen_size])
    return sm


def mesh(assets, site, data, row, install, *, lod=None, screen_size=0.15):
    """Install or verify a content-addressed near mesh with optional (data, row) LOD1."""
    assert __debug__
    dm, materials, result = packed(assets, data, row, install)
    levels = [dm]
    sources = [(data, row)]
    if lod is not None:
        assert 0 < screen_size <= 0.9999
        assert all(lod[1][k] == row[k] for k in ("id", "pivot"))
        far, shared, info = packed(assets, *lod, install, result["slots"])
        assert shared == materials
        levels.append(far)
        sources.append(lod)
        result["lod1"] = dict(info, screen_size=screen_size)
        result["palette_sha"] = assets.digest(
            ["authored-lod1-v1", result["palette_sha"], info["palette_sha"], screen_size]
        )
    sig = result["palette_sha"]
    path = assets.DEST + "/SM_" + site + "_" + sig[:16]
    if install and not E.does_asset_exist(path):
        sm = _create(assets, path, levels, materials, screen_size)
        E.set_metadata_tag(sm, assets.TAG, sig)
        assert E.save_loaded_asset(sm, False)
    sm = u.load_asset(path)
    assert sm and E.get_metadata_tag(sm, assets.TAG) == sig, path
    body = sm.get_editor_property("body_setup")
    assert body.get_editor_property("collision_trace_flag") == assets.COMPLEX
    assert body.get_editor_property("double_sided_geometry")
    assert sm.get_editor_property("lod_for_collision") == 0
    assert len(sm.get_editor_property("static_materials")) == len(materials)
    assert all(sm.get_material(i) == m for i, m in enumerate(materials.values()))
    assert assets.EDITOR.get_lod_count(sm) == len(levels)
    if lod is not None:
        reduction = assets.EDITOR.get_lod_reduction_settings(sm, 1)
        assert reduction.get_editor_property("base_lod_model") == 1
        assert reduction.get_editor_property("percent_triangles") == 1.0
        assert not sm.is_lod_screen_size_auto_computed()
        assert (
            math.dist(assets.EDITOR.get_lod_screen_sizes(sm), [1.0, screen_size]) < 1e-7
        )
    for i, (buffer, record) in enumerate(sources):
        build = assets.EDITOR.get_lod_build_settings(sm, i)
        assert build.get_editor_property("use_full_precision_u_vs")
        assert not build.get_editor_property("generate_lightmap_u_vs")
        assert not build.get_editor_property("recompute_normals")
        assert build.get_editor_property("recompute_tangents")
        triangles = sm.get_num_triangles(i)
        assert triangles == record["triangles"], (path, i, triangles, record["triangles"])
        assert sm.get_num_sections(i) == len(palette.slots(record["slots"]))
        if not install:
            verify(assets, sm, buffer, record, i, result["slots"])
    return sm, result
