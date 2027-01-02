"""Generate or verify R20 regional wet paving. Use UE PythonScript with
-AllowCommandletRendering -RenderOffscreen -d3d11 and add -WriteWet to write.
Only the new regional master and instances are saved.
"""
from pathlib import Path
import re
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Plugins/FredLighting/Source/FredLighting/Private"
DEST = "/Game/World/Regional/Lighting"
TAG = "FredR20Wet"
M, E, MP = u.MaterialEditingLibrary, u.EditorAssetLibrary, u.MaterialProperty

# Sample the project's periodic linear cloud noise in world space. Two
# incommensurate scales break up the pools and soften the drying front.
SHAPE = """
float2 q = float2(-2.*Place.x+Place.y, Place.x+2.*Place.y) * .004472136;
float shelter = 0.;
if (all(abs(q-float2(46.,57.)) < float2(40.,51.))) {
    float2 d;
    SHELTERS
}
float a = Texture2DSample(Banks, BanksSampler, q / float2(17.1, 24.7)).r;
float b = Texture2DSample(Banks, BanksSampler, (q.yx + .34*q) / float2(6.7, 4.5)).r;
float pocket = .72*a + .28*b;
float up = Parameters.TangentToWorld[2].z;
float exposed = smoothstep(.73,.96,up)*(1.-shelter);
// Step stone is also used on a passage and at C315. Restrict splash to
// the William flight in phase3h/build.py and phase3i/iron.py.
float riser = Splash * (1.-smoothstep(.05,.3,abs(up))) *
              float(all(abs(q-float2(88.5,22.5)) < float2(2.1,2.05)));
float film = max(exposed,riser)*saturate(Wetting*(.48+.93*pocket));
float edge = smoothstep(.875-.22*Filling, .915-.22*Filling, pocket);
float pool = exposed*Capacity*smoothstep(.995,.999,up)*edge*smoothstep(0.,.45,Filling);
float rough = lerp(saturate(DryRough*Gain), .40+.10*(1.-b), film);
return float3((1.-.39*film)*(1.-.12*pool), lerp(rough,.15,pool), pool*.94);
"""


def shape():
    lines = []
    for row in re.findall(r"^    \{([.0-9, ]+)\},", (SRC / "FredWet.h").read_text(), re.M):
        x, y, X, Y, z = map(float, row.split(","))
        lines.append(f"""d = min(q-float2({x},{y}),float2({X},{Y})-q);
    shelter = max(shelter,smoothstep(-.045,.18,min(d.x,d.y))*step(Place.z,{100*(z-10):.2f}));""")
    assert len(lines) == 5
    return SHAPE.replace("SHELTERS", "\n    ".join(lines))


def props(obj, **settings):
    for k, v in settings.items():
        obj.set_editor_property(k, v)
    return obj


def asset(name, cls, factory, write):
    path = DEST + "/" + name
    file = ROOT / "Content" / (path[6:] + ".uasset")
    assert file.resolve() == file
    if file.exists():
        obj = u.load_asset(path)
        assert E.get_metadata_tag(obj, TAG) == "1" and (not write or file.stat().st_nlink == 1)
    else:
        assert write and not E.does_asset_exist(path)
        obj = u.AssetToolsHelpers.get_asset_tools().create_asset(name, DEST, cls, factory())
    assert isinstance(obj, cls) and obj.get_path_name() == path + "." + name
    return obj


def save(obj):
    E.set_metadata_tag(obj, TAG, "1")
    assert E.save_loaded_asset(obj, False)


