"""Build temporary SM_Sprite_* and SM_Directional_* assets in /Game/CanopyTrial.

First run sprites.py offline. Then use a rendering UE PythonScript commandlet
with FRED_SPRITES_MODE=build (empty destination) or verify (fresh process).
Use meshes to repeat only mesh generation against unchanged trial materials.
The source packages and the level are read-only. Runtime swaps should leave
component material slot 1 free and enable WPO on the far ISMs.
"""
import json
import math
import os
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import distant as source
import sprites_shader as shader

ED = u.get_default_object(u.StaticMeshEditorSubsystem)
source.ue, source.ED = u, ED
E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
TOOLS = u.AssetToolsHelpers.get_asset_tools()
DEST = "/Game/CanopyTrial/"
OUT = source.ROOT / "Saved/Canopy/Sprites"
MODE = os.environ["FRED_SPRITES_MODE"]
BUILD = MODE in ("build", "meshes")
KINDS = ("Sprite", "Directional")
ATLAS = "T_CanopyViews"
SPEC = json.loads((OUT / "sprites.json").read_bytes())
SHAPES = SPEC["shapes"]


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def save(asset):
    assert BUILD and asset.get_path_name().startswith(DEST)
    assert E.save_loaded_asset(asset, False)


def texture():
    if MODE == "build":
        task = props(u.AssetImportTask(), filename=str(OUT / (ATLAS + ".png")),
                     destination_path=DEST.rstrip("/"), automated=True, save=False,
                     replace_existing=False, factory=u.TextureFactory())
        TOOLS.import_asset_tasks([task])
        tex, = task.get_objects()
        props(tex, srgb=True, compression_settings=u.TextureCompressionSettings.TC_BC7,
              virtual_texture_streaming=False, never_stream=True,
              mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,
              alpha_coverage_thresholds=u.Vector4(0, 0, 0, .35),
              do_scale_mips_for_alpha_coverage=True)
        E.set_metadata_tag(tex, "CanopyViews", SPEC["atlas"])
        save(tex)
    tex = u.load_asset(DEST + ATLAS)
    assert E.get_metadata_tag(tex, "CanopyViews") == SPEC["atlas"]
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (1024, 2048)
    return tex


def space(key):
    t = u.MaterialPositionTransformSource
    return getattr(t, next(k for k in dir(t) if k.upper() in (key, "TRANSFORMPOSSOURCE_" + key)))


def link(a, b, pin=""):
    assert M.connect_material_expressions(a, "", b, pin), (a, b, pin)
    return b


def build_material(kind, atlas):
    # Preserve the entire near handoff including its instance pivot, 70 m
    # threshold, vertex interpolator, shading, alpha clip and random tint.
    mat = E.duplicate_asset(source.BASE + "M_Tree_Mid", DEST + "M_" + kind)
    assert mat and mat.get_path_name().startswith(DEST)
    mat.modify()

    def node(name, x, y, **kw):
        return props(M.create_material_expression(mat, getattr(u, "MaterialExpression"+name), x, y), **kw)

    def custom(name, code, x, y, count, **inputs):
        expr = node("Custom", x, y, code=code, description=name,
                    output_type=getattr(u.CustomMaterialOutputType, "CMOT_FLOAT"+str(count)),
                    inputs=[props(u.CustomInput(), input_name=k) for k in inputs])
        for key, value in inputs.items():
            link(value, expr, key)
        return expr

    def transform(start, end, value, x):
        return link(value, node("TransformPosition", x, 1200, transform_source_type=space(start),
                                transform_type=space(end)))

    uv = node("TextureCoordinate", -2080, 840)
    eye = transform("WORLD", "INSTANCE", node("CameraPositionWS", -2110, 1200), -1870)
    head = shader.vertex(SHAPES)
    local = custom("CanopyPlane", head + shader.geometry(kind), -1510, 1200, 3, Eye=eye, UV=uv)
    world = transform("INSTANCE", "WORLD", local, -1210)
    shift = link(world, node("Subtract", -700, 1200), "A")
    link(node("WorldPosition", -1050, 1420), shift, "B")
    assert M.connect_material_property(shift, "", MP.MP_WORLD_POSITION_OFFSET)
    frames = custom("CanopyProjection", head + shader.lookup(kind), -1560, 800, 4, Eye=eye, UV=uv)
    frame = link(frames, node("VertexInterpolator", -1260, 800))
    args = dict(Frame=frame, Atlas=node("TextureObject", -1320, 500, texture=atlas))
    if kind == "Directional":
        args["UV"] = uv
    sample = custom("CanopySample", getattr(shader, kind.upper()), -960, 700, 4, **args)
    color = link(sample, node("ComponentMask", -680, 630, r=True, g=True, b=True, a=False))
    alpha = link(sample, node("ComponentMask", -680, 830, r=False, g=False, b=False, a=True))
    for slot, value in ((MP.MP_BASE_COLOR, color), (MP.MP_OPACITY_MASK, alpha)):
        mul = M.get_material_property_input_node(mat, slot)
        assert isinstance(mul, u.MaterialExpressionMultiply)
        assert isinstance(M.get_inputs_for_material_expression(mat, mul)[0], u.MaterialExpressionTextureSample)
        link(value, mul, "A")
    M.recompile_material(mat)
    save(mat)


