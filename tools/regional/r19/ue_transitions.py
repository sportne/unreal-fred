"""Add worn ground beside selected paths after the R19 soft treatment."""
from hashlib import sha256
from pathlib import Path

import transitions as t

TAG = "R19Shoulders"
FIRST = "2be67ec271459417a95ba6f828e07404a6021d99d5d48365e69a2bb0b4918f7b"
SOD = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Sod"
FINISH = "/Game/MarketSquare/Exteriors_3L1/M_3L_Finish"
SOD_PARENT = "/Game/R19Pilot/M_R19_UmwSod"
SOD_INSTANCE = "/Game/R19Pilot/MI_R19_UmwSod"
TILES = tuple("/Game/World/Regional/CityBlocks/SM_" + name for name in (
    "X95Y101_Surface00_a14178129f8d",
    "X94Y101_Surface00_f4fcafd0fdb3",
    "X94Y99_Surface00_e079c99ae885",
))

# Same fine relief samples as ue_detail. The mask controls where the
# estimated soil, crushed fines and lighter chips break through. Keep
# some of the local soil color even at the path. Paving stays separate.
CODE = f"""
float2 p = Place.xy * .01;
float2 uv = (p - float2{t.ORIGIN}) / float2{t.SPAN};
float3 verge = Texture2DSample(Margin, MarginSampler, uv).rgb;
float offset = abs(verge.r * 2. - 1.) * {t.RANGE};
float2 q = float2(dot(p, float2(.8,.6)), dot(p, float2(-.6,.8)));
float3 a = Texture2DSample(Field,FieldSampler,p / 4.096).rgb * 2. - 1.;
float b = Texture2DSample(Field,FieldSampler,q / 7.31 + float2(.31,.73)).b * 2. - 1.;
float wear = saturate(verge.b + .30 * b);
float width = (.095 + .265 * wear) * verge.g;
float distanceToEdge = offset + .086 * a.b + .028 * a.r;
float amount = 1. - smoothstep(width - .09, width + .145, distanceToEdge);
float chip = smoothstep(.41, .77, a.g + .16 * b);
float3 fines = float3(.129,.111,.087) * (1. + .28 * a.b - .10 * a.r);
float3 grit = lerp(fines, float3(.182,.164,.133), .26 * chip);
return lerp(Land.rgb, grit, amount * (.40 + .23 * verge.g) * saturate(2. * verge.g));
"""

# The R16 paths are above the HS lawn as well as the terrain. Only three
# 250 m cells get the duplicate sod. Taper inside the outer edges since
# blocks_pack assigns each intact triangle to its centroid's cell.
SOD_CODE = CODE.replace("return lerp", """
float2 south = min(p - float2(-1500,250), float2(-1000,500) - p);
float2 north = min(p - float2(-1500,-250), float2(-1250,0) - p);
amount *= smoothstep(10., 20., max(min(south.x,south.y), min(north.x,north.y)));
return lerp""")


