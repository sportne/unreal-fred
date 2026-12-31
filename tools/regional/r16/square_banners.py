"""Original hanging alley textiles, in UE cm relative to an N15 standard."""

from hashlib import sha256
from math import cos, pi, sin, sqrt
from struct import iter_unpack, pack

DEST = "/Game/World/Regional/StreetFinish"
PALETTE = "/Game/R12/M_Palette_f89342a41022"
FABRICS = {
    # Ground, arch, sky, hill, river, reflection, sun and edge binding, sRGB.
    "Tide":   ("135D63", "F8E6BC", "E4985F", "823D3D", "0C4056", "81CAC3", "FFDB83"),
    "Brick":  ("963B36", "FFEAC2", "186073", "143E46", "176D73", "AED4B8", "F8BB50"),
    "Indigo": ("203D5D", "F5DEAE", "79B7A9", "983E3A", "105665", "F9E7BB", "F9B252"),
}
ORDER = ("Tide", "Brick", "Indigo", "Tide", "Brick", "Indigo")
# The N15 shaft sits at Y=0. Its two 18 mm radius rails run along local
# +Y from 9.8 to 71.8 cm, with a stop beginning at 71.4 cm.
MID, HALF, BASE, RISE = 41, 29, 290, 218


def linear(rgb):
    def channel(value):
        c = value / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(map(channel, bytes.fromhex(rgb)))


def bands(x, column, phase):
    """Ordered elevations and ink immediately below. Breaks share vertices."""
    ground, arch, sky, hill, water, froth, gilt = range(7)
    border = 24 < abs(column) < 25
    base = gilt if border else ground
    result = [(0, ground), (5, ground), (6, gilt), (10, ground),
              (11, gilt), (22, base), (32, base)]
    # Alternating ripples extending into the field below the arch.
    for i in range(5):
        wave = 40 + i * 11 + 3.4 * sin(x * .13 + i * .83 + phase)
        result.extend([(wave, base if i < 2 else water), (wave + 2.3, froth)])
    result.append((94, water))
    # Keep the same breaks through the piers to avoid cracks along the
    # curved fabric where the printed scene meets the foot of the arch.
    sun = sqrt(max(0, 9**2 - x*x))
    pier = arch if abs(column) < 23 else base
    inks = (hill, sky, gilt, sky) if abs(column) < 18 else (pier,) * 4
    result += [(108 + 8 * cos(x * .14 + phase), inks[0]),
               (134 - sun, inks[1]), (134 + sun, inks[2]),
               (146 + sqrt(max(0, 18**2 - x*x)), inks[3]),
               (146 + sqrt(max(0, 23**2 - x*x)), pier)]
    result += [(177, base), (178.5, gilt), (187, base)]
    diamond = max(0, 6 - abs(x)) * 1.25
    result += [(195 - diamond, base), (195 + diamond, gilt),
               (207, base), (208, gilt), (212, ground), (213, gilt), (RISE, ground)]
    return result


def fabric(name):
    """Emit clockwise opaque front, reverse and rounded rail sleeves.

    Use adjacent ink regions instead of overlay triangles. Keep the fabric
    2.4 mm thick between sleeves. Both edges follow a shallow central bow.
    """
    colors = list(map(linear, FABRICS[name]))
    phase = tuple(FABRICS).index(name) * 2*pi/3
    positive = [0, 2, 4, 6, 8, 9, 11, 13, 15, 16.75, 17.7, 18, 20, 22, 22.75, 23, 24, 25, HALF]
    columns = [-v for v in reversed(positive[1:])] + positive
    raw = bytearray()

    def add(pts, ink, edge=False):
        for dx, y, z in pts:
            u = dx/5 if edge else (y+HALF)/(2*HALF)
            raw.extend(pack("<8f", dx, MID+y, BASE+z, u, 1-z/RISE, *colors[ink]))

    def surface(y, z, side):
        s = sin(pi*z/RISE)
        depth = .12 + 2.08 * max(0, 1-min(z, RISE-z)/5)
        bow = s * (2.1 + 1.35*sin(y*.18 + phase + z*.017)) + .48*s*s*sin(y*.25 - z*.083)
        return bow + side*depth, y, z

    for left, right in zip(columns, columns[1:]):
        column = (left+right)/2
        lo, hi = bands(left, column, phase), bands(right, column, phase)
        assert [i for _, i in lo] == [i for _, i in hi]
        for ((a, _), (b, ink)), ((c, _), (d, _)) in zip(zip(lo, lo[1:]), zip(hi, hi[1:])):
            assert a <= b and c <= d
            for side in (-1, 1):
                p, q = surface(left, a, side), surface(right, c, side)
                r, t = surface(right, d, side), surface(left, b, side)
                if d > c:
                    add((p, q, r)[::-side], ink)
                if b > a:
                    add((p, r, t)[::-side], ink)
            for edge, sign, low, high in ((left,-1,a,b), (right,1,c,d)):
                if edge == sign*HALF and 5 <= low < high <= RISE-5:
                    p, q = surface(edge, low, -1), surface(edge, low, 1)
                    r, t = surface(edge, high, 1), surface(edge, high, -1)
                    add((p, q, r)[::sign], 0, edge=True)
                    add((p, r, t)[::sign], 0, edge=True)

        # Continue the two skins across the top and underneath the lower rod.
        for z, direction in ((0, -1), (RISE, 1)):
            def sleeve(y, i):
                return 2.2*cos(i*pi/8), y, z + direction*2.2*sin(i*pi/8)
            for j in range(8):
                p, q = sleeve(left, j), sleeve(right, j)
                r, t = sleeve(right, j+1), sleeve(left, j+1)
                add((p, q, r)[::-direction], 0)
                add((p, r, t)[::-direction], 0)

    vertices = list(iter_unpack("<8f", raw))
    assert len(vertices) % 3 == 0
    return (vertices, [0]*(len(vertices)//3)), sha256(raw).hexdigest()
