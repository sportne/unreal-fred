"""Original iron, concrete and cast tread atlas for lids_seed.py.

Four square tiles in Blender's lower-left UV convention, each with
padding beyond the footprint. All drawing takes place in metres.
"""
import bpy
import numpy as np

from lids import PROFILES

SIZE = 1024


def span(kind):
    return max(PROFILES[kind][:2])*1.08


def tile(kind, rng):
    n = SIZE
    j, i = np.mgrid[:n, :n]
    x, y = (v+.5-n/2 for v in (i, j))
    x, y = x*span(kind)/n, y*span(kind)/n
    r = np.hypot(x, y)
    w, d, diameter = PROFILES[kind]
    radius = diameter/2
    s = r/radius
    small = kind in ('Patch', 'Plate')

    def noise(step):
        h = rng.standard_normal((n//step+2, n//step+2))
        ii, jj = i//step, j//step
        u, v = i%step/step, j%step/step
        return ((1-v)*((1-u)*h[jj,ii]+u*h[jj,ii+1]) +
                v*((1-u)*h[jj+1,ii]+u*h[jj+1,ii+1]))

    def fade(z):
        return z.clip(0, 1)

    def band(z, width):
        return np.exp(-(z/width)**2)

    def mix(a, b, weight):
        return a+(b-a)*weight[...,None]

    cloud, fleck, pit, grain = noise(96), noise(15), noise(3), noise(1)
    stain = cloud+.61*noise(36)+.33*fleck+.19*pit+.1*grain
    grit = 8*fleck+10*pit+11*grain+11*(grain>1.45)-24*(pit < -1.35)
    # Rust catches in the seam and pits. Rolling contact polishes the ribs.
    iron = {'Road': (81,78,75), 'Apron': (79,69,60),
            'Plate': (53,51,49), 'Patch': (59,56,53)}[kind]
    oxide = {'Road': (116,78,61), 'Apron': (113,69,48),
             'Plate': (106,70,53), 'Patch': (105,65,42)}[kind]
    patina = {'Road': .31, 'Apron': .79, 'Plate': -.07, 'Patch': -.12}[kind]
    rust = fade(patina+.45*stain+.32*band(s-.865, .05)-.11*pit)
    body = mix(np.array(iron), np.array(oxide), rust)
    body += (grit+6*cloud+4*noise(7))[...,None]

    # A virtual height field gives soft wear and occlusion inside the
    # rolled rim. It does not add a raised lip to the walkable surface.
    turn = {'Road': .23, 'Apron': .75, 'Plate': -.12, 'Patch': -.34}[kind]
    a, b = x*np.cos(turn)+y*np.sin(turn), y*np.cos(turn)-x*np.sin(turn)
    if kind == 'Apron':
        # Broken rings of bars around a plain central boss.
        theta = np.arctan2(b, a)
        course = np.rint(s/.127)
        radial = .034-abs(s-.127*course)
        gaps = abs(np.cos((course*3+1)*theta+course*.47))
        tread = np.minimum(radial, .08*(gaps-.31))
        tread = np.minimum(tread, s-.18)
    elif kind == 'Patch':
        tread = np.minimum(.028-abs(s-.52), abs(b)/radius-.045)
    else:
        # A staggered grid of blunted diamonds.
        pitch = radius*(.156 if small else .126)
        u, v = (a+b)/pitch, (a-b)/pitch
        p, q = abs(u-np.rint(u)), abs(v-np.rint(v))
        tread = .125*np.minimum(.35-np.maximum(p,q), .60-p-q)
        tread = np.minimum(tread, s-.165)
    tread = np.minimum(tread, .685-s)
    tread = np.maximum(tread, .013-abs(s-.733))
    tread = np.maximum(tread, .012-abs(s-.126))
    # Two opposed dark lifting recesses, with rounded ends.
    hole = np.hypot(np.maximum(abs(a)-.05*radius, 0), abs(b)-.615*radius)/radius-.035
    tread = np.minimum(tread, hole-.039)
    wear = .0018*pit+.0012*grain
    relief = fade(.5+(tread+wear)/.013)-1.6*fade(.5-(hole+wear)/.017)
    gy, gx = np.gradient(relief)
    bright = 24*relief + 98*(gy-gx)
    bright -= 17*band(tread+.009, .012)+14*band(hole-.006, .014)
    bright += 39*band(s-.799, .009)+24*band(s-.914, .008)
    bright -= 32*band(s-.848, .031)+21*band(s-.964, .006)
    body += bright[...,None]
    body *= (1-.76*fade(.5-(hole+wear)/.009))[...,None]
    body *= (1-.69*fade((.022-abs(s-.854))/.009))[...,None]
    body *= (1-.64*fade((s-.967)/.024))[...,None]

    if small:
        edge = np.minimum(w/2-abs(x), d/2-abs(y))
        stain = fade(.39+.42*stain+.33*band(s-1, .14))
        if kind == 'Patch':
            surround = mix(np.array([173,172,164]), np.array([131,131,126]), stain)
            surround += (grit-18*(fleck+pit < -2.1)+7*noise(32))[...,None]
        else:
            surround = mix(np.array([141,139,128]), np.array([87,94,89]), stain)
            surround += (grit+6*noise(55)-24*band(edge-.015, .002))[...,None]
            surround += (18*band(edge-.011, .0017))[...,None]
        surround -= (56*band(s-1,.042)+62*band(edge,.009))[...,None]
        body = mix(body, surround, fade((s-.99)/.014))
    return body.clip(7, 255)/255


def draw(path):
    rng = np.random.default_rng(40303)
    pixels = np.ones((SIZE*2, SIZE*2, 4), dtype='f')
    for i, kind in enumerate(PROFILES):
        x, y = (i%2)*SIZE, (i//2)*SIZE
        pixels[y:y+SIZE, x:x+SIZE, :3] = tile(kind, rng)
    image = bpy.data.images.new('Lids', width=SIZE*2, height=SIZE*2, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.file_format = 'PNG'
    image.filepath_raw = str(path)
    image.save()
    bpy.data.images.remove(image)
