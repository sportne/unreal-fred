"""C1 and Regional02 meet on William Street. L owns both shared batch hides."""

from collections import defaultdict
from functools import cache

from .fronts import Block, c, h, regional, sh

HIDE = h.kit.HIDE[2:4]
CUT = (2317283, 2317294, 2317299, 2317318)


@cache
def prior():
    rows = {k: v for k, v in h.kit.sources().items() if v[0] in HIDE}
    if len(rows) != 20 or not all(regional.owner(i) in rows for i in CUT):
        raise ValueError("Review C1 William batch")
    return rows


@cache
def tiers(owner):
    roofs = defaultdict(list)
    for _, t, _ in prior()[regional.owner(owner)][1]:
        if c.normal(t)[2] > 0.01:
            roofs[round(t[0][2], 2)].append(sh.Polygon([p[:2] for p in t]))
    return {z: sh.orient_polygons(sh.union_all(g)) for z, g in roofs.items()}


class William(Block):
    def __init__(self, label, ground, plans, wings, retained=()):
        super().__init__(label, ground, plans, retained=retained)
        self.wings = wings
        self.targets.update({regional.owner(k): label for k in wings})
        self.coowners = {
            k: v
            for k, v in prior().items()
            if k in self.targets or (label == "L" and int(k[5:]) not in CUT)
        }

    def sources(self):
        return self.coowners | super().sources()

    def geometry(self):
        return {"BlockBuilding_" + k[5:]: self.build(k)[0] for k in self.sources()}

    def obstacles(self):
        return sh.STRtree(
            [h.footprint(regional.owner(i)) for i in self.plans]
            + [s for i in self.wings for s in tiers(i).values()]
            + list(self.retained)
        )

    def build(self, key):
        if key not in self.coowners:
            return super().build(key)
        mesh, panels = defaultdict(list), []
        owner = int(key[5:])
        if key not in self.targets:
            for _, tri, path in self.coowners[key][1]:
                mesh[path].append((tuple(map(c.ue, tri)), c.DEFAULT, c.PIGMENT))
        else:
            if self.wings[owner].keys() != tiers(owner).keys():
                raise ValueError((key, "Changed C1 divisions"))
            for z, shape in tiers(owner).items():
                group, lights = self.piece(shape, self.wings[owner][z])
                for path, faces in group.items():
                    mesh[path].extend(faces)
                panels.extend(lights)
        return mesh, panels


def walls(shape):
    pts = list(shape.exterior.coords)[:-1]
    start = pts.index(min(pts))
    pts = pts[start:] + pts[:start]
    return [h.plane(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]


def canopy(mesh, wall, z, paint, depth, a=0, b=None):
    b = wall.w if b is None else b
    j = c.Joinery(mesh, wall)
    j.box(paint, a, b, z, z + 0.201, depth)
    j.box("Ivory", a, b, z + 0.028, z + 0.067, depth + 0.024, depth - 0.016)
    top = [
        wall.pt(x, z + 0.2 + (0.45 if d == 0 else 0), d)
        for x, d in ((a, depth), (b, depth), (b, 0), (a, 0))
    ]
    c.add(mesh, paint, *top)
    c.add(mesh, "Ivory", *reversed(top))
    for end in (a, b):
        pts = [
            wall.pt(end, z + 0.2, 0),
            wall.pt(end, z + 0.2, depth),
            wall.pt(end, z + 0.65, 0),
        ]
        c.add(mesh, paint, *pts[:: 1 if end == b else -1])


def mechanical(mesh, units, z):
    for u, v, w in units:
        j = h.Timber(mesh, c.east(u, v, z))
        j.box("Zinc", -w, w, -0.09, 0.84, w, -w)
        j.box("Flashing", -w - 0.03, w + 0.03, 0.84, 0.926, w + 0.03, -w - 0.03)
        for k in range(4):
            j.box(
                "Sash",
                -w * 0.84,
                w * 0.84,
                0.21 + k * 0.126,
                0.27 + k * 0.126,
                w + 0.014,
                w - 0.017,
            )


def east_dormers(mesh, u, centers, z, width, height, rise, depth):
    unit = defaultdict(list)
    c.dormer(unit, 0, 0, 0, width / 2, height, rise, depth)
    for v in centers:
        x, y, t = c.xyz(u, v, z)
        for path, faces in unit.items():
            for tri, uv, col in faces:
                mesh[path].append(
                    (
                        tuple(
                            (100 * x - a, -100 * y - b, 100 * t + d) for a, b, d in tri
                        ),
                        uv,
                        col,
                    )
                )


def dormers(mesh, centers, v, z, facing, half, height, rise, depth):
    from blocks.charles.buildings import dormers as place

    place(mesh, centers, v, z, facing, half, height, rise, depth)
