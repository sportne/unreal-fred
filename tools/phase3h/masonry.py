"""Original tileable 3H materials for Market Square's seats, stairs and walks.

Run with Python and NumPy from any directory. Wilson's October 2022 steps,
the museum overview and Dawn Bowen's 2007 view inform the warm/dark rowlocks,
paler paving and grey stair units. Their photographs are visual references
only. No photograph or third-party texture enters the tiles. Dimensions,
tones, joint layouts and wear are estimates, in metres and linear RGB.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'Saved/research/lidar/packages'),
                str(ROOT / 'tools/phase3b')]
import numpy as np
from brick_maps import N, field, png, smooth

DEST = ROOT / 'Art/MarketSquare/Surfaces'
# UV remapping on seats also allows 10 cm rows for pavers on horizontal faces.
# Stairs use one stone row per tread, rescaled for the upper and church flights.
SIZE = {'Brick': (2.40, 1.92), 'Stone': (3.60, 2.48), 'Walk': (4., 4.)}


def course(x, y, cols, rows, width, depth, stagger=True):
    """Distance from both joints with indices wrapped at the repeat."""
    v = y * (rows/depth)
    j = np.floor(v).astype(int) % rows
    u = x * (cols/width) + ((j % 2) * .5 if stagger else 0.)
    i = np.floor(u).astype(int) % cols
    a = (.5 - abs(u % 1 - .5)) * (width/cols)
    b = (.5 - abs(v % 1 - .5)) * (depth/rows)
    return j, i, a, b


def brick(rng, x, y, dust, grain, fleck, wash, cloud):
    """Fired clay stretchers with a few overfired and sand-faced bricks."""
    j, i, a, b = course(x + .0016*fleck + .0008*grain,
                        y + .0011*wash + .0009*grain, 12, 24, *SIZE['Brick'])
    # Radius worn into corners, then scattered chips extending into the face.
    chip = smooth((.65*grain + .55*fleck - .48)/.37)
    d = (np.minimum(a, b) - .0018*smooth(1 - abs(a-b)/.008)
         + .00075*dust - chip*.003)
    body = smooth((d-.0023)/.0034)
    rise = smooth((d-.0009)/.0069)
    palette = np.array([(.190,.058,.033), (.218,.081,.047), (.141,.043,.030),
                        (.194,.065,.040), (.154,.052,.036), (.208,.067,.041),
                        (.170,.050,.029), (.114,.047,.039), (.237,.095,.058)])
    key = rng.choice([0,0,1,2,3,3,4,5,6,7,8], (24,12))
    fired = palette[key[j,i]]
    tone = rng.uniform(.93,1.08,(24,12))[j,i]
    grain_tone = 1 + .071*cloud + .087*wash + .07*fleck + .096*grain + .07*dust
    face = fired * (tone*grain_tone)[:,:,None]
    salt = smooth((wash*.5 + fleck*.46 + grain*.26 - .37)/.42)
    face += np.array([.049,.045,.036]) * salt[:,:,None]
    mortar = np.array([.274,.207,.151]) * (1+.14*dust+.11*grain+.12*cloud)[:,:,None]
    rgb = (mortar + (face-mortar)*body[:,:,None]) * (.78+.22*rise)[:,:,None]
    height = .0036*rise + .00032*fleck + .00020*grain + .00011*dust - .0006*chip
    rough = .927-.074*body+.044*fleck+.033*grain+.028*dust
    return rgb, height, rough


def stone(rng, x, y, dust, grain, fleck, wash, cloud):
    """Grey cut stone with a slightly worn nosing, rust freckles and fine pits."""
    j, i, a, b = course(x+.001*grain+.0016*wash, y+.00075*fleck,
                        4, 8, *SIZE['Stone'])
    d = np.minimum(a,b) + .001*dust
    rise = smooth((d-.0015)/.009)
    seam = smooth((d-.001)/.005)
    tint = rng.uniform(-1,1,(8,4))[j,i]
    tone = rng.uniform(.95,1.05,(8,4))[j,i]
    iron = smooth((wash*.52 + fleck*.4 + grain*.4 - .39)/.47)
    pits = smooth((dust*.78 + grain*.6 - .58)/.32)
    # Deliberately modest seams. Avoid broad dark stripes on the vertical faces.
    edge = .55 + .45*seam + .085*seam*(1-smooth(d/.024))
    grain_tone = 1+.045*cloud+.059*wash+.043*fleck+.064*grain+.088*dust-.25*pits
    rgb = np.dstack((.294+.018*tint,.286+.008*tint,.273-.01*tint))
    rgb *= (tone*edge*grain_tone)[:,:,None]
    rgb -= np.array([.017,.047,.060]) * (iron*rise)[:,:,None]
    height = .0029*rise + .00044*fleck + .00029*grain + .00015*dust - .0007*pits
    rough = .842+.037*fleck+.030*grain+.041*dust+.047*(1-rise)
    return rgb, height, rough


def walk(rng, x, y, dust, grain, fleck, wash, cloud):
    """Warm concrete, tooled slab joints and faint broom marks."""
    j, i, a, b = course(x+.0009*grain,y+.0009*fleck,2,2,*SIZE['Walk'],False)
    d = np.minimum(a,b) + .0012*dust
    groove = smooth((d-.0007)/.007)
    rise = smooth((d-.001)/.013)
    # Fine brush marks diminish around the rolled edges.
    brush = rng.uniform(-1,1,(y.shape[0],1)) * (.6+.4*wash) * smooth(d/.033)
    pebbles = smooth((dust*.62 - grain*.57 - .45)/.45)
    tint = rng.uniform(.975,1.025,(2,2))[j,i]
    tone = (1+.048*cloud+.051*wash+.043*fleck+.063*grain+.070*dust+
            .033*brush-.24*pebbles)
    edge = (.47+.53*groove)*(1+.057*(1-smooth(d/.039)))
    rgb = np.array([.356,.313,.27]) * (tint*edge*tone)[:,:,None]
    height = (.0039*rise + .00042*fleck + .00027*grain + .00022*dust +
              .00023*brush - .00065*pebbles)
    rough = .888+.033*fleck+.021*grain+.041*dust+.021*brush
    return rgb, height, rough


def generate(folder=DEST):
    folder.mkdir(parents=True, exist_ok=True)
    for seed, (key, surface) in enumerate(zip(SIZE, (brick,stone,walk)), 9073):
        rng = np.random.default_rng(seed)
        w, h = SIZE[key]
        x = (np.arange(N)+.5)[None,:] * (w/N)
        y = (N-.5-np.arange(N))[:,None] * (h/N)
        fields = [field(rng, n) for n in (512,235,68,14,4)]
        color, relief, rough = surface(rng,x,y,*fields)
        # Central differences wrap at the repeat. Texture +V points down,
        # matching Unreal's DirectX convention with Flip Green disabled.
        def slope(axis, length):
            return (np.roll(relief,1,axis)-np.roll(relief,-1,axis))*(N/(2*length))
        normal = np.dstack((slope(1,w), slope(0,h), np.ones_like(relief)))
        normal /= np.linalg.norm(normal,axis=2,keepdims=True)
        assert np.isfinite(normal).all() and color.min()>0 and color.max()<1
        assert .6<rough.min() and rough.max()<1.06
        rough = np.minimum(.99, rough)
        srgb = np.where(color<=.0031308, 12.92*color, 1.055*color**(1/2.4)-.055)
        png(folder / f'T_MS_{key}_C.png', np.dstack((srgb,rough)))
        png(folder / f'T_MS_{key}_N.png', normal*.5+.5)


if __name__ == '__main__':
    generate()
