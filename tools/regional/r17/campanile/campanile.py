"""Parametric UMW Centennial Campanile. Metres, Z up, origin at base center.

python -B tools/regional/r17/campanile/campanile.py [--out DIR]
Height is sourced; other sizes are estimated from two photographs. See README.md.
"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from math import cos, pi, radians, sin, sqrt, tan
from pathlib import Path


@dataclass
class Spec:
    height: float = 88 * .3048   # sourced; assumed to include the finial
    base: float = 3.20           # half widths of the square stages
    upper: float = 2.60
    clock: float = 2.15
    belfry: float = 1.30         # octagon, center to flat
    base_wall: float = 1.00
    upper_wall: float = .60
    belfry_wall: float = .22
    base_arch: tuple = (0., 3.25, 1.25)       # sill, springing, radius
    upper_arch: tuple = (7.53, 9.90, 1.05)
    belfry_arch: tuple = (20.53, 22.00, .36)
    z_base: float = 6.50         # top of lower brick
    z_upper_floor: float = 7.55
    z_upper: float = 12.60       # top of upper brick
    z_clock: float = 13.60
    z_clock_top: float = 18.10
    z_deck: float = 18.70
    z_belfry: float = 20.55
    z_belfry_top: float = 22.60
    z_dome: float = 23.34
    z_finial: float = 24.95
    dome: float = 1.38           # octagon, center to flat
    dial: float = .63
    z_dial: float = 16.40
    arc: int = 20


COLORS = {  # sRGB preview estimates
    "Brick": (.36, .17, .13), "BrickTrim": (.43, .21, .16), "Limestone": (.84, .80, .70),
    "White": (.93, .93, .91), "Gold": (.80, .48, .13), "Bronze": (.38, .27, .14),
    "Metal": (.25, .25, .25), "Dial": (.97, .97, .95), "Black": (.03, .03, .03),
    "Collision": (.2, .8, .3),
}
# Numeral strokes in a unit-high cell. Strokes stay apart so no faces overlap.
GLYPHS = {
    "I": (.30, [((0, -.5), (0, .5))]),
    "V": (.70, [((-.25, .5), (-.08, -.5)), ((.25, .5), (.08, -.5))]),
    "X": (.70, [((-.25, -.5), (.25, .5)), ((-.25, .5), (-.07, .14)), ((.07, -.14), (.25, -.5))]),
}
NUMERALS = "XII I II III IIII V VI VII VIII IX X XI".split()


class Mesh:
    def __init__(self):
        self.objects = defaultdict(list)

    def face(self, name, mat, points):
        self.objects[name, mat].append(points)

    def loft(self, name, mat, levels, n=4, center=(0, 0), ends=True):
        """Stack (z, half width or circumradius) levels; n=4 is an axis-aligned square."""
        k = sqrt(2) if n == 4 else 1
        rings = [[(center[0] + r*k*cos((2*i+1)*pi/n), center[1] + r*k*sin((2*i+1)*pi/n), z)
                  for i in range(n)] for z, r in levels]
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i+1) % n
                self.face(name, mat, (a[i], a[j], b[j], b[i]))
        if ends:
            self.face(name, mat, rings[0][::-1])
            self.face(name, mat, rings[-1])

    @staticmethod
    def at(side, u, d, z):
        """u runs right along an elevation, d outward. Side is in quarter turns."""
        c, s = cos(side*pi/2), sin(side*pi/2)
        return (d*c - u*s, d*s + u*c, z)

    def prism(self, name, mat, side, outline, d0, d1):
        """Extrude a convex outline, counterclockwise in (u, z)."""
        def p(q, d):
            return self.at(side, q[0], d, q[1])
        self.face(name, mat, [p(q, d1) for q in outline])
        self.face(name, mat, [p(q, d0) for q in outline[::-1]])
        for a, b in zip(outline, outline[1:] + outline[:1]):
            self.face(name, mat, (p(a, d0), p(b, d0), p(b, d1), p(a, d1)))

    def bar(self, name, mat, side, u0, u1, z0, z1, d0, d1):
        self.prism(name, mat, side, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], d0, d1)

    def stroke(self, name, mat, side, a, b, w, d0, d1):
        """Straight stroke of half width w."""
        x, y = b[0]-a[0], b[1]-a[1]
        k = w/sqrt(x*x+y*y)
        x, y = -y*k, x*k
        self.prism(name, mat, side, [(a[0]-x, a[1]-y), (b[0]-x, b[1]-y), (b[0]+x, b[1]+y), (a[0]+x, a[1]+y)], d0, d1)

    def ring(self, name, mat, side, zs, r0, r1, d0, d1, arc):
        """Continuous semicircular archivolt."""
        def p(r, i, d):
            return self.at(side, -r*cos(pi*i/arc), d, zs+r*sin(pi*i/arc))
        for i in range(arc):
            j = i+1
            self.face(name, mat, (p(r0, i, d1), p(r0, j, d1), p(r1, j, d1), p(r1, i, d1)))
            self.face(name, mat, (p(r1, i, d0), p(r1, j, d0), p(r0, j, d0), p(r0, i, d0)))
            self.face(name, mat, (p(r0, i, d1), p(r0, i, d0), p(r0, j, d0), p(r0, j, d1)))
            self.face(name, mat, (p(r1, j, d1), p(r1, j, d0), p(r1, i, d0), p(r1, i, d1)))
        self.face(name, mat, (p(r1, 0, d0), p(r0, 0, d0), p(r0, 0, d1), p(r1, 0, d1)))
        self.face(name, mat, (p(r0, arc, d0), p(r1, arc, d0), p(r1, arc, d1), p(r0, arc, d1)))

    def rib(self, name, mat, angle, path, w):
        """Closed rib of half width w; path holds (inner, outer) pairs of (radius, z)."""
        c, s = cos(angle), sin(angle)
        rings = [[(r*c-v*s, r*s+v*c, z) for (r, z), v in ((a, -w), (b, -w), (b, w), (a, w))] for a, b in path]
        for a, b in zip(rings, rings[1:]):
            for i in range(4):
                j = (i+1) % 4
                self.face(name, mat, (a[i], a[j], b[j], b[i]))
        self.face(name, mat, rings[0][::-1])
        self.face(name, mat, rings[-1])

    def write(self, path, mtl):
        index, lines, uvs = {}, ["mtllib " + mtl, "# metres, Z up"], 0
        for (name, mat), faces in self.objects.items():
            lines += ["o " + (name if mat == "Collision" else f"{name}_{mat}"), "usemtl " + mat]
            for f in faces:
                a, b, c = f[:3]
                e, g = [b[i]-a[i] for i in range(3)], [c[i]-a[i] for i in range(3)]
                n = [abs(e[1]*g[2]-e[2]*g[1]), abs(e[2]*g[0]-e[0]*g[2]), abs(e[0]*g[1]-e[1]*g[0])]
                assert max(n) > 1e-9, (name, mat, f)
                ax = ((1, 2), (0, 2), (0, 1))[n.index(max(n))]
                refs = []
                for p in f:
                    key = tuple(round(x, 5) for x in p)
                    if key not in index:
                        index[key] = len(index)+1
                        lines.append("v %.5f %.5f %.5f" % key)
                    lines.append("vt %.5f %.5f" % (p[ax[0]]/1.5, p[ax[1]]/1.5))
                    uvs += 1
                    refs.append(f"{index[key]}/{uvs}")
                lines += ["f " + " ".join((refs[0], refs[i], refs[i+1])) for i in range(1, len(refs)-1)]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return sum(len(f)-2 for faces in self.objects.values() for f in faces)


def arcade(m, name, mats, n, h, t, z0, z1, opening, arc, trim, key):
    """n mitred walls with through openings, returned reveals, archivolts and keystones."""
    wall, band, stone = mats
    zb, zs, r = opening
    k = tan(pi/n)
    assert (h-t)*k > r and abs(z0-zb) < 1e-6 and zb < zs and zs+r+trim+key < z1
    curve = [(-r*cos(pi*i/arc), zs+r*sin(pi*i/arc)) for i in range(arc+1)]
    path = [(-r, zb)] + curve + [(r, zb)]
    for side in (i*4/n for i in range(n)):
        for d, flip in ((h, False), (h-t, True)):
            def add(q):
                m.face(name, wall, [m.at(side, u, d, z) for u, z in (q[::-1] if flip else q)])
            for a, b in ((zb, zs), (zs, z1)):
                add([(-d*k, a), (-r, a), (-r, b), (-d*k, b)])
                add([(r, a), (d*k, a), (d*k, b), (r, b)])
            for a, b in zip(curve, curve[1:]):
                add([a, b, (b[0], z1), (a[0], z1)])
        for a, b in zip(path, path[1:]):
            m.face(name, wall, [m.at(side, *q) for q in (
                (a[0], h, a[1]), (a[0], h-t, a[1]), (b[0], h-t, b[1]), (b[0], h, b[1]))])
        o, w = r+trim, key*.35
        mid = r+trim*.55
        orders = [(r-.012, o, h-.03, h+.04)] if n != 4 else [
            (r-.012, mid, h-.30, h+.03), (mid-.01, o, h-.03, h+.06)]
        for r0, r1, d0, d1 in orders:
            m.ring(name, band, side, zs, r0, r1, d0, d1, arc)
            if n == 4:  # brick orders run down the jambs; the inner one returns into the reveal
                for u0, u1 in ((-r1, -r0), (r0, r1)):
                    m.bar(name, band, side, u0, u1, zb, zs, d0, d1)
        m.prism(name, stone, side, [(-w, zs+o-.03), (w, zs+o-.03), (w*1.4, zs+o+key), (-w*1.4, zs+o+key)], h-.02, h+.11)
        if n == 4:  # pale springing blocks
            for u in (-o-.24, o-.04):
                m.bar(name, stone, side, u, u+.28, zs-.15, zs+.04, h-.04, h+.09)


def cornice(m, name, mat, z, h, top, rise, p=1., dentils=True):
    k = rise/1.05
    m.loft(name, mat, [(z-.02, h+.06*p), (z+.30*k, h+.06*p), (z+.36*k, h+.15*p), (z+.52*k, h+.15*p),
                       (z+.58*k, h+.40*p), (z+.74*k, h+.50*p), (z+.82*k, h+.50*p), (z+rise, top)])
    n = round(2*h/.30) if dentils else 0
    for side in range(4):
        for i in range(n):
            u = -h+.10+i*(2*h-.20)/(n-1)
            m.bar(name, mat, side, u-.08, u+.08, z+.38*k, z+.56*k, h+.13*p, h+.27*p)


def column(m, name, side, u, d, z0, z1, r):
    b, e = r*1.25, r*1.1
    m.bar(name, "White", side, u-b, u+b, z0, z0+e, d-b, d+b)
    m.bar(name, "White", side, u-b, u+b, z1-e, z1, d-b, d+b)
    m.loft(name, "White", [(z0+e-.01, r*1.15), (z0+e*1.8, r), (z1-e*1.9, r*.86), (z1-e+.01, r*1.15)],
           10, m.at(side, u, d, 0)[:2])


def balustrade(m, name, side, half, d, z, h, n):
    """Open rail between posts, which the caller supplies."""
    m.bar(name, "White", side, -half, half, z-.02, z+.12, d-.09, d+.09)
    m.bar(name, "White", side, -half, half, z+h-.14, z+h-.03, d-.11, d+.11)
    for i in range(n):
        u = -half+(i+.5)*2*half/n
        m.loft(name, "White", [(z+.11, .055), (z+.18, .035), (z+h*.38, .070), (z+h*.68, .032), (z+h-.13, .055)],
               6, m.at(side, u, d, 0)[:2])


def post(m, name, center, z, h, w):
    m.loft(name, "White", [(z-.05, w), (z+h-.02, w), (z+h-.02, w+.04), (z+h+.06, w+.04)], center=center)


def clock_face(m, side, z, r, d):
    for mat, rad, out in (("Black", r+.035, .03), ("Dial", r, .05)):
        m.prism("Clock", mat, side, [(rad*cos(i*pi/16), z+rad*sin(i*pi/16)) for i in range(32)], d-.02, d+out)
    size = r*.24
    for hour, text in enumerate(NUMERALS):
        c, s = cos(hour*pi/6), sin(hour*pi/6)

        def turn(x, y):  # x right and y up, turned clockwise about the dial center
            return (x*c+y*s, z-x*s+y*c)
        x = -sum(GLYPHS[g][0] for g in text)/2
        for g in text:
            w, strokes = GLYPHS[g]
            for a, b in strokes:
                p, q = (turn((x+w/2+v[0])*size, r*.80+v[1]*size) for v in (a, b))
                m.stroke("Clock", "Black", side, p, q, .07*size, d+.04, d+.06)
            x += w
    for angle, length, w, out in ((305, .50, .022, .075), (60, .74, .015, .09)):  # 10:10
        a = radians(angle)
        m.stroke("Clock", "Black", side, (-.12*r*sin(a), z-.12*r*cos(a)),
                 (length*r*sin(a), z+length*r*cos(a)), w, d+.04, d+out)


def build(s):
    m = Mesh()
    B, S, T, O = s.base, s.upper, s.clock, s.belfry
    brick = ("Brick", "BrickTrim", "Limestone")
    arcade(m, "Base", brick, 4, B, s.base_wall, 0, s.z_base, s.base_arch, s.arc, .50, .35)
    cornice(m, "Base", "Limestone", s.z_base, B, S+.05, s.z_upper_floor-s.z_base)
    arcade(m, "Upper", brick, 4, S, s.upper_wall, s.z_upper_floor-.02, s.z_upper, s.upper_arch, s.arc, .28, .30)
    cornice(m, "Upper", "Limestone", s.z_upper, S, T+.30, s.z_clock-s.z_upper)
    for side in range(4):
        balustrade(m, "Balcony", side, 1.26, S+.32, s.z_upper_floor-.10, .90, 9)
        for u in (-1.40, 1.40):
            post(m, "Balcony", m.at(side, u, S+.32, 0)[:2], s.z_upper_floor-.10, .90, .16)

    # Clock tier: recessed field behind corner piers and rails, with paired columns.
    z, top, P = s.z_clock, s.z_clock_top, T-.12
    m.loft("Clock", "White", [(z-.05, T+.26), (z+.40, T+.26), (z+.50, T+.20)])
    m.loft("Clock", "White", [(z+.45, P), (top+.01, P)])
    for x in (-1, 1):
        for y in (-1, 1):
            m.loft("Clock", "White", [(z+.46, .50), (top+.02, .50)], center=(x*(T-.5), y*(T-.5)))
    e = T-1.
    for side in range(4):
        m.bar("Clock", "White", side, -e-.02, e+.02, z+.44, z+1.0, P-.02, T-.02)
        m.bar("Clock", "White", side, -e-.02, e+.02, top-.35, top+.03, P-.02, T-.02)
        for w, a, b in ((e-.16, z+1.25, z+1.32), (e-.07, top-.57, top-.50)):
            m.bar("Clock", "White", side, -w, w, a, b, P-.02, P+.05)
        for u in (-e+.17, e-.24):
            m.bar("Clock", "White", side, u, u+.07, z+1.31, top-.56, P-.02, P+.04)
        for u in (T-.36, T-.78):
            for sign in (-1, 1):
                column(m, "Clock", side, sign*u, T, z+.48, top+.04, .135)
        clock_face(m, side, s.z_dial, s.dial, P)
    cornice(m, "Clock", "White", top, T+.16, T+.17, s.z_deck-top, .5, False)
    R = T-.10
    for side in range(4):
        balustrade(m, "Balustrade", side, R-.20, R, s.z_deck, .85, 12)
        post(m, "Balustrade", m.at(side, R, R, 0)[:2], s.z_deck, .85, .22)

    # Octagonal belfry; loft radii here reach the corners.
    z, f, c = s.z_deck, s.z_belfry, cos(pi/8)
    q = (O+.34)/c
    m.loft("Belfry", "White", [(z-.02, q+.06), (z+.15, q+.06), (z+.20, q), (f-.88, q), (f-.80, q+.09), (f-.70, q+.09),
                               (f-.62, q-.12), (f-.18, q-.12), (f-.12, q-.04), (f, q-.04)], 8)
    white = ("White",)*3
    arcade(m, "Belfry", white, 8, O, s.belfry_wall, f-.02, s.z_belfry_top, s.belfry_arch, 12, .06, .12)
    for i in range(8):
        m.bar("Belfry", "White", i/2, -.45, .45, z+.32, f-1.0, O+.32, O+.37)
        for u in (-.455, .455):
            column(m, "Belfry", i/2, u, O+.03, f-.01, s.z_belfry_top+.01, .065)
    t, q = s.z_belfry_top, (O+.14)/c
    m.loft("Belfry", "White", [(t-.02, q), (t+.25, q), (t+.33, q+.09), (t+.46, q+.09), (t+.54, q-.05),
                               (s.z_dome, q-.05)], 8)
    m.bar("Bell", "Metal", 0, -O+.15, O-.15, t-.20, t-.08, -.07, .07)
    b, q = t-.24, .42
    m.loft("Bell", "Bronze", [(b-.09, .02), (b-.15, q*.48), (b-q*1.3, q*.62), (b-q*1.75, q*.93), (b-q*1.75, q),
                              (b-q*1.3, q*.70), (b-.12, q*.56), (b, q*.30), (b+.05, .02)], 24, ends=False)
    m.loft("Bell", "Metal", [(b-q*1.7, .05), (b-q*1.5, .07), (b-q*1.4, .025), (b-.05, .025)], 10)

    f = s.z_finial
    angles = [radians(80*i/10) for i in range(11)]
    levels = [(s.z_dome-.02+(f-s.z_dome+.02)*sin(a)/sin(angles[-1]), s.dome/c*cos(a)) for a in angles]
    m.loft("Dome", "Gold", levels, 8)
    path = [[(r+e*cos(a), z+e*sin(a)) for e in (-.02, .015)] for a, (z, r) in zip(angles, levels)]
    for i in range(8):
        m.rib("Dome", "Gold", (2*i+1)*pi/8, path, .018)
    m.loft("Finial", "Gold", [(f-.06, .27), (f+.08, .27), (f+.16, .13), (f+.40, .10), (f+.46, .16), (f+.51, .08),
                              (f+.57, .15), (f+.67, .19), (f+.77, .15), (f+.84, .06), (s.height, .012)], 16)
    zs = [p[2] for faces in m.objects.values() for q in faces for p in q]
    assert abs(min(zs)) < 1e-6 and abs(max(zs)-s.height) < 1e-6
    return m


def collision(s):
    """Convex pieces: two boxes per L-shaped pier, then solid stages above the walk-through arch."""
    m, r, B = Mesh(), s.base_arch[2], s.base
    crown, inner = s.base_arch[1]+r, B-s.base_wall
    for side in range(4):
        for i, (u0, u1) in enumerate(((r, B), (-inner, -r))):
            m.bar(f"UCX_Campanile_{2*side+i:02}", "Collision", side, u0, u1, 0, crown, inner, B)
    pieces = [(levels, n, (0, 0)) for levels, n in (
        ([(crown, B), (s.z_base, B)], 4),
        ([(s.z_base, B+.10), (s.z_base+.60, B+.50), (s.z_base+.82, B+.50), (s.z_upper_floor, s.upper+.05)], 4),
        ([(s.z_upper_floor, s.upper), (s.z_upper, s.upper)], 4),
        ([(s.z_upper, s.upper+.10), (s.z_upper+.60, s.upper+.50), (s.z_clock, s.clock+.30)], 4),
        ([(s.z_clock, s.clock+.17), (s.z_deck, s.clock+.17)], 4),
        ([(s.z_deck, 1.78), (s.z_dome, 1.60)], 8),
        ([(s.z_dome, s.dome/cos(pi/8)), (s.z_dome+.95, s.dome/cos(pi/8)*.80), (s.z_finial, .27)], 8))]
    for i, (levels, n, center) in enumerate(pieces, 8):
        m.loft(f"UCX_Campanile_{i:02}", "Collision", levels, n, center)
    return m


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[4]/"Saved/r17/campanile")
    a = p.parse_args()
    spec = Spec()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out/"campanile.mtl").write_text("".join(
        f"newmtl {k}\nKd {c[0]} {c[1]} {c[2]}\nKa 0 0 0\nNs 20\n\n" for k, c in COLORS.items()), encoding="utf-8")
    for name, mesh in (("campanile", build(spec)), ("campanile_collision", collision(spec))):
        print(name, mesh.write(a.out/(name+".obj"), "campanile.mtl"), "triangles")


if __name__ == "__main__":
    main()
