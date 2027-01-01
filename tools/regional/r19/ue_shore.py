"""Install the pond reach in the R19 copy only, after soft and shore.py."""
import math
import struct
from hashlib import sha256

if __package__:
    from .ue_edges import STUDY, canonical, read
else:
    from ue_edges import STUDY, canonical, read

BANK = STUDY.parent / "bank"
POOL = "/Game/World/Regional/Corridors/SM_R18_Canal_Pool_C320"
PARENT = "/Game/R19Pilot/M_R19_Shore"
INSTANCE = "/Game/R19Pilot/MI_R19_Shore_C320"
GROUND = "/Game/RegionalGround/MI_Ground_C320"
SOURCE_SHA = "e5c64a9321f1b66da7e8fe1de0f467706c45c635856d312a57032ecc7e1e8b9c"

# The existing C320 grass and its small-scale relief continue to the pool.
# UV1 controls the damp band. The other two scales break up its upper edge.
CODE = """
float2 p = Place.xy * .01;
float broad = Texture2DSample(Field,FieldSampler,p / 6.83).b * 2. - 1.;
float fine = Texture2DSample(Field,FieldSampler,p / 1.83).b * 2. - 1.;
float fromWater = Profile.x;
float border = Profile.y + .26 * broad + .14 * fine;
float turf = smoothstep(-.15,.17,fromWater - border);
float damp = 1. - smoothstep(-.04,.25,fromWater + .07 * fine);
float3 dirt = float3(.175,.119,.072) * (1. + .35 * broad + .50 * fine);
return lerp(dirt * (1. - .46 * damp), Land, turf);
"""


def targets():
    return [POOL]


