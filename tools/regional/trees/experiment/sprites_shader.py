"""Code for UE material custom nodes. Dimensions are instance-local cm."""


def vertex(shapes):
    dims = ["float3(%s)" % ", ".join("%.7f" % d for d in row) for row in shapes.values()]
    return f"""
float species = floor(UV.x * .5 + .125);
float2 uv = UV - float2(2.*species, 0.);
float3 shape = species < .5 ? {dims[0]} : species < 1.5 ? {dims[1]} :
               species < 2.5 ? {dims[2]} : {dims[3]};
float3 pivot = float3(0., 0., shape.x);
float3 ray = Eye - pivot;
float radial = length(ray.xy);
float2 axis = radial > .01 ? ray.xy / radial : float2(0., 1.);
float2 pitch = normalize(float2(max(radial, .01), max(ray.z, 0.)));
float3 rightAxis = float3(axis.y, -axis.x, 0.);
float3 downAxis = float3(axis * pitch.y, -pitch.x);
float2 offset = (uv * 2. - 1.) * shape.yz;
"""


def geometry(kind):
    # Preserve the upright at street level. On steep flights, foreshorten
    # the single-view crown towards its local diameter about the crown center.
    squash = "" if kind == "Directional" else """
float overhead = smoothstep(.35, 1., pitch.y);
float scaleV = lerp(1., clamp(shape.y / (.61 * shape.z), .56, 1.12), overhead);
offset.y = (offset.y + .16 * shape.z) * scaleV - .16 * shape.z * pitch.x;
"""
    return squash + "return pivot + offset.x * rightAxis + offset.y * downAxis;"


def lookup(kind):
    if kind == "Sprite":
        return """
// One broadside source per species. Remove the exposed stem in plan view.
return float4(uv, 4. * species, smoothstep(.45, .92, pitch.y));
"""
    return """
float az = frac(atan2(rightAxis.y, rightAxis.x) * .15915494309) * 8.;
float altitude = atan2(pitch.y, pitch.x) * 1.9098593171;
// A single top frame in fixed XY coordinates removes the polar singularity.
float2 plan = .5 + .5 * (offset.x * rightAxis.xy + offset.y * axis) / shape.yz;
return float4(az, altitude + 4. * species, plan);
"""


# Explicit mip stops before filtering unrelated tiles together across a
# small tree's padding. At 128x128 source this still permits an 8x8 image.
MIP = """
float2 dx = ddx(uv), dy = ddy(uv);
float lod = min(4., 6.8 + .5 * log2(max(1e-6, max(dot(dx,dx), dot(dy,dy)))));
float2 texel = float2(.125, .0625);
"""

SPRITE = "float2 uv = Frame.xy;\n" + MIP + """
float4 c = Texture2DSampleLevel(Atlas, AtlasSampler, (uv+float2(0.,Frame.z))*texel, lod);
c.a *= 1. - Frame.w * smoothstep(.62, .73, uv.y);
return c;
"""

DIRECTIONAL = """
float species = floor((UV.x + .25) * .5);
float2 uv = UV - float2(2.*species, 0.);
""" + MIP + """
float2 frame = float2(Frame.x, clamp(Frame.y, 4.*species, 4.*species + 2.99999));
float2 lo = floor(frame);
float2 mixUV = frame - lo;
float nextX = lo.x >= 7. ? 0. : lo.x + 1.;
float2 a = (uv + lo) * texel;
float2 b = (uv + float2(nextX,lo.y)) * texel;
float4 x = lerp(Texture2DSampleLevel(Atlas, AtlasSampler, a, lod),
                Texture2DSampleLevel(Atlas, AtlasSampler, b, lod), mixUV.x);
float4 y;
if (lo.y >= species * 4. + 2.) {
    float2 plan = clamp(Frame.zw, .037, .963);
    y = Texture2DSampleLevel(Atlas, AtlasSampler, (plan+float2(0.,lo.y+1.))*texel, lod);
    y.a *= saturate(24. * (.5 - max(abs(Frame.z-.5),abs(Frame.w-.5))));
} else {
    float2 delta = float2(0., texel.y);
    y = lerp(Texture2DSampleLevel(Atlas, AtlasSampler, a + delta, lod),
             Texture2DSampleLevel(Atlas, AtlasSampler, b + delta, lod), mixUV.x);
}
return lerp(x, y, mixUV.y);
"""