def bind(d, mat, tex, campus=False):
    u, e, m, mp = d.u, d.E, d.M, d.MP
    code = SOD_CODE if campus else CODE
    version = sha256(code.encode()).hexdigest()
    base = m.get_material_property_input_node(mat, mp.MP_BASE_COLOR)
    if isinstance(base, u.MaterialExpressionCustom) and base.get_editor_property("description") == TAG:
        current = base.get_editor_property("code").replace("\r\n", "\n")
        assert e.get_metadata_tag(mat, TAG) == sha256(current.encode()).hexdigest()
        if current == code:
            return
        assert not campus and e.get_metadata_tag(mat, TAG) == FIRST
        expr = d.props(base, code=code)
    else:
        def node(kind, x, y, **props):
            return d.props(m.create_material_expression(mat, kind, x, y), **props)

        def sample(texture, y):
            return node(u.MaterialExpressionTextureObject, 60, y, texture=texture,
                        sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

        if campus:
            place = node(u.MaterialExpressionWorldPosition, 60, 640)
            field = sample(u.load_asset(d.TEXTURE), 890)
        else:
            import ue_margins as margins
            assert base.get_editor_property("description") == margins.TAG
            assert base.get_editor_property("code").replace("\r\n", "\n") == margins.SOFT
            _, _, place, field, _ = m.get_inputs_for_material_expression(mat, base)
            assert isinstance(place, u.MaterialExpressionWorldPosition)
            assert field.get_editor_property("texture").get_path_name().split(".")[0] == d.TEXTURE
        pins = dict(Land=base, Place=place, Field=field, Margin=sample(tex, 1170))
        expr = node(u.MaterialExpressionCustom, 480, 820, description=TAG, code=code,
                    output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                    inputs=[d.props(u.CustomInput(), input_name=k) for k in pins])
        for key, src in pins.items():
            assert m.connect_material_expressions(src, "", expr, key)
        assert m.connect_material_property(expr, "", mp.MP_BASE_COLOR)
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert m.get_material_property_input_node(mat, mp.MP_BASE_COLOR) == expr
    e.set_metadata_tag(mat, TAG, version)
    assert e.save_loaded_asset(mat, False)


def campus_sod(d, tex):
    u, e, m = d.u, d.E, d.M
    stock = u.load_asset(SOD)
    assert stock.get_editor_property("parent") == u.load_asset(FINISH)
    parent = (u.load_asset(SOD_PARENT) if e.does_asset_exist(SOD_PARENT)
              else e.duplicate_asset(FINISH, SOD_PARENT))
    assert parent.get_path_name().split(".")[0] == SOD_PARENT
    bind(d, parent, tex, campus=True)
    sod = (u.load_asset(SOD_INSTANCE) if e.does_asset_exist(SOD_INSTANCE)
           else e.duplicate_asset(SOD, SOD_INSTANCE))
    assert sod.get_path_name().split(".")[0] == SOD_INSTANCE
    if sod.get_editor_property("parent") != parent:
        assert sod.get_editor_property("parent") == stock.get_editor_property("parent")
        m.set_material_instance_parent(sod, parent)
        m.update_material_instance(sod)
        assert sod.get_editor_property("parent") == parent and e.save_loaded_asset(sod, False)
    for key in ("Field", "Relief"):
        source = m.get_material_instance_texture_parameter_value(stock, key)
        assert source and m.get_material_instance_texture_parameter_value(sod, key) == source
    for path in TILES:
        sm = u.load_asset(path)
        assert isinstance(sm, u.StaticMesh) and sm.get_path_name().split(".")[0] == path
        slots = [s.material_interface for s in sm.get_editor_property("static_materials")]
        index, = [i for i, value in enumerate(slots) if value in (stock, sod)]
        if slots[index] == stock:
            sm.set_material(index, sod)
            assert sm.get_material(index) == sod and e.save_loaded_asset(sm, False)
        u.log(f"R19 UMW sod {path} slot {index}")


def apply():
    import unreal as u
    import ue_margins as margins

    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not __debug__ or "-run=pythonscript" not in flags or project != t.OUT / "Study":
        raise RuntimeError("R19 study commandlet only")
    d = margins.d
    e = d.E
    texture = d.DEST + "/" + t.SOURCE.stem
    for package in (d.PARENT, texture, SOD_PARENT, SOD_INSTANCE, *TILES):
        path = project / "Content" / (package[6:] + ".uasset")
        assert path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1)
    mat = u.load_asset(d.PARENT)
    assert isinstance(mat, u.Material) and mat.get_path_name().split(".")[0] == d.PARENT
    assert e.get_metadata_tag(mat, margins.TAG) == sha256(margins.SOFT.encode()).hexdigest()
    assert t.SOURCE.resolve() == t.SOURCE
    digest = sha256(t.SOURCE.read_bytes()).hexdigest()
    settings = dict(compression_settings=u.TextureCompressionSettings.TC_BC7,
                    srgb=False, compression_no_alpha=True, flip_green_channel=False,
                    address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP,
                    virtual_texture_streaming=False, never_stream=True,
                    mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    if not e.does_asset_exist(texture):
        task = d.props(u.AssetImportTask(), filename=str(t.SOURCE), destination_path=d.DEST,
                       automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and tex.get_path_name().split(".")[0] == texture
        e.set_metadata_tag(d.props(tex, **settings), TAG, digest)
        assert e.save_loaded_asset(tex, False)
    tex = u.load_asset(texture)
    assert e.get_metadata_tag(tex, TAG) == digest
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (t.SIZE, t.SIZE)
    assert all(tex.get_editor_property(k) == v for k, v in settings.items())

    bind(d, mat, tex)
    campus_sod(d, tex)
    u.log("R19 shoulder mask " + digest)
    return mat
