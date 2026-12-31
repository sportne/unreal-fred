"""R16 local road overrides. Run after surface_run.py. See deck.md."""
import json
import os
from pathlib import Path
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import deck as d

MODE = os.environ["FRED_R16_DECK_MODE"]
APPLY = MODE == "apply"
E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
TAG = "R16Deck"
VERSION = "world-xy-400-v1"
TINT = (.098, .108, .118)
ROUGH = .86
# The old meshes restart their tangent frames on every triangle. Use the actual
# interpolated grade and project the sampled XY perturbation into its tangent
# plane. Suppress relief on steep faces where the XY projection is stretched.
NORMAL = """
float3 n = normalize(GradeWS);
float3 d = float3(Chip.xy, 0.);
d -= n * dot(n, d);
return normalize(n * max(Chip.z, .1) + d * saturate((n.z - .5) * 2.5));
"""


def package(obj):
    return obj.get_path_name().split(".")[0]


def stock():
    assert d.digest(d.PARENT) == d.SOURCE_SHA
    mat = u.load_asset(d.ASPHALT)
    assert isinstance(mat, u.MaterialInstanceConstant)
    assert E.get_metadata_tag(mat, "R16Surface") == "Asphalt", "Apply the surface pass first"
    t = M.get_material_instance_vector_parameter_value(mat, "Tint")
    assert max(abs(a-b) for a, b in zip((t.r, t.g, t.b), TINT)) < 1e-5
    assert abs(M.get_material_instance_scalar_parameter_value(mat, "Rough") - ROUGH) < 1e-5
    assert abs(M.get_material_instance_scalar_parameter_value(mat, "Metal")) < 1e-5
    maps = [M.get_material_instance_texture_parameter_value(mat, k) for k in ("Field", "Relief")]
    assert tuple(map(package, maps)) == d.MAPS
    for tex in maps:
        assert E.get_metadata_tag(tex, "R16Surface")
        assert tex.address_x == tex.address_y == u.TextureAddress.TA_WRAP
    return maps


def props(obj, **kw):
    for key, value in kw.items():
        obj.set_editor_property(key, value)
    return obj


def build(mat, maps):
    def node(kind, x, y, **kw):
        return props(M.create_material_expression(mat, getattr(u, "MaterialExpression" + kind), x, y), **kw)

    def link(src, dst, pin, channel=""):
        assert M.connect_material_expressions(src, channel, dst, pin), (src, dst, pin)

    props(mat, tangent_space_normal=False)
    pos = node("WorldPosition", -1700, -200)
    xy = node("ComponentMask", -1400, -200, r=True, g=True, b=False, a=False)
    link(pos, xy, "")
    uv = node("Multiply", -1180, -200, const_b=1 / 400.)
    link(xy, uv, "A")
    st = u.MaterialSamplerType
    color = node("TextureSample", -950, -310, texture=maps[0], sampler_type=st.SAMPLERTYPE_COLOR)
    normal = node("TextureSample", -950, 120, texture=maps[1], sampler_type=st.SAMPLERTYPE_NORMAL)
    for sample in (color, normal):
        link(uv, sample, "UVs")
    tint = node("Constant3Vector", -920, -530, constant=u.LinearColor(*(2*x for x in TINT), 1.))
    base = node("Multiply", -490, -380)
    link(color, base, "A", "RGB")
    link(tint, base, "B")
    rough = node("Multiply", -490, -125, const_b=2 * ROUGH)
    link(color, rough, "A", "A")
    clip = node("Saturate", -260, -125)
    link(rough, clip, "")
    grade = node("VertexInterpolator", -640, 520)
    link(node("VertexNormalWS", -940, 520), grade, "")
    relief = node("Custom", -430, 140, code=NORMAL, description=TAG,
                  output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                  inputs=[props(u.CustomInput(), input_name=k) for k in ("Chip", "GradeWS")])
    link(normal, relief, "Chip", "RGB")
    link(grade, relief, "GradeWS")
    for expr, prop in ((base, MP.MP_BASE_COLOR), (clip, MP.MP_ROUGHNESS), (relief, MP.MP_NORMAL)):
        assert M.connect_material_property(expr, "", prop)


