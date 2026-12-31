"""R16 river and ground. Run two fresh UE commandlets with FRED_R16_RIVER_MODE=apply, verify."""
import json
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import river as r

E, M, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
MODE = os.environ["FRED_R16_RIVER_MODE"]
APPLY = MODE == "apply"
LEVEL = "/Game/World/Regional/L_RegionalStream"
TAG = "R16River"
PINS = {"Shore": "0d1870d50ae9a3d92423b2f3120a11ee7f465dba9644d293437c3025306edbd6",
        "Ripples": "0c7c015cb042cceeaae2a4d88338e17a1d9106fbf4af5d3de049fcb02b7884ac"}

# Both materials use the exact same world projection. Clamp the bank term
# outside the atlas via the texture address mode and the baked black border.
BANK = """
float2 p = Place.xy * .01;
float2 axis = float2(dot(p,float2(.75,.66)),dot(p,float2(-.66,.75)));
float2 uv = (axis + float2(6144.,1280.)) / float2(12288.,3072.);
float3 reach = Texture2DSample(Shore, ShoreSampler, uv).rgb;
"""
CODE = {
    "Land": BANK + """
float n = Texture2DSample(Grain, GrainSampler, p / 38.).b - .5;
// Hard surfaces are nearly neutral. Ease the variation out over those pages.
float earth = saturate((max(Stock.r,Stock.g) - Stock.b) * 48.);
float wet = reach.r * (.75 + .48*n);
float3 mottled = Stock * (1. + n * earth * float3(.56,.43,.29));
return mottled * (1. - wet * float3(.22,.27,.23));
""",
    "Waves": """
float2 p = Place.xy * .01;
float2 downstream = float2(dot(p,float2(.68,.733)),dot(p,float2(-.733,.68)));
float2 crosswind = float2(dot(p,float2(.97,.243)),dot(p,float2(-.243,.97)));
float3 a = Texture2DSample(Grain,GrainSampler,(downstream - Clock * float2(.27,.032)) / 14.).rgb - .5;
float3 b = Texture2DSample(Grain,GrainSampler,(crosswind - Clock * float2(.16,-.048)) / 5.7).rgb - .5;
float2 da = a.r * float2(.68,.733) + a.g * float2(-.733,.68);
float2 db = b.r * float2(.97,.243) + b.g * float2(-.243,.97);
return normalize(float3(.36 * da + .23 * db,1.));
""",
    "Water": BANK + """
float rim = 1. - saturate(abs(dot(Waves,Eye)));
float reeds = saturate((reach.r * .51 + reach.g * .62) * (.84 + .42 * reach.b));
float3 body = lerp(float3(.034,.107,.117),float3(.099,.140,.091),reeds);
float3 sky = float3(.121,.218,.282);
float3 tone = lerp(body,sky,rim * rim * (.91 - .57*reeds));
return tone * (1. + .36*(reach.b-.5) + .69*Waves.x - .49*Waves.y);
""",
    # Match C3 SolarFill1 on backfaces. The top face receives no emission.
    "Fill": """
return float3(.0243,.07425,.108) * saturate(Solar.b * 1.3333) * (1. - Side);
""",
}


def package(obj):
    return obj.get_path_name().split(".")[0]


def file(path):
    assert path.startswith("/Game/")
    f = r.ROOT / "Content" / (path[6:] + ".uasset")
    assert f.resolve() == f and (not APPLY or not f.exists() or f.stat().st_nlink == 1)
    return f


def props(obj, **kw):
    for k, v in kw.items():
        obj.set_editor_property(k, v)
    return obj


def save(obj, tag):
    assert APPLY
    E.set_metadata_tag(obj, TAG, tag)
    assert E.save_loaded_asset(obj, False)


