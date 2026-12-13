"""Generate original 3M street materials using NumPy and Pillow.

Asphalt repeats in 4 m. Curb repeats in 1.5 m or 2 m on the gutter.
Decode RGB from sRGB, take roughness directly from alpha and multiply
both by 2 and the specified swatch. Normal maps use Unreal's DirectX
convention. No reference image pixels are used in the generator.
"""
from pathlib import Path
import runpy

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/'Art/MarketSquare/3M/Surfaces'
shared = runpy.run_path(str(ROOT/'tools/phase3l/surfaces.py'))
SIZE, U, V, field, ramp = (shared[k] for k in ('SIZE','U','V','field','ramp'))


def aggregate(rng, n):
    """Weathered chip faces with differing pigment and depth per stone."""
    # The angular profile is cut out of a rotated superellipse. Keep chips
    # within their cells for cheap sampling. Warp boundaries to avoid a grid.
    x = n*U + .55*field(rng, n//3) + .22*field(rng, n)
    y = n*V + .55*field(rng, n//3) + .22*field(rng, n)
    i, j = np.floor(x), np.floor(y)
    u, v = x-i-.5, y-j-.5
    index = j.astype('i') % n, i.astype('i') % n

    def sample(lo, hi):
        return rng.uniform(lo, hi, (n, n)).astype('f')[index]

    ang = sample(0, np.pi)
    cs, sn = np.cos(ang), np.sin(ang)
    a = cs*u+sn*v
    b = (cs*v-sn*u)*sample(1, 1.7)
    r = (abs(a)**3 + abs(b)**3)**(1/3)
    chip = ramp((sample(.19, .48) - r)*5.2)
    return chip, chip*sample(-1, 1)


def asphalt(rng):
    # Blended fines, oxidized binder and small polished faces. Width changes,
    # patches and painted markings belong to the site geometry.
    mottling = field(rng, 6, 7)
    wear = field(rng, 3, 9, U+.02*field(rng, 6))
    rub = field(rng, 15, 23)
    fines = field(rng, 94)
    grit = field(rng, 407)
    chip, mineral = aggregate(rng, 236)
    surface = field(rng, 532)
    nick = ramp((.67*grit+.48*fines+.43*surface-.41)*3.4)
    # Keep broad variations quiet across multiple four-metre repeats.
    # Most light scatter should come from the exposed aggregate.
    tone = (.007*mottling+.006*wear+.011*rub+.033*fines+.070*grit+
            .064*chip+.21*mineral+.046*surface-.111*nick)
    rough = -.009*wear+.037*fines+.049*surface-.084*chip+.073*nick
    relief = (.33*mottling+.24*rub+.41*fines+.43*grit+.99*chip+
              .18*surface-.86*nick)
    return tone, rough, relief


def curb(rng):
    # Fine cut aggregate with irregular pale mineral inclusions. A low
    # frequency dark wash ties pits together without baking curb edges or
    # joints into the texture, which is also used on the narrower gutter.
    fog = field(rng, 7)
    wash = field(rng, 16, 21, U+.025*field(rng, 5))
    dust = field(rng, 58)
    grit = field(rng, 204)
    tooth = field(rng, 471)
    chip, mineral = aggregate(rng, 119)
    pock = ramp((grit*.58+tooth*.32+wash*.31+dust*.25-.42)*4.8)
    aged = ramp((.56*fog+.49*wash+.32*dust+.19*tooth-.18)*2.5)
    tone = (.066*fog-.048*wash-.059*dust+.052*grit+.041*tooth+
            .052*chip+.159*mineral-.193*pock-.112*aged)
    rough = .039*dust+.056*tooth-.07*chip+.08*pock+.063*aged
    relief = (.97*fog+.39*wash+.32*dust+.22*grit+.135*tooth+
              .26*chip-.77*pock-.18*aged)
    return tone, rough, relief


SEEDS = {asphalt: 826301, curb: 826302}
SPAN_MM = {asphalt: 4000, curb: 1500}


def channels(finish, seed):
    tone, rough, height = finish(np.random.default_rng(seed))
    linear = np.clip(.5+tone-tone.mean(), .14, .80)
    alpha = np.clip(.5+rough-rough.mean(), .26, .74)
    grey = 1.055*linear**(1/2.4)-.055
    dx, dy = [(np.roll(height, 1, k)-np.roll(height, -1, k))*
              (SIZE/(2*SPAN_MM[finish])) for k in (1,0)]
    normal = np.dstack((dx,dy,np.ones_like(dx)))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return np.dstack((grey,grey,grey,alpha)), normal*.5+.5, height


def generate():
    ART.mkdir(parents=True, exist_ok=True)
    for finish, seed in SEEDS.items():
        color, normal, _ = channels(finish, seed)
        for label, data in [('C', color), ('N', normal)]:
            image = Image.fromarray(np.rint(data*255).astype('uint8'))
            image.save(ART/f'T_{finish.__name__.title()}_{label}.png')


if __name__ == '__main__':
    generate()
