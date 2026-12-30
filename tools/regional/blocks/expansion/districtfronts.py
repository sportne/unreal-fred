"""Reusable exterior recipes for the small lots beyond Prince Edward.

Select streets and stories by hand. Use the eave boundary for the shorter
rear service and accessory structures without guessing additional addresses.
"""

from collections import defaultdict
from dataclasses import replace

from .folded import FoldedRoof
from .fronts import Design, c, check_panel, h
from .nfronts import porch
from .southfronts import Charlotte
from .westfronts import walls


def house(edge, finish="Whitewash", roof=c.SLATE, bays=3, stories=2, **kwargs):
    return Design(
        finish,
        stories,
        edge,
        bays,
        kwargs.pop("door", bays // 2),
        roof,
        kwargs.pop("paint", "Sash"),
        shutters=kwargs.pop("shutters", True),
        **kwargs,
    )


def secondary(owners, *, aligned=False):
    plans = {}
    for owner in owners:
        shape = h.footprint(f"VGIN:{owner}")
        faces = walls(shape)
        i = max(range(len(faces)), key=lambda j: faces[j].w)
        spec = ("Whitewash", "Limewash", "InfillBrick")[owner % 3]
        cap = "Tar" if shape.area < 9 else ("Zinc" if owner % 2 else c.SLATE)
        count = max(1, round(faces[i].w / 4)) if shape.area > 9 else 0
        # Follow a shed's own eaves on oblique streets. A fixed world
        # axis on a 45-degree plot makes a ridge between opposite corners.
        plans[owner] = Design(
            spec, 1, i, count, None, cap, align=i if aligned and cap != "Tar" else None
        )
    return plans


class District(Charlotte):
    porch_radius = None

    def __init__(
        self,
        label,
        ground,
        plans,
        wings=None,
        porches=None,
        protected=(),
        porch_ids=(),
        stacks=None,
        north_setbacks=None,
    ):
        super().__init__(label, ground, plans, wings or {}, porches)
        self.retained = [h.footprint(f"VGIN:{i}") for i in protected]
        self.verandas = porch_ids
        self.stacks = stacks or {}
        self.north_setbacks = north_setbacks or {}

    def site(self, i):
        if i not in self.north_setbacks:
            return super().site(i)
        # Only move the wall and its short returns in the preview. The
        # survey eave edge can run through a ground-level walking route.
        limit, offset = self.north_setbacks[i]
        pts = h.outline(f"VGIN:{i}")
        for k, point in enumerate(pts):
            u, v, _ = c.street((*point, 0))
            if v < limit:
                pts[k] = c.xyz(u, v + offset, 0)[:2]
        shape = h.sh.Polygon(pts)
        if not shape.is_valid or min(pts) != pts[0]:
            raise ValueError(("Check setback and wall numbering", i))
        return shape

    def build(self, key):
        owner = int(key[5:])
        if owner in self.north_setbacks:
            mesh, panels = self.piece(self.site(owner), self.plans[owner])
        else:
            mesh, panels = super().build(key)
        if owner in self.verandas:
            wall = walls(self.site(owner))[self.plans[owner].front]
            z = self.grade(wall, wall.w * 0.5)
            porch(
                mesh,
                wall,
                1.238,
                z + 2.942,
                4 if wall.w > 5.43 else 2,
                "Zinc",
                ground=self.ground,
                radius=self.porch_radius,
            )
        for stack in self.stacks.get(owner, ()):
            h.kit.stack(mesh, *stack)
        return mesh, panels


def wing(key, indices, recipe):
    """Split at existing eave corners. Keep edge references in source order."""
    pts = h.outline(key)
    origin = min(indices, key=lambda j: pts[j])
    order = indices[indices.index(origin) :] + indices[: indices.index(origin)]
    shape = h.sh.Polygon([pts[j] for j in order])
    if not shape.is_valid or not shape.exterior.is_ccw:
        raise ValueError(("Invalid wing", key, indices))
    return shape, replace(
        recipe,
        front=order.index(recipe.front),
        extra={order.index(i): v for i, v in recipe.extra.items()},
        align=order.index(recipe.align) if recipe.align is not None else None,
    )


def cornice(mesh, shape, design, level, paint="Ivory", levels=True):
    """Project light coping and belt courses along all the longer elevations."""
    for p in walls(shape):
        if p.w < 1.24:
            continue
        j = h.Timber(mesh, p)
        if levels:
            for i in range(1, design.floors):
                z = level + 3.35 * i
                j.box(paint, 0, p.w, z - 0.106, z + 0.091, 0.108, -0.042)
        z = level + design.floors * 3.35 + 0.12 + design.raise_eave
        j.box(paint, 0, p.w, z - 0.227, z + 0.166, 0.231, -0.197)


def dormer_row(mesh, shape, design, eave, count, offset=1.18, *, roof=None, span=None):
    """Turn the recessed dormer to follow the actual street on a diagonal lot."""
    p = walls(shape)[design.front]
    if roof is None:
        roof = FoldedRoof(shape, 0, design.fold or 1, eave, p.n, design.pitch)
    for i in range(count):
        start, end = span or (0, p.w)
        x = start + (i + 0.5) * (end - start) / count
        hgt = roof.height(p.pt(x, 0, -offset)[:2])
        peak = 1.531
        depth = next(
            (
                d * 0.1
                for d in range(8, 73)
                if roof.height(p.pt(x, 0, -offset - d * 0.1)[:2]) > hgt + peak
            ),
            None,
        )
        if not depth:
            raise ValueError(("Dormer too high for roof", x, hgt))
        unit = defaultdict(list)
        c.dormer(unit, 0, 0, 0, 0.707, 1.128, 0.381, depth + 0.04)

        def place(pt, x=x, hgt=hgt):
            a, b, t = pt
            out, s, z = c.street((a, -b, t))
            return c.ue(p.pt(x + s / 100, hgt - 0.033 + z / 100, -offset + out / 100))

        for mat, faces in unit.items():
            mesh[mat].extend(
                (tuple(map(place, tri)), uv, col) for tri, uv, col in faces
            )


def pavilion(shape, ground):
    mesh = defaultdict(list)
    center = shape.centroid.coords[0]
    z = ground.surface(center)[0] + 2.793
    for p in walls(shape):
        j = h.Timber(mesh, p)
        base = ground.surface(p.origin[:2])[0] - 0.121
        h.column(j, 0, 0, base, z - 0.247, 0.115)
        j.box("Whitewash", 0, p.w, z - 0.247, z, 0.142, -0.142)
        a, b = p.pt(0, z, 0), p.pt(p.w, z, 0)
        c.add(mesh, "pale", a, b, (*center, z + 1.447))
        c.add(
            mesh,
            "Ivory",
            (*center, z + 1.372),
            p.pt(p.w, z - 0.051, 0),
            p.pt(0, z - 0.051, 0),
        )
    return mesh, []


def solar_bank(mesh, key, shape, design, eave, columns, rows=2, sides=(1,)):
    """Mount each framed module wholly on one hip or gable plane."""
    normal = walls(shape)[design.align].n
    if design.cross:
        normal = (-normal[1], normal[0])
    roof = FoldedRoof(shape, 0, design.fold or 1, eave, normal, design.pitch)
    ((a, b, l, r, _),) = roof.cells
    for side in sides:
        for col in range(columns):
            for row in range(rows):
                u = (a + b) / 2 + side * (0.89 + 1.29 * row)
                v = (l + r) / 2 + (col - (columns - 1) / 2) * 1.09
                for mat, dz, w, hgt in (
                    ("Zinc", 0.055, 0.633, 0.533),
                    ("Sash", 0.067, 0.601, 0.501),
                ):
                    pts = [
                        roof.xy((u + dx, v + dy))
                        for dx, dy in ((-w, -hgt), (w, -hgt), (w, hgt), (-w, hgt))
                    ]
                    check_panel(shape, key, pts)
                    corners = [(*point, roof.height(point) + dz) for point in pts]
                    if (
                        abs(
                            roof.height(roof.xy((u, v)))
                            + dz
                            - sum(p[2] for p in corners) / 4
                        )
                        > 0.00001
                    ):
                        raise ValueError(("Plate crosses a roof fold", key, col, row))
                    c.add(mesh, mat, *corners)


def hip_dormer(mesh, shape, d, eave):
    """A single hipped dormer recessed into a street slope."""
    p = walls(shape)[d.front]
    roof = FoldedRoof(shape, 0, d.fold, eave, p.n, d.pitch)
    center = p.w / 2
    wall = h.plane(
        p.pt(center - 0.781, 0, -0.927)[:2], p.pt(center + 0.781, 0, -0.927)[:2]
    )
    z = roof.height(wall.pt(0.781, 0, 0)[:2]) - 0.034
    t = z + 1.173
    j = h.Timber(mesh, wall)
    h.cut(mesh, wall, "Ivory", 0.26, 1.302, z + 0.135, t - 0.116, (), False)
    for a, b, l, r in (
        (0, 0.26, z - 0.14, t),
        (1.302, 1.562, z - 0.14, t),
        (0.26, 1.302, z - 0.14, z + 0.135),
        (0.26, 1.302, t - 0.116, t),
    ):
        j.box("Ivory", a, b, l, r, 0, -0.184)
    depth = next(
        (
            s * 0.1
            for s in range(16, 65)
            if all(
                roof.height(wall.pt(x, 0, -s * 0.1)[:2]) > y
                for x, y in ((0.781, t + 0.349), (0, t), (1.562, t))
            )
        ),
        None,
    )
    if not depth:
        raise ValueError("Hip dormer crosses ridge")
    for x in (0, 1.448):
        j.box("Ivory", x, x + 0.114, z - 0.144, t, -0.103, -depth)
    j.box("Ivory", -0.083, 1.645, t - 0.089, t, 0.132, -depth)
    a, b, r, s = [
        wall.pt(x, t + 0.002, y)
        for x, y in ((-0.13, 0.168), (1.692, 0.168), (1.692, -depth), (-0.13, -depth))
    ]
    peak = wall.pt(0.781, t + 0.349, -0.637)
    back = wall.pt(0.781, t + 0.349, -depth)
    c.add(mesh, c.SLATE, a, b, peak)
    c.add(mesh, c.SLATE, b, r, back, peak)
    c.add(mesh, c.SLATE, s, a, peak, back)


def roof_lantern(mesh, u, v, z, scale=0.43):
    """Reduce the square louvered cupola to a small ventilator at ridge level."""
    from .nfronts import cupola

    source = defaultdict(list)
    cupola(source, 0, 0, 0)
    center = c.ue(c.xyz(u, v, z))
    for mat, faces in source.items():
        for tri, uv, color in faces:
            mesh[mat].append(
                (
                    tuple(
                        tuple(x + y * scale for x, y in zip(center, pt)) for pt in tri
                    ),
                    uv,
                    color,
                )
            )


def arcade(mesh, p, top, bays, grade, finish="Ivory"):
    """Use the actual mullion pitch so columns miss door and glazing centers."""
    j = h.Timber(mesh, p)
    j.box(finish, 0.047, p.w - 0.047, top - 0.36, top, 2.384, -0.041)
    j.box("Flashing", 0.031, p.w - 0.031, top, top + 0.104, 2.415, -0.051)
    for k in range(0, bays + 1, 2):
        x = 0.239 if k == 0 else p.w - 0.239 if k == bays else p.w * k / bays
        floor = grade(p, x, 2.051)
        j.box(finish, x - 0.174, x + 0.174, floor - 0.209, top - 0.344, 2.225, 1.877)
        j.box("Stone", x - 0.21, x + 0.21, floor - 0.247, floor + 0.617, 2.261, 1.841)


def inset_hip(mesh, p, z, begin, end, depth, finish, pitch=0.423):
    """A raised rectangular roof over part of a flat range."""
    outline = h.sh.Polygon(
        [
            p.pt(x, 0, -y)[:2]
            for x, y in ((begin, 0), (end, 0), (end, depth), (begin, depth))
        ]
    )
    h.Timber(mesh, p).box("Ivory", begin, end, z - 0.037, z + 0.213, 0.046, -depth)
    FoldedRoof(outline, 0, "hip", z + 0.22, p.n, pitch).mesh(mesh, finish)
    return h.plane(p.pt(begin, 0, 0)[:2], p.pt(end, 0, 0)[:2])


def roof_rim(mesh, site, z, paint, depth=2.46, rise=1.384):
    """A low hipped perimeter with an open central mechanical well."""
    inner = site.buffer(-depth, join_style="mitre")
    if inner.is_empty:
        raise ValueError("No space for mechanical well")
    rim = site - inner
    for tri in h.sh.get_parts(h.sh.constrained_delaunay_triangles(rim)):
        points = list(tri.exterior.coords)[:3]
        levels = [
            z + 0.028 + rise * min(1, site.boundary.distance(h.sh.Point(xy)) / depth)
            for xy in points
        ]
        c.add(
            mesh,
            paint,
            *[(*xy, height) for xy, height in zip(points, levels)][
                :: 1 if tri.exterior.is_ccw else -1
            ],
        )
    for piece in h.sh.get_parts(inner):
        for p in walls(h.sh.orient_polygons(piece)):
            h.Timber(mesh, p).box(
                "Zinc", 0, p.w, z - 0.016, z + 0.026 + rise, 0.046, -0.07
            )
