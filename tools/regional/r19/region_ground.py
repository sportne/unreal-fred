"""Dry city gravel from existing Blocks04 yard plans and Hanover's Sophia lot.

The stock limestone is shared with architecture, seating and planting beds.
Override only CityBlocks surface slots, and qualify each pixel against the
gravel plans. Original estimates, in William/Caroline grid metres. No survey,
new images, mesh writes, map edits or changes to collision or planting.
"""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dryland as d
import trial

OUT = trial.OUT / "region_ground"
DEST = "/Game/R19Pilot/RegionGround/"
PARENT, INSTANCE, CHIPS, WEAR = NEW = tuple(DEST + k for k in (
    "M_R19_Gravel", "MI_R19_Gravel", "T_R19_StoneChips", "T_R19_Wear"))
CITY = "/Game/World/Regional/CityBlocks/"
CAMERAS = dict(FauquierLane="-16296.46 -43169.53 443.82 -26 63.435 0",
               BartonCourt="-39802.01 24373.14 1113.74 -31 -116.565 0",
               KenmoreTurn="-65785.12 41948.64 406.22 -29 -116.565 0")


def offline():
    lib = str(trial.ROOT / "Saved/regional-rollout/R9/sites/lib")
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import numpy as np
    import shapely as sh
    return np, sh


def plans():
    """Use the untrimmed paving limits. Actual slot geometry clips lawns,
    walks, buildings, reserved features and earlier paving in front of it.
    """
    np, sh = offline()

    result = {"E_Gravel": sh.union_all([sh.box(*b) for b in d.BOXES])
              - sh.box(50.28, -171.44, 84.9, -170.8)}
    for path in sorted((trial.HERE.parent / "blocks/expansion").glob("*street.json")):
        data = json.loads(path.read_bytes())
        for name, spec in data.get("yards", {}).items():
            if spec["finish"] != "gravel" or "color" in spec:
                continue
            # Summit has its own darker Patina slot. Keep the canal unchanged.
            if name in ("IV_Service", "ED_Canal"):
                continue
            parts = [sh.box(*b) for b in spec["boxes"]]
            parts.extend(sh.Polygon(ring) for ring in spec.get("polygons", []))
            if spec.get("park"):
                p = data["park"]
                assert not p["diagonals"] and not p["boxes"]
                parts.append(sh.Point(p["center"]).buffer(p["radius"], quad_segs=12))
            if "seat" in spec:
                x, y, r = spec["seat"]
                parts.append(sh.Point(x, y).buffer(r, quad_segs=10))
            if "curve" in spec:
                start, center, radius, a, b, end, width = spec["curve"]
                theta = np.deg2rad(np.linspace(a, b, 11))
                bend = center + radius*np.c_[np.cos(theta), np.sin(theta)]
                parts.append(sh.LineString([start, *bend, end]).buffer(width/2, cap_style="flat"))
            area = sh.union_all(parts)
            for x, y, r in spec.get("wells", ()):
                area -= sh.Point(x, y).buffer(r, quad_segs=7)
            assert name not in result and area.is_valid and not area.is_empty
            result[name] = area
    return result


def overrides():
    np, sh = offline()
    grid = np.array([[2, -1], [-1, -2]]) / np.sqrt(5)
    area = sh.transform(sh.union_all(list(plans().values())), lambda xy: xy @ grid)
    sh.prepare(area)
    paths = {}
    for path in sorted((trial.ROOT / "Content" / CITY[6:]).glob("SM_X*Y*_Surface00_*.uasset")):
        u, v = map(int, re.match(r"SM_X(\d+)Y(\d+)_", path.stem).groups())
        x, y = 250*(u-100), 250*(v-100)
        if area.intersects(sh.box(x, y, x+250, y+250)) and d.STONE.encode() in path.read_bytes():
            paths[CITY+path.stem] = {d.STONE: INSTANCE}
    assert d.TILE in paths
    return paths


