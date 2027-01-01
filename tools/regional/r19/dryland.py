"""R19 study. Original crushed stone, wheel wear and canal silts, all estimated.

Run prepare() offline and apply(unreal) in the isolated rendering commandlet.
Dimensions use the Block E GRAVEL_LOT plan and R18 canal profile. No image
sources, survey additions or changes to source geometry.
"""
from pathlib import Path
import sys

import trial

DEST = "/Game/R19Pilot/Dryland"
SOURCE = trial.OUT / "dryland/T_R19_Scree.png"
TILE = "/Game/World/Regional/CityBlocks/SM_X100Y100_Surface00_12bf0d626930"
POOL = "/Game/World/Regional/Corridors/SM_R18_Canal_Pool_C320"
SHORE = "/Game/R19Pilot/M_R19_Shore"
SOIL = "/Game/MarketSquare/StreetLife/M_MS_Soil"
STONE = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Limestone"
FINISH = "/Game/MarketSquare/Exteriors_3L1/M_3L_Finish"
NEW = [DEST + "/" + k for k in (SOURCE.stem, "M_R19_Scree", "MI_R19_Sophia", "M_R19_Silt")]
CAMERAS = dict(SophiaGravel="16323.30 14310.84 39.62 -33 162.897 0",
               SophiaLane="15741.92 16949.40 38.20 -25 -116.565 0",
               SophiaWear="14176.67 12253.65 38.18 -34 -116.565 0",
               EastJoin="-116325 -54030 698 -22 132 0",
               TowpathBank="-125410 -59980 679 -19 102 0")


def field(n=1024):
    """2 mm texels. Two grades of fractured stone with gaps filled by fines."""
    import numpy as np
    rng = np.random.default_rng(19139)
    y, x = np.indices((n, n), dtype="f")
    x, y = (x + .5) / n, (y + .5) / n

    def noise(count):
        a = rng.standard_normal((count, count)).astype("f")
        i, j = (x*count).astype(int), (y*count).astype(int)
        u, v = x*count-i, y*count-j
        return sum(a[(j+b)%count, (i+c)%count]*s*t
                   for b,s in enumerate((1-v,v)) for c,t in enumerate((1-u,u)))

    def rock(count):
        # Randomly cut corners and taper the low flanks into the dust bed.
        rx, ry, angle, size, shape, grey = rng.random((6, count, count), dtype="f")
        i, j = (x*count).astype(int), (y*count).astype(int)
        height, light = np.zeros_like(x), np.zeros_like(x)
        for a in (-1,0,1):
            for b in (-1,0,1):
                idx = (j+b)%count, (i+a)%count
                dx = x*count-i-a-.12-.76*rx[idx]
                dy = y*count-j-b-.12-.76*ry[idx]
                c, s = np.cos(angle[idx]*3.14), np.sin(angle[idx]*3.14)
                u, v = abs(dx*c+dy*s), abs(dy*c-dx*s)*(1.+.85*shape[idx])
                r = np.maximum(np.maximum(u,v), .69*u+.71*v)
                d = r / (.21+.39*size[idx])
                h = np.clip(3.7*(1.-d),0.,1.)*(.5+.5*size[idx])*(1.-.32*d)
                light = np.where(h>height, (grey[idx]-.37)*1.25+(.60-d)*.52, light)
                height = np.maximum(h,height)
        return height, light

    dust = np.tanh(noise(9)*.95+noise(32)*.65+noise(90)*.24)
    fine, tint = rock(167)
    coarse, color = rock(78)
    coverage = np.clip(coarse*5.+.08*dust,0.,1.)
    grain = rng.standard_normal((n,n)).astype("f")
    height = .31*grain + 1.9*fine*(1.-coverage) + 5.4*coarse + .6*dust
    light = color*coverage + (1.-coverage)*(tint*.76 + .42*fine - .21) + .12*grain
    slope = [(np.roll(height,1,k)-np.roll(height,-1,k))/4 for k in (1,0)]
    return np.stack((*slope, light, dust),axis=-1)


def prepare():
    sys.path.insert(0,str(trial.ROOT/"Saved/regional-rollout/R9/sites/lib"))
    from PIL import Image
    import numpy as np
    assert SOURCE.resolve() == SOURCE
    SOURCE.parent.mkdir(parents=True,exist_ok=True)
    values = field()
    assert np.isfinite(values).all() and abs(values[:,:,2].mean()) < .15
    Image.fromarray(np.clip((values+1)*127.5,0,255).round().astype("uint8")).save(SOURCE)
    return SOURCE



# World east/south converted to William/Caroline axes. The material slot
# bounds are coarser than the lot. Keep all other limestone in this cell.
BOXES = [(47.45,-203.45,92.05,-170.8),(43.1,-206.45,69.25,-175.93),
         (61.8,-235.7,69.25,-183.),(47.45,-206.45,69.25,-170.8)]