def graph(mat, albedo, relief):
    def node(kind, x, y, **settings):
        return props(M.create_material_expression(mat, getattr(u, "MaterialExpression"+kind), x, y), **settings)

    def custom(text, title, x, y, **inputs):
        n = node("Custom", x, y, description=title, code=text,
                 output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,
                 inputs=[props(u.CustomInput(), input_name=k) for k in inputs])
        for name, (source, pin) in inputs.items():
            assert M.connect_material_expressions(source, pin, n, name), name
        return n

    def scalar(name, y, default=0.):
        return node("ScalarParameter", -1200, y, parameter_name=name, default_value=default), ""

    M.delete_all_material_expressions(mat)
    props(mat, used_with_instanced_static_meshes=True)
    st = u.MaterialSamplerType
    rgb = node("TextureSampleParameter2D", -1200, -760, parameter_name="Field",
               texture=albedo, sampler_type=st.SAMPLERTYPE_COLOR)
    norm = node("TextureSampleParameter2D", -720, 720, parameter_name="Relief",
                texture=relief, sampler_type=st.SAMPLERTYPE_NORMAL)
    tint = node("VectorParameter", -710, -1100, parameter_name="Pigment", default_value=u.LinearColor(1, 1, 1, 1))
    banks = node("TextureObject", -1200, -300, texture=u.load_asset("/Game/MarketSquare/Sky/T_MS_Clouds"),
                 sampler_type=st.SAMPLERTYPE_LINEAR_COLOR)
    mask = custom(shape(), "Rain film and depressions", -700, -200,
                  Place=(node("WorldPosition", -1200, -470), ""), Banks=(banks, ""),
                  DryRough=(rgb, "A"), Gain=scalar("Gain", 0, 1.), Wetting=scalar("Wetting", 200),
                  Filling=scalar("Filling", 400), Capacity=scalar("Capacity", 600, 1.),
                  Splash=scalar("Splash", 800))
    shade = custom("return saturate(Albedo*TintRGB)*Film.x;", "Wet pigment", -330, -650,
                   Film=(mask, ""), Albedo=(rgb, "RGB"), TintRGB=(tint, ""))
    smooth = custom("return normalize(lerp(ReliefTS,float3(0.,0.,1.),Film.z));", "Water surface", -330, 410,
                    Film=(mask, ""), ReliefTS=(norm, "RGB"))
    rough = node("ComponentMask", -330, 20, r=False, g=True, b=False, a=False)
    assert M.connect_material_expressions(mask, "", rough, "")
    for src, prop in ((shade, MP.MP_BASE_COLOR), (rough, MP.MP_ROUGHNESS), (smooth, MP.MP_NORMAL)):
        assert M.connect_material_property(src, "", prop)


def original(path):
    mat = u.load_asset(path)
    if isinstance(mat, u.MaterialInstanceConstant):
        assert mat.get_editor_property("parent").get_name() == "M_3L_Finish"
        assert M.get_material_instance_scalar_parameter_value(mat, "Metal") == 0.
        tint = M.get_material_instance_vector_parameter_value(mat, "Tint")
        rough = M.get_material_instance_scalar_parameter_value(mat, "Rough")
        return (M.get_material_instance_texture_parameter_value(mat, "Field"),
                M.get_material_instance_texture_parameter_value(mat, "Relief"),
                u.LinearColor(2*tint.r, 2*tint.g, 2*tint.b, 1), 2*rough)
    assert isinstance(mat, u.Material) and M.get_num_material_expressions(mat) == 2, path
    pair = []
    for prop, channel in ((MP.MP_BASE_COLOR, "RGB"), (MP.MP_NORMAL, "RGB"), (MP.MP_ROUGHNESS, "A")):
        expr = M.get_material_property_input_node(mat, prop)
        assert str(M.get_material_property_input_node_output_name(mat, prop)) == channel
        pair.append(expr.get_editor_property("texture"))
    assert pair[0] == pair[2]
    return pair[0], pair[1], u.LinearColor(1, 1, 1, 1), 1.


def run():
    flags = u.SystemLibrary.get_command_line().lower().split()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    if not (__debug__ and project == ROOT and "-run=pythonscript" in flags and "-allowcommandletrendering" in flags):
        raise RuntimeError("Use the project rendering commandlet with assertions enabled")
    write = "-writewet" in flags
    bindings = re.findall(r'WET_SURFACE\("(.*?)", "(.*?)"\)', (SRC / "FredWet.cpp").read_text())
    assert len(bindings) == 12
    sources = {key: original("/Game/MarketSquare/"+path) for path, key in bindings}
    master = asset("M_R20_Wet", u.Material, u.MaterialFactoryNew, write)
    if write:
        graph(master, *sources["Asphalt"][:2])
    rough = M.get_material_property_input_node(master, MP.MP_ROUGHNESS)
    mask, = M.get_inputs_for_material_expression(master, rough)
    assert mask.get_editor_property("code").replace("\r\n", "\n") == shape()
    errors = M.recompile_material(master)
    assert not errors, errors
    if write:
        save(master)
    for key, (color, normal, tint, gain) in sources.items():
        mi = asset("MI_R20_Wet_"+key, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew, write)
        capacity = {"Curb": .05, "Step": .25, "Slab": .75, "Walk": .7}.get(key, 1.)
        values = (("texture", "Field", color), ("texture", "Relief", normal),
                  ("vector", "Pigment", tint), ("scalar", "Gain", gain), ("scalar", "Capacity", capacity),
                  ("scalar", "Splash", .56 if key == "Step" else 0.))
        if write:
            M.set_material_instance_parent(mi, master)
            for kind, name, val in values:
                assert getattr(M, f"set_material_instance_{kind}_parameter_value")(mi, name, val)
            M.update_material_instance(mi)
            save(mi)
        assert mi.get_editor_property("parent") == master
        for kind, name, val in values:
            got = getattr(M, f"get_material_instance_{kind}_parameter_value")(mi, name)
            assert (abs(got-val) < .0001 if kind == "scalar" else got == val), (key, name, got, val)
    u.log(f"R20 Wet verified {len(sources)} surfaces write={write}")


if __name__ == "__main__":
    run()
