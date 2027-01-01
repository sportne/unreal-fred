"""Sandbox only. R19 display cases on the 3L Caroline frontage, alley to 900.

The old glass serves upper windows and other districts too. Restrict the
backdrop to these ground-floor storefronts in the original local grid.
All stock, colors and lighting behind the modeled merchandise are invented.
"""
from hashlib import sha256
from pathlib import Path
import sys
from random import Random

if __package__:
    from .ue_glass import STUDY, r16
else:
    from ue_glass import STUDY, r16

DISPLAY = r16.DISPLAY
ORIGINAL = "851ee68d3b26885fa4b30563243c0f47fa5bd1c42f899e0e2ec69efade6e824c"
DEST = "/Game/R19Pilot/Shop"
SOURCE = STUDY.parent / "shop/T_R19_Showroom.png"
TEXTURE = DEST + "/" + SOURCE.stem
TAG = "R19Showroom"
SIZE = (2048, 256)  # One 64 x 8 m elevation in linear color, 32 pixels/m.


def prepare():
    """Paint bays, shelves and spotlit pottery behind the actual 3L cases."""
    sys.path.append(str(r16.ROOT / "Saved/regional-rollout/R9/sites/lib"))
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np

    rng = Random(1919)
    room = Image.new("RGB", SIZE, (21, 20, 18))
    pen = ImageDraw.Draw(room)
    spots = []
    # Lengths from the six 3L shells. At this scale a book spine spans
    # 1–3 pixels. Keep the palette subdued behind the real display pieces.
    pigments = [(112, 55, 32), (49, 71, 68), (77, 41, 26), (147, 119, 78),
                (40, 50, 55), (116, 97, 69), (176, 152, 107)]
    for station, length in [(0, 8.1), (8.1, 7.8), (15.9, 8.3), (24.2, 16),
                            (40.2, 8.1), (48.3, 13.5)]:
        n = round(length / 1.30)
        for j in range(n):
            x, end = [round(32 * (1 + station + k * length/n)) for k in (j, j+1)]
            mid = (x + end)//2
            pen.rectangle((x+1, 97, end-2, 200), rng.choice([(76, 57, 42), (43, 50, 49), (93, 74, 49)]))
            if j % 3 == 1:
                # Framed receding hills on a deep wall.
                pen.rectangle((x+5, 123, end-6, 145), (22, 17, 13))
                pen.rectangle((x+7, 125, end-8, 143), (155, 136, 95))
                pen.rectangle((x+9, 127, end-10, 141), (97, 107, 108))
                pen.polygon([(x+9, 139), (mid-4, 132), (mid+5, 137), (end-10, 130),
                             (end-10, 141), (x+9, 141)], (37, 51, 53))
                continue
            for y in (133, 151, 169, 187):
                pen.rectangle((x+2, y, end-2, y+2), (17, 13, 11))
                pen.line((x+1, y, end-2, y), (127, 93, 58))
                if rng.random() < .50:
                    a = x + rng.randint(3, 10)
                    for _ in range(rng.randint(4, 10)):
                        b = a + rng.randint(1, 3)
                        if b >= end-2:
                            break
                        pen.rectangle((a, y-rng.randint(7, 13), b, y-1), rng.choice(pigments))
                        a = b+1
                else:
                    a = mid + rng.randint(-7, 7)
                    c = rng.choice(pigments)
                    pen.rectangle((a-2, y-13, a+2, y-6), c)
                    pen.ellipse((a-5, y-10, a+5, y-1), c)
                    pen.line((a-3, y-7, a-3, y-4), (190, 155, 106))
            if j % 3 == 0:
                h = rng.randint(114, 125)
                pen.line((mid, 94, mid, h), (15, 12, 9))
                pen.polygon([(mid-2, h), (mid+2, h), (mid+7, h+6), (mid-7, h+6)], (93, 63, 31))
                pen.ellipse((mid-5, h+5, mid+5, h+7), (255, 230, 161))
                spots.append((mid, h+7))

    pixels = np.asarray(room.filter(ImageFilter.GaussianBlur(.68)), dtype="f")
    y, x = np.ogrid[:SIZE[1], :SIZE[0]]
    light = np.zeros(SIZE[::-1], dtype="f")
    for a, b in spots:
        light += 1 / (1 + ((x-a)/16)**2 + ((y-b)/22)**2)
    pixels *= (.49 + light[..., None] * np.array([1.19, 1., .74]))
    assert SOURCE.resolve() == SOURCE
    SOURCE.parent.mkdir(exist_ok=True)
    Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save(SOURCE)
    return sha256(SOURCE.read_bytes()).hexdigest()