def texture(name):
    src = r.source(name)
    path = r.DEST + "/" + src.stem
    address = u.TextureAddress.TA_CLAMP if name == "Shore" else u.TextureAddress.TA_WRAP
    options = dict(address_x=address, address_y=address, srgb=False, compression_no_alpha=True,
                   compression_settings=u.TextureCompressionSettings.TC_BC7,
                   virtual_texture_streaming=False, never_stream=True,
                   mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    if file(path).exists():
        tex = u.load_asset(path)
    else:
        assert APPLY and not E.does_asset_exist(path)
        task = props(u.AssetImportTask(), filename=str(src), destination_path=r.DEST, automated=True,
                     replace_existing=False, save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert package(tex) == path
        save(props(tex, **options), PINS[name])
    assert isinstance(tex, u.Texture2D) and package(tex) == path
    assert E.get_metadata_tag(tex, TAG) == PINS[name]
    # Wait for platform data before checking the dimensions in a fresh process.
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    dims = (tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
    assert dims == r.SIZES[name], (path, dims)
    for k, v in options.items():
        assert tex.get_editor_property(k) == v, (name, k)
    return tex


def node(mat, kind, x, y, **kw):
    return props(M.create_material_expression(mat, getattr(u, "MaterialExpression"+kind), x, y), **kw)


def custom(mat, name, x, y, **inputs):
    expr = node(mat, "Custom", x, y, code=CODE[name], description=TAG+name,
                output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                inputs=[props(u.CustomInput(), input_name=k) for k in inputs])
    for k, v in inputs.items():
        assert M.connect_material_expressions(v, "", expr, k), k
    return expr


def build(mat, ground, textures, mpc):
    def tex(name, y):
        return node(mat, "TextureObject", -1540, y, texture=textures[name],
                    sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    place = node(mat, "WorldPosition", -1540, 980)
    grain, shore = tex("Ripples", 1200), tex("Shore", 1520)
    if ground:
        stock = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
        assert isinstance(stock, u.MaterialExpressionMultiply)
        base = custom(mat, "Land", -320, 820, Stock=stock, Place=place, Grain=grain, Shore=shore)
    else:
        props(mat, two_sided=True, tangent_space_normal=False)
        waves = custom(mat, "Waves", -980, 960, Place=place, Grain=grain, Clock=node(mat, "Time", -1540, 710))
        base = custom(mat, "Water", -470, 700, Place=place, Shore=shore,
                      Waves=waves, Eye=node(mat, "CameraVectorWS", -980, 520))
        fill = custom(mat, "Fill", -490, -130,
                      Solar=node(mat, "CollectionParameter", -1170, -210, collection=mpc, parameter_name="Solar"),
                      Side=node(mat, "TwoSidedSign", -1170, 90))
        assert M.connect_material_property(fill, "", MP.MP_EMISSIVE_COLOR)
        assert M.connect_material_property(waves, "", MP.MP_NORMAL)
        assert M.connect_material_property(node(mat, "Constant", -470, 330, r=.37), "", MP.MP_ROUGHNESS)
    assert M.connect_material_property(base, "", MP.MP_BASE_COLOR)


def material(ground, textures, mpc):
    path = r.GROUND if ground else r.WATER
    tag = r.OLD[r.GROUND] if ground else r.PUBLISHED
    mat = u.load_asset(path) if file(path).exists() else None
    if not mat:
        assert APPLY and not ground and not E.does_asset_exist(path)
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(path.split("/")[-1], r.DEST,
                                                                u.Material, u.MaterialFactoryNew())
    assert isinstance(mat, u.Material) and package(mat) == path
    previous = E.get_metadata_tag(mat, TAG)
    if not previous:
        assert APPLY and (r.digest(file(path)) == tag if ground else not file(path).exists())
        build(mat, ground, textures, mpc)
    else:
        assert previous == tag
    edited = not previous

    def pins(expr, name, keys):
        nonlocal edited
        assert expr.get_editor_property("description") == TAG+name
        if expr.get_editor_property("code").replace("\r\n", "\n") != CODE[name]:
            assert APPLY
            props(expr, code=CODE[name])
            edited = True
        items = expr.get_editor_property("inputs")
        result = dict(zip((str(i.get_editor_property("input_name")) for i in items),
                          M.get_inputs_for_material_expression(mat, expr), strict=True))
        assert result.keys() == set(keys.split()) and all(result.values())
        for k, t in (("Grain","Ripples"), ("Shore","Shore")):
            if k in result:
                assert result[k].get_editor_property("texture") == textures[t]
        return result

    base = M.get_material_property_input_node(mat, MP.MP_BASE_COLOR)
    rough = M.get_material_property_input_node(mat, MP.MP_ROUGHNESS)
    assert abs(rough.get_editor_property("r") - (.87 if ground else .37)) < .001
    assert mat.get_editor_property("blend_mode") == u.BlendMode.BLEND_OPAQUE
    if ground:
        land = pins(base, "Land", "Stock Place Grain Shore")
        assert isinstance(land["Stock"], u.MaterialExpressionMultiply)
        page, = [e for e in M.get_material_expressions(mat) if isinstance(e, u.MaterialExpressionTextureSampleParameter2D)]
        assert str(page.get_editor_property("parameter_name")) == "Page"
        assert page.get_editor_property("mip_value_mode") == u.TextureMipValueMode.TMVM_MIP_LEVEL
    else:
        assert mat.get_editor_property("two_sided") and not mat.get_editor_property("tangent_space_normal")
        water = pins(base, "Water", "Place Shore Waves Eye")
        normal = M.get_material_property_input_node(mat, MP.MP_NORMAL)
        assert water["Waves"] == normal
        waves = pins(normal, "Waves", "Place Grain Clock")
        assert waves["Place"] == water["Place"] and isinstance(waves["Clock"], u.MaterialExpressionTime)
        fill = pins(M.get_material_property_input_node(mat, MP.MP_EMISSIVE_COLOR), "Fill", "Solar Side")
        assert fill["Solar"].get_editor_property("collection") == mpc
        assert str(fill["Solar"].get_editor_property("parameter_name")) == "Solar"
        assert isinstance(fill["Side"], u.MaterialExpressionTwoSidedSign)
    if edited:
        errors = M.recompile_material(mat)
        assert not errors, errors
        save(mat, tag)
    return mat


def actors():
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    world = u.WorldPartitionBlueprintLibrary
    names = {f"SM_WP_C{k}_water_pass": k for k in r.IDS}
    desc = [d for d in world.get_actor_descs() if str(d.label).endswith("_water_pass")]
    assert len(desc) == len(names) and {str(d.label) for d in desc} == names.keys()
    world.load_actors([d.guid for d in desc])
    live = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
            if a.get_actor_label() in names]
    found = {a.get_actor_label(): a for a in live}
    assert len(live) == len(names) and found.keys() == names.keys()
    report = {}
    for d in desc:
        label = str(d.label)
        a = found[label]
        path = a.get_package().get_name()
        assert path.startswith("/Game/__ExternalActors__/World/Regional/L_RegionalStream/")
        assert path == str(d.actor_package) and file(path).is_file()
        c = a.static_mesh_component
        assert c.get_num_materials() == 1 and not a.get_actor_enable_collision()
        assert c.get_world_scale() == u.Vector(1, 1, 1)
        assert c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        assert package(c.static_mesh) == r.mesh(names[label])
        binding = package(c.get_material(0))
        assert binding == r.WATER or (APPLY and binding == r.SOURCE), (label, binding)
        report[label] = dict(package=path, mesh=package(c.static_mesh), guid=d.guid.export_text(),
                             spatial=bool(d.is_spatially_loaded), grid=str(a.get_editor_property("runtime_grid")),
                             origin=list(c.get_world_location().to_tuple()), actor=a.get_path_name())
    assert len({a["package"] for a in report.values()}) == len(names)
    return found, report


def main():
    flags = u.SystemLibrary.get_command_line().lower().split()
    assert __debug__ and MODE in ("apply", "verify")
    assert "-run=pythonscript" in flags
    if APPLY:
        assert "-allowcommandletrendering" in flags and "-nullrhi" not in flags
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == r.ROOT
    assert r.digest(file(r.SOURCE)) == r.OLD[r.SOURCE]
    assert {k:r.digest(r.source(k)) for k in r.SIZES} == PINS
    found, report = actors()
    textures = {k:texture(k) for k in r.SIZES}
    mpc = u.load_asset("/Game/MarketSquare/Sky/MPC_MS_Sky")
    assert isinstance(mpc, u.MaterialParameterCollection)
    water = material(False, textures, mpc)
    material(True, textures, mpc)
    save_packages = []
    for a in found.values():
        c = a.static_mesh_component
        if c.get_material(0) != water:
            assert APPLY and package(c.get_material(0)) == r.SOURCE
            a.modify()
            c.modify()
            c.set_material(0, water)
            save_packages.append(a.get_package())
        assert c.get_material(0) == water
    if save_packages:
        assert u.EditorLoadingAndSavingUtils.save_packages(save_packages, False)
    packages = [r.GROUND, r.WATER, r.SOURCE, *(package(t) for t in textures.values()),
                *(row["package"] for row in report.values())]
    hashes = {p:r.digest(file(p)) for p in packages}
    assert hashes[r.SOURCE] == r.OLD[r.SOURCE]
    record = dict(actors=report, packages=hashes, images=PINS)
    if not APPLY:
        assert record == json.loads((r.OUT / "apply.json").read_bytes())
    target = r.OUT / (MODE + ".json")
    assert target.resolve() == target and (not target.exists() or target.stat().st_nlink == 1)
    target.write_text(json.dumps(record, sort_keys=True, indent=2))
    u.log(f"R16 river {MODE} checked {len(report)} water actors and ground master")


if __name__ == "__main__":
    main()
