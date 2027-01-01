"""VGIN 2317173 · courthouse facing Princess Anne and Charlotte."""

from collections import defaultdict

from blocks.expansion.westfronts import walls

from .detail import Elevation, bevel, c, h, inscription, ionic, sh


def portico(mesh, group, wall, level, solid):
    j = h.Timber(mesh, wall)
    x = wall.w / 2
    for offset in (-4.405, -1.765, 1.765, 4.405):
        u = x + offset
        a = group.grade(wall, u, 1.16) - 0.456
        for mat, lo, hi, r in (
            ("Stone", a, level + 0.38, 0.676),
            (c.BRICK, level + 0.38, level + 1.975, 0.555),
            ("Ivory", level + 1.975, level + 2.152, 0.663),
        ):
            bevel(j, mat, u - r, u + r, lo, hi, 1.186 + r, 1.186 - r)
        ionic(j, u, 1.186, level + 2.152, level + 9.26, 0.405, solid)
    if solid:
        return
    for a, b, d, r in (
        (9.26, 9.433, 1.997, 5.169),
        (9.433, 10.094, 2.081, 5.24),
        (10.094, 10.255, 2.168, 5.332),
        (10.255, 10.445, 2.275, 5.391),
    ):
        bevel(j, "Ivory", x - r, x + r, level + a, level + b, d)
    inscription(j, "FREDERICKSBURG COURTHOUSE", x, level + 9.635, 2.081, 0.237)
    z = level + 10.445
    j.strip("Stone", ((x - 5.38, z), (x + 5.38, z), (x, z + 2.118)), 2.156, -0.48)
    for side in (-1, 1):
        for mat, offset, w, d in (
            ("Ivory", -0.082, 0.216, 2.362),
            ("Ivory", 0.108, 0.177, 2.484),
            ("Zinc", 0.242, 0.091, 2.514),
        ):
            j.bar(mat, x + side * 5.442, z + offset, x, z + 2.135 + offset, w, d)


def tower(mesh, wall, level):
    # Square brick drum under the clipped-corner glazed lantern.
    x = wall.w / 2
    center = -4.935
    half = 2.625
    z = level + 14.245
    j = h.Timber(mesh, wall)
    j.box(c.BRICK, x - half, x + half, z - 3.754, z + 2.24, -0.082, center - half)
    p = h.plane(wall.pt(x - half, 0, 0.3)[:2], wall.pt(x + half, 0, 0.3)[:2])
    e = Elevation(mesh, p, None, 0)
    # The pediment projects well forward. Keep the louver above its crest
    # from eye height on the opposite side of Princess Anne.
    e.roundel(half, z + 1.08, 0.548, 0)
    e.close(z - 3.73, z + 2.241)
    for end in (0, 2 * half):
        c.add(
            mesh,
            c.BRICK,
            *(
                p.pt(end, t, d)
                for t, d in (
                    (z - 3.73, 0),
                    (z - 3.73, -0.382),
                    (z + 2.24, -0.382),
                    (z + 2.24, 0),
                )[:: 1 if end == 2 * half else -1]
            ),
        )
    for a, b, r in ((2.207, 2.425, 2.775), (2.425, 2.647, 2.958)):
        j.box("Ivory", x - r, x + r, z + a, z + b, 0.325 + r - 2.64, center - r)
    # The octagon is centered over the brick work, including the projection.
    center = -3.515

    def ring(r, t):
        a = r * 0.528
        return [
            wall.pt(x + u, z + t, center + d)
            for u, d in (
                (-a, r),
                (a, r),
                (r, a),
                (r, -a),
                (a, -r),
                (-a, -r),
                (-r, -a),
                (-r, a),
            )
        ]

    for a, b, r, s, mat in (
        (2.63, 2.943, 2.534, 2.534, "Ivory"),
        (2.943, 3.225, 2.534, 2.296, "Whitewash"),
        (7.722, 8.056, 2.296, 2.548, "Ivory"),
        (8.056, 8.286, 2.548, 2.548, "Whitewash"),
        (8.286, 8.415, 2.548, 2.315, "Zinc"),
        (8.415, 9.211, 2.315, 1.996, c.SLATE),
        (9.211, 9.912, 1.996, 1.263, c.SLATE),
        (9.912, 10.218, 1.263, 0.595, c.SLATE),
    ):
        low, high = ring(r, a), ring(s, b)
        for i in range(8):
            c.add(mesh, mat, low[i - 1], low[i], high[i], high[i - 1])
    for i in range(1, 7):
        c.add(mesh, c.SLATE, high[0], high[i], high[i + 1])
    pts = ring(2.296, 0)
    for i in range(8):
        p = h.plane(pts[i][:2], pts[(i + 1) % 8][:2])
        e = Elevation(mesh, p, None, 0, "Ivory")
        e.opening(
            0,
            0,
            p.w / 2,
            0.737 if i % 2 else 1.287,
            z + 3.658,
            z + 6.559,
            0 if i % 2 else 0.644,
            grid=(2 if i % 2 else 4, 7),
        )
        e.close(z + 3.225, z + 7.722)
        for u in (0.113, p.w - 0.113):
            e.j.box("Whitewash", u - 0.102, u + 0.102, z + 3.24, z + 7.601, 0.102)
            e.j.box("Ivory", u - 0.141, u + 0.141, z + 7.421, z + 7.728, 0.155)


