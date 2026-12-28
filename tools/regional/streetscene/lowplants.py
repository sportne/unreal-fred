"""Original procedural Lee plants. No Unreal, Blender or NumPy dependency.

Logical mesh names identify in-memory recipes. Dimensions in Unreal cm.
"""

import hashlib
import json
from functools import lru_cache
from math import cos, sin, tau
from pathlib import Path
from random import Random

HEDGE, SHRUB, CLUMP = ("/Game/LeePlants/SM_Lee_" + k for k in ("Hedge", "Shrub", "Clump"))
SIZES_CM = {HEDGE: (120, 60, 75), SHRUB: (85, 85, 70), CLUMP: (42, 42, 34)}
LEAF = "/Game/MarketSquare/StreetLife/M_MSG_Leaf"
SPRAYS = "/Game/MarketSquare/StreetLife/T_MSG_Sprays"
PALETTE = "/Game/R12/M_Palette_f89342a41022"


def add(p, d, length=1):
    return tuple(a + length*b for a, b in zip(p, d))


def radial(angle, r=1, z=0):
    return r*cos(angle), r*sin(angle), z


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


def solid(parts, a, b, c, rgb, back=False):
    # M7 palette reads RG in UV1 and blue/roughness in UV2. The solid
    # material culls backfaces, so thin blades need an explicit reverse.
    uv = ((0, 0), (1, 0), (0, 1))
    colors = (rgb,)*3 if isinstance(rgb[0], (float, int)) else rgb
    parts[PALETTE].append(((a, b, c), uv, colors))
    if back:
        parts[PALETTE].append(((c, b, a), uv[::-1], colors[::-1]))


def stem(parts, foot, tip, radius):
    wood = (.074, .051, .027)
    rings = [[add(p, radial(j*tau/4, r)) for j in range(4)]
             for p, r in [(foot, radius), (tip, .31*radius)]]
    for i in range(4):
        a, b = (rings[0][j] for j in (i-1, i))
        c, d = (rings[1][j] for j in (i-1, i))
        solid(parts, a, b, d, wood)
        solid(parts, a, d, c, wood)
    a, b, c, d = rings[1]
    solid(parts, a, b, c, wood)
    solid(parts, a, c, d, wood)


