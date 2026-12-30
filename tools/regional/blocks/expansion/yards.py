"""Block courts, marked stalls and visual driveway flares on retained ground."""

from functools import cache
from itertools import pairwise

from . import street
from .public import GRID, REGION, Surface, central, kit, np, sh

APRONS = REGION["aprons"]


def track(spec, paint=False, *, stripe_width=0.08):
    """Parallel grade-following lanes around a grass infield."""
    x, y, degrees, half, radius, count, pitch = spec
    angle = np.deg2rad(degrees)
    axis = np.array([np.cos(angle), np.sin(angle)])
    line = sh.LineString([x, y] + np.outer([-half, half], axis))

    def oval(distance):
        return line.buffer(distance, quad_segs=24)

    if not paint:
        return oval(radius + count * pitch) - oval(radius)
    return sh.union_all(
        [
            oval(r + stripe_width / 2) - oval(r - stripe_width / 2)
            for r in np.linspace(radius + 0.12, radius + count * pitch - 0.12, count + 1)
        ]
    )


def tennis_lines(courts):
    from .parks import court_lines

    painted = []
    template = court_lines([(0, 0, True)])
    for x, y, bearing in courts:
        theta = np.deg2rad(bearing)
        axis = np.array([np.cos(theta), np.sin(theta)])
        basis = np.array([axis, [-axis[1], axis[0]]])
        painted.append(sh.transform(template, lambda p: p @ basis + [x, y]))
    return sh.union_all(painted)


def curve(start, center, radius, angle0, angle1, end, width):
    """Straight approaches with a sampled circular bend, in grid metres."""
    theta = np.linspace(np.deg2rad(angle0), np.deg2rad(angle1), 11)
    bend = np.asarray(center) + radius * np.c_[np.cos(theta), np.sin(theta)]
    axis = sh.LineString([start, *bend, end])
    return axis.buffer(width / 2, cap_style="flat")


def stalls(
    x, y, depth, count, pitch=2.69, aisle=0, turn=False, skew=0, bearing=0, *, width=0.1
):
    """Optional striped access aisles flank a central row of parking spaces."""
    if count < 1 or (aisle and count < 2):
        raise ValueError("Check parking row")

    def bar(a, b):
        return sh.LineString((a, b)).buffer(width / 2, cap_style="flat")

    def pt(u, v):
        u += skew * v
        if bearing:
            angle = np.deg2rad(bearing)
            c, s = np.cos(angle), np.sin(angle)
            u, v = u * c - v * s, u * s + v * c
        return (x + v, y + u) if turn else (x + u, y + v)

    widths = [pitch] * count
    if aisle:
        widths = [pitch, aisle] + widths[2:] + [aisle, pitch]
    ticks = np.cumsum([0] + widths)
    result = [bar(pt(u, 0), pt(u, depth)) for u in ticks]
    result.append(bar(pt(ticks[0], 0), pt(ticks[-1], 0)))
    for w, (left, right) in zip(widths, pairwise(ticks), strict=True):
        if w != pitch:
            for v in np.linspace(0.05, 0.67, 5):
                result.append(bar(pt(left, v * depth), pt(right, (v + 0.27) * depth)))
    return sh.union_all(result)


