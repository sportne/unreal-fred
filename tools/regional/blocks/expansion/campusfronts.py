"""Campus masonry, colonnades and access to the open deck on Alvey."""

from collections import defaultdict
from dataclasses import replace

from .civic import pediment
from .decks import garage, level
from .districtfronts import District, cornice, dormer_row, roof_lantern
from .folded import FoldedRoof
from .fronts import Design, c, h
from .westfronts import mechanical, walls


def hall(edge, bays, levels, door, finish, **kwargs):
    if finish not in ("Membrane", "Tar"):
        kwargs.setdefault("align", edge)
        kwargs.setdefault("fold", "well")
    return Design(c.BRICK, levels, edge, bays, door, finish, "Mahogany", **kwargs)


def colonnade(mesh, edge, grade, width, depth, height, ped=True):
    j = h.Timber(mesh, edge)
    x = edge.w / 2
    top = grade(edge, x) + height
    for offset in (-0.45, -0.161, 0.161, 0.45):
        u = x + offset * width
        h.column(
            j,
            u,
            depth - 0.376,
            grade(edge, u, depth - 0.376) - 0.184,
            top - 0.398,
            0.183,
        )
    j.box("Ivory", x - width / 2, x + width / 2, top - 0.427, top, depth, -0.056)
    j.box(
        "Stone",
        x - width / 2 - 0.078,
        x + width / 2 + 0.078,
        top,
        top + 0.122,
        depth + 0.081,
        -0.089,
    )
    if ped:
        pediment(
            mesh,
            replace(edge, origin=edge.pt(0, 0, depth)),
            top + 0.081,
            width + 0.156,
            1.878,
            depth + 0.073,
        )


def penthouses(mesh, shape, z, setback, rise, paint):
    """Break up a broad flat roof. Clip the upper level against the actual wings."""
    tops = []
    for inset in h.sh.get_parts(shape.buffer(-setback, join_style="mitre")):
        if inset.area < 18:
            continue
        level(mesh, inset, z + rise, "pale" if paint == "Membrane" else "Flashing")
        for edge in walls(inset):
            j = h.Timber(mesh, edge)
            j.box("Stone", 0, edge.w, z - 0.06, z + rise - 0.094, 0.001, -0.164)
            j.box("Ivory", 0, edge.w, z + rise - 0.107, z + rise + 0.038, 0.124, -0.211)
        tops.append(inset)
    return h.sh.union_all(tops)