def check(mat, maps):
    def parents(node):
        return [n for n in M.get_inputs_for_material_expression(mat, node) if n]

    assert mat.get_editor_property("blend_mode") == u.BlendMode.BLEND_OPAQUE
    assert not mat.get_editor_property("tangent_space_normal")
    assert M.get_num_material_expressions(mat) == 12
    base = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    clip = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    relief = M.get_material_property_input_node(mat, MP.MP_NORMAL)
    assert isinstance(base, u.MaterialExpressionMultiply) and isinstance(clip, u.MaterialExpressionSaturate)
    color, tint = parents(base)
    t = tint.get_editor_property("constant")
    assert max(abs(a-2*b) for a, b in zip((t.r, t.g, t.b), TINT)) < 1e-5
    rough, = parents(clip)
    assert parents(rough) == [color] and abs(rough.get_editor_property("const_b") - 2*ROUGH) < 1e-5
    assert relief.get_editor_property("code").replace("\r\n", "\n") == NORMAL
    normal, grade = parents(relief)
    assert isinstance(grade, u.MaterialExpressionVertexInterpolator)
    source, = parents(grade)
    assert isinstance(source, u.MaterialExpressionVertexNormalWS)
    assert [tex.get_editor_property("texture") for tex in (color, normal)] == maps
    uv, = parents(color)
    assert parents(normal) == [uv] and abs(uv.get_editor_property("const_b") - 1/400.) < 1e-8
    mask, = parents(uv)
    assert [bool(mask.get_editor_property(c)) for c in "rgba"] == [True, True, False, False]
    pos, = parents(mask)
    assert isinstance(pos, u.MaterialExpressionWorldPosition)


def material(maps):
    path = d.MATERIAL
    new = not d.file(path).exists()
    if new:
        assert APPLY and not E.does_asset_exist(path)
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(path.split("/")[-1], d.DEST,
                                                                u.Material, u.MaterialFactoryNew())
        build(mat, maps)
    else:
        mat = u.load_asset(path)
        assert E.get_metadata_tag(mat, TAG) == VERSION
    assert isinstance(mat, u.Material) and package(mat) == path
    check(mat, maps)
    if new:
        errors = M.recompile_material(mat)
        assert not errors, errors
        E.set_metadata_tag(mat, TAG, VERSION)
        assert E.save_loaded_asset(mat, False)
    return mat


def actors():
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(d.LEVEL)
    w = u.WorldPartitionBlueprintLibrary
    descs = [desc for desc in w.get_actor_descs() if str(desc.label) in d.ROADS]
    assert len(descs) == 11 and {str(desc.label) for desc in descs} == d.ROADS.keys()
    w.load_actors([desc.guid for desc in descs])
    live = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
            if a.get_actor_label() in d.ROADS]
    found = {a.get_actor_label(): a for a in live}
    assert len(live) == 11 and found.keys() == d.ROADS.keys()
    report = {}
    for desc in descs:
        label = str(desc.label)
        mesh, actor, origin, pin, mesh_sha = d.ROADS[label]
        a = found[label]
        assert a.get_package().get_name() == actor == str(desc.actor_package), label
        c = a.static_mesh_component
        assert package(c.static_mesh) == mesh and d.digest(mesh) == mesh_sha, mesh
        assert c.get_num_materials() == 2 and package(c.get_material(1)) == d.ASPHALT
        assert a.get_actor_enable_collision() and str(c.get_collision_profile_name()) == "BlockAll"
        assert c.get_world_scale() == u.Vector(1, 1, 1)
        assert c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        assert c.get_world_location() == u.Vector(*origin), label
        binding = package(c.get_material(0))
        if binding != d.MATERIAL:
            assert APPLY and binding == d.PARENT and d.digest(actor) == pin, (label, binding)
            assert d.file(actor).stat().st_nlink == 1
        report[label] = dict(package=actor, mesh=mesh, guid=desc.guid.export_text(),
                             spatial=bool(desc.is_spatially_loaded), grid=str(a.get_editor_property("runtime_grid")),
                             origin=list(origin), profile=str(c.get_collision_profile_name()))
    return found, report


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    flags = u.SystemLibrary.get_command_line().lower().split()
    assert MODE in ("apply", "verify") and "-run=pythonscript" in flags
    if APPLY:
        assert "-allowcommandletrendering" in flags and "-nullrhi" not in flags
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == d.ROOT
    maps = stock()
    found, report = actors()
    mat = material(maps)
    saves = []
    for a in found.values():
        c = a.static_mesh_component
        if c.get_material(0) != mat:
            assert APPLY and package(c.get_material(0)) == d.PARENT
            a.modify()
            c.modify()
            c.set_material(0, mat)
            saves.append(a.get_package())
        assert c.get_material(0) == mat and package(c.get_material(1)) == d.ASPHALT
    if saves:
        assert u.EditorLoadingAndSavingUtils.save_packages(saves, False)
    paths = [d.PARENT, d.ASPHALT, d.MATERIAL, *d.MAPS, *(a["package"] for a in report.values())]
    record = dict(actors=report, packages={path: d.digest(path) for path in paths})
    assert record["packages"][d.PARENT] == d.SOURCE_SHA
    assert all(d.digest(row[0]) == row[4] for row in d.ROADS.values())
    d.OUT.mkdir(exist_ok=True, parents=True)
    if not APPLY and (d.OUT / "apply.json").exists():
        assert record == json.loads((d.OUT / "apply.json").read_bytes())
    out = d.OUT / (MODE + ".json")
    assert out.resolve() == out and (not out.exists() or out.stat().st_nlink == 1)
    out.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    u.log(f"R16 deck {MODE} checked {len(report)} road components, wrote {len(saves)} actors")


if __name__ == "__main__":
    main()