class Yards:
    def __init__(self, site):
        self.street, self.data = site, site.data
        self.plan = cache(self.plan)
        self.yards = cache(self.yards)
        self.markings = cache(self.markings)
        self._build = cache(self._build)
        self.note = (
            self.data["source"]
            + " Cross-block paths, parking count and widths inferred."
        )

    def plan(self, key):
        """Unclipped paving. Use the same limits to cut lawns around angled lanes."""
        spec = self.data["yards"][key]
        plan = sh.union_all(
            [sh.box(*b) for b in spec["boxes"]]
            + [sh.Polygon(p) for p in spec.get("polygons", [])]
            + [
                sh.LineString(line).buffer(0.017, cap_style="flat", join_style="bevel")
                for line in spec.get("joints", ())
            ]
        )
        if spec.get("park"):
            plan |= self.street.park()
        if spec.get("apron"):
            plan |= self.street.apron()
        if spec.get("circle"):
            plan |= self.street.circle()
        if "seat" in spec:
            x, y, r = spec["seat"]
            plan |= sh.Point(x, y).buffer(r, quad_segs=10)
        if "rotary" in spec:
            from .parks import rotary

            plan |= rotary(spec["rotary"])
        if spec.get("octagon"):
            x, y, r = spec["octagon"]
            plan |= sh.Point(x, y).buffer(r, quad_segs=2)
        if "curve" in spec:
            plan = curve(*spec["curve"]) | plan
        if "track" in spec:
            plan |= track(spec["track"])
        if "inset" in spec:
            # Follow the curved road margins on the irregular blocks.
            perimeter = sh.transform(
                self.street.ground.district(), lambda xy: xy @ GRID.T
            )
            plan &= perimeter.buffer(-spec["inset"], join_style="mitre")
        for x, y, r in spec.get("wells", ()):
            plan -= sh.Point(x, y).buffer(r, quad_segs=7)
        for x, y, side, bearing in spec.get("square_wells", ()):
            angle = np.deg2rad(bearing)
            axis = np.array([np.cos(angle), np.sin(angle)])
            normal = np.array([-axis[1], axis[0]])
            plan -= kit.rect([x, y], axis, normal, side / 2, -side / 2, side / 2)
        return plan

    def yards(self):
        """Earlier paths take precedence over a drive or court that meets them."""
        covered = (
            self.street.lawns()
            | sh.union_all(list(self.street.walks().values()))
            | self.street.reserved()
        )
        result = {}
        for key in self.data["yards"]:
            plan = self.plan(key)
            result[key] = plan - covered
            covered |= plan
        return result

    def markings(self):
        result = {}
        for key, spec in self.data["yards"].items():
            if "track" in spec:
                result[key] = track(
                    spec["track"], paint=True, stripe_width=spec.get("stripe_width", 0.08)
                )
            if "tennis" in spec:
                result[key] = tennis_lines(spec["tennis"])
            if "parking" in spec:
                plan = sh.Polygon()
                for row in spec["parking"]:
                    plan |= stalls(*row, width=spec.get("stripe_width", 0.1))
                for crossing in spec.get("crossings", ()):
                    plan |= street.ladder(*crossing)
                for x, y, heading in spec.get("arrows", ()):
                    # Bearing in local block coordinates, counterclockwise from east.
                    a = np.deg2rad(heading)
                    u = np.array([np.cos(a), np.sin(a)])
                    v = np.array([-u[1], u[0]])
                    outline = [
                        (-1.45, -0.12), (0.3, -0.12), (0.3, -0.6), (1.45, 0),
                        (0.3, 0.6), (0.3, 0.12), (-1.45, 0.12),
                    ]
                    plan |= sh.Polygon(np.asarray(outline) @ [u, v] + [x, y])
                for x, y, w, h in spec.get("hatches", []):
                    stripe = spec["stripe_width"]
                    border = sh.box(x, y, x + w, y + h)
                    plan |= border.boundary.buffer(stripe / 2, join_style="mitre")
                    for t in np.arange(x - h, x + w, 1.1):
                        bar = sh.LineString([(t, y), (t + h, y + h)])
                        plan |= border & bar.buffer(stripe / 2, cap_style="flat")
                result[key] = plan
        return result

    def apron(self, key, depth, lo, hi):
        """Follow the installed 18 cm curb, including slope changes within the drive."""
        direction = self.data.get("apron_normals", {}).get(key)
        dx, dy = direction or self.street.out[key.partition("_")[0]]
        out = [dx, dy] @ GRID
        basis = np.array([out, [-out[1], out[0]]])
        if direction is None and dx - dy < 0:
            lo, hi = -hi, -lo
        center = [depth, (lo + hi) / 2] @ basis
        local = dict(self.street.ground.patch(center, (hi - lo) / 2 + 1))
        support = np.vstack([local["Curb"], local["Gutter"]])
        plan = sh.union_all(sh.polygons(local["Curb"][:, :, :2] @ basis.T))
        breaks = (support[:, :, :2] @ basis.T)[:, :, 1]
        uniform = np.linspace(lo, hi, int(np.ceil((hi - lo) / 0.25)) + 1)
        s = np.unique(
            np.r_[
                uniform,
                lo + 0.5,
                hi - 0.5,
                np.round(breaks[(breaks > lo) & (breaks < hi)], 3),
            ]
        )
        spans = np.stack(
            [np.c_[s * 0 + depth - 0.65, s], np.c_[s * 0 + depth + 0.65, s]], axis=1
        )
        limits = sh.bounds(sh.intersection(plan, sh.linestrings(spans)))
        if not np.allclose(limits[:, 2] - limits[:, 0], 0.18, atol=0.0001):
            raise ValueError("Check curb width " + key)
        d = limits[:, :1] + np.array([0.003, 0.1445, 0.1805, 0.473])
        grid = np.stack([d, np.broadcast_to(s[:, None], d.shape)], axis=2)
        xy = grid @ basis
        z = central._heights(support, xy.reshape(-1, 2)).reshape(d.shape)
        if not np.isfinite(z).all():
            raise ValueError("Check curb support " + key)
        fade = np.clip(np.minimum(s - lo, hi - s) / 0.5, 0, 1)
        slope = z[:, 1] + (0.036 / 0.3285) * (z[:, 3] - z[:, 1])
        z[:, 2] += np.maximum(0.0, slope - z[:, 2]) * fade
        # The original gutter's crossfall changes between grade stations.
        # Leave a 6 mm cover to clear both diagonals at the drive flare.
        xyz = np.dstack([xy, z + 0.006]).reshape(-1, 3)
        faces = np.array(
            [
                tri
                for i in range(len(xyz) - 4)
                if i % 4 != 3
                for tri in ((i, i + 1, i + 5), (i, i + 5, i + 4))
            ]
        )
        mesh = Surface(
            "Street_" + key + "_Apron",
            "curb apron",
            self.street.evidence(key),
            self.street.ground,
        )
        finish = self.data.get("apron_finish", "concrete")
        mesh.add(street.MATERIALS[finish], xyz[faces], grid.reshape(-1, 2)[faces])
        return mesh

    def _build(self):
        rows, meshes = [], {}
        for key, plan in self.yards().items():
            mesh = Surface("YD_" + key, "yard", self.note, self.street.ground)
            mesh.lay(
                plan, ["ground"], street.MATERIALS[self.data["yards"][key]["finish"]]
            )
            if "gravel_repeat" in self.data["yards"][key]:
                # Vary the grain continuously over broad service courts. Work
                # in metres so different terrain triangles share the same UVs.
                repeat = self.data["yards"][key]["gravel_repeat"]
                for material, faces in mesh.slots.items():
                    xy = np.array([p for p, _, _ in faces])[:, :, :2] / [100, -100]
                    uv = xy / repeat + 0.19 * np.sin(0.47 * xy[:, :, ::-1])
                    uv -= np.rint(uv.mean(axis=1, keepdims=True))
                    mesh.slots[material] = [
                        (p, coords, rgb)
                        for (p, _, rgb), coords in zip(faces, uv.tolist(), strict=True)
                    ]
            if "color" in self.data["yards"][key]:
                from .pool import PALETTE

                rgb = self.data["yards"][key]["color"]
                mesh.slots = {
                    PALETTE: [
                        (p, t, [rgb] * 3)
                        for faces in mesh.slots.values()
                        for p, t, _ in faces
                    ]
                }
            mesh.emit(rows, meshes)
        for key, plan in self.markings().items():
            # Compact origins limit float32 drift across the longest shopping
            # courts. Keep each stripe whole, including its grade breaks.
            spec = self.data["yards"][key]
            width = spec.get("paint_tile_m")
            sport = "track" in spec or "tennis" in spec
            tiles = {}
            if width:
                for part in sh.get_parts(plan):
                    cell = tuple(np.floor(np.asarray(part.centroid.coords[0]) / width))
                    tiles.setdefault(cell, []).append(part)
            else:
                tiles[()] = [plan]
            for i, (_, parts) in enumerate(sorted(tiles.items())):
                suffix = "_Lines" if sport else "_Stalls"
                name = "YD_" + key + suffix + (f"_{i}" if i else "")
                role = "athletic paint" if sport else "parking paint"
                mesh = Surface(name, role, self.note, self.street.ground)
                surface = sh.union_all(parts) if width else plan
                mesh.lay(surface, ["ground"], kit.STRIPE, lift=0.014)
                mesh.emit(rows, meshes)
        for key, dimensions in self.data["aprons"].items():
            self.apron(key, *dimensions).emit(rows, meshes)
        return rows, meshes

    def placements(self):
        return self._build()[0]

    def geometry(self):
        return self._build()[1]


SITE = Yards(street.SITE)
yards, markings = SITE.yards, SITE.markings
placements, geometry = SITE.placements, SITE.geometry