def spray(parts, foot, az, pitch, length, width, roll, tile):
    # As in 3I garden.py, fold each atlas patch around its central vein.
    axis = radial(az, cos(pitch), sin(pitch))
    side = radial(az-tau/4)
    across = add(tuple(cos(roll)*x for x in side), cross(side, axis), sin(roll))
    up = cross(across, axis)
    # Narrow a low spray before its folded edge crosses the soil. A card
    # corner below grade would lift the woody roots during bounds fitting.
    for t in (0, 1):
        z = foot[2] + length*(t-.032)*axis[2]
        drop = .5*abs(across[2])+(.06+.07*t)*up[2]
        width = min(width, (z-.5)/drop)
    points, uv = [], []
    for t in (0, 1):
        mid = add(foot, axis, length*(t-.032))
        for j in (-1, 0, 1):
            edge = add(mid, across, .5*j*width)
            points.append(add(edge, up, -abs(j)*width*(.06+.07*t)))
            uv.append(((tile % 2+.5+.5*j)/2, (tile//2+1-t)/2))
    for face in [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)]:
        parts[LEAF].append((tuple(points[i] for i in face), tuple(uv[i] for i in face),
                            ((0, 0, 0),)*3))


def hedge(parts, rng):
    # Two interlocking rows. Keep a dense, dark skirt below a short flush
    # of new growth. Shorten the shoots on the two end plants.
    rand = rng.uniform
    for i in range(6):
        for side in (-1, 1):
            x = (i-2.5)*18 + side*2
            height = rand(65, 70) - (3 if i in (0, 5) else 0)
            foot = (x+rand(-4, 4), side*rand(3, 9), 0)
            axis = (x-foot[0], side*11-foot[1], height)
            stem(parts, foot, add(foot, axis, .79), 1.02)
            spray(parts, add(foot, axis, .05), side*1.57+i*.24, .12, 15, 21, .10, 0)
            for j in range(19):
                t = (j+rand(.1, .9))/19
                tip = t > .76
                az = 2.4*j + rand(-.45, .45) + i + side
                spray(parts, add(foot, axis, .07+.65*t), az,
                      rand(.70, 1.5) if tip else rand(.15, .95),
                      rand(20, 26), rand(22, 32), rand(-.44, .44) if t < .12 else rand(-.78, .78),
                      rng.choice([3, 0, 1]) if tip else 3)


def bloom(parts, tip, rng):
    # Round heads of warm white florets, tilted out from the stem.
    for k in range(7):
        a = k*2.4
        p = add(tip, radial(a, 2.7 if k else 0))
        r = rng.uniform(2.25, 2.85)
        petals = [add(p, radial(a+j*tau/5, r, .55-1.65*cos(j*tau/5) if k else 2.7))
                  for j in range(5)]
        for j in range(5):
            color = (.87, .72, .61) if j % 2 else (.74, .50, .46)
            solid(parts, p, petals[j-1], petals[j], ((.62, .32, .08), color, color), True)


def shrub(parts, rng):
    # Open fountain of arching branches. High central canes carry blossoms.
    rand = rng.uniform
    for i in range(17):
        az = i*2.4 + rand(-.19, .19)
        spread = (i/17)**.6
        foot = radial(az, spread*5)
        axis = radial(az, 28*spread, 60-32*spread**2 + rand(-4, 4))
        flowers = i in (0, 2, 3, 5, 7, 9, 10)
        tip = add(foot, axis, 1 if flowers else .87)
        stem(parts, foot, tip, .78)
        for j in range(8):
            t = .24+.088*j
            angle = az + 2.4*j + rand(-.42, .42)
            spray(parts, add(foot, axis, t), angle, rand(.12, 1.18),
                  rand(18, 25)*(1-.35*t**3), rand(17, 24), rand(-.95, .95),
                  rng.choice([1, 2]) if j > 4 else rng.choice([0, 1, 3]))
        if flowers:
            bloom(parts, tip, rng)


def clump(parts, rng):
    # Outer strap leaves arch down and out. Young blades rise through the
    # center. Vary the tint across blades and shade each root separately.
    rand = rng.uniform
    for i in range(54):
        a = i*2.4 + rand(-.12, .12)
        s = (i/54)**.65
        height = rand(28, 35)*(1-.38*s*s)
        reach = rand(14, 23)*s
        twist = rand(-1.45, 1.45)
        width = rand(.75, 1.5)
        green = rng.choice([(.13, .26, .046), (.19, .31, .063), (.084, .20, .055)])
        rings = []
        for t, w, tone in [(0, .6, .22), (.39, 1, .66), (.66, .81, .90),
                            (.84, .53, 1.03), (1, 0, 1.2)]:
            center = radial(a+.27*t*twist, 4*s+reach*t*t, height*t*(1-.61*s*t*t))
            edge = radial(a+tau/4+twist*t, width*w)
            rings.append((add(center, edge, -1), add(center, edge), tuple(x*tone for x in green)))
        for j, ((p, q, c), (r, v, d)) in enumerate(zip(rings, rings[1:])):
            solid(parts, p, r, q, (c, d, c), True)
            if j < len(rings)-2:
                solid(parts, q, r, v, (c, d, d), True)


@lru_cache(maxsize=12)
def geometry(mesh, seed=16):
    """Per-material triangles of (xyz, uv0, linear rgb), with three corners each."""
    parts = {PALETTE: [], LEAF: []}
    {HEDGE: hedge, SHRUB: shrub, CLUMP: clump}[mesh](parts, Random(seed))
    axes = list(zip(*(p for group in parts.values() for xyz, _, _ in group for p in xyz)))
    scale = [d/(max(v)-min(v)) for d, v in zip(SIZES_CM[mesh], axes)]
    # Reflect Y for Unreal. Clockwise visible faces, Z up, pivot at grade.
    scale[1] *= -1
    center = [(max(v)+min(v))/2 for v in axes[:2]] + [min(axes[2])]

    def convert(p):
        return tuple(round((x-c)*s, 5) for x, c, s in zip(p, center, scale))

    return {path: [(tuple(map(convert, xyz)), uv, colors) for xyz, uv, colors in faces]
            for path, faces in parts.items() if faces}


def digest(mesh, content_dir):
    """Pin the generated transfer plus every project package it consumes."""
    parts = geometry(mesh)
    h = hashlib.sha256(json.dumps(parts, allow_nan=False, separators=(",", ":")).encode())
    for path in [*parts, *([SPRAYS] if LEAF in parts else [])]:
        file = Path(content_dir) / (path[6:]+".uasset")
        if file.resolve() != file or file.stat().st_size < 1024:
            raise ValueError(file)
        h.update(hashlib.sha256(file.read_bytes()).digest())
    return h.hexdigest()
