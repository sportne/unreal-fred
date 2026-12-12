"""Generate repeatable 8-bit masonry maps from the approved color study."""
from pathlib import Path
import struct
import zlib

import numpy as np

N = 1024
DX, DZ = .211, .068
COLS, ROWS = 12, 36
WIDTH, HEIGHT = COLS * DX, ROWS * DZ
COLORMAP = 'T_BrickField_C.png'
NORMALMAP = 'T_BrickField_N.png'
# Scene-linear study colors. No external photographs in this material.
PALETTE = np.array([(.225,.074,.046),(.285,.100,.060),(.257,.084,.050),
                    (.309,.115,.072),(.263,.092,.063),(.329,.129,.083),
                    (.205,.066,.043),(.251,.094,.062)], dtype=np.float32)
MORTAR = np.array([.292,.223,.164], dtype=np.float32)


def png(path, values):
    """Store raw channels, no alpha premultiplication or display transform."""
    def chunk(name, data):
        return (struct.pack('>I', len(data)) + name + data
                + struct.pack('>I', zlib.crc32(name + data)))
    code = {3: 2, 4: 6}[values.shape[2]]
    data = np.rint(np.clip(values, 0, 1)*255).astype(np.uint8)
    stream = b''.join(b'\0' + row.tobytes() for row in data)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'
                     + chunk(b'IHDR', struct.pack('>IIBBBBB', N,N,8,code,0,0,0))
                     + chunk(b'IDAT', zlib.compress(stream, 6)) + chunk(b'IEND', b''))


def smooth(t):
    a = np.clip(t, 0, 1)
    return a*a*(3-2*a)


def field(rng, n):
    """Soft wrapped variation at n cells per tile."""
    p = (np.arange(N, dtype=np.float32)+.5)*(n/N)
    i = p.astype(np.int32)
    f = smooth(p-np.floor(p))
    a = rng.uniform(-1, 1, size=(n,n)).astype(np.float32)
    b = a[:,i]*(1-f) + a[:,(i+1)%n]*f
    return b[i,:]*(1-f[:,None]) + b[(i+1)%n,:]*f[:,None]


def generate(folder: Path):
    rng = np.random.default_rng(922)
    x = (np.arange(N, dtype=np.float32)+.5)[None,:]*(WIDTH/N)
    z = (N-np.arange(N, dtype=np.float32)-.5)[:,None]*(HEIGHT/N)
    fine = field(rng, 512)
    grain = field(rng, 160)
    marks = field(rng, 42)
    tint = field(rng, 5)
    # A little movement along each fired edge, always periodic.
    z = z + .00065*marks + .00048*grain
    row = np.floor(z/DZ).astype(np.int32)
    x = x + .105*(row%2).astype(np.float32) + .0009*field(rng, 100)
    col = np.floor(x/DX).astype(np.int32)
    bx = DX*.5-abs(x%DX-DX*.5)
    bz = DZ*.5-abs(z%DZ-DZ*.5)
    # Rounded corners in the coverage and relief masks, both centered at 4 mm.
    d = np.minimum(bx, bz) - .0011*smooth(1-abs(bx-bz)/.005) + fine*.0006
    mask = smooth((d-.0024)/.0032)
    rise = smooth((d-.001)/.006)
    keys = rng.choice([0,1,1,2,2,3,4,4,5,6,7,7], size=(ROWS,COLS))
    colors = PALETTE[keys[row%ROWS, col%COLS]]
    shade = 1+.09*tint+.05*marks+.045*grain+.048*fine
    face = colors * shade[:,:,None]
    mortar = MORTAR * (.96+.07*grain+.09*fine)[:,:,None]
    rgb = mortar+(face-mortar)*mask[:,:,None]
    rgb *= (.89+.11*rise)[:,:,None]
    color = 1.055*np.maximum(rgb, 0)**(1/2.4)-.055
    rough = .954-.043*mask+.018*grain+.023*fine+.015*marks
    png(folder/COLORMAP, np.dstack((color, rough)))

    height = .003*rise + .00025*marks + .00018*grain + .000105*fine
    def downhill(axis, span):
        return (np.roll(height,1,axis)-np.roll(height,-1,axis))*(N/(2*span))
    # PNG scanlines go down. Unreal expects DirectX normals (green points down).
    normal = np.dstack((downhill(1,WIDTH), downhill(0,HEIGHT), np.ones_like(height)))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    png(folder/NORMALMAP, normal*.5+.5)