def roof(mesh, edges, level):
    """Miter the two continuous eave rings, including the shallow wall offsets."""

    def ring(depth, height):
        pts = []
        for i, p in enumerate(edges):
            q = edges[i - 1]
            dot = sum(a * b for a, b in zip(p.n, q.n))
            pts.append(
                (
                    *[
                        a + depth * (b + d) / (1 + dot)
                        for a, b, d in zip(p.origin, p.n, q.n)
                    ],
                    level + height,
                )
            )
        return pts

    low = ring(0.189, 10.225)
    high = ring(-1.147, 14.245)
    for i in range(len(edges)):
        c.add(mesh, c.SLATE, low[i - 1], low[i], high[i], high[i - 1])
    poly = sh.Polygon([p[:2] for p in high])
    assert poly.is_valid
    h.roof_mesh(mesh, h.Roof((), 0, 0, level + 14.245, 0, "pale"), poly)
    for i, p in enumerate(edges):
        if i in (0, 1, 3, 5, 7, 8, 9, 12, 14, 17):
            continue
        j = h.Timber(mesh, p)
        span = p.w
        count = round(span / 3.18)
        for k in range(count):
            u = span * (k + 0.5) / count
            if i == 10:
                if abs(u - span / 2) < 4.85:
                    continue
                u += 0.343 if u > span / 2 else -0.343
            round_head = i in (2, 6, 10, 13)
            if round_head:
                if i != 10 and k != count // 2:
                    continue
                if i != 10:
                    u = span / 2
            a, b = level + 10.246, level + (12.741 if round_head else 12.38)
            w = 1.331 if round_head else 0.938
            r = w / 2 + 0.163
            # An open-front lead cheek returns to the rising roof plane.
            for side in (-1, 1):
                j.box(
                    "Zinc",
                    u + side * r - 0.081,
                    u + side * r + 0.081,
                    a,
                    b,
                    0.313,
                    -0.673,
                )
            j.box("Zinc", u - r - 0.092, u + r + 0.092, b, b + 0.124, 0.371, -0.721)
            p2 = h.plane(p.pt(u - r, 0, 0.29)[:2], p.pt(u + r, 0, 0.29)[:2])
            e = Elevation(mesh, p2, None, 0, "Ivory" if round_head else "Zinc")
            if round_head:
                e.roundel(r, b - 0.68 if i == 10 else a + 0.986, 0.513, 6)
            else:
                e.opening(
                    0,
                    0,
                    r,
                    w,
                    a + 0.137,
                    b - 0.093,
                    trim=None,
                    grid=(3, 4),
                    depth=0.121,
                )
            e.close(a, b)


def build(group, key):
    mesh, panels = defaultdict(list), []
    edges = walls(h.footprint(key))
    level = group.grade(edges[4], edges[4].w / 2)
    base = min(group.grade(p, p.w / 2) for p in edges) - 1.0
    roof(mesh, edges, level)
    spec = {0: 1, 2: 1, 4: 5, 6: 1, 10: 5, 11: 5, 13: 1, 15: 5, 16: 5, 18: 8, 19: 9}
    for i, p in enumerate(edges):
        e = Elevation(mesh, p, panels, i)
        n = spec.get(i, 0)
        j = e.j
        for k in range(n):
            x = p.w * (k + 0.5) / n
            if i == 10:
                x = p.w / 2 + (-6.227, -3.081, 0, 3.081, 6.227)[k]
            entry = (i, k) in ((10, 2), (13, 0), (19, 3))
            wide = i in (2, 6, 13)
            grade = max(group.grade(p, x + t) for t in (-1.1, 0, 1.1))
            sill = grade + 0.064 if entry else max(grade + 0.661, level + 0.205)
            w = 2.18 if entry else (2.791 if wide else 1.393)
            spring = level + (2.17 if entry else 2.422)
            rise = min(1.115, w * 0.5)
            e.opening(
                k,
                0,
                x,
                w,
                sill,
                spring,
                rise,
                door="Ivory" if entry else None,
                depth=0.356 if entry else 0.228,
            )
            upper = wide or (i == 4 and k in (1, 2, 3)) or (i == 11 and k == 0)
            w = 2.891 if wide else (1.965 if upper else 1.335)
            e.opening(
                k,
                1,
                x,
                w,
                level + 4.902,
                level + (7.894 if upper else 8.427),
                0.991 if upper else 0,
                grid=(6 if wide else 4, 7),
            )
            if not upper:
                j.strip(
                    "InfillBrick",
                    (
                        (x - 0.738, level + 8.51),
                        (x + 0.738, level + 8.51),
                        (x + 1, level + 8.925),
                        (x - 1, level + 8.925),
                    ),
                    0.04,
                )
        e.close(base, level + 10.281)
        for a, b, d in (
            (3.856, 4.023, 0.12),
            (9.38, 9.96, 0.143),
            (9.96, 10.118, 0.212),
            (10.118, 10.317, 0.303),
        ):
            bevel(j, "Ivory", -0.027, p.w + 0.027, level + a, level + b, d)
    portico(mesh, group, edges[10], level, False)
    tower(mesh, edges[10], level)
    return mesh, panels