def material(kind, atlas):
    if MODE == "build":
        build_material(kind, atlas)
    mat = u.load_asset(DEST + "M_" + kind)
    assert mat.get_editor_property("used_with_instanced_static_meshes")
    assert mat.get_editor_property("blend_mode") == u.BlendMode.BLEND_MASKED
    assert mat.get_editor_property("two_sided") and not mat.get_editor_property("tangent_space_normal")
    assert abs(mat.get_editor_property("opacity_mask_clip_value") - .35) < 1e-5
    assert isinstance(M.get_material_property_input_node(mat, MP.MP_WORLD_POSITION_OFFSET),
                      u.MaterialExpressionSubtract)
    expressions = M.get_material_expressions(mat)
    expected = {"CanopyPlane":shader.vertex(SHAPES)+shader.geometry(kind),
                "CanopyProjection":shader.vertex(SHAPES)+shader.lookup(kind),
                "CanopySample":getattr(shader, kind.upper())}
    assert {n.get_editor_property("description"):n.get_editor_property("code").replace("\r\n", "\n")
            for n in expressions if isinstance(n, u.MaterialExpressionCustom)} == expected
    return mat


def mesh(kind, mat, name, row):
    original = "SM_Mid_" + name
    base = u.load_asset(source.BASE + original)
    source.check(base, source.ADOPTED[original][1])
    reference = source.render(base, 0)
    path = DEST + "SM_" + kind + "_" + name
    # UE merges the individual LOD spheres. Center the rest plane on the
    # LOD0 sphere with a small margin inside it. An exact copy of the first
    # upright at y=0 enlarges two of the four merged spheres by up to 5.4%.
    # WPO computes the full plane from UV and the local camera, independent
    # of the rest pose. UV's whole units encode the species.
    center = base.get_bounds().origin.to_tuple()
    ex, _, ez = base.get_bounds().box_extent.to_tuple()
    scale = min(1., base.get_bounds().sphere_radius / math.hypot(ex, ez)) * .99
    points = [(center[0]+x*ex*scale, center[1], center[2]+z*ez*scale)
              for z in (1, -1) for x in (-1, 1)]
    uv = [(2*row + x, y) for y in (0, 1) for x in (0, 1)]
    faces = [(0, 1, 3), (0, 3, 2)]
    if BUILD:
        sm = E.duplicate_asset(source.BASE + original, path)
        assert sm and sm.get_path_name() == path + "." + path.split("/")[-1]
        sm.modify()
        source.append(sm, points, uv, faces)
        sm.add_material(mat)
        ED.set_lod_material_slot(sm, 1, 1, 0)
    else:
        sm = u.load_asset(path)
    assert ED.get_lod_count(sm) == 2 and not sm.is_lod_screen_size_auto_computed()
    assert list(ED.get_lod_screen_sizes(sm)) == [2., source.SCREEN]
    assert sm.get_material(0) == base.get_material(0) and sm.get_material(1) == mat
    assert len(sm.get_editor_property("static_materials")) == 2
    assert ED.get_lod_material_slot(sm, 0, 0) == 0 and ED.get_lod_material_slot(sm, 1, 0) == 1
    assert sm.get_num_triangles(0) == 14 and sm.get_num_triangles(1) == 2
    for lod in (0, 1):
        assert sm.get_num_sections(lod) == 1 and ED.is_section_cast_shadow_enabled(sm, lod, 0)
    before, after = base.get_bounds(), sm.get_bounds()
    for label, bounds in (("original", before), ("trial", after)):
        u.log(f"Canopy {path} {label} bounds o={bounds.origin.to_tuple()} "
              f"e={bounds.box_extent.to_tuple()} r={bounds.sphere_radius}")
    for key in ("origin", "box_extent"):
        assert math.dist(getattr(after, key).to_tuple(), getattr(before, key).to_tuple()) < .00025
    coords, indices, normals, uv0, _ = u.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, 0)
    assert [[*coords[i].to_tuple(), *uv0[i].to_tuple(), *normals[i].to_tuple()]
            for i in indices] == reference
    # UE can report cached editor mesh-description bounds immediately after
    # rebuilding. Also measure the actual render buffers and verify on reload.
    radius = max(math.dist(before.origin.to_tuple(), v.to_tuple()) for v in coords)
    u.log(f"Canopy {path} LOD0 rendered radius={radius}")
    assert abs(radius - before.sphere_radius) < .00025
    assert abs(after.sphere_radius - before.sphere_radius) < .001
    pos, idx, _, tex, _ = u.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 1, 0)
    assert len(idx) == 6 and set(t.to_tuple() for t in tex) == set(uv)
    for p, t in zip(pos, tex, strict=True):
        assert math.dist(p.to_tuple(), points[uv.index(t.to_tuple())]) < .00025
    if BUILD:
        save(sm)
    return dict(path=path, lod=[14, 2], slots=[0, 1], radius=after.sphere_radius,
                source_radius=before.sphere_radius, render_radius=radius)


