"""Open reinforced-concrete levels clipped to an existing building outline."""

from collections import defaultdict

from .fronts import c, h, public, sh
from .westfronts import walls


def service_apron(mesh, panels, grade, *, skirt=0.51):
    """Join a level roll-up sill to a sloping drive across the full opening."""
    for p in panels:
        if p.mat != "HousePane" or p.h < 2.22 or p.w < 2.3:
            continue
        run = p.depth + 1.86
        radius = p.w / 2 + 0.058
        for k in range(8):
            a, b = (radius * (s / 4 - 1) for s in (k, k + 1))
            l, r = (grade(p, x, run) - p.origin[2] + 0.021 for x in (a, b))
            c.add(mesh, "Stone", p.pt(a, l, run), p.pt(b, r, run), p.pt(b, -0.018, 0))
            c.add(
                mesh, "Stone", p.pt(a, l, run), p.pt(b, -0.018, 0), p.pt(a, -0.018, 0)
            )
            if k in (0, 7):
                x, toe = (b, r) if k else (a, l)
                side = (
                    p.pt(x, -skirt, 0),
                    p.pt(x, -skirt, run),
                    p.pt(x, toe, run),
                    p.pt(x, -0.018, 0),
                )
                c.add(mesh, "Stone", *side[:: -1 if k else 1])


def concrete_floor(mesh, shape, ground):
    """Clip concrete to the actual grade triangles, including the sloping aprons."""
    local = sh.transform(shape, lambda xy: xy @ public.GRID.T)
    for _, xy, z in public._pieces(ground.GROUND, local, public.WALK):
        for tri in public.np.dstack((xy, z + 0.044)):
            c.add(mesh, "Stone", *map(tuple, tri))


def level(mesh, shape, z, paint):
    # Triangulate once per floor. Gaps between the beams stay open to the sky.
    for t in sh.get_parts(sh.constrained_delaunay_triangles(shape)):
        xy = list(t.exterior.coords)[:-1]
        top = [(*p, z) for p in xy[:: 1 if t.exterior.is_ccw else -1]]
        c.add(mesh, paint, *top)
        c.add(mesh, "Stone", *((x, y, z - 0.255) for x, y, z in reversed(top)))


def garage(
    shape,
    ground,
    roof,
    count,
    wall=c.BRICK,
    step=3.072,
    openings=(),
    ramp=None,
    passage=None,
):
    """Each real level has a continuous soffit, waist-height curb and open bays."""
    mesh = defaultdict(list)
    concrete_floor(mesh, shape, ground)
    for i in range(count):
        floor = shape
        if i == 0 and ramp:
            edge, start, end, left, right = ramp
            p = walls(shape)[edge]
            outline = [
                p.pt(x, 0, -d)[:2]
                for x, d in ((start, left), (end, left), (end, right), (start, right))
            ]
            cutout = sh.Polygon(outline)
            if not shape.contains(cutout):
                raise ValueError("Ramp outside deck")
            floor = shape - cutout
            z0 = roof - step
            for j, k in ((0, 1), (3, 2)):
                a, b = outline[j], outline[k]
                c.add(
                    mesh,
                    "Stone",
                    (*a, z0 - 0.255),
                    (*b, roof - 0.255),
                    (*b, roof),
                    (*a, z0),
                )
                c.add(
                    mesh,
                    "Ivory",
                    (*a, z0),
                    (*b, roof),
                    (*b, roof + 0.71),
                    (*a, z0 + 0.71),
                )
            for j, k, l in ((0, 1, 2), (2, 3, 0)):
                pts = [(*outline[a], z0 if a in (0, 3) else roof) for a in (j, k, l)]
                c.add(mesh, "Stone", *pts[:: 1 if cutout.exterior.is_ccw else -1])
                c.add(
                    mesh,
                    "Stone",
                    *(
                        (x, y, z - 0.255)
                        for x, y, z in pts[:: -1 if cutout.exterior.is_ccw else 1]
                    ),
                )
        level(mesh, floor, roof - step * i, "Stone")
    for edge, p in enumerate(walls(shape)):
        j = h.Timber(mesh, p)
        gap = passage and passage[0] == edge
        n = max(1, round(p.w / 5.084))
        z0 = min(ground.surface(p.pt(s, 0, 0)[:2])[0] for s in (0, p.w)) - 0.394
        for k in range(n):
            x = k * p.w / n
            r = min(x + 0.537, p.w)
            short = gap and r > passage[1] and x < passage[2]
            j.box(wall, x, r, z0, roof if short else roof + 0.855, 0.009, -0.617)
        for i in range(count):
            z = roof - i * step
            spans = [(0, p.w)]
            if gap and i == 0:
                spans = [(0, passage[1]), (passage[2], p.w)]
                j.box(wall, passage[1], passage[2], z - 0.316, z, 0.052, -0.421)
            for a, b in spans:
                j.box(wall, a, b, z - 0.316, z + 0.828, 0.052, -0.421)
                j.box("Ivory", a, b, z + 0.828, z + 0.943, 0.098, -0.459)
        if edge not in openings:
            j.box(wall, 0, p.w, z0, z0 + 1.13, 0.084, -0.424)
    return mesh, []
