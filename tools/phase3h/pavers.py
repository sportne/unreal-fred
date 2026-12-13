"""Build independent tileable court surfaces. Run python tools/phase3h/pavers.py.

Original procedural materials. Local visual comparisons only: the museum's
undated paving image, Lakelyn R. Wiley's 2018 reverse view and Billy Wilson's
October 2022 views (CC BY-NC 2.0). No reference pixels are inputs. Course
sizes, wear, colors and individual stone outlines are estimates in metres.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'Saved/research/lidar/packages'),
                str(ROOT / 'tools/phase3b')]
import numpy as np
from brick_maps import N, field, png, smooth

SIZE = {'Panel': 2.61, 'Cobble': 2.79, 'Soil': 2.61}
WELL = 1.90
OUT = ROOT / 'Art/MarketSquare/Surfaces'


def panel(rng, x, y, fine, grit, speck, mark, wash, well=False):
    # One full panel, UV center at (.5,.5). Twenty-four short ends and a
    # lengthwise unit on either side give 28 short widths across the panel.
    w = SIZE['Panel'] / 28
    a = (x + .0009*grit + .0014*speck + .0011*mark) % SIZE['Panel'] / w
    b = (y + .0009*fine + .0015*mark + .0012*wash) % SIZE['Panel'] / w
    rim_x = (a < 2) | (a >= 26)
    rim = rim_x | (b < 2) | (b >= 26)
    if well:
        # Wilson's 2022 view shows a second straight, darker course around
        # the opening. Twenty ends along each short run, 24 across the caps.
        half = WELL/(2*w)
        cap = abs(b-14) > half
        ends = (b-14+half)*10/half
        du = np.where(cap, .5-abs(a%1-.5), abs(a-14)-half)
        dv = np.where(cap, abs(b-14)-half, (.5-abs(ends%1-.5))*half/10)
        body = np.where(cap, np.floor(a)+32*(b>14), 64+np.floor(ends)+32*(a>14))
    else:
        # A 45 degree lattice. Two horizontal cells followed by two vertical
        # cells across each diagonal. Both halves share one unit id and tint.
        p = (a+b-4)*(17/24)
        q = (b-a)*(17/24)
        i, j = np.floor(p).astype(int), np.floor(q).astype(int)
        k = (i-j) % 4
        i -= k == 1
        j -= k == 2
        horizontal = k < 2
        du = np.minimum(p-i, 1+horizontal-(p-i))
        dv = np.minimum(q-j, 2-horizontal-(q-j))
        body = i*40+j+20
    cut = np.minimum(12-abs(a-14), 12-abs(b-14))
    du = np.where(rim, np.where(rim_x, 1-abs(a%2-1), .5-abs(a%1-.5)),
                  np.minimum(du, cut))
    dv = np.where(rim, np.where(rim_x, .5-abs(b%1-.5), 1-abs(b%2-1)), dv)
    key = np.where(rim, 1600 + np.floor(a/np.where(rim_x, 2, 1))*32
                   + np.floor(b/np.where(rim_x, 1, 2)), body).astype(int)
    # Fired red clay with a few reducing-fired, smoky faces. Edges around
    # each panel are warmer and cleaner than the walked herringbone field.
    dark = rng.random(2600)[key] < .15
    temper = rng.uniform(-1, 1, 2600)[key]
    value = rng.uniform(.74, 1.26, 2600)[key]
    red = np.where(rim, .271, np.where(dark, .122, .221))
    green = np.where(rim, .102, np.where(dark, .065, .077))
    blue = np.where(rim, .065, np.where(dark, .053, .049))
    face = np.dstack((red+.019*temper, green+.011*temper, blue+.004*temper))
    if well:
        face[~rim] = np.array([.113,.056,.035]) + temper[~rim,None]*[.016,.008,.005]
    margin = w*np.minimum(du, dv) - .0025*smooth(1-abs(du-dv)/.072)
    margin += .0013*fine + .0008*grit - .0035*smooth((-speck-.47)*3.)
    edge = smooth((margin-.0013)/.0043)
    bevel = smooth((margin-.0006)/.007)
    pores = smooth((fine+.68*grit-.92)/.38)
    stain = smooth((mark-.25*wash-.28)/.68)
    shade = value*(1+.07*speck+.09*grit+.09*fine+.052*wash-.21*pores-.15*stain)
    face *= shade[..., None]
    joint = np.array([.069,.055,.041])*(1+.24*fine+.15*grit)[..., None]
    rgb = joint + (face-joint)*edge[..., None]
    h = (.0036 + .00045*temper)*bevel + .00025*speck + .00016*grit + .0001*fine
    rough = .919-.073*edge+.026*speck+.024*fine+.026*temper
    return rgb, h, rough


def cobble(rng, x, y, fine, grit, speck, mark, wash):
    # Unequal granite setts, roughly six rows across the 0.93 m gray strip.
    # Row boundaries ripple together, leaving connected joints at tile edges.
    size = SIZE['Cobble']
    rows = 18
    dy = size/rows
    v = (y+.021*mark+.014*wash+.006*speck+.002*grit) % size
    row = np.floor(v/dy).astype(int)
    u = (x+.018*field(rng, 12)+.008*speck+.003*grit) % size
    offset = rng.uniform(0, size, rows)
    left, width, stone = np.empty_like(u), np.empty_like(u), np.empty_like(row)
    for r in range(rows):
        pick = row == r
        n = rng.integers(12, 17)
        limits = np.cumsum(np.r_[0., rng.uniform(.69,1.31,n)])
        limits *= size/limits[-1]
        at = (u[pick] + offset[r]) % size
        col = np.searchsorted(limits, at, side='right')-1
        left[pick] = at-limits[col]
        width[pick] = limits[col+1]-limits[col]
        stone[pick] = 16*r+col

    def per_stone(lo, hi):
        return rng.uniform(lo, hi, 16*rows)[stone]

    radius = per_stone(.021,.052)
    px = np.minimum(left, width-left)
    py = .5*dy-abs(v % dy-.5*dy)
    edge = np.minimum(np.minimum(px,py),
                      radius-np.hypot(np.maximum(radius-px,0),np.maximum(radius-py,0)))
    edge += .0031*grit + .0016*fine
    edge -= per_stone(.0025,.0075)
    mask = smooth(edge/.006)
    shoulder = smooth((edge+.003)/.017)
    crown = smooth(edge/.057)
    tint = per_stone(-1,1)
    value = per_stone(.68,1.29)
    vein = smooth((.68*speck + .37*grit + .38*mark-.48)/.32)
    face = np.dstack((.265+.026*tint,.273+.012*tint,.29-.025*tint))
    face *= (value*(1+.16*fine+.14*grit+.12*speck+.09*wash+.17*vein))[..., None]
    joint = np.array([.093,.082,.069])*(1+.30*fine+.21*grit+.17*mark)[...,None]
    rgb = (joint + (face-joint)*mask[...,None])*(.84+.16*shoulder)[...,None]
    h = (per_stone(.004,.009)*shoulder + .003*crown +
         .00049*speck + .00039*grit + .00028*fine)
    rough = .936 - .168*shoulder+.055*grit+.037*tint
    return rgb, h, rough


def soil(rng, x, y, fine, grit, speck, mark, wash):
    # Narrow chips lie at varying angles over dark, finely broken mulch.
    s = SIZE['Soil']
    chips, relief = np.zeros_like(fine), np.zeros_like(fine)
    for grid in (76, 47, 32):
        a, b = (x % s)*(grid/s), (y % s)*(grid/s)
        def noise():
            return rng.random((grid,grid))[b.astype(int),a.astype(int)]
        angle = noise()*np.pi
        u = a%1-.5+.26*(noise()-.5)
        v = b%1-.5+.26*(noise()-.5)
        p = (u*np.cos(angle)+v*np.sin(angle))/(.14+.18*noise())
        q = (u*np.sin(angle)-v*np.cos(angle))/(.038+.054*noise())
        shape = smooth((1.16-np.hypot(p,q)+.22*grit)*2.8)
        chips += shape*np.where(noise()<.12,1.,.11)*(noise()+.52)
        relief += shape*.0013
    scatter = .8+.31*fine+.46*grit+.26*speck+.13*mark+.13*wash
    base = np.array([.069,.039,.022])*np.maximum(.2,scatter)[...,None]
    rgb = base + np.array([.225,.128,.046])*chips[...,None]
    h = .00054*fine+.0011*grit+.0021*speck+.003*mark+relief
    # One continuous tile across the rim and soil meshes. The texture's
    # straight inner course ends exactly at the 1.90 m opening.
    clay, top, rough = panel(rng, x, y, fine, grit, speck, mark, wash, well=True)
    d = WELL/2 - np.maximum(abs(x%s-s/2),abs(y%s-s/2))
    inner = smooth(d/.004)
    color = clay + (rgb-clay)*inner[...,None]
    return color, top+(h-top)*inner, rough+(.91+.042*grit-.043*chips-rough)*inner


def generate(folder=OUT):
    folder.mkdir(exist_ok=True, parents=True)
    for seed, make in enumerate((panel, cobble, soil), start=220418):
        key = make.__name__.capitalize()
        span = SIZE[key]
        rng = np.random.default_rng(seed)
        u = (np.arange(N)+.5)*(span/N)
        rgb, h, rough = make(rng, u[None,:], u[:,None],
                             *(field(rng,k) for k in (732,298,92,21,5)))
        assert np.isfinite(rgb).all() and np.isfinite(h).all() and np.isfinite(rough).all()
        color = 1.055*np.maximum(rgb, .0031308)**(1/2.4)-.055
        png(folder/f'T_MS_{key}_C.png', np.dstack((color,rough)))
        # DirectX tangent frame, positive green points down the PNG rows.
        def slope(axis):
            return (np.roll(h,1,axis)-np.roll(h,-1,axis))*(N/(2*span))
        normal = np.dstack((slope(1), slope(0), np.ones_like(h)))
        normal /= np.linalg.norm(normal, axis=2, keepdims=True)
        png(folder/f'T_MS_{key}_N.png', normal*.5+.5)
        print(key, span, rgb.mean(axis=(0,1)), 'height mm', h.min()*1e3, h.max()*1e3)


if __name__ == '__main__':
    generate()