def vents(mesh, shape, z, count, wide=False):
    """Space equipment in banks, fully inside the flat part of each roof."""
    from math import ceil

    inner = shape.buffer(-2.49)
    if inner.is_empty:
        return
    x0, y0, x1, y1 = inner.bounds
    nx, ny = ceil((x1 - x0) / 7.5), ceil((y1 - y0) / 9.4)
    machines = []
    for row in range(ny):
        for col in range(nx):
            pt = x0 + (col + 0.5) * (x1 - x0) / nx, y0 + (row + 0.5) * (y1 - y0) / ny
            if inner.contains(h.sh.Point(pt)):
                machines.append((*c.street((*pt, 0))[:2], 1.49 if wide else 0.92))
    step = max(1, len(machines) // count)
    mechanical(mesh, machines[::step][:count], z)


class Campus(District):
    attached = {2310702: 2310699, 2310846: 2310847}

    def arcade(self, shape, finish, backing=None):
        mesh = defaultdict(list)
        edges = walls(shape)
        z = max(self.grade(p, 0) for p in edges) + 3.814
        for t in h.sh.get_parts(h.sh.constrained_delaunay_triangles(shape)):
            corners = t.exterior.coords[:-1]
            if not t.exterior.is_ccw:
                corners = corners[::-1]
            c.add(mesh, finish, *((*pt, z) for pt in corners))
            c.add(mesh, "Ivory", *((*pt, z - 0.368) for pt in reversed(corners)))
        placed = []
        for p in edges:
            j = h.Timber(mesh, p)
            j.box("Ivory", 0, p.w, z - 0.398, z, 0.013, -0.112)
            n = max(1, round(p.w / 3.88))
            for k in range(n):
                x = (k + 0.5) * p.w / n
                spot = h.sh.Point(p.pt(x, 0, -0.25)[:2])
                # The hall carries the inside edge of an attached gallery.
                # Keep the outer columns off the door and window returns.
                if backing is not None and backing.distance(spot) < 0.65:
                    continue
                if not shape.contains(spot) or any(
                    spot.distance(q) < 1.44 for q in placed
                ):
                    continue
                h.column(j, x, -0.25, self.grade(p, x, -0.25) - 0.17, z - 0.271, 0.153)
                placed.append(spot)
        return mesh, []

    def build(self, key):
        i = int(key[5:])
        shape = self.site(i)
        if i == 2319979:
            shape = h.sh.Polygon(
                [
                    c.xyz(x, y, 0)[:2]
                    for x, y in (
                        (920.9, -1043.02),
                        (902.3, -1043.02),
                        (902.3, -1041.2),
                        (920.9, -1041.2),
                    )
                ]
            )
        if i in self.attached:
            return self.arcade(
                shape, "Flashing" if i == 2310702 else "Zinc", self.site(self.attached[i])
            )
        if i == 2319979:
            return self.arcade(shape, "Zinc")
        if i == 2319955:
            return self.parking(shape)
        mesh, panels = super().build(key)
        if i not in self.plans:
            return mesh, panels
        d = self.plans[i]
        p = walls(shape)[d.front]
        ground = self.grade(p, p.w / 2)
        z = ground + d.floors * 3.35 + 0.12 + d.raise_eave
        if d.wall == c.BRICK and d.floors >= 2:
            cornice(mesh, shape, d, ground, levels=i in (2319935, 2319937, 2320136))
        if i in (2320136, 2310798, 2319937, 2310349, 2310514, 2310325):
            setback, rise, color, units = {
                2320136: (10.11, 3.422, "Membrane", 18),
                2310798: (5.09, 2.331, "Membrane", 7),
                2319937: (7.21, 1.747, "Tar", 9),
                2310349: (3.47, 1.033, "Tar", 4),
                2310514: (4.72, 1.469, "Tar", 3),
                2310325: (3.855, 1.091, "Membrane", 3),
            }[i]
            upper = penthouses(mesh, shape, z, setback, rise, color)
            vents(mesh, upper, z + rise, units, i in (2320136, 2319937))
            if i == 2320136:
                for arc in walls(shape)[56:64]:
                    j = h.Timber(mesh, arc)
                    j.box("Stone", 0, arc.w, z + 0.011, z + 0.625, 0.116, -0.647)
                    j.box("Ivory", 0, arc.w, z + 0.614, z + 0.843, 0.419, -0.67)
            elif i == 2310798:
                colonnade(mesh, p, self.grade, 10.67, 3.1, 6.491)
            elif i == 2310349:
                colonnade(mesh, walls(shape)[39], self.grade, 9.42, 2.775, 6.535)
        if i in (2319935, 2310461, 2310847):
            roof = FoldedRoof(shape, 0, d.fold, z, p.n, d.pitch)
            cap = roof.caps[0]
            center = cap.representative_point().coords[0]
            top = roof.height(center)
            if i == 2319935:
                u, v, _ = c.street((*center, 0))
                roof_lantern(mesh, u, v, top - 0.147, 0.488)
                colonnade(mesh, p, self.grade, 12.568, 2.842, 6.59, False)
            else:
                vents(mesh, cap, top, 8)
                if i == 2310461:
                    colonnade(mesh, walls(shape)[34], self.grade, 9.916, 2.803, 6.61)
        if i == 2310474:
            dormer_row(mesh, shape, d, z, 7, 1.531)
        if i == 2319968:
            dormer_row(mesh, shape, d, z, 4, 0.851, span=(2.55, 12.37))
        return mesh, panels

    def parking(self, shape):
        mesh, _ = garage(
            shape,
            self.ground,
            33.43,
            3,
            "Stone",
            step=2.926,
            openings=(0, 3, 4),
            ramp=(0, 33, 61, 14.7, 21.3),
            passage=(0, 8.82, 12.69),
        )
        west = walls(shape)[0]
        j = h.Timber(mesh, west)
        for x in (0.32, 90.1):
            j.box("Stone", x, x + 4.72, 33.37, 36.624, -0.56, -5.19)
            j.box("Zinc", x - 0.075, x + 4.795, 36.607, 36.835, -0.48, -5.27)
        # Walk from the western opening to the paved Alvey verge. The surface
        # drops away sharply beyond the curb and is left intact under the span.
        a, b = west.pt(8.97, 33.43, 0.002), west.pt(12.54, 33.43, 0.002)
        e, f = c.xyz(1192.22, -1090.31, 32.24), c.xyz(1192.22, -1086.81, 32.24)

        def lift(pt, dz):
            return (*pt[:2], pt[2] + dz)

        c.add(mesh, "Stone", b, a, e, f)
        c.add(mesh, "Stone", *(lift(p, -0.462) for p in (f, e, a, b)))
        for l, r in ((a, e), (f, b), (e, f)):
            c.add(mesh, "Ivory", l, lift(l, -0.462), lift(r, -0.462), r)
        for start, end in ((a, e), (f, b)):
            edge = h.plane(start[:2], end[:2])
            k = h.Timber(mesh, edge)
            for u in range(23):
                x = edge.w * u / 22
                z = start[2] + (end[2] - start[2]) * u / 22
                k.box("Sash", x - 0.036, x + 0.036, z - 0.055, z + 1.17, 0.011, -0.068)
                if u in (7, 15):
                    k.box(
                        "Stone",
                        x - 0.317,
                        x + 0.317,
                        self.grade(edge, x, -0.465) - 0.747,
                        z - 0.337,
                        -0.144,
                        -0.828,
                    )
            for height in (0.27, 0.724, 1.132):
                k.strip(
                    "Sash",
                    (
                        (0, start[2] + height),
                        (edge.w, end[2] + height),
                        (edge.w, end[2] + height + 0.063),
                        (0, start[2] + height + 0.063),
                    ),
                    0.019,
                    -0.092,
                )
        return mesh, []
