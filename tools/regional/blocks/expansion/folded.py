"""Clip a hipped roof or parallel gables against a regional eave plan."""

from itertools import pairwise

from . import houses as h

sh, c = h.sh, h.c


class FoldedRoof:
    def __init__(self, shape, axis, kind, eave, normal=None, pitch=0):
        self.normal = normal
        self.axis = axis
        self.eave = eave
        xy = [self.uv(pt) for pt in shape.exterior.coords]
        x, y = zip(*xy)
        a, b = min(x) - 0.025, max(x) + 0.025
        l, r = min(y) - 0.025, max(y) + 0.025
        self.max_rise = 5.17 if kind in ("steep", "well") else 2.58
        self.plateau = 0.497 if kind == "well" else 1
        self.slope = 0.67 if isinstance(kind, tuple) else 0.38
        if normal is not None:
            self.slope = pitch or (0.466 if isinstance(kind, int) else 0.41)
            if pitch:
                self.max_rise = max(self.max_rise, (b - a) * pitch / 2)
        self.edges = []
        self.faces = []

        def panel(*corners):
            for x, z in pairwise(corners + corners[:1]):
                self.edges.append(sh.LineString([self.xy(x), self.xy(z)]))
            self.faces.append(
                shape.intersection(sh.Polygon([self.xy(p) for p in corners]))
            )

        self.vault = kind == "vault"
        self.cells = []
        self.caps = []
        n = kind if isinstance(kind, int) else 1
        # Extra breaks carry distinct ridges above the wings of a court.
        breaks = (
            [a, *kind, b]
            if isinstance(kind, tuple)
            else [a + (b - a) * k / n for k in range(n + 1)]
        )
        for i, j in pairwise(breaks):
            mid = (i + j) / 2
            inset = (
                min((r - l) * 0.435, (j - i) * 0.45) if not isinstance(kind, int) else 0
            )
            if self.vault:
                self.cells.append((i, j, l, r, 0))
                for left, right in pairwise([i + (j - i) * k / 14 for k in range(15)]):
                    panel((left, l), (right, l), (right, r), (left, r))
                continue
            self.cells.append((i, j, l, r, inset))
            panel((i, l), (mid, l + inset), (mid, r - inset), (i, r))
            panel((j, l), (mid, l + inset), (mid, r - inset), (j, r))
            if inset:
                panel((i, l), (j, l), (mid, l + inset))
                panel((i, r), (j, r), (mid, r - inset))

        if self.plateau < 1:
            dx = (b - a) * 0.5 * self.plateau
            dy = inset * self.plateau
            center = sh.Polygon(
                [
                    self.xy(p)
                    for p in (
                        (a + dx, l + dy),
                        (b - dx, l + dy),
                        (b - dx, r - dy),
                        (a + dx, r - dy),
                    )
                ]
            )
            self.faces = [piece - center for piece in self.faces]
            self.caps = [shape & center]
            self.edges.extend(
                sh.LineString([p, q]) for p, q in pairwise(center.exterior.coords)
            )

    def uv(self, p):
        if self.normal is not None:
            a, b = self.normal
            x, y = p
            return a * x + b * y, -b * x + a * y
        return c.street((*p, 0))[:2][:: -1 if self.axis else 1]

    def xy(self, p):
        if self.normal is not None:
            a, b = self.normal
            u, v = p
            return a * u - b * v, b * u + a * v
        return c.xyz(*p[:: -1 if self.axis else 1], 0)[:2]

    def height(self, p):
        x, y = self.uv(p)
        for i, j, l, r, inset in self.cells:
            if x <= j + 1e-7:
                f = min(x - i, j - x) * 2 / (j - i)
                if self.vault:
                    f = max(0, 1 - (1 - f) ** 2) ** 0.5
                if inset:
                    f = min(f, (y - l) / inset, (r - y) / inset)
                return self.eave + min((j - i) * self.slope * 0.5, self.max_rise) * min(
                    f, self.plateau
                )
        raise ValueError(p)

    def mesh(self, mesh, finish):
        for piece in self.faces + self.caps:
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(piece)):
                if tri.area < 1e-7:
                    continue
                pts = [(*xy, self.height(xy)) for xy in tri.exterior.coords[:-1]]
                c.add(
                    mesh,
                    "pale" if piece in self.caps else finish,
                    *pts[:: 1 if tri.exterior.is_ccw else -1],
                )

    def verge(self, mesh, p, paint, cap):
        line = sh.LineString([p.pt(x, 0, 0)[:2] for x in (0, p.w)])
        cuts = [0]
        for hit in sorted(
            line.project(q)
            for edge in self.edges
            if (q := edge.intersection(line)).geom_type == "Point"
        ):
            if cuts[-1] + 0.001 < hit < p.w - 0.001:
                cuts.append(hit)
        cuts.append(p.w)
        j = c.Joinery(mesh, p)
        for a, b in pairwise(cuts):
            z, t = (self.height(p.pt(s, 0, 0)[:2]) for s in (a, b))
            c.add(
                mesh,
                paint,
                p.pt(a, cap, 0),
                p.pt(b, cap, 0),
                p.pt(b, t, 0),
                p.pt(a, z, 0),
            )
            for u, v, d, mat in (
                (-0.21, -0.055, 0.16, "Ivory"),
                (-0.055, 0.016, 0.22, "Zinc"),
            ):
                j.strip(mat, ((a, z + u), (b, t + u), (b, t + v), (a, z + v)), d)
