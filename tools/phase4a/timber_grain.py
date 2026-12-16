"""Original U11 grain. Requires NumPy (bundled with Blender). No source image."""
import struct
import zlib

import numpy as np


def grain():
    # One turn of the pole by the full exposed length. Periodic across the seam.
    w, h = 512, 4096
    rng = np.random.default_rng(1103)
    u = (np.arange(w, dtype=np.float32)[None, :] + .5) / w
    v = (np.arange(h, dtype=np.float32)[:, None] + .5) / h

    def field(nx, ny, x=u):
        grid = rng.standard_normal((ny+1, nx), dtype=np.float32)
        i, j = np.floor(nx*x).astype(np.int32), (ny*v).astype(np.int32)
        a, b = nx*x-i, ny*v-j
        lo, hi = i % nx, (i+1) % nx
        return ((1-b)*((1-a)*grid[j,lo]+a*grid[j,hi]) +
                b*((1-a)*grid[j+1,lo]+a*grid[j+1,hi])).astype(np.float32)

    # Fibres bow around occasional branch scars and follow long shakes.
    x = u + .003*field(6,18) + .0009*field(19,60) + .00035*field(45,240)
    scars = np.zeros_like(x)
    for _ in range(17):
        center, high = rng.uniform(.10,.90), rng.uniform(.02,.98)
        radius = rng.uniform(.009,.023)
        s = slice(int(max(0,high-.02)*h), int((high+.02)*h))
        a, b = (u-center)/radius, (v[s]-high)*6.7/radius
        r = np.hypot(a,b)
        x[s] -= .89*radius*a*np.exp(-.45*r*r)
        scars[s] += (16*np.cos(13*r)-35)*np.exp(-.72*r*r)

    bleach = field(12,10,x) + .35*field(53,55,x)
    fibres = field(146,13,x)
    flecks = rng.standard_normal((h,w),dtype=np.float32)
    light = (11*bleach + 12*field(59,6,x) + 11*fibres +
             8*field(402,43,x) + 8*field(260,470,x) + 5*flecks + scars)
    splits = np.clip(-2.4*field(255,7,x)-3.25,0,1)
    light -= 45*splits
    # Grayed surface high on the shaft, darker wet splash zone at the foot.
    light -= 19*np.clip((.038-v)*38 + .14*bleach,0,1)
    warmth = field(6,3) - .52*bleach
    rgb = np.stack([97+light+5*warmth, 83+light, 62+light-3*warmth],axis=2)
    return np.clip(rgb[::-1],16,206).astype(np.uint8)


def write_png(path):
    def chunk(name, data):
        return (struct.pack('>I',len(data)) + name + data +
                struct.pack('>I',zlib.crc32(name+data)))

    pixels = grain()
    h, w, _ = pixels.shape
    rows = b''.join(b'\0'+row.tobytes() for row in pixels)
    with path.open("xb") as dest:
        dest.write(b'\x89PNG\r\n\x1a\n')
        dest.write(chunk(b'IHDR',struct.pack('>2I5B',w,h,8,2,0,0,0)))
        dest.write(chunk(b'IDAT',zlib.compress(rows)))
        dest.write(chunk(b'IEND',b''))