# World-space projection onto one back wall across the case and recessed
# door. Smoothly bound lateral travel near grazing angles. Use the same
# opposing street and three tints as the original display material.
CASES = """
float2 alongShop = float2(.4515,.8922);
float2 inward = float2(-.8922,.4515);
float station = dot(P.xy, alongShop) - 44.55;
float recess = dot(P.xy, inward) - 9.63;
[branch] if (station >= 0. && station < 61.81 && recess > -.4 &&
             recess < 2.1 && P.z > .8 && P.z < 5.55) {
    float2 ray = -float2(dot(Eye.xy,alongShop),Eye.z);
    float2 wallUV = float2(station + 1., P.z) + (2.12 - recess) *
                    ray / max(.43, -dot(Eye.xy,inward));
    wallUV = clamp(wallUV, float2(.1,.15), float2(63.9,7.85));
    float3 room = Texture2DSampleLevel(Showroom, ShowroomSampler,
                    float2(wallUV.x / 64., 1. - wallUV.y / 8.), lod).rgb;
    float sun = smoothstep(.08,.56,Solar.z) * (1. - .45 * storm);
    float facade = clamp(image.r - .095, 0., .4);
    outside += lerp(skyHue,float3(.57,.51,.43),.28) * (.62 * sun * facade);
    outside *= .53 + 2.2*SkyTint.rgb;
    float3 wash = room * (.028 + .245*day + .84*lamp) * (.72 + 2.4*ShopTint.rgb);
    return outside * fresnel + wash * (.12 + .88*cosine);
}
"""


def shader():
    original = r16.glass("display")
    sample = next(row for row in original.splitlines(True) if row.startswith("float2 fabric ="))
    anchor = "float3 inside ="
    assert original.count(anchor) == 1
    return original.replace(sample, "").replace(anchor, CASES + sample + anchor)


def package(asset):
    return asset.get_path_name().split(".")[0]


def props(obj, **values):
    for key, value in values.items():
        obj.set_editor_property(key, value)
    return obj


def texture(u):
    e = u.EditorAssetLibrary
    path = STUDY / "Content" / (TEXTURE[6:] + ".uasset")
    assert SOURCE.resolve() == SOURCE and path.resolve() == path
    digest = sha256(SOURCE.read_bytes()).hexdigest()
    if path.exists():
        assert path.stat().st_nlink == 1
        tex = u.load_asset(TEXTURE)
    else:
        assert not e.does_asset_exist(TEXTURE)
        task = props(u.AssetImportTask(), filename=str(SOURCE), destination_path=DEST,
                     automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        assert isinstance(tex, u.Texture2D) and package(tex) == TEXTURE
        props(tex, srgb=False, compression_settings=u.TextureCompressionSettings.TC_BC7,
              compression_no_alpha=True, never_stream=False, virtual_texture_streaming=False,
              address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP)
        e.set_metadata_tag(tex, TAG, digest)
        assert e.save_loaded_asset(tex, False)
    assert package(tex) == TEXTURE and e.get_metadata_tag(tex, TAG) == digest
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == SIZE
    assert not tex.srgb and tex.compression_settings == u.TextureCompressionSettings.TC_BC7
    return tex


def apply(u, verify=False):
    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == STUDY and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Requires an isolated R19 rendering commandlet")
    path = project / "Content" / (DISPLAY[6:] + ".uasset")
    assert path.resolve() == path and path.stat().st_nlink == 1
    m, e = u.MaterialEditingLibrary, u.EditorAssetLibrary
    mat = u.load_asset(DISPLAY)
    assert isinstance(mat, u.Material) and package(mat) == DISPLAY
    prop = u.MaterialProperty.MP_EMISSIVE_COLOR

    def graph():
        expr = m.get_material_property_input_node(mat, prop)
        assert isinstance(expr, u.MaterialExpressionCustom)
        names = [str(a.get_editor_property("input_name")) for a in expr.get_editor_property("inputs")]
        pins = dict(zip(names, m.get_inputs_for_material_expression(mat, expr), strict=True))
        assert package(pins["Field"].get_editor_property("texture")) == r16.TEXTURE
        return expr, pins

    expr, pins = graph()
    if not verify:
        assert sha256(path.read_bytes()).hexdigest() == ORIGINAL
        assert expr.get_editor_property("code").replace("\r\n", "\n") == r16.glass("display")
        assert expr.get_editor_property("description") == "R16Lighting_display"
        tex = texture(u)
        pins["Showroom"] = props(m.create_material_expression(
            mat, u.MaterialExpressionTextureObject, -1520, 1470), texture=tex,
            sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        props(expr, code=shader(), description=TAG,
              inputs=[props(u.CustomInput(), input_name=k) for k in pins])
        for name, source in pins.items():
            assert m.connect_material_expressions(source, "", expr, name), name
        errors = m.recompile_material(mat)
        assert not errors, errors
        assert e.save_loaded_asset(mat, False)
    expr, pins = graph()
    assert expr.get_editor_property("description") == TAG
    assert expr.get_editor_property("code").replace("\r\n", "\n") == shader()
    tex = pins["Showroom"].get_editor_property("texture")
    assert package(tex) == TEXTURE and e.get_metadata_tag(tex, TAG) == sha256(SOURCE.read_bytes()).hexdigest()
    u.log("R19 Caroline cases " + DISPLAY)


if __name__ == "__main__":
    print(prepare())
