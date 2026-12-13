"""Generate original repeating exterior finishes for Market Square 3L.1.

Run with NumPy and Pillow. Each tile spans 1.6 m on both axes. RGB is a
neutral sRGB multiplier, A a linear roughness multiplier. Decode both and
multiply by 2 and the material's pigment or roughness. Normals are DirectX.
The generator consumes no third-party artwork or image data.
"""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/'Art/MarketSquare/3L/Surfaces'
SIZE = 1024
PITCH_MM = 1600 / SIZE
AXIS = (np.arange(SIZE, dtype=np.float32) + .5) / SIZE
U, V = AXIS[None, :], AXIS[:, None]
TAU = 2 * np.pi


def ramp(x):
    t = np.clip(x, 0, 1)
    return t*t*(3-2*t)


def field(rng, nx, ny=None, u=U, v=V):
    """Cubic value noise on the torus, optionally warped by other fields."""
    ny = ny or nx
    a = rng.uniform(-1, 1, (ny, nx)).astype('f')
    # Stagger cell origins so broad flat spots never coincide at tile edges.
    x, y = u*nx + np.float32(rng.random()), v*ny + np.float32(rng.random())
    i, j = np.floor(x), np.floor(y)
    fx, fy = ramp(x-i), ramp(y-j)
    i, j = i.astype('i') % nx, j.astype('i') % ny
    I, J = (i+1) % nx, (j+1) % ny
    return ((1-fy)*((1-fx)*a[j, i] + fx*a[j, I])
            + fy*((1-fx)*a[J, i] + fx*a[J, I]))


def wood(rng):
    """Painted joinery with long growth rings and shallow brush drag."""
    # Vertical grain follows the predominant jambs, stiles and painted
    # boarding. Bend around a few knots, keeping contrast low under paint.
    warp = .008*field(rng, 10, 3) + .002*field(rng, 19, 6)
    knot = 0.
    for x, y, r in ((.128, .205, .012), (.359, .676, .009), (.705, .421, .016),
                    (.921, .852, .012), (.542, .943, .007)):
        dx, dy = ((U-x+.5) % 1-.5)/r, ((V-y+.5) % 1-.5)/(2*r)
        rr = dx*dx + dy*dy
        warp -= dx*r*.83*np.exp(-rr/6)
        knot += np.exp(-rr) * (.65+.35*np.cos(rr*10))
    p = U + warp
    curls = np.sin(TAU*(76*p + field(rng, 18, 4, p)*.38))
    late = ramp((curls-.18)*1.24) * (.65+.35*field(rng, 21, 8))
    cut = field(rng, 119, 10, p)
    bands = field(rng, 23, 5, p)
    drag = field(rng, 322, 18, U+.09*warp)
    pores = field(rng, 490)
    pigment = (.066*bands + .042*cut - .042*late - .084*knot
               + .043*drag + .02*pores + .028*field(rng, 6))
    return (pigment, .064*cut + .062*drag + .048*pores + .072*late,
            .65*bands + .40*cut - .31*late - .29*knot + .187*drag + .094*pores)


def panel(rng):
    """Rolled enamel and stucco. Leave board seams to the modeled profiles."""
    bloom = field(rng, 8, 5)
    wear = field(rng, 21, 16)
    pigment = field(rng, 60)
    stipple = field(rng, 342)
    orange_peel = field(rng, 156)
    # Fine rain streaks break up large fascia faces, without baked shadows.
    streak = field(rng, 85, 6, U+.0009*field(rng, 9))
    streak = ramp((streak-.04)*1.62) * (.65+.35*field(rng, 16, 5))
    dry = ramp((wear*.65+bloom*.32+.23*pigment+.11*stipple-.19)*2.1)
    return (.067*bloom+.039*wear+.024*pigment+.024*stipple-.057*streak+.04*dry,
            -.078*bloom+.123*dry+.070*stipple-.072*streak+.057*orange_peel,
            .72*bloom+.30*wear+.138*pigment+.115*stipple-.126*streak+.132*orange_peel)


def stone(rng):
    """Pale cut stone with interrupted bedding, inclusions and open pores."""
    grain = field(rng, 182)
    grit = field(rng, 428)
    p = V + .026*field(rng, 6, 5)+.008*field(rng, 22)+.002*field(rng, 63)
    bed = field(rng, 5, 14, U, p)
    shell = field(rng, 15, 36, U, p)
    cloud = field(rng, 9)
    chip = field(rng, 51)
    v = .65*shell+.37*bed+.16*chip+.09*grain
    pale = ramp((v-.34)*5)
    pores = ramp((.58*grain+.34*grit+.29*chip-.36)*4.6)
    patina = ramp((.61*cloud+.30*shell+.21*chip+.12*grit-.12)*3.3)
    return (.088*cloud+.058*bed+.064*chip+.063*grain+.037*grit
            +.065*pale-.20*pores-.116*patina, .076*chip+.055*grain
            +.058*grit+.102*pores+.107*patina-.048*pale,
            .85*cloud+.62*bed+.28*chip+.229*grain+.144*grit+.19*pale-.94*pores)


def canvas(rng):
    """Soft dye fade, tension ripples and an alternating over-under weave."""
    fade = field(rng, 9, 4)
    thread = field(rng, 216, 14)
    weft = field(rng, 18, 206)
    ribs = field(rng, 20, 6, U+.007*field(rng, 5, 4))
    fleck = field(rng, 403)
    # Resolve the stylized woven bundles over ~5 texels for clean minification.
    u = np.cos(TAU*(192*U+.21*field(rng, 9, 12)))
    v = np.cos(TAU*(192*V+.22*field(rng, 14, 9)))
    weave = u*v + .32*(u+v)
    return (.069*fade+.048*ribs+.025*thread+.022*weft+.046*weave+.022*fleck,
            -.077*fade+.064*thread+.047*weft-.069*weave,
            1.8*fade+1.44*ribs+.132*thread+.082*weft+.167*weave+.067*fleck)


def channels(finish, seed):
    tone, matte, relief = finish(np.random.default_rng(seed))
    # Center each multiplier in linear space before the RGB transfer curve.
    color = np.clip(.5+tone-tone.mean(), .19, .72)
    rough = np.clip(.5+matte-matte.mean(), .25, .75)
    grey = 1.055*color**(1/2.4)-.055
    packed = np.dstack((grey, grey, grey, rough))
    # Height is millimeters. U points right and V points down the PNG.
    dx, dy = [(np.roll(relief, 1, k)-np.roll(relief, -1, k))/(2*PITCH_MM)
              for k in (1, 0)]
    norm = np.dstack((dx, dy, np.ones_like(dx)))
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    return packed, .5*norm+.5, relief


SEEDS = {wood: 84083, panel: 70783, stone: 98183, canvas: 23313}


def generate():
    ART.mkdir(parents=True, exist_ok=True)
    for finish, seed in SEEDS.items():
        packed, normal, _ = channels(finish, seed)
        for label, data in [('C', packed), ('N', normal)]:
            im = Image.fromarray(np.rint(255*data).astype('uint8'))
            im.save(ART/f'T_{finish.__name__.title()}_{label}.png')


if __name__ == '__main__':
    generate()
