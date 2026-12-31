"""Shared allowlist, local shader bodies and verification inputs for R16 lighting."""

from pathlib import Path

if __package__:
    from .light_pins import FRED, OUT, PALETTE, ROOT, digest
else:
    from light_pins import FRED, OUT, PALETTE, ROOT, digest

MPC = "/Game/MarketSquare/Sky/MPC_MS_Sky"
DEST = "/Game/World/Regional/StreetFinish"
TEXTURE = DEST + "/T_R16_WindowField"
FIELD = OUT / "T_R16_WindowField.png"
DISPLAY = "/Game/MarketSquare/Exteriors_3L1/M_3L_Display"
LIB = "/Game/Fredericksburg/Library/Materials"
SURFACE = LIB + "/M_Surface"
COLOR = "/Game/Germania/M_Color"
PLAZA = "/Game/MarketSquare/StreetLife"
STREET = "/Game/R12/MI_street_glass_8d37a227f38f"
GLASS, BULB = "R16Glazing", "R16Opal"
INSTANCES = {
    **{LIB + "/MI_" + shade + "Glass": (SURFACE, GLASS) for shade in ("", "Light", "Dark", "Blue")},
    PLAZA + "/MI_MSI_Opal": (SURFACE, BULB),
    "/Game/Germania/MI_glass": (COLOR, GLASS),
    "/Game/Germania/MI_reflect": (COLOR, GLASS),
    STREET: (COLOR, GLASS),
}
MASTERS = {
    DISPLAY: "display", SURFACE: "surface", COLOR: "color", PALETTE: "palette",
    PLAZA + "/M_MSI_Smoke": "pane",
    FRED + "LanternGlass": "pane", FRED + "LanternOpal": "bulb", FRED + "RoadwayLens": "road",
}
for district in ("Downtown", "CityBlocks"):
    prefix = f"/Game/World/Regional/{district}/"
    MASTERS[prefix + "M_Fred_LanternGlass_ISM_3def350b7d2c"] = "pane"
    MASTERS[prefix + "M_Fred_LanternOpal_ISM_1602dc8fac68"] = "bulb"
    if district == "CityBlocks":
        MASTERS[prefix + "M_Fred_RoadwayLens_ISM_69d15773eed6"] = "road"


def packages():
    return set(MASTERS) | set(INSTANCES) | {TEXTURE}


def inputs():
    return {p.name: digest(p) for p in (
        FIELD, Path(__file__), Path(__file__).with_name("light.py"),
        Path(__file__).with_name("light_run.py"), Path(__file__).with_name("light_stock.py"),
    )}


# Solar.B is the vertical component of the sequenced unit direction. The nearby
# light pool uses this exact curve. F10 dusk and dawn sample about 60 percent.
TWILIGHT = "float lamp = 1.0 - smoothstep(-.03, .25, Solar.z);\n"
LAMP = {
    "bulb": TWILIGHT + "return float3(1., .56, .25) * (7.2 * lamp);",
    "road": TWILIGHT + "return float3(1., .68, .42) * (5.0 * lamp);",
    "pane": TWILIGHT + "return lerp(float3(.22,.253,.263), float3(2.15,1.14,.405), lamp);",
}

# Linear #253d46 and roughness .115, read from UV1/UV2 at 715 Lee.
# Keep this branch free of implicit derivatives. The mip footprint below
# is calculated before the branch, so a mixed quad can skip both samples.
MASK = """
float4 delta = abs(float4(Paint.rgb, Finish) - float4(.01850, .046665, .061246, .115));
[branch] if (any(delta > .0004)) return float3(0.,0.,0.);
"""
FOOTPRINT = """
float3 P = Wall.xyz * .01;
float3 px = ddx(P), py = ddy(P);
float lod = max(0., .5 * log2(max(1.e-8, max(dot(px,px),dot(py,py))) * 4900.));
"""

# Sideways and vertical components of the reflected ray equal those of
# the continuation into the room for upright glazing. Limit at grazing views.
WINDOW = """
float cosine = saturate(dot(Eye.xyz, Face.xyz));
float2 right = float2(Face.y, -Face.x);
float2 slope = -float2(dot(Eye.xy, right), Eye.z) / max(.35,cosine);
float front = dot(P.xy, right);
float block = dot(P.xy, Face.xy);
float2 back = float2(front + .19*block, P.z) + .16 * slope;
float2 opposite = float2(front + .49*block, 1.8) + float2(12.,15.) * slope;
float2 mapUV = float2(opposite.x / 36., clamp((18. - opposite.y)/22.,.045,.955));
float2 image = Texture2DSampleLevel(Field, FieldSampler, mapUV, max(lod,2.3)).rg;
float2 fabric = Texture2DSampleLevel(Field, FieldSampler, back * float2(.0625,-.0833333), lod).ba;
float storm = smoothstep(.54,1.,Coverage);
float day = smoothstep(-.16,.32,Solar.z);
float edge = 1. - cosine;
float fresnel = .54 + 1.16 * edge*edge*edge;
float3 skyHue = lerp(float3(.31,.51,.74), float3(.48,.53,.57),storm);
float evening = saturate(1. - abs(Solar.z - .045)*5.5);
skyHue += (1. - storm) * evening * float3(.43,.13,.055);
float3 outside = skyHue * ((.019 + day * .27) * image.r);
outside += float3(.085,.042,.017) * image.g * lamp;
float3 inside = float3(.056,.049,.040) * day * fabric.x;
float occupation = smoothstep(.15,.64,fabric.y);
float vitality = .006 + occupation * (.31 + .34 * fabric.y);
float lights = saturate(lamp + storm * (.09 + .11*evening));
float3 hue = lerp(float3(1.,.41,.145), float3(.96,.73,.49), saturate(fabric.y*1.16));
inside += hue * lights * vitality * (.19 + 1.17 * fabric.x);
"""


def glass(kind):
    body = FOOTPRINT + (MASK if kind == "palette" else "") + TWILIGHT + WINDOW
    if kind == "display":
        # Preserve the three 3L instance swatches. The original reflection
        # carried its noon brightness into the night independent of Solar.
        body += "outside *= .53 + 2.2*SkyTint.rgb;\ninside *= .72 + 2.4*ShopTint.rgb;\n"
    return body + "return outside * fresnel + inside * (.3 + .7 * cosine);"
