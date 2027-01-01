"""Regional R19 dry masonry. Only apply to a fresh copy of the installed city.

Preserve the two linear Regional02 brick fields and their 1.68 x 1.40 m UVs.
Share a single additional BC7 sample (slopes, color gain and roughness).
Paint and trim reuse the installed R19 mineral fields. Finish estimates only.
"""
import json
import runpy
import sys
from pathlib import Path

if __package__:
    from . import fronts as f
else:
    import fronts as f

ROOT = f.ROOT
OUT = ROOT / "Saved/R19/region_walls"
DEST = "/Game/R19Pilot/RegionWalls"
MAP = DEST + "/T_R19_RunningBond"
PNG = OUT / "T_R19_RunningBond.png"
ART = ROOT / "Art/World/Regional/Textures"
GRAIN = ROOT / "tools/phase3l/surfaces.py"
SOURCE = "/Game/World/Regional/Source"
BASE = SOURCE + "/Materials/M_R02_"
BRICK = ("Clay", "Plum")
TRIM = ("Ivory", "Trim", "Stone", "Iron", "Teal")
PAINT = [f.base.CONTEXT + name for name in (
    "GeSteel_58cdff7d824d06e7", "SpCream_ca0db26109b2f791",
    "GeSage_f52e9bd7b4b50c51", "CrSoftGreen_8555e83b81b96fb1")]
FIELD = f.DEST + "/T_R19_SoftTint_C"
NORMAL = f.DEST + "/T_R19_Paint_N"
TAG = "R19Regional"


def targets():
    return [BASE + k for k in BRICK + TRIM] + PAINT


def manifest():
    sources = [ART / (k + ".png") for k in BRICK] + [GRAIN, Path(__file__).resolve()]
    return dict(sources={p.relative_to(ROOT).as_posix(): f.digest(p) for p in sources},
                detail=f.digest(PNG))


