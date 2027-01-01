"""R19B/F study. Run prepare() offline, then apply(u) and edges(u) after glass.

Original, estimated surface detail. Source colors from the existing Germania,
Elm and R12 palettes. Keep the relief master, board normals and UE geometry.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

if __package__:
    from . import walls, ue_walls as base
else:
    import walls
    import ue_walls as base

ROOT = walls.ROOT
OUT = ROOT / "Saved/R19/fronts"
DEST = "/Game/R19Pilot/Fronts"
PALETTE = "/Game/R12/M_Palette_f89342a41022"
NAMES = (*walls.SOFT, "Paint_N", "Lap_C")


def filename(name):
    return OUT / ("T_R19_" + name + ".png")


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def manifest():
    return dict(sources={k: digest(walls.source(k)) for k in (*walls.WOOD, "siding_N")},
                textures={k: digest(filename(k)) for k in NAMES})


def prepare():
    sys.path.append(str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    import numpy as np
    from PIL import Image

    assert OUT.resolve() == OUT
    OUT.mkdir(exist_ok=True, parents=True)
    shared = runpy.run_path(str(ROOT / "tools/phase3l/surfaces.py"))

    def write(name, tile):
        path = filename(name)
        assert path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1)
        assert np.isfinite(tile).all() and tile.min() >= 0 and tile.max() <= 1
        encoded = np.rint(tile * 255).astype("uint8")
        Image.fromarray(encoded).save(path)
        return encoded.astype("f") / 255

    def linear(color):
        return ((color + .055) / 1.055) ** 2.4

    def field(key, value, alpha):
        srgb = 1.055 * value ** (1 / 2.4) - .055
        tile = write(key, np.dstack((srgb, srgb, srgb, alpha)))
        factor = 2 * linear(tile[:, :, 0])
        assert abs(factor.mean() - 1) < .001 and .025 < factor.std() < .18
        assert abs(tile[:, :, 3].mean() - .5) < .005
        return factor

    # Reproduce the two reviewed soft gains, sharing the same relief.
    color, normal = walls.paint(np, shared)
    write("Paint_N", normal)
    for key, gain in walls.SOFT.items():
        field(key, .5 + gain * (linear(color[:, :, 0]) - .5), color[:, :, 3])

    # All six originals have the same grain coordinates. Collapse their
    # relative luminance into one neutral map. Keep a linear tint per house.
    shades, signals = {}, []
    for key in walls.WOOD:
        with Image.open(walls.source(key)) as im:
            rgb = linear(np.asarray(im, dtype="f") / 255)
        assert rgb.shape == (512, 512, 3)
        mean = rgb.mean((0, 1), dtype=float)
        shades[key] = mean.tolist()
        signals.append(rgb[:, :, 1] / mean[1])
    brush, dry = walls.siding(np, shared)
    # Broaden the overlap shadow just under each 160 mm lip, with a
    # narrow sunward edge above. Warp only the brush, never the groove.
    phase = (np.arange(512)[:, None] * 12 / 512) % 1
    shadow = np.exp(-phase * 12)
    ridge = np.exp((phase - 1) * 24)
    lap = np.mean(signals, axis=0) * (1 + 1.65 * brush - .21 * shadow + .048 * ridge)
    factor = field("Lap_C", .5 * lap / lap.mean(), dry)
    rows = np.ceil(np.arange(12) * 512 / 12).astype(int)
    assert np.all(factor[rows].mean(1) < factor[rows - 1].mean(1) - .25)
    assert all(max(value) * factor.max() < 1.13 for value in shades.values())
    report = dict(manifest(), shades=shades)
    (OUT / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def targets():
    return [*base.targets(), PALETTE]


def guard(u, paths):
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not (__debug__ and project == base.STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("R19 isolated rendering commandlet only")
    for path in paths:
        file = project / "Content" / (path[6:] + ".uasset")
        assert file.resolve() == file and file.stat().st_nlink == 1, path
    dest = project / "Content" / DEST[6:]
    assert dest.resolve() == dest and OUT.resolve() == OUT


def props(obj, **settings):
    for key, value in settings.items():
        obj.set_editor_property(key, value)
    return obj


def texture(u, key, sig):
    src = filename(key)
    path = DEST + "/" + src.stem
    e = u.EditorAssetLibrary
    assert src.resolve() == src and not e.does_asset_exist(path)
    task = props(u.AssetImportTask(), filename=str(src), destination_path=DEST,
                 automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex, u.Texture2D) and base.package(tex) == path
    normal = key == "Paint_N"
    tc = u.TextureCompressionSettings
    props(tex, compression_settings=tc.TC_NORMALMAP if normal else tc.TC_BC7,
          srgb=not normal, compression_no_alpha=False, flip_green_channel=False,
          virtual_texture_streaming=False, never_stream=False,
          address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP)
    e.set_metadata_tag(tex, "R19Fronts", sig)
    assert e.save_loaded_asset(tex, False)
    return tex


def apply(u):
    guard(u, base.targets())
    report = json.loads((OUT / "manifest.json").read_bytes())
    assert report == dict(manifest(), shades=report["shades"])
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    parent, grooves = u.load_asset(base.FINISH), u.load_asset(base.GROOVES)
    assert base.package(parent) == base.FINISH and base.package(grooves) == base.GROOVES
    mats = {}
    for path in base.targets():
        mi = u.load_asset(path)
        key = base.SIDING.get(path)
        assert isinstance(mi, u.MaterialInstanceConstant) and base.package(mi) == path
        assert base.package(mi.get_editor_property("parent")) == (base.WOOD if key else base.FLAT)
        rough = m.get_material_instance_scalar_parameter_value(mi, "Rough")
        assert abs(rough - (.84 if key else .87)) < .0001
        if key:
            image = ("/Game/Elm/" if key == "sage" else "/Game/Germania/") + key
            assert base.package(m.get_material_instance_texture_parameter_value(mi, "Image")) == image
            assert m.get_material_instance_texture_parameter_value(mi, "Normal") == grooves
            tint = u.LinearColor(*report["shades"][key], 1)
            name = "Lap_C"
        else:
            assert abs(m.get_material_instance_scalar_parameter_value(mi, "Metal")) < .0001
            tint = m.get_material_instance_vector_parameter_value(mi, "Color")
            name = "SoftCream_C" if path == base.PAINT[0] else "SoftTint_C"
        assert min(tint.r, tint.g, tint.b) > 0
        mats[path] = mi, name, tint, rough

    maps = {k: texture(u, k, h) for k, h in report["textures"].items()}
    u.SystemLibrary.execute_console_command(parent, "Editor.AsyncTextureCompilationFinishAll")
    for k, t in maps.items():
        assert t.blueprint_get_size_x() == t.blueprint_get_size_y() == (512 if k == "Lap_C" else 1024)
    report["instances"] = {}
    for path, (mi, name, tint, rough) in mats.items():
        normal = grooves if name == "Lap_C" else maps["Paint_N"]
        m.clear_all_material_instance_parameters(mi)
        m.set_material_instance_parent(mi, parent)
        assert m.set_material_instance_vector_parameter_value(mi, "Tint", tint)
        assert m.set_material_instance_scalar_parameter_value(mi, "Rough", rough)
        assert m.set_material_instance_texture_parameter_value(mi, "Field", maps[name])
        assert m.set_material_instance_texture_parameter_value(mi, "Relief", normal)
        m.update_material_instance(mi)
        assert mi.get_editor_property("parent") == parent
        assert m.get_material_instance_vector_parameter_value(mi, "Tint") == tint
        assert abs(m.get_material_instance_scalar_parameter_value(mi, "Rough") - rough) < .0001
        assert m.get_material_instance_texture_parameter_value(mi, "Field") == maps[name]
        assert m.get_material_instance_texture_parameter_value(mi, "Relief") == normal
        assert e.save_loaded_asset(mi, False)
        report["instances"][path] = dict(tint=[tint.r, tint.g, tint.b], rough=rough,
                                          field=base.package(maps[name]), relief=base.package(normal))
    (OUT / "apply.json").write_text(json.dumps(report, indent=2) + "\n")
    u.log(f"R19 fronts {len(mats)} instances, {len(maps)} maps")
    return report


# R12 urban/streetside and automatic/generate_entry use cast for the landing
# and step_edge for its projecting 53 x 46 mm nosing. On the inspected Lee
# boxes UV0.v goes back-to-front on tops, top-to-bottom on vertical faces.
# Keep the palette's original UV1/2 connections to the R16/R19 glass graph.
PORCH = """
float4 oldFinish = float4(Paint.rgb, Finish);
bool castStone = all(abs(oldFinish - float4(.571125,.520996,.439657,.65)) < .0004);
bool nose = all(abs(oldFinish - float4(.313989,.201556,.147027,.65)) < .0004);
bool joinery = all(abs(oldFinish - float4(.896269,.863157,.775822,.65)) < .0004);
float3 P = Place.xyz / 160.;
float3 px = ddx(P), py = ddy(P);
[branch] if (!(castStone || nose || joinery)) return oldFinish;
// One world-scale sample per affected pixel. Vertical faces project onto
// their dominant plane. Keep the phase independent of the box UV seams.
float2 q = abs(Face.z) > .7 ? P.xy : float2(abs(Face.x) > abs(Face.y) ? P.y : P.x, P.z);
float lod = max(0., .5 * log2(max(1.e-8, max(dot(px,px),dot(py,py))) * 1048576.));
float4 grain = Texture2DSampleLevel(Field, FieldSampler, q, lod);
float tone = clamp(2. * grain.r - 1., -.19, .18);
float dry = grain.a - .5;
if (joinery) return float4(Paint.rgb * (1. + .48 * tone), Finish + dry);
float upward = saturate(Face.z);
float v = saturate(Panel.y);
if (nose) {
    // About 7 mm of rubbed aggregate over the upper outside arris.
    float edge = lerp(1. - smoothstep(.01,.18,v), smoothstep(.85,.99,v), upward);
    float ends = smoothstep(.0,.04,min(Panel.x,1.-Panel.x));
    float polished = edge * (.6 + .4 * ends) * saturate(1. + 2.*tone);
    return float4(Paint.rgb * (1. + 1.9*tone + .24*polished), .76 + dry - .17*polished);
}
// Cast also covers paths with metric UVs. Use only world-space grain.
return float4(Paint.rgb * (1. + 1.85*tone), min(.97,.83 + 1.55*dry));
"""


def edges(u):
    """Follow the glass stage. Do not modify the R16 emissive graph or the mesh."""
    guard(u, [PALETTE])
    m, prop, e = u.MaterialEditingLibrary, u.MaterialProperty, u.EditorAssetLibrary
    mat = u.load_asset(PALETTE)
    assert isinstance(mat, u.Material) and base.package(mat) == PALETTE
    tex = u.load_asset(DEST + "/" + filename("SoftCream_C").stem)
    assert e.get_metadata_tag(tex, "R19Fronts") == digest(filename("SoftCream_C"))
    source = m.get_material_property_input_node
    pigment, rough, glass = [source(mat, p) for p in
                             (prop.MP_BASE_COLOR, prop.MP_ROUGHNESS, prop.MP_EMISSIVE_COLOR)]
    assert isinstance(pigment, u.MaterialExpressionAppendVector)
    assert isinstance(rough, u.MaterialExpressionComponentMask)
    assert isinstance(glass, u.MaterialExpressionCustom)
    glass_code = glass.get_editor_property("code")

    def node(kind, x, y, **options):
        cls = getattr(u, "MaterialExpression" + kind)
        return props(m.create_material_expression(mat, cls, x, y), **options)

    pins = dict(Paint=pigment, Finish=rough,
                Face=node("PixelNormalWS", -1160, -1040),
                Place=node("WorldPosition", -1160, -890),
                Panel=node("TextureCoordinate", -1160, -740, coordinate_index=0),
                Field=node("TextureObject", -1160, -590, texture=tex,
                           sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR))
    expr = node("Custom", -670, -900, code=PORCH, description="R19Fronts",
                output_type=u.CustomMaterialOutputType.CMOT_FLOAT4,
                inputs=[props(u.CustomInput(), input_name=k) for k in pins])
    for key, value in pins.items():
        assert m.connect_material_expressions(value, "", expr, key), key
    for rgb, p in ((True, prop.MP_BASE_COLOR), (False, prop.MP_ROUGHNESS)):
        mask = node("ComponentMask", -240, -870 if rgb else -650,
                    r=rgb, g=rgb, b=rgb, a=not rgb)
        assert m.connect_material_expressions(expr, "", mask, "")
        assert m.connect_material_property(mask, "", p)
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert source(mat, prop.MP_EMISSIVE_COLOR) == glass and glass.get_editor_property("code") == glass_code
    for p in (prop.MP_BASE_COLOR, prop.MP_ROUGHNESS):
        assert list(m.get_inputs_for_material_expression(mat, source(mat, p))) == [expr]
    version = sha256(PORCH.encode()).hexdigest()
    e.set_metadata_tag(mat, "R19Fronts", version)
    assert e.save_loaded_asset(mat, False)
    u.log("R19 fronts updated cast, step_edge and warm_white on " + PALETTE)
    return version


SIDING_PARENT = DEST + "/M_R19_Siding_ISM"


def instanced(u):
    """Run after apply. Germania also draws the fixed siding on instanced meshes."""
    guard(u, base.SIDING)
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    source = u.load_asset(base.FINISH)
    flag = "used_with_instanced_static_meshes"
    original = source.get_editor_property(flag)
    lap = u.load_asset(DEST + "/" + filename("Lap_C").stem)
    grooves = u.load_asset(base.GROOVES)
    assert lap and grooves

    def parameters(mi):
        assert m.get_material_instance_texture_parameter_value(mi, "Field") == lap
        assert m.get_material_instance_texture_parameter_value(mi, "Relief") == grooves
        return (m.get_material_instance_vector_parameter_value(mi, "Tint"),
                m.get_material_instance_scalar_parameter_value(mi, "Rough"))

    instances = {}
    for path in base.SIDING:
        mi = u.load_asset(path)
        assert base.package(mi) == path and mi.get_editor_property("parent") == source
        instances[path] = mi, parameters(mi)
    assert len(instances) == 6 and not e.does_asset_exist(SIDING_PARENT)
    parent = e.duplicate_asset(base.FINISH, SIDING_PARENT)
    assert isinstance(parent, u.Material) and base.package(parent) == SIDING_PARENT
    parent.set_editor_property(flag, True)
    errors = m.recompile_material(parent)
    assert not errors, errors
    assert parent.get_editor_property(flag) and e.save_loaded_asset(parent, False)
    for path, (mi, expected) in instances.items():
        m.set_material_instance_parent(mi, parent)
        m.update_material_instance(mi)
        assert mi.get_editor_property("parent") == parent and parameters(mi) == expected, path
        assert e.save_loaded_asset(mi, False), path
    assert source.get_editor_property(flag) == original
    u.log("R19 fronts instancing enabled on six siding finishes via " + SIDING_PARENT)
    return SIDING_PARENT


if __name__ == "__main__":
    print(prepare()["textures"])
