"""Shared atlas transforms. Unreal east and south in metres."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Saved/R18Water"
SIZES = {"RiverFlow": (4096, 1024), "CanalFlow": (2048, 512), "Ledges": (1024, 1024)}
# Orthogonal axes, origin offset and covered extent. River matches R16.
FRAMES = {
    "RiverFlow": ((0.75, 0.66), (6144, 1280), (12288, 3072)),
    "CanalFlow": ((0.9, 0.43589), (2900, 544), (2252.8, 614.4)),
    "Ledges": ((1.0, 0.0), (1002, 1867), (160, 128)),
}


def source(name):
    return OUT / f"T_R18_{name}.png"


def project(name, xy):
    (a, b), (x, y), (w, h) = FRAMES[name]
    return (
        f"(float2(dot({xy},float2({a},{b})),dot({xy},float2(-{b},{a}))) + float2({x},{y})) / float2({w},{h})"
    )


# R16 comparison and solar backface terms from r16/river_run.py.
FILL = """
return float3(.0243,.07425,.108) * saturate(Solar.b * 1.3333) * (1. - Side);
"""
CONTROL = """
if (View.GeneralPurposeTweak == -180. || View.GeneralPurposeTweak == -182. ||
    View.GeneralPurposeTweak == -183.) {
    float2 downstream = float2(dot(p,float2(.68,.733)),dot(p,float2(-.733,.68)));
    float2 crosswind = float2(dot(p,float2(.97,.243)),dot(p,float2(-.243,.97)));
    float3 a = Texture2DSample(Grain,GrainSampler,(downstream - Clock * float2(.27,.032)) / 14.).rgb - .5;
    float3 b = Texture2DSample(Grain,GrainSampler,(crosswind - Clock * float2(.16,-.048)) / 5.7).rgb - .5;
    float2 da = a.r * float2(.68,.733) + a.g * float2(-.733,.68);
    float2 db = b.r * float2(.97,.243) + b.g * float2(-.243,.97);
    result = normalize(float3(.36 * da + .23 * db,1.));
}
"""
CURRENT = """
// Advection follows the channel. Restart two half a period apart, at zero
// weight, to keep the current from stretching the wavelets over long runs.
float2 flow = 2.*Local.rg - 1.;
float2 uv = float2(dot(p,float2(.56,.8285)), dot(p,float2(-.8285,.56)));
float2 drift = float2(dot(flow,float2(.56,.8285)), dot(flow,float2(-.8285,.56)));
float2 phase = frac(Clock * .091 + float2(0.,.5));
float2 weight = 1. - abs(2.*phase-1.);
weight = weight * weight * (3. - 2.*weight);
weight *= rsqrt(dot(weight,weight));
float2 a = Texture2DSample(Grain,GrainSampler,(uv - drift*(phase.x-.5)*Run) / 16.).rg - .5;
float2 b = Texture2DSample(Grain,GrainSampler,(uv - drift*(phase.y-.5)*Run) / 16.).rg - .5;
float2 swell = a*weight.x + b*weight.y;
float2 slope = flow*swell.x + float2(-flow.y,flow.x)*swell.y;
float2 wind = float2(dot(p,float2(.98,.199)),dot(p,float2(-.199,.98)));
float2 small = Texture2DSample(Grain,GrainSampler,(wind - Clock*Breeze) / 6.8).rg - .5;
float2 chop = small.x*float2(.98,.199) + small.y*float2(-.199,.98);
float3 result = normalize(float3(Strength * (.39*slope + Fine*chop),1.));
"""

BASE = """
float2 p = Place.xy * .01;
float3 reach = Texture2DSample(Shore, ShoreSampler, SHORE_UV).rgb;
float rim = 1. - saturate(abs(dot(Waves,Eye)));
float reeds = saturate((reach.r * .51 + reach.g * .62) * (.84 + .42 * reach.b));
float3 body = lerp(float3(.034,.107,.117),float3(.099,.140,.091),reeds);
float3 sky = float3(.121,.218,.282);
float shine = rim * rim * (.91 - .57*reeds);
"""
DEPTH = """
float d = saturate(Local.b + .055*(reach.b-.5));
body = lerp(Silt,Mid,smoothstep(.01,.23,d));
body = lerp(body,Deep,smoothstep(.20,.86,d));
// A dark, irregular water-side lip at the edge of the fitted bed.
body *= .66 + .34*smoothstep(.005,.097,d + .07*(Waves.x-.5*Waves.y));
"""
REFLECTION = """
// Project an estimated canopy plane into the baked open-water mask.
// Ripple motion can perturb the reflection without changing its mip choice.
float2 dx = ddx(p), dy = ddy(p);
float footprint = max(dot(dx,dx),dot(dy,dy));
float lod = max(.55,.5*log2(1.+footprint*InvPitch2));
float3 ray = reflect(-Eye,normalize(float3(Waves.xy*.37,1.)));
float2 farBank = p + ray.xy*(Canopy / (.095 + abs(ray.z)));
float openWater = Texture2DSampleLevel(Field,FieldSampler,BANK_UV,lod).a;
float storm = smoothstep(.54,1.,Coverage);
float lowSun = saturate(1. - abs(Solar.z - .045)*5.5);
float3 horizon = lerp(float3(.157,.277,.364),float3(.207,.247,.258),storm);
horizon += (1. - storm) * lowSun * float3(.128,.043,.012);
float3 foliage = float3(.042,.082,.067) * (.74 + .52*reach.b);
sky = lerp(foliage,horizon,.18 + .82*openWater);
shine = .061 + .825 * rim * rim;
"""
FOAM = """
// Off the Falmouth ledges the clamped mask has a black border.
float wake = Texture2DSample(Ledges, LedgesSampler, LEDGE_UV).r;
float crests = smoothstep(-.073,.121,Waves.x + .48*Waves.y);
float foam = smoothstep(.095,.89,wake) * (.15 + .42*crests);
tone = lerp(tone,float3(.47,.524,.498),foam);
"""


def code(canal, review=False):
    name = "CanalFlow" if canal else "RiverFlow"
    flow = (
        "float2 p = Place.xy * .01;\nreturn Texture2DSample(Field,FieldSampler,"
        + project(name, "p")
        + ").rgb;"
    )
    waves = "float2 p = Place.xy * .01;\n"
    waves += (
        "float Run=.64, Strength=.31, Fine=.25; float2 Breeze=float2(.047,-.008);"
        if canal
        else "float Run=4.65, Strength=1., Fine=.18; float2 Breeze=float2(.139,-.04);"
    )
    waves += CURRENT + (CONTROL if review else "") + "return result;\n"
    base = BASE.replace("SHORE_UV", project("RiverFlow", "p"))
    # The final shader has no comparison control or legacy branches.
    if review:
        base += "float mode = View.GeneralPurposeTweak;\n"
        base += "if (mode != -180. && mode != -181. && mode != -183.) {\n"
    base += (
        "float3 Silt=float3(.068,.078,.043), Mid=float3(.048,.083,.062), Deep=float3(.029,.059,.048);"
        if canal
        else "float3 Silt=float3(.071,.086,.054), Mid=float3(.044,.091,.088), Deep=float3(.027,.062,.068);"
    )
    base += DEPTH
    if review:
        base += "}\nif (mode != -180. && mode != -181. && mode != -182.) {\n"
    base += "float Canopy=5.1, InvPitch2=.82645;" if canal else "float Canopy=10.5, InvPitch2=.11111;"
    base += REFLECTION.replace("BANK_UV", project(name, "farBank"))
    if review:
        base += "}\n"
    base += "float3 tone = lerp(body,sky,shine) * (1. + .36*(reach.b-.5) + .69*Waves.x - .49*Waves.y);\n"
    if not canal:
        if review:
            base += (
                "if (mode != -180. && mode != -181. && mode != -182. && mode != -183. && mode != -184.) {\n"
            )
        base += FOAM.replace("LEDGE_UV", project("Ledges", "p"))
        if review:
            base += "}\n"
    return dict(Flow=flow, Waves=waves, Water=base + "return tone;\n", Fill=FILL)