def lot_mask():
    lines = ["float edgeDist = -1000.;"]
    for i, (x,y,a,b) in enumerate(BOXES):
        lines += [f"float2 e{i} = min(localXY-float2({x},{y}),float2({a},{b})-localXY);",
                  f"edgeDist = max(edgeDist,min(e{i}.x,e{i}.y));"]
    return "\n".join(lines)


LOT = """
float2 p = Place.xy * .01;
float2 localXY = float2(2*p.x-p.y,-p.x-2*p.y)*.4472135955;
""" + lot_mask() + """
float inside = step(-.005,edgeDist);
float2 rot = float2(.8*p.x+.6*p.y,.8*p.y-.6*p.x);
float4 a = Texture2DSample(Chips,ChipsSampler,p / 2.048)*2.-1.;
float4 b = Texture2DSample(Chips,ChipsSampler,rot / 3.57)*2.-1.;
float mottling = Texture2DSample(Chips,ChipsSampler,p / 19.43).a*2.-1.;
float warp = .16*mottling + .07*b.a;
float2 lane = localXY - float2(65.36,-200.0);
float gap = abs(abs(lane.x-.17*sin(lane.y*.24)+warp)-.79);
float service = (1.-smoothstep(.10,.52,gap))*(1.-smoothstep(-4.,4.,lane.y));
float turn = length(float2(lane.x-9.,lane.y+5.));
float bend = 1.-smoothstep(.04,.66,abs(abs(turn-9.+warp)-.79));
service = max(service, bend*smoothstep(-6.,-3.,lane.y)*(1.-smoothstep(7.,10.,lane.x)));
float track = service * saturate(.64 + .40*mottling + .30*a.a);
"""
GRAVEL = LOT + """
float grit = (.74*a.b + .48*b.b)*(1.-.55*track);
float shoulder = 1.-smoothstep(.06,.85,edgeDist+warp);
float sediment = .5 + .22*mottling + .16*b.a + .07*a.a;
float3 dry = lerp(float3(.234,.221,.202),float3(.245,.207,.161),sediment);
float3 color = lerp(dry,Stock.rgb,.30) * (1. + .88*grit + .12*mottling + .10*b.a);
color *= 1. - .22*track - shoulder*(.12+.11*b.a);
// Broken dark residue in two irregular patches, not a repeating decal.
float2 scuff = localXY-float2(79.4,-200.32);
float dist = min(length(scuff*float2(.78,1.36)),length(scuff+float2(.64,.31))*1.7);
float stain = 1.-smoothstep(.18,.53,dist+.18*b.a+.09*a.a+.06*a.b);
color *= 1. - stain*float3(.37,.34,.28);
return lerp(Stock.rgb,color,inside);
"""
RELIEF = LOT + """
float2 slope = .68*a.rg + .35*float2(.8*b.r-.6*b.g,.6*b.r+.8*b.g);
return normalize(Stock.xyz + float3(slope * (1.-.50*track)*inside,0.));
"""

# R18 C320 pool at NAVD88 15.14 m in the constant reach. Project continuous
# silt across the legacy split UVs. Keep the same result at both R19 joins.
SILT = """
float2 p = Place.xy * .01;
float4 a = Texture2DSample(Chips,ChipsSampler,p/2.048)*2.-1.;
float2 q = float2(.8*p.x+.6*p.y,.8*p.y-.6*p.x);
float4 b = Texture2DSample(Chips,ChipsSampler,q/5.7)*2.-1.;
float scatter = .68*a.b + .43*b.b;
float h = Place.z*.01 - 5.14 + .046*b.a + .021*a.a;
float deposit = smoothstep(.012,.137,h);
float3 silt = lerp(float3(.102,.068,.042),float3(.202,.158,.094),deposit);
silt *= 1. + .73*scatter + .20*b.a + .12*a.a;
float limit = smoothstep(-1410.,-1370.,p.x)*(1.-smoothstep(-1130.,-1090.,p.x));
return lerp(Stock.rgb,silt,.77*limit);
"""


def set_props(obj, **kw):
    for key, value in kw.items():
        obj.set_editor_property(key, value)
    return obj