def blend_ends(u, mat):
    """Use the R18 soil material's UV0 color, roughness and tangent normal."""
    from ue_detail import props, M, MP

    def node(kind, x, y, **options):
        return props(M.create_material_expression(mat, getattr(u, "MaterialExpression"+kind), x, y),
                     **options)

    def link(src, dst, pin="", output=""):
        assert M.connect_material_expressions(src, output, dst, pin), (output, pin)

    color = node("TextureSample", -520, 2590,
                 texture=u.load_asset("/Game/MarketSquare/StreetLife/T_MS_Soil_C"))
    normal = node("TextureSample", -520, 2980,
                  texture=u.load_asset("/Game/MarketSquare/Detail/T_MS_Soil_N"),
                  sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    # UE 5.9's Transform defaults to tangent -> world. This pilot ground
    # parent has tangent_space_normal disabled.
    world = node("Transform", -130, 2980)
    link(normal, world, output="RGB")
    fade = node("Custom", 0, 2370, code="return smoothstep(0., 1., JoinUV.x);",
                output_type=u.CustomMaterialOutputType.CMOT_FLOAT1,
                inputs=[props(u.CustomInput(), input_name="JoinUV")])
    link(node("TextureCoordinate", -520, 2370, coordinate_index=2), fade, "JoinUV")
    for i, (prop, src, out) in enumerate(((MP.MP_BASE_COLOR, color, "RGB"),
                                         (MP.MP_ROUGHNESS, color, "A"), (MP.MP_NORMAL, world, ""))):
        mix = node("LinearInterpolate", 920, 2300+300*i)
        link(src, mix, "A", out)
        link(M.get_material_property_input_node(mat, prop), mix, "B")
        link(fade, mix, "Alpha")
        assert M.connect_material_property(mix, "", prop)


def shore_material(u):
    import ue_margins as m
    from ue_detail import props, E, M, MP

    assert u.load_asset(GROUND).get_editor_property("parent") == u.load_asset(m.d.PARENT)
    mat = u.load_asset(PARENT) if E.does_asset_exist(PARENT) else E.duplicate_asset(m.d.PARENT, PARENT)
    base = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    existing_join = isinstance(base, u.MaterialExpressionLinearInterpolate)
    if existing_join:
        _, base, _ = M.get_inputs_for_material_expression(mat, base)
        assert base.get_editor_property("description") == "R19Shore"
    if base.get_editor_property("description") == "R19Shore":
        expr = base
    else:
        assert base.get_editor_property("code").replace("\r\n", "\n") == m.SOFT
        _, _, pos, field, _ = M.get_inputs_for_material_expression(mat, base)
        uv = props(M.create_material_expression(mat, u.MaterialExpressionTextureCoordinate, 50, 1220),
                   coordinate_index=1)
        pins = dict(Land=base, Place=pos, Field=field, Profile=uv)
        expr = props(M.create_material_expression(mat, u.MaterialExpressionCustom, 440, 850),
                     description="R19Shore", output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                     inputs=[props(u.CustomInput(), input_name=k) for k in pins])
        for name, node in pins.items():
            assert M.connect_material_expressions(node, "", expr, name)
        assert M.connect_material_property(expr, "", MP.MP_BASE_COLOR)
    expr.set_editor_property("code", CODE)
    if not existing_join:
        blend_ends(u, mat)
    errors = M.recompile_material(mat)
    assert not errors, errors
    assert E.save_loaded_asset(mat, False)
    mi = u.load_asset(INSTANCE) if E.does_asset_exist(INSTANCE) else E.duplicate_asset(GROUND, INSTANCE)
    assert mi.get_editor_property("parent") in (u.load_asset(m.d.PARENT), mat)
    M.set_material_instance_parent(mi, mat)
    M.update_material_instance(mi)
    assert mi.get_editor_property("parent") == mat and E.save_loaded_asset(mi, False)
    return mi


def transfer(rows, source_soil, selected, replacement):
    soil = {i: tuple(x[:9]) for i, *x in struct.iter_unpack("<I18f", source_soil)}
    removed = {i for i, in struct.iter_unpack("<I", selected)}
    assert len(removed) == 1024 and removed <= soil.keys()
    for i in removed:
        slot, tri = rows[i]
        assert slot == 1 and tuple(t for p in tri for t in p[:3]) == soil[i]
    points = list(struct.iter_unpack("<12f", replacement))
    assert len(points) == 5120 * 3 and all(math.isfinite(v) for p in points for v in p)
    new = [(3, tuple(points[i:i+3])) for i in range(0, len(points), 3)]
    return removed, new


def match_uv(rows, removed, new):
    """Match the UVs of the incident face on either side of each R18 crest."""
    ends = {p[:3] for _, tri in new for p in tri if p[7] == 0}
    assert len(ends) == 12
    joins = {}
    for i, (slot, tri) in enumerate(rows):
        if slot == 1 and i not in removed:
            shared = [p for p in tri if p[:3] in ends]
            if len(shared) == 2:
                front = min(p[2] for p in tri) < 1514
                for p in shared:
                    joins[p[:3], front] = p[3:5]
    assert len(joins) == 16
    for i, (slot, tri) in enumerate(new):
        front = min(p[2] for p in tri) < 1514
        new[i] = slot, tuple(p[:3] + joins[p[:3], front] + p[5:] if p[7] == 0 else p for p in tri)


def apply():
    import unreal as u
    from pathlib import Path
    from ue_corridors import source, pkg

    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Shore requires the isolated rendering commandlet")
    for package in (POOL, PARENT, INSTANCE):
        file = STUDY / "Content" / (package[6:] + ".uasset")
        assert file.resolve() == file and (not file.exists() or file.stat().st_nlink == 1)
        if package == POOL:
            assert sha256(file.read_bytes()).hexdigest() == SOURCE_SHA, "Restore the original R18 pool first"
    sm = u.load_asset(POOL)
    assert pkg(sm) == POOL and sm.get_num_lods() == 1
    slots = list(sm.get_editor_property("static_materials"))
    mats = [pkg(s.material_interface) for s in slots]
    assert mats == ["/Game/World/Regional/Corridors/M_R18_Canal",
                    "/Game/MarketSquare/StreetLife/M_MS_Soil", "/Game/MarketSquare/Square/MI_Market_leaf"]
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    build = editor.get_lod_build_settings(sm, 0)
    assert not build.get_editor_property("recompute_normals")
    dm = source(sm)
    rows = list(read(dm))
    removed, new = transfer(rows, (BANK/"soil.bin").read_bytes(), (BANK/"shore.ids").read_bytes(),
                            (BANK/"shore.bin").read_bytes())
    match_uv(rows, removed, new)
    expected = [row for i, row in enumerate(rows) if i not in removed] + new
    slot = u.StaticMaterial()
    slot.set_editor_property("material_interface", shore_material(u))
    slot.set_editor_property("material_slot_name", u.Name("S3_R19Shore"))
    sm.set_editor_property("static_materials", slots + [slot])
    buf = u.GeometryScriptSimpleMeshBuffers()
    points = [p for _, tri in new for p in tri]
    buf.vertices = [u.Vector(*p[:3]) for p in points]
    buf.uv0 = [u.Vector2D(*p[3:5]) for p in points]
    buf.uv1 = [u.Vector2D(*p[5:7]) for p in points]
    buf.uv2 = [u.Vector2D(*p[7:9]) for p in points]
    buf.normals = [u.Vector(*p[9:]) for p in points]
    buf.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, len(points), 3)]
    dm.delete_triangles_from_mesh(u.GeometryScript_List.convert_array_to_index_list(sorted(removed)))
    dm.compact_mesh()
    dm.append_buffers_to_mesh(buf, 3, False)
    opt = u.GeometryScriptCopyMeshToAssetOptions()
    opt.enable_recompute_normals = False
    opt.enable_recompute_tangents = True
    opt.enable_remove_degenerates = build.get_editor_property("remove_degenerates")
    opt.emit_transaction = opt.replace_materials = False
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dm, sm, opt, u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    editor.set_lod_build_settings(sm, 0, build)
    assert [pkg(s.material_interface) for s in sm.get_editor_property("static_materials")] == mats + [INSTANCE]
    assert sm.get_num_triangles(0) == len(expected)
    actual = canonical(read(source(sm)))
    delta = canonical(expected) - actual
    assert not delta, (len(delta), next(iter(delta)))
    assert u.EditorAssetLibrary.save_loaded_asset(sm, False)
    u.log(f"R19 shore verified {len(expected)} triangles including water and plants")