def main():
    args = u.SystemLibrary.get_command_line().lower().split()
    assert __debug__ and MODE in ("build", "meshes", "verify") and "-run=pythonscript" in args
    assert "-allowcommandletrendering" in args and "-nullrhi" not in args
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == source.ROOT
    source.preflight("adopted")
    assert ["SM_Mid_"+k for k in SHAPES] == [
        "SM_Mid_BroadTree", "SM_Mid_StreetTree", "SM_Mid_MatureShade", "SM_Mid_TallWood"]
    assert source.digest(OUT / (ATLAS+".png")) == SPEC["atlas"]
    if BUILD:
        for file, expected in SPEC["inputs"].items():
            assert source.digest(source.ROOT / file) == expected
        assets = ["SM_"+k+"_"+n for k in KINDS for n in SHAPES]
        if MODE == "build":
            assets += [ATLAS] + ["M_"+k for k in KINDS]
        for name in assets:
            assert not E.does_asset_exist(DEST + name), name
    atlas = texture()
    checks = []
    for kind in KINDS:
        mat = material(kind, atlas)
        for row, name in enumerate(SHAPES):
            checks.append(mesh(kind, mat, name, row))
            u.log("Canopy trial checked " + checks[-1]["path"])
    source.preflight("adopted")
    (OUT / (MODE+".json")).write_text(json.dumps(checks, indent=2))
    if MODE == "verify":
        folder = source.ROOT / "Content/CanopyTrial"
        hashes = {p.name: source.digest(p) for p in folder.glob("*.uasset")}
        hashes["verify.json"] = source.digest(OUT / "verify.json")
        (OUT / "verified.json").write_text(json.dumps(hashes, indent=2))
    u.log("Canopy sprites " + MODE + " passed")


if __name__ == "__main__":
    main()