def bake(yards):
    """Sparse signed distances at 50 cm intervals. The 192² page table
    occupies the upper left 768² texels, one constant BC7 block per entry.
    Four duplicate texels around each page keep filtering continuous.
    """
    np, sh = offline()
    atlas = np.zeros((2048, 2048, 3), dtype="u1")
    pages = iter((u, v) for v in range(32) for u in range(32) if u >= 12 or v >= 12)
    area = sh.union_all(list(yards.values()))
    assert sh.box(-2688, -2688, 2688, 2688).contains(area)
    sh.prepare(area)
    rings = sh.get_rings(sh.get_parts(area))
    segments = np.concatenate([np.stack((r.coords[:-1], r.coords[1:]), axis=1) for r in rings])
    edges = sh.STRtree(sh.linestrings(segments))
    # Mark only vehicle approaches for paired wear. Derive wheel lines from
    # both long margins, avoiding the centres of broad yards and footpaths.
    lanes = sh.union_all([a for k, a in yards.items()
                          if re.search(r"_(Lane|Drive|Alley|Access|Spur|Turn|Service)", k)])
    sh.prepare(lanes)
    y, x = np.indices((192, 192))
    row, col = np.where(sh.intersects(area, sh.box((x-96)*28, (y-96)*28, (x-95)*28, (y-95)*28)))
    assert len(row) <= 880
    local = (np.arange(64) - 3.5) / 2.
    for j, i in zip(row, col):
        u, v = next(pages)
        atlas[4*j:4*j+4, 4*i:4*i+4] = [u*8, v*8, 255]
        x, y = np.meshgrid((i-96)*28 + local, (j-96)*28 + local)
        inside = sh.contains_xy(area, x, y)
        _, dist = edges.query_nearest(sh.points(x.ravel(), y.ravel()), all_matches=False, return_distance=True)
        dist = dist.reshape(x.shape)
        dist[~inside] *= -1
        page = atlas[64*v:64*v+64, 64*u:64*u+64]
        page[:,:,0] = np.clip(127.5 + 60*dist, 0, 255).round()
        page[:,:,1] = sh.contains_xy(lanes, x, y)*255
        # Sparse dry residues preferentially collect near low-use margins.
        patch = np.sin(.71*x + .36*y) + np.cos(1.31*y - .43*x) + .57*np.sin(3.4*x + y)
        page[:,:,2] = np.clip((patch - 1.24)*.8, 0, 1)*255
    return atlas


def source(package):
    return OUT / (package.rsplit("/", 1)[1] + ".png")


def prepare():
    np, sh = offline()
    from PIL import Image
    assert OUT.resolve() == OUT
    OUT.mkdir(exist_ok=True, parents=True)
    yards = plans()
    paths = overrides()
    (OUT/"slots.json").write_text(json.dumps(paths, indent=2))
    Image.fromarray(bake(yards)).save(source(WEAR))
    values = d.field()
    Image.fromarray(np.clip((values+1)*127.5, 0, 255).round().astype("u1")).save(source(CHIPS))
    print("R19 gravel plans", len(yards), "unclipped m2", round(sh.union_all(list(yards.values())).area),
          "surface slots", len(paths))
    return NEW


# Tile scale is 22% finer than the original 2.048 m and 3.57 m trial.
# Decode table addresses from constant blocks in mip zero. Zero blue
# denotes an unmapped page. Never rely on a reduced index table.
COMMON = """
float2 p = Place.xy * .01;
float2 localXY = float2(2*p.x-p.y,-p.x-2*p.y)*.4472135955;
float2 page = floor(localXY / 28.) + 96.;
float3 address = Texture2DSampleLevel(Wear,WearSampler,(page*4.+2.)/2048.,0.).rgb;
float2 origin = round(address.rg * (255./8.))*64. + 4.;
float2 uv = (origin + frac(localXY / 28.)*56.)/2048.;
float3 mask = Texture2DSampleLevel(Wear,WearSampler,uv,0.).rgb;
float edgeDist = (mask.r * 255. - 127.5) / 60.;
float inside = step(.5,address.b)*smoothstep(-.26,.045,edgeDist);
float2 rot = float2(.8*p.x+.6*p.y,.8*p.y-.6*p.x);
float4 a = Texture2DSample(Chips,ChipsSampler,p / 1.60)*2.-1.;
float4 b = Texture2DSample(Chips,ChipsSampler,rot / 2.79)*2.-1.;
float mottling = Texture2DSample(Chips,ChipsSampler,p / 19.43).a*2.-1.;
float warp = .11*mottling + .055*b.a;
float2 lane = localXY - float2(65.36,-200.);
float gap = abs(abs(lane.x-.17*sin(lane.y*.24)+warp)-.79);
float service = (1.-smoothstep(.085,.40,gap))*(1.-smoothstep(-4.,4.,lane.y));
float turn = length(float2(lane.x-9.,lane.y+5.));
float bend = 1.-smoothstep(.04,.46,abs(abs(turn-9.+warp)-.79));
service = max(service, bend*smoothstep(-6.,-3.,lane.y)*(1.-smoothstep(7.,10.,lane.x)));
service *= 1.-smoothstep(35.,36.,abs(lane.y));
float drive = mask.g*(1.-smoothstep(.07,.39,abs(edgeDist-.86+warp)));
float track = max(service, .76*drive) * saturate(.75 + .34*mottling + .24*a.a);
"""
COLOR = COMMON + """
float grit = (.74*a.b + .48*b.b)*(1.-.55*track);
float shoulder = 1.-smoothstep(.06,.82,edgeDist+warp);
float sediment = .5 + .22*mottling + .16*b.a + .07*a.a;
float3 dry = lerp(float3(.234,.221,.202),float3(.245,.207,.161),sediment);
float3 color = lerp(dry,Stock.rgb,.30) * (1. + .84*grit + .105*mottling + .09*b.a);
color *= 1. - .21*track - shoulder*(.105+.085*b.a);
color *= 1. - mask.b*saturate(.56+.34*shoulder+.26*a.a)*float3(.115,.097,.081);
return lerp(Stock.rgb,color,inside);
"""
RELIEF = COMMON + """
float2 slope = .68*a.rg + .35*float2(.8*b.r-.6*b.g,.6*b.r+.8*b.g);
return normalize(Stock.xyz + float3(slope * (1.-.50*track)*inside,0.));
"""


