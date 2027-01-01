"""Regional display cases. Original, illustrative shop interiors, January 2027.

region_shop.csv is a compact survey of project artwork in UE metres, outward
normals, sill centres and untrimmed opening sizes. 3L reflects Edge.box in
phase3l/caroline, william and george (primary cases only). A-G use the three
blocks/*buildings.DISPLAYS tables with their C1 panel IDs. Expansion records
are ground HousePane caps on primary shop/storefront walls from
expansion.fronts.Block.facade, including split wings, excluding service bays.
The id on generated rows is a sample ordinal. Recheck against the recipes
after geometry changes. This is neither a business list nor new GIS evidence.
"""

import csv
import json
import math
import re
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random

if __package__:
    from . import shop
else:
    import shop

ROOT, STUDY = shop.r16.ROOT, shop.STUDY
WORK = STUDY.parent / "region_shop"
DEST = shop.DEST
MASTER = DEST + "/M_R19_Display"
OLD = "/Game/MarketSquare/Exteriors_3L1/"
SWAPS = {OLD + "MI_3L_Retail" + k: DEST + "/MI_R19_" + k for k in ("Dark", "Glass", "Light")}
SIZES = {"Showroom": (2048, 1024), "Positions": (1024, 1024)}
TAG = "R19RegionDisplay"
props, package = shop.props, shop.package


def panes():
    with Path(__file__).with_suffix(".csv").open(encoding="utf8") as data:
        for row in list(csv.reader(data))[1:]:
            yield (*row[:4], *map(float, row[4:]))


def overrides():
    """Include all visual parts of batches containing a listed opening."""
    selected = set()
    owners = set()
    for block, owner, *_ in panes():
        if block == "3L":
            selected.add(OLD + "SM_3L_" + owner)
        else:
            owners.add("VGIN:" + owner)
    index = ROOT / "tools/phase4b/streaming/source/batches.json"
    batches = set()
    for name, row in json.loads(index.read_bytes())["rows"].items():
        match = owners.intersection(row.get("ids", ()))
        if match:
            batches.add(name)
            owners -= match
    assert not owners, owners
    region = ROOT / "Content/World/Regional"
    numbers = {name[-4:] for name in batches if name.startswith("SM_Regional02_")}
    # A-C use the consolidated CityBlocks parts. R17 substituted four
    # retained visual parts when installing landmarks and the elevators.
    files = list((region / "Landmarks").glob("SM_Retained_*.uasset"))
    files += list((region / "Elevators").glob("SM_Near_0197_*_Building*_Retained.uasset"))
    assert len(files) == 4
    for path in (region / "CityBlocks").glob("SM_*_Building*.uasset"):
        if path.stem.startswith(
            (
                "SM_Near_0197_df3d858f45b2ca74_Building00_",
                "SM_Near_0197_df3d858f45b2ca74_Building01_",
                "SM_Keep_C2_building_block_0_Building00_",
                "SM_Neighbors_0199_Building00_",
            )
        ):
            continue
        m = re.match(r"SM_(?:Near|Neighbors|Regional02)_(\d{4})_", path.stem)
        if (
            (m and m[1] in numbers)
            or path.stem.split("_Building")[0] in batches
            or re.match(r"SM_[ABC]_Base_", path.stem)
        ):
            files.append(path)
    for f in files:
        selected.add("/Game/" + f.relative_to(ROOT / "Content").with_suffix("").as_posix())
    return {name: SWAPS.copy() for name in sorted(selected)}


def source(key):
    return WORK / ("T_R19_" + key + ".png")