def prepare():
    sys.path.append(str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image

    assert OUT.resolve() == OUT
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (PNG, OUT / "manifest.json"):
        assert p.resolve() == p and (not p.exists() or p.stat().st_nlink == 1)
    s = runpy.run_path(str(GRAIN))
    rng = np.random.default_rng(19489)
    size = s["SIZE"]
    assert size == 1024
    # phase4b/procedural/blend.py writes the bond at pixel origins, y up.
    # Its one-sided mortar ramp extends into each brick by 9.55 and 8.75 mm.
    x = np.arange(size, dtype="f")[None, :] * 1680 / size
    y = np.arange(size, dtype="f")[::-1, None] * 1400 / size
    dx = (x + 105 * ((y // 70) % 2)) % 210
    dy = y % 70
    joint = 1 - np.minimum(np.minimum(dx * (22 / 210), dy * (8 / 70)), 1)
    for key in BRICK:
        with Image.open(ART / (key + ".png")) as im:
            rgb = np.asarray(im, dtype="f") / 255
        # Check registration against the actual packed artwork by green channel.
        assert rgb.shape == (size, size, 3)
        assert np.corrcoef(rgb[:, :, 1].ravel(), joint.ravel())[0, 1] > .95

    def grain(w, h=None, warp=0):
        return s["field"](rng, round(1680/w), round(1400/(h or w)),
                          s["U"], s["V"] + warp / 1400)

    sand = grain(4)
    clay = grain(32, 10, 2.2 * grain(25))
    grit = grain(10, 8, .8 * sand)
    burn = grain(83, 46, 5 * clay)
    # Slightly abraded edges over recessed, uneven bedding. Center the join
    # inside the existing mortar ramp, then round the shoulders across repeats.
    dist = np.minimum(abs((dx + 102) % 210 - 105), abs((dy + 32) % 70 - 35))
    cut = dist + .83 * grit + .53 * sand
    bed = 1 - s["ramp"]((cut - .45) / 6.1)
    rim = (1 - bed) * s["ramp"]((10 - cut) / 5)
    pit = s["ramp"]((grit + .44*sand + .23*clay - .71)*3.7)
    wear = rim * s["ramp"]((clay + .55*grit + .34)*1.4)
    tone = (.073*clay + .053*burn + .041*grit - .18*pit + .085*wear - .064*bed)
    dry = .049*clay + .041*burn + .075*pit + .081*bed - .068*wear
    # Zero-mean per substrate to preserve the original distant color.
    tone -= tone.mean()
    tone -= (joint-joint.mean()) * ((tone*joint).mean() / joint.var())
    dry -= dry.mean()
    height = -1.74*bed + .24*clay + .21*grit + .1*sand + .27*burn - .44*pit - .22*wear
    slopes = [(np.roll(height, 1, axis)-np.roll(height, -1, axis)) * size/(2*span)
              for axis, span in ((1, 1680), (0, 1400))]
    tile = np.dstack((*slopes, tone/.72, dry/.42))
    encoded = np.rint(np.clip(.5 + tile, 0, 1)*255).astype("uint8")
    Image.fromarray(encoded).save(PNG)
    report = manifest()
    (OUT / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


BRICK_SHADE = """
return float4(Stock.rgb * (1. + .72 * (Detail.b - .5)), Dry + .42 * (Sheen - .5));
"""
RELIEF = "return normalize(float3(Detail.rg - .5, 1.));"

# Blender gives depth faces (0,0) UVs, exported as (0,1) in Regional02.
# These include box ends as well as 190 mm returns. Keep the shade soft.
JOINERY = """
float3 p = Place.xyz / 160.;
float2 q = abs(Face.z) > .7 ? p.xy : float2(abs(Face.x) > abs(Face.y) ? p.y : p.x, p.z);
float4 t = Texture2DSample(Field,FieldSampler,q);
float d = clamp(2. * t.r - 1., -.20, .19);
float endFace = 1. - step(.0000001, abs(Panel.x) + abs(Panel.y - 1.));
float top = saturate(Face.z);
float scuff = top * saturate(.58 + 3.*d);
float shade = endFace * (1. - top) * (.064 - .18*d);
return float4(Stock.rgb * (1. + GAIN * d - shade + .047*scuff),
              clamp(Dry + 1.33*(t.a-.5) - .05*scuff, .55, .98));
"""


def shader(key):
    return BRICK_SHADE if key in BRICK else JOINERY.replace("GAIN", "1.67" if key == "Stone" else ".86")


def texture(u, digest, create):
    e = u.EditorAssetLibrary
    options = dict(compression_settings=u.TextureCompressionSettings.TC_BC7, srgb=False,
                   compression_no_alpha=False, flip_green_channel=False, never_stream=False,
                   virtual_texture_streaming=False, address_x=u.TextureAddress.TA_WRAP,
                   address_y=u.TextureAddress.TA_WRAP, mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    if create:
        assert not e.does_asset_exist(MAP) and PNG.resolve() == PNG
        task = f.props(u.AssetImportTask(), filename=str(PNG), destination_path=DEST,
                       automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert f.base.package(tex) == MAP
        f.props(tex, **options)
        e.set_metadata_tag(tex, TAG, digest)
        assert e.save_loaded_asset(tex, False)
    tex = u.load_asset(MAP)
    assert f.base.package(tex) == MAP and e.get_metadata_tag(tex, TAG) == digest
    for k, v in options.items():
        assert tex.get_editor_property(k) == v
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
    return tex


def graph(u, key, detail, create):
    e, m, p = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
    mat = u.load_asset(BASE + key)
    assert isinstance(mat, u.Material) and f.base.package(mat) == BASE + key
    brick = key in BRICK
    color, rough, normal = p.MP_BASE_COLOR, p.MP_ROUGHNESS, p.MP_NORMAL

    def output(prop):
        return m.get_material_property_input_node(mat, prop)

    def node(kind, x, y, **opts):
        return f.props(m.create_material_expression(mat, getattr(u, "MaterialExpression"+kind), x, y), **opts)

    def custom(text, kind, pins, y):
        expr = node("Custom", -140, y, code=text, description=TAG, output_type=kind,
                    inputs=[f.props(u.CustomInput(), input_name=k) for k in pins])
        for pin, (src, channel) in pins.items():
            assert m.connect_material_expressions(src, channel, expr, pin), pin
        return expr

    if create:
        assert m.get_num_material_expressions(mat) == 2 and not output(normal)
        pins = dict(Stock=(output(color), "RGB" if brick else ""), Dry=(output(rough), ""))
        typ, sampler = u.CustomMaterialOutputType, u.MaterialSamplerType
        if brick:
            sample = node("TextureSample", -490, 420, texture=detail,
                          sampler_type=sampler.SAMPLERTYPE_LINEAR_COLOR)
            pins.update(Detail=(sample, "RGB"), Sheen=(sample, "A"))
            bump = custom(RELIEF, typ.CMOT_FLOAT3, dict(Detail=(sample, "RGB")), 450)
            assert m.connect_material_property(bump, "", normal)
        else:
            pins.update(Place=(node("WorldPosition", -540, 390), ""),
                        Face=(node("PixelNormalWS", -540, 570), ""),
                        Panel=(node("TextureCoordinate", -540, 740, coordinate_index=0), ""),
                        Field=(node("TextureObject", -540, 910, texture=u.load_asset(FIELD),
                                    sampler_type=sampler.SAMPLERTYPE_COLOR), ""))
        finish = custom(shader(key), typ.CMOT_FLOAT4, pins, 30)
        for prop, rgb in ((color, True), (rough, False)):
            mask = node("ComponentMask", 230, 0 if rgb else 170, r=rgb, g=rgb, b=rgb, a=not rgb)
            assert m.connect_material_expressions(finish, "", mask, "")
            assert m.connect_material_property(mask, "", prop)
        errors = m.recompile_material(mat)
        assert not errors, errors
        e.set_metadata_tag(mat, TAG, key)
        assert e.save_loaded_asset(mat, False)
    assert e.get_metadata_tag(mat, TAG) == key
    inputs = lambda expr: list(m.get_inputs_for_material_expression(mat, expr))
    expr, = inputs(output(color))
    assert inputs(output(rough)) == [expr]
    assert expr.get_editor_property("code").replace("\r\n", "\n") == shader(key)
    old, dry, *more = inputs(expr)
    assert abs(dry.get_editor_property("default_value") - .78) < .0001
    if brick:
        assert f.base.package(old.get_editor_property("texture")) == SOURCE + "/Textures/" + key
        assert more[0].get_editor_property("texture") == detail
        assert output(normal).get_editor_property("code") == RELIEF and inputs(output(normal)) == [more[0]]
        assert mat.get_editor_property("tangent_space_normal")
    else:
        assert isinstance(old, u.MaterialExpressionVectorParameter) and not output(normal)
        assert f.base.package(more[-1].get_editor_property("texture")) == FIELD


def painted(u, path, create):
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    mi = u.load_asset(path)
    assert isinstance(mi, u.MaterialInstanceConstant) and f.base.package(mi) == path
    rough = m.get_material_instance_scalar_parameter_value(mi, "Rough")
    assert abs(rough - .87) < .0001 and abs(m.get_material_instance_scalar_parameter_value(mi, "Metal")) < .0001
    field = f.DEST + "/T_R19_SoftCream_C" if path == PAINT[1] else FIELD
    if create:
        assert f.base.package(mi.get_editor_property("parent")) == f.base.FLAT
        tint = m.get_material_instance_vector_parameter_value(mi, "Color")
        assert min(tint.r, tint.g, tint.b) > 0
        m.clear_all_material_instance_parameters(mi)
        m.set_material_instance_parent(mi, u.load_asset(f.base.FINISH))
        assert m.set_material_instance_vector_parameter_value(mi, "Tint", tint)
        assert m.set_material_instance_scalar_parameter_value(mi, "Rough", rough)
        assert m.set_material_instance_texture_parameter_value(mi, "Field", u.load_asset(field))
        assert m.set_material_instance_texture_parameter_value(mi, "Relief", u.load_asset(NORMAL))
        m.update_material_instance(mi)
        assert m.get_material_instance_vector_parameter_value(mi, "Tint") == tint
        e.set_metadata_tag(mi, TAG, field)
        assert e.save_loaded_asset(mi, False)
    assert f.base.package(mi.get_editor_property("parent")) == f.base.FINISH
    assert e.get_metadata_tag(mi, TAG) == field
    for pin, tex in (("Field", field), ("Relief", NORMAL)):
        assert f.base.package(m.get_material_instance_texture_parameter_value(mi, pin)) == tex
    tint = m.get_material_instance_vector_parameter_value(mi, "Tint")
    return [tint.r, tint.g, tint.b]


def run(u, create):
    f.guard(u, targets())
    assert (f.base.STUDY / "Content" / DEST[6:]).resolve() == f.base.STUDY / "Content" / DEST[6:]
    report = manifest()
    assert report == json.loads((OUT / "manifest.json").read_bytes())
    detail = texture(u, report["detail"], create)
    for key in BRICK + TRIM:
        graph(u, key, detail, create)
    report["tints"] = {path: painted(u, path, create) for path in PAINT}
    receipt = OUT / "apply.json"
    if create:
        receipt.write_text(json.dumps(report, indent=2) + "\n")
    assert report == json.loads(receipt.read_bytes())
    u.log(f"R19 regional masonry and paint read back {len(targets())} packages")
    return report


def apply(u):
    return run(u, True)


def check(u):
    return run(u, False)


if __name__ == "__main__":
    print(prepare())