def texture(u, package):
    props = d.set_props
    task = props(u.AssetImportTask(), filename=str(source(package)), destination_path=DEST.rstrip("/"),
                 automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex, u.Texture2D) and tex.get_path_name().split(".")[0] == package
    mode = u.TextureAddress.TA_CLAMP if package == WEAR else u.TextureAddress.TA_WRAP
    props(tex, compression_settings=u.TextureCompressionSettings.TC_BC7, srgb=False,
          compression_no_alpha=package == WEAR, flip_green_channel=False, address_x=mode, address_y=mode,
          virtual_texture_streaming=False, never_stream=package == WEAR,
          mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert u.EditorAssetLibrary.save_loaded_asset(tex, False)
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    return tex


def apply(u):
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    flags = u.SystemLibrary.get_command_line().lower().split()
    if not (__debug__ and project == trial.SANDBOX and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("R19 gravel requires the isolated rendering commandlet")
    e, m, mp = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
    for package in NEW:
        path = project/"Content"/(package[6:]+".uasset")
        assert path.resolve() == path and not path.exists() and not e.does_asset_exist(package)
    chips, wear = texture(u, CHIPS), texture(u, WEAR)
    mat = e.duplicate_asset(d.FINISH, PARENT)

    def node(kind, x, y, **props):
        cls = getattr(u, "MaterialExpression" + kind)
        return d.set_props(m.create_material_expression(mat, cls, x, y), **props)

    inputs = {"Place": node("WorldPosition", -920, 3680)}
    for key, tex, y in (("Chips", chips, 3900), ("Wear", wear, 4100)):
        inputs[key] = node("TextureObject", -920, y, texture=tex,
                           sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    normal = m.get_material_property_input_node(mat, mp.MP_NORMAL)
    assert mat.get_editor_property("tangent_space_normal")
    world = node("Transform", -540, 4320)
    pin = "RGB" if isinstance(normal, u.MaterialExpressionTextureSample) else ""
    assert m.connect_material_expressions(normal, pin, world, "")
    d.set_props(mat, tangent_space_normal=False)
    base = m.get_material_property_input_node(mat, mp.MP_BASE_COLOR)
    for src, code, prop, y in ((base, COLOR, mp.MP_BASE_COLOR, 3580), (world, RELIEF, mp.MP_NORMAL, 4220)):
        pins = dict(Stock=src, **inputs)
        expr = node("Custom", 120, y, description="R19RegionalGravel", code=code,
                    output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                    inputs=[d.set_props(u.CustomInput(), input_name=k) for k in pins])
        for key, value in pins.items():
            assert m.connect_material_expressions(value, "", expr, key)
        assert m.connect_material_property(expr, "", prop)
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert e.save_loaded_asset(mat, False)
    stone = e.duplicate_asset(d.STONE, INSTANCE)
    m.set_material_instance_parent(stone, mat)
    m.update_material_instance(stone)
    assert e.save_loaded_asset(stone, False)
    check(u)


def check(u):
    m, mp = u.MaterialEditingLibrary, u.MaterialProperty
    mat, stone, chips, wear = map(u.load_asset, NEW)
    assert all((mat, stone, chips, wear))
    u.SystemLibrary.execute_console_command(mat, "Editor.AsyncTextureCompilationFinishAll")
    assert stone.get_editor_property("parent") == mat and not mat.get_editor_property("tangent_space_normal")
    for tex, size in ((chips, 1024), (wear, 2048)):
        assert (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) == (size, size)
        assert not tex.get_editor_property("srgb")
        assert tex.get_editor_property("compression_settings") == u.TextureCompressionSettings.TC_BC7
    assert wear.get_editor_property("never_stream")
    for prop, code in ((mp.MP_BASE_COLOR, COLOR), (mp.MP_NORMAL, RELIEF)):
        expr = m.get_material_property_input_node(mat, prop)
        assert expr.get_editor_property("code").replace("\r\n", "\n") == code
        stock, place, tile, atlas = m.get_inputs_for_material_expression(mat, expr)
        assert tile.get_editor_property("texture") == chips and atlas.get_editor_property("texture") == wear
    u.log("R19 regional gravel material and maps verified")


if __name__ == "__main__":
    prepare()