def import_tile(u):
    task = set_props(u.AssetImportTask(), filename=str(SOURCE), destination_path=DEST,
                     automated=True, replace_existing=False, save=False, factory=u.TextureFactory())
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex,u.Texture2D) and tex.get_path_name().split(".")[0] == NEW[0]
    set_props(tex, compression_settings=u.TextureCompressionSettings.TC_BC7,
              srgb=False, compression_no_alpha=False, flip_green_channel=False,
              address_x=u.TextureAddress.TA_WRAP, address_y=u.TextureAddress.TA_WRAP,
              virtual_texture_streaming=False, never_stream=False,
              mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert u.EditorAssetLibrary.save_loaded_asset(tex, False)
    u.SystemLibrary.execute_console_command(tex, "Editor.AsyncTextureCompilationFinishAll")
    assert (tex.blueprint_get_size_x(),tex.blueprint_get_size_y()) == (1024,1024)
    return tex


def finish(u, mat, tex, kind):
    m, mp = u.MaterialEditingLibrary, u.MaterialProperty

    def node(name, x, y, **props):
        cls = getattr(u, "MaterialExpression"+name)
        return set_props(m.create_material_expression(mat,cls,x,y),**props)

    def link(src,dst,pin="",output=""):
        assert m.connect_material_expressions(src,output,dst,pin), (src,dst,pin)

    place = node("WorldPosition",-920,3680)
    chips = node("TextureObject",-920,3900,texture=tex,
                 sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    def branch(src,code,y,output=""):
        expr = node("Custom",120,y,description="R19"+kind,code=code,
                    output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                    inputs=[set_props(u.CustomInput(),input_name=k) for k in ("Stock","Place","Chips")])
        link(src,expr,"Stock",output)
        link(place,expr,"Place")
        link(chips,expr,"Chips")
        return expr

    base = m.get_material_property_input_node(mat,mp.MP_BASE_COLOR)
    if kind == "Shore":
        assert isinstance(base,u.MaterialExpressionLinearInterpolate)
        soil, reach, fade = m.get_inputs_for_material_expression(mat,base)
        assert reach.get_editor_property("description") == "R19Shore"
        link(branch(soil,SILT,3580,"RGB"),base,"A")
        # Retain the grassy side of the existing R19 profile. Break up
        # the exposed dirt with chips at a second scale near the water.
        exposed = branch(reach, """
float2 p = Place.xy*.01;
float4 a = Texture2DSample(Chips,ChipsSampler,p/2.048)*2.-1.;
float4 b = Texture2DSample(Chips,ChipsSampler,p/4.318)*2.-1.;
float soilAmount = smoothstep(.012,.054,Stock.r-Stock.g);
return Stock.rgb*(1.+soilAmount*(.51*a.b+.32*b.b+.12*b.a));
""",3980)
        link(exposed,base,"B")
    elif kind == "Gravel":
        result = branch(base,GRAVEL,3580)
        assert m.connect_material_property(result,"",mp.MP_BASE_COLOR)
        normal = m.get_material_property_input_node(mat,mp.MP_NORMAL)
        assert mat.get_editor_property("tangent_space_normal")
        # As in ue_shore, Transform defaults to tangent -> world in 5.9.
        world = node("Transform",-540,4220)
        link(normal,world,output="RGB" if isinstance(normal,u.MaterialExpressionTextureSample) else "")
        set_props(mat,tangent_space_normal=False)
        assert m.connect_material_property(branch(world,RELIEF,4220),"",mp.MP_NORMAL)
    else:
        assert kind == "Silt" and isinstance(base,u.MaterialExpressionTextureSample)
        assert m.connect_material_property(branch(base,SILT,3580,"RGB"),"",mp.MP_BASE_COLOR)
    errors = m.recompile_material(mat)
    assert not errors, errors
    assert u.EditorAssetLibrary.save_loaded_asset(mat,False)


def apply(u):
    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == trial.SANDBOX and "-run=pythonscript" in flags
            and "-allowcommandletrendering" in flags and "-nullrhi" not in flags):
        raise RuntimeError("Requires the isolated R19 rendering commandlet")
    e, m = u.EditorAssetLibrary, u.MaterialEditingLibrary
    for pkg in [TILE,POOL,SHORE,*NEW]:
        path = project/"Content"/(pkg[6:]+".uasset")
        assert path.resolve()==path
        if pkg in NEW:
            assert not path.exists() and not e.does_asset_exist(pkg)
        else:
            assert path.stat().st_nlink==1
    tile, pool, shore = map(u.load_asset,(TILE,POOL,SHORE))
    assert tile.get_material(1)==u.load_asset(STONE)
    assert pool.get_material(1)==u.load_asset(SOIL)
    assert pool.get_material(3).get_editor_property("parent")==shore
    tex = import_tile(u)
    parent = e.duplicate_asset(FINISH,NEW[1])
    finish(u,parent,tex,"Gravel")
    stone = e.duplicate_asset(STONE,NEW[2])
    m.set_material_instance_parent(stone,parent)
    m.update_material_instance(stone)
    assert stone.get_editor_property("parent")==parent and e.save_loaded_asset(stone,False)
    soil = e.duplicate_asset(SOIL,NEW[3])
    finish(u,soil,tex,"Silt")
    finish(u,shore,tex,"Shore")
    for mesh,material in ((tile,stone),(pool,soil)):
        original = [s.material_interface for s in mesh.get_editor_property("static_materials")]
        count = mesh.get_num_triangles(0)
        mesh.set_material(1,material)
        original[1] = material
        assert original == [s.material_interface for s in mesh.get_editor_property("static_materials")]
        assert mesh.get_num_triangles(0)==count and e.save_loaded_asset(mesh,False)
        u.log(f"R19 dryland {mesh.get_name()} slot 1 {material.get_name()} {count} faces")


if __name__ == "__main__":
    print(prepare())