def positions():
    """One-third metre spatial buckets plus three records per pane, all lossless.
    Wrapped buckets can alias. Check exact position, plane, normal and height
    in shader and reject overflowing cells here. Row zero of each record is
    its world centre. Keep PNG alpha nonzero to avoid transparent pixel fill.
    """
    from PIL import Image

    pixels = Image.new("RGBA", SIZES["Positions"], (0, 0, 0, 1))
    buckets = defaultdict(set)
    themes = (
        ("books", "STORIES", "POETRY"),
        ("print", "PRINTS", "ARTS"),
        ("ware", "vases", "SPICE", "TEA", "OLIVE"),
        ("VINYL",),
    )
    for i, (block, owner, label, style, x, y, z, nx, ny, w, h) in enumerate(panes(), 1):
        assert i < 1024 and abs(math.hypot(nx, ny) - 1) < 0.0001
        case = block in ("ABC", "DE", "FG")
        offsets = (0.0, -0.57) if case else (0.0, 0.363) if block == "3L" else (0.0,)
        for step in range(-math.ceil(w * 100) - 1, math.ceil(w * 100) + 2):
            for d in offsets:
                a = x + step * 0.005 * ny + d * nx
                b = y - step * 0.005 * nx + d * ny
                for u in {math.floor((a + s) * 3) for s in (-0.014, 0.014)}:
                    for v in {math.floor((b + s) * 3) for s in (-0.014, 0.014)}:
                        buckets[u % 1024, v % 1018].add(i)

        # 6 cm position quantization, 1 cm sill heights. Store high bytes
        # in alpha. The angle check remains independent of material tint.
        def pair(value):
            n = round(value)
            return n % 256, n // 256

        rng = Random(owner + label)
        kind = next((k for k, names in enumerate(themes) if style in names), rng.randrange(4))
        records = [
            (*pair(x / 0.06 + 39000), *pair(y / 0.06 + 39000)),
            (*pair((z + 5) * 100), round(128 + nx * 125), round(128 + ny * 125)),
            (
                round(w * 32),
                round(h * 64),
                kind * 64 + rng.randrange(64),
                2 if case else 3 if block == "3L" else 1,
            ),
        ]
        for j, values in enumerate(records):
            assert min(values) >= 0 and max(values) <= 255 and values[-1]
            pixels.putpixel((i, 1018 + j), values)
    for cell, ids in buckets.items():
        assert len(ids) <= 2, (cell, ids)
        a, b = (sorted(ids) + [0])[:2]
        pixels.putpixel(cell, (a % 256, a // 256, b % 256, b // 256 + 1))
    pixels.save(source("Positions"))
    return buckets


def showroom():
    """Four 32 m walls at 64 px/m. Books, landscapes, ceramics and records."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    rng = Random(1929)
    canvas = Image.new("RGB", SIZES["Showroom"], (24, 21, 18))
    pen = ImageDraw.Draw(canvas)
    lamps = []
    inks = [
        (104, 53, 33),
        (53, 79, 73),
        (84, 41, 28),
        (142, 103, 61),
        (35, 54, 56),
        (189, 150, 94),
        (116, 90, 53),
        (75, 36, 28),
        (183, 165, 127),
    ]
    picture = 0
    for k in range(4):
        y = 256 * k
        a = -6
        while a < 2048:
            w = rng.randint(73, 125)
            b = a + w
            c = (a + b) // 2
            pen.rectangle(
                (a + 2, y + 23, b - 2, y + 217),
                rng.choice([(87, 62, 43), (47, 58, 57), (109, 82, 57)]),
            )
            pen.rectangle((a + 3, y + 199, b - 3, y + 223), (48, 34, 24))
            if k == 1 or rng.random() < 0.16:
                mid = y + rng.randint(100, 132)
                pigment = rng.choice(inks[:3])
                motif = picture % 5
                picture += 1
                # Keep the other furnishings and lamps on the same random sequence.
                rx = min(w // 2 - 10, (32, 22, 25, 29, 35)[motif])
                ry = (23, 30, 27, 29, 22)[motif]
                paper = [(77, 107, 119), inks[8], inks[3], inks[4], (128, 118, 97)][motif]
                for t, col in [
                    (0, (30, 24, 19)),
                    (3, (150, 111, 75)),
                    (5, (189, 168, 123)),
                    (9, paper),
                ]:
                    pen.rectangle((c - rx + t, mid - ry + t, c + rx - t, mid + ry - t), col)
                if motif == 0:  # Sloop
                    pen.polygon([(c - 9, mid + 4), (c + 1, mid - 11), (c + 1, mid + 4)], inks[8])
                    pen.polygon(
                        [
                            (c - 12, mid + 6),
                            (c + 12, mid + 6),
                            (c + 6, mid + 10),
                            (c - 7, mid + 10),
                        ],
                        pigment,
                    )
                elif motif == 1:  # Botanical print
                    pen.line((c - 3, mid + 15, c + 3, mid - 15), pigment, 2)
                    for dy in (-10, 0, 10):
                        pen.ellipse((c - 10, mid + dy - 6, c, mid + dy), inks[1])
                        pen.ellipse((c, mid + dy - 9, c + 10, mid + dy - 3), pigment)
                elif motif == 2:  # Jug
                    pen.ellipse((c, mid - 6, c + 12, mid + 5), outline=pigment, width=3)
                    pen.rectangle((c - 5, mid - 11, c + 3, mid + 3), pigment)
                    pen.ellipse((c - 10, mid - 5, c + 8, mid + 12), pigment)
                elif motif == 3:  # Arch
                    pen.arc((c - 13, mid - 13, c + 13, mid + 13), 180, 360, inks[5], 5)
                    for dx in (-13, 9):
                        pen.rectangle((c + dx, mid, c + dx + 4, mid + 12), inks[5])
                else:  # Estuary at sunset
                    pen.ellipse((c + 3, mid - 10, c + 11, mid - 2), (210, 159, 93))
                    pen.polygon(
                        [(c - rx + 9, mid - 4), (c + 4, mid + 3), (c - rx + 9, mid + 6)], pigment
                    )
                    pen.line((c - 5, mid + 7, c + 15, mid + 7), inks[5], 2)
            else:
                step = (31, 40, 43, 47)[k]
                for z in range(y + 195, y + 87, -step):
                    pen.rectangle((a + 2, z, b - 2, z + 5), (27, 18, 15))
                    pen.line((a + 2, z, b - 2, z), (156, 113, 68), 2)
                    x = a + 7
                    while x < b - 23:
                        col = rng.choice(inks)
                        if k == 0:
                            t = rng.randint(3, 9)
                            h = rng.randint(14, 24)
                            pen.rectangle((x, z - h, x + t, z - 1), col)
                            pen.line((x, z - h + 4, x + t, z - h + 4), inks[5])
                            x += t + 2
                        elif k == 2:
                            x += 10
                            r = rng.randint(6, 10)
                            pen.rectangle((x - 4, z - 3 * r, x + 4, z - r), col)
                            pen.ellipse((x - r, z - 2 * r, x + r, z - 1), col)
                            pen.line((x - 4, z - 12, x - 4, z - 6), inks[8], 2)
                            x += rng.randint(16, 26)
                        else:
                            pen.rectangle((x, z - 30, x + 29, z - 1), col)
                            pen.ellipse((x + 4, z - 28, x + 25, z - 7), (22, 19, 17))
                            pen.ellipse((x + 12, z - 20, x + 17, z - 15), inks[5])
                            x += 35
            if rng.random() < 0.24:
                h = y + rng.randint(41, 67)
                pen.line((c, y + 18, c, h), (15, 13, 10), 2)
                pen.polygon([(c - 4, h), (c + 4, h), (c + 13, h + 12), (c - 13, h + 12)], inks[0])
                pen.ellipse((c - 11, h + 10, c + 11, h + 15), (255, 238, 170))
                lamps.append((c, h + 12))
            a = b
    pixels = np.asarray(canvas.filter(ImageFilter.GaussianBlur(0.85)), dtype="f")
    y, x = np.ogrid[:1024, :2048]
    gain = np.full((1024, 2048), 0.54, dtype="f")
    for a, b in lamps:
        gain += 1.28 / (1 + ((x - a) / 33) ** 2 + ((y - b) / 49) ** 2)
    Image.fromarray(np.clip(pixels * gain[..., None], 0, 255).astype("uint8")).save(
        source("Showroom")
    )


def digest(key):
    return sha256(source(key).read_bytes()).hexdigest()


def prepare():
    sys.path.append(str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
    WORK.mkdir(parents=True, exist_ok=True)
    positions()
    showroom()
    return {key: digest(key) for key in SIZES}


# Position lookup uses uncompressed byte records. No derivative or mip
# interpolation on addresses. Test both candidates in shared cells.
CASES = """
float2 cell = floor(P.xy*3.);
cell -= floor(cell/float2(1024.,1018.))*float2(1024.,1018.);
float4 ids = round(255.*Texture2DSampleLevel(Positions,PositionsSampler,(cell+.5)/1024.,0.));
float2 keys = ids.rb + 256.*(ids.ga-float2(0.,1.));
[branch] if (keys.x > 0. && cosine > .18) {
    [loop] for (int j=0; j<2; ++j) {
        float key = keys[j];
        if (key<.5) break;
        float2 uv = float2(key+.5,1018.5)/1024.;
        float4 p0 = round(255.*Texture2DSampleLevel(Positions,PositionsSampler,uv,0.));
        float2 center = (p0.rb+256.*p0.ga-39000.)*.06;
        float4 p1 = round(255.*Texture2DSampleLevel(Positions,PositionsSampler,uv+float2(0.,1./1024.),0.));
        float2 normal = (p1.ba-128.)/125.;
        float z = P.z + 5. - .01*(p1.r+256.*p1.g);
        float4 info = round(255.*Texture2DSampleLevel(Positions,PositionsSampler,uv+float2(0.,2./1024.),0.));
        float w = info.r/32., h = info.g/64.;
        float reveal = dot(center-P.xy,normal);
        float plane = info.a==2. ? .57 : (info.a==3. ? -.363 : 0.);
        float along = dot(P.xy-center, right);
        if (dot(Face.xy,normal)<.98 || min(abs(reveal),abs(reveal-plane))>.085 ||
            abs(along)>.5*w+.08 || z<-.03 || z>h+.03) continue;
        // Shallow case with dark side returns and a quiet ceiling above
        // the last shelf. Dampen travel and fade into the original reflection.
        float2 hit = float2(along,z) + slope * (.84 - reveal*.66);
        float sides = 1.-smoothstep(.50*w,.50*w+.33,abs(hit.x));
        float ceiling = 1.-smoothstep(.80,1.10,hit.y/h);
        float row = floor(info.b/64.);
        float2 st = float2(frac((hit.x + 4. + fmod(info.b,64.)*.38)/32.),
                           (row + clamp(.82-hit.y/h*.65,.075,.94))*.25);
        float3 room = Texture2DSampleLevel(Showroom, ShowroomSampler, st, lod).rgb;
        float3 glow = lerp(float3(.052,.043,.036),room,sides*ceiling);
        // A warm ceiling wash only on 3L transoms forward of the display.
        if (info.a == 3. && reveal < -.25)
            glow += float3(.061,.039,.021) * lamp * (1. - ceiling);
        float sun = smoothstep(.08,.56,Solar.z)*(1.-.45*storm);
        float3 reflected = outside + (.53+2.2*SkyTint.rgb)*lerp(skyHue,float3(.57,.51,.43),.28) *
                           (.62*sun*clamp(image.r-.095,0.,.4));
        float3 wash = glow*(.028+.245*day+.84*lamp)*(.72+2.4*ShopTint.rgb);
        float3 display = reflected*fresnel + wash*(.12+.88*cosine);
        return lerp(stock,display,smoothstep(.18,.54,cosine));
    }
}
"""


def shader():
    base = shop.r16.glass("display")
    start, tail = base.rsplit("return ", 1)
    return start + "float3 stock = " + tail + CASES + "return stock;"


def guard(u):
    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (
        __debug__
        and project == STUDY
        and "-run=pythonscript" in flags
        and "-allowcommandletrendering" in flags
        and "-nullrhi" not in flags
    ):
        raise RuntimeError("Requires an isolated R19 rendering commandlet")


def texture(u, key):
    file = source(key)
    assert file.resolve() == file
    task = props(
        u.AssetImportTask(),
        filename=str(file),
        destination_path=DEST,
        automated=True,
        replace_existing=False,
        save=False,
        factory=u.TextureFactory(),
    )
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    (tex,) = task.get_objects()
    assert package(tex) == DEST + "/" + file.stem
    tc = u.TextureCompressionSettings
    data = key == "Positions"
    props(
        tex,
        srgb=False,
        compression_settings=tc.TC_EDITOR_ICON if data else tc.TC_BC7,
        compression_no_alpha=not data,
        never_stream=data,
        virtual_texture_streaming=False,
        address_x=u.TextureAddress.TA_CLAMP,
        address_y=u.TextureAddress.TA_CLAMP,
    )
    if data:
        props(
            tex,
            mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,
            filter=u.TextureFilter.TF_NEAREST,
        )
    u.EditorAssetLibrary.set_metadata_tag(tex, TAG, digest(key))
    assert u.EditorAssetLibrary.save_loaded_asset(tex, False)
    return tex


def graph(u, mat):
    m = u.MaterialEditingLibrary
    expr = m.get_material_property_input_node(mat, u.MaterialProperty.MP_EMISSIVE_COLOR)
    names = [str(a.get_editor_property("input_name")) for a in expr.get_editor_property("inputs")]
    pins = dict(zip(names, m.get_inputs_for_material_expression(mat, expr), strict=True))
    assert package(pins["Field"].get_editor_property("texture")) == shop.r16.TEXTURE
    return expr, pins


def apply(u):
    guard(u)
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    for path in (MASTER, *SWAPS.values(), *(DEST + "/" + source(k).stem for k in SIZES)):
        assert not e.does_asset_exist(path), path
    tex = {k: texture(u, k) for k in SIZES}
    mat = e.duplicate_asset(shop.DISPLAY, MASTER)
    assert package(mat) == MASTER
    expr, pins = graph(u, mat)
    assert expr.get_editor_property("code").replace("\r\n", "\n") == shop.r16.glass("display")
    for i, (k, t) in enumerate(tex.items()):
        pins[k] = props(
            m.create_material_expression(
                mat, u.MaterialExpressionTextureObject, -1520, 1470 + 230 * i
            ),
            texture=t,
            sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
        )
    props(
        expr,
        code=shader(),
        description=TAG,
        inputs=[props(u.CustomInput(), input_name=k) for k in pins],
    )
    for name, pin in pins.items():
        assert m.connect_material_expressions(pin, "", expr, name)
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert e.save_loaded_asset(mat, False)
    for old, new in SWAPS.items():
        mi = e.duplicate_asset(old, new)
        assert package(mi) == new
        m.set_material_instance_parent(mi, mat)
        m.update_material_instance(mi)
        assert e.save_loaded_asset(mi, False)
    check(u)


def check(u):
    guard(u)
    mat = u.load_asset(MASTER)
    expr, pins = graph(u, mat)
    assert expr.get_editor_property("description") == TAG
    assert expr.get_editor_property("code").replace("\r\n", "\n") == shader()
    u.SystemLibrary.execute_console_command(mat, "Editor.AsyncTextureCompilationFinishAll")
    for k, size in SIZES.items():
        tex = pins[k].get_editor_property("texture")
        assert package(tex) == DEST + "/" + source(k).stem and not tex.srgb
        assert u.EditorAssetLibrary.get_metadata_tag(tex, TAG) == digest(k)
        assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == size
        if k == "Positions":
            assert tex.compression_settings == u.TextureCompressionSettings.TC_EDITOR_ICON
            assert (
                tex.never_stream and tex.get_editor_property("filter") == u.TextureFilter.TF_NEAREST
            )
    for old, new in SWAPS.items():
        mi = u.load_asset(new)
        assert mi.get_editor_property("parent") == mat
        for key in ("ShopTint", "SkyTint"):
            value = u.MaterialEditingLibrary.get_material_instance_vector_parameter_value
            assert value(mi, key) == value(u.load_asset(old), key)
    u.log("R19 regional cases verified")


if __name__ == "__main__":
    print(prepare())
