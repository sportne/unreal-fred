"""Secondary garden proposals for the H–JS visual preview only.

Use the signed block's final lawn in street metres (u, v). The worn paths,
building masks and documented open spaces take precedence over a proposal.
Root probes are in east/north metres on the packed sod triangles. Reuse
the project's own Lee understory, broad and narrow trees and flower sprays.
"""

from functools import cache
from importlib import import_module
from random import Random

from . import plants as shared
from .plants import GRID, HERE, kit, low, np, sh

PLAN = kit.load(HERE / "enrich.json")


def location(row):
    return np.array(row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]


def outline(row):
    p, y, r = row["rotation"]
    bounds = kit.project(
        {
            "xyz_m": location(row),
            "pitch_deg": p,
            "yaw_deg": y,
            "roll_deg": r,
            "scale": row["scale"],
        },
        kit.SIZE[row["mesh"]],
    )
    return sh.transform(bounds, lambda xy: xy @ GRID.T)


@cache
def retained():
    data = np.fromfile(shared.public.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    return sh.STRtree(sh.points((data[:, :2] / [100, -100]) @ GRID.T))


def near(tree, shape, distance):
    return bool(len(tree.query(shape, predicate="dwithin", distance=distance)))


def grade(rows, geometry):
    # The grade of the untrimmed block can be different from that of the
    # exposed lawn. Include the actual 8 mm finish and floating-point pivots.
    faces = []
    for row in rows:
        body = geometry.get(row["mesh"], {})
        if kit.SOD in body:
            packed = np.asarray([face[0] for face in body[kit.SOD]], dtype="<f4")
            faces.append(packed / [100, -100, 100] + location(row))
    return np.concatenate(faces)


def row_for(key, kind, xyz, role, evidence, scale, **rotation):
    row = kit.actor(key, kind, xyz, role, evidence, scale, **rotation)
    row["id"] = key
    return row


def directions(degrees):
    a = np.deg2rad(degrees)
    return np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])


def low_group(style, rng):
    """Offsets along and away from the wall. Keep the taller row behind."""
    rand = rng.uniform
    if style == "box":
        height = rand(0.55, 0.76)
        for x in (-0.53, 0.53):
            yield x, 0, low.HEDGE, (1.12, 0.62, height), 0
        for x in (0.26, 0.62, 0.98):
            yield (
                x,
                rand(0.4, 0.56),
                low.CLUMP,
                (0.41, 0.38, rand(0.23, 0.35)),
                rand(0, 360),
            )
    elif style == "shrub":
        for x, y, width in (
            (-0.7, 0.09, 0.68),
            (0.06, -0.06, 0.95),
            (0.83, 0.01, 0.79),
        ):
            size = width * rand(0.9, 1.04)
            yield (
                x,
                y,
                low.SHRUB,
                (size, size * 0.91, size * rand(0.67, 0.87)),
                rand(0, 360),
            )
        for x in (-0.57, -0.22, 0.53):
            yield (
                x,
                rand(0.42, 0.58),
                low.CLUMP,
                (0.42, 0.4, rand(0.27, 0.35)),
                rand(0, 360),
            )
    elif style == "pocket":
        yield 0.23, 0, low.SHRUB, (0.74, 0.64, rand(0.44, 0.6)), rand(0, 360)
        yield -0.37, -0.04, low.SHRUB, (0.6, 0.57, 0.41), rand(0, 360)
        yield -0.13, 0.43, low.CLUMP, (0.37, 0.35, 0.24), rand(0, 360)
    elif style == "specimen":
        # One flowering shrub with a lower skirt trailing to one side.
        side = rng.choice((-1, 1))
        size = (rand(0.93, 1.12), 0.86, rand(0.69, 0.86))
        yield -0.17 * side, -0.08, low.SHRUB, size, rand(0, 360)
        yield 0.38 * side, 0.10, low.CLUMP, (0.57, 0.48, 0.38), rand(0, 360)
        yield 0.14 * side, 0.39, low.CLUMP, (0.45, 0.42, 0.27), rand(0, 360)
    elif style == "sedge":
        for x, y in (
            (-0.34, 0),
            (0.11, -0.14),
            (0.56, 0.08),
            (-0.53, 0.37),
            (-0.05, 0.32),
        ):
            width = rand(0.46, 0.63)
            yield (
                x,
                y,
                low.CLUMP,
                (width, width * 0.92, width * rand(0.58, 0.97)),
                rand(0, 360),
            )
    elif style == "island":
        # Form a short crescent around one side of a tree, leaving a mowing gap.
        for x, y, turn in ((-0.38, -0.06, 20), (0.38, -0.06, -20)):
            yield x, y, low.HEDGE, (0.79, 0.41, rand(0.44, 0.53)), turn
    elif style == "entrance grass":
        # Let the outer blades mingle. Set a shorter clump forward of the pair.
        side = rng.choice((-1, 1))
        for x, y, width, height in (
            (-0.24, -0.10, 0.72, 0.44),
            (0.16, 0.02, 0.58, 0.33),
            (-0.09, 0.28, 0.47, 0.25),
        ):
            size = (width * rand(0.94, 1.05), width * 0.91, height * rand(0.9, 1.1))
            yield side * x, y, low.CLUMP, size, rand(0, 360)
    elif style == "tuft":
        for x, y in ((-0.38, -0.11), (0, 0), (0.38, -0.11)):
            width = rand(0.30, 0.4)
            yield x, y, low.CLUMP, (width, width, width * rand(0.6, 0.92)), rand(0, 360)
    else:
        raise ValueError(style)


class Plot:
    def __init__(self, code, site, plants, rows, *, extra_fixtures=None):
        self.code = code
        self.prefix = "Enrich_" + code + "_"
        self.source = plants.group.source
        if protected := plants.group.data.get("plot"):
            self.reserve_plot = sh.box(*protected).buffer(0.45)
        else:
            self.reserve_plot = sh.Polygon()
        self.added, self.shapes = [], {}
        self.data = shared.public.REGION if code == "H" else site.DATA
        self.lawns = {k: lawn for k, lawn, *_ in plants.lawns()}
        self.area = sh.union_all(list(self.lawns.values()))
        sh.prepare(self.area)
        self.edge = sh.STRtree(sh.get_parts(self.area.boundary))
        self.world = grade(rows, plants.geometry())
        self.index = sh.STRtree(sh.polygons(self.world[:, :, :2]))
        self.parts = []
        self.trees = []
        self.guards = [self.reserve_plot]
        self.guards.extend(site.walks().values())
        self.guards.extend(site.yards().values())
        self.guards.extend(sh.box(*r) for r in self.data.get("reserved", ()))
        self.guards.extend(sh.Polygon(r) for r in self.data.get("retained_paths", ()))
        fixtures = site.geometry()
        if extra_fixtures:
            fixtures = fixtures | extra_fixtures
        self.borders = []
        for row in rows:
            role = row["role"]
            center = location(row)[:2] @ GRID.T
            if row["mesh"] in kit.SIZE:
                self.borders.append(outline(row))
            elif role == "street tree":
                self.trees.append(sh.Point(center))
            elif row["id"].startswith("Furniture_") or role in (
                "lamp",
                "pole",
                "sign",
                "bin",
                "bench",
                "signal",
                "rack",
                "fitting",
            ):
                size = row.get("radius_m", 1.0 if role in ("bench", "rack") else 0.4)
                reach = 0.8 if role in ("bench", "rack", "hydrant") else 0.42
                self.guards.append(sh.Point(center).buffer(size + reach))
            elif row["mesh"] in fixtures and role not in (
                "sidewalk",
                "yard",
                "parking paint",
            ):
                # Assembled parking lights, gate piers, pergolas and flagpoles
                # can share a single pivot well away from the obstacle.
                groups = fixtures[row["mesh"]]
                pts = np.asarray(
                    [v for group in groups.values() for v, _, _ in group], dtype="<f4"
                )
                if pts.size:
                    p, y, r = row["rotation"]
                    frame = kit.basis({"yaw_deg": y, "pitch_deg": p, "roll_deg": r})
                    xyz = (pts * row["scale"] / 100) @ frame + location(row)
                    self.guards.extend(
                        sh.convex_hull(sh.polygons(xyz[:, :, :2] @ GRID.T))
                    )
        for _, a, b in self.data.get("fences", []):
            self.guards.append(sh.LineString([a, b]).buffer(0.29))
        if line := self.data.get("rail_clearance"):
            self.guards.append(sh.LineString(line).buffer(10.65))
        self.fronts = import_module(
            ".buildings" if code == "H" else "." + code.lower() + "fronts", __package__
        )
        self.doors = []
        for key, door in self.fronts.entrances():
            center = np.array(door.origin[:2]) @ GRID.T
            out = np.array(door.n) @ GRID.T
            axis = np.array([out[1], -out[0]])
            self.guards.append(
                shared.public.kit.rect(
                    center, axis, out, door.w / 2 + 0.43, -0.15, door.depth + 8
                )
            )
            if door.w <= 1.9:
                self.doors.append((key, door, center, axis, out))
        # Include projections such as porch posts, stair flights and decks.
        # A convex envelope errs on the side of leaving a recessed bay open.
        buildings = self.fronts.geometry()
        for row in self.fronts.placements():
            mesh = buildings[row["mesh"]]
            pts = np.asarray(
                [v for group in mesh.values() for v, _, _ in group], dtype="<f4"
            )
            if pts.size:
                if row["rotation"] != [0, 0, 0] or row["scale"] != [1, 1, 1]:
                    raise ValueError("Check exterior transform " + row["id"])
                uv = (
                    pts[:, :, :2].reshape(-1, 2) / [100, -100] + location(row)[:2]
                ) @ GRID.T
                self.guards.append(sh.multipoints(uv).convex_hull)
        for ring in PLAN.get("keep", {}).get(code, []):
            self.guards.append(sh.box(*ring))
        for layer in ("Road", "Curb", "Gutter", "Asphalt", "SiteSidewalk"):
            self.guards.extend(site.footprints(layer))
        self.blocked = sh.STRtree(self.guards)
        self.previous = sh.STRtree(self.borders)
        self.crowns = [
            (sh.Point(u, v), max(sx, sy) * width(habit))
            for _, u, v, _, sx, sy, _, habit in plants.group.data["trees"]
        ]

    def z(self, xy):
        ids = self.index.query(sh.box(*np.min(xy, axis=0), *np.max(xy, axis=0)))
        return kit._heights(self.world[ids], xy)

    def proposal(self, uv, label):
        bed = next(k for k, lawn in self.lawns.items() if sh.contains_xy(lawn, *uv))
        return (
            f"Proposed {label} on {bed}. See {self.code} garden notes, {self.source} "
            "visual reference. Species, extent and placement estimated."
        )

    def safe(self, bounds, gap):
        return (
            self.area.contains(bounds)
            and not near(self.edge, bounds, gap)
            and not near(self.blocked, bounds, gap)
            and not near(self.previous, bounds, 0.14)
            and not near(retained(), bounds, 0.66)
            and all(not tree.dwithin(bounds, 0.78) for tree in self.trees)
            and all(not part.dwithin(bounds, 0.16) for part in self.parts)
        )

    def fit(self, key, uv, kind, size, bearing, note):
        xy = uv @ GRID
        yaw = -bearing - 26.56505118
        axis, out = directions(-yaw)
        probes = (
            np.array([axis, -axis, out, -out])
            * np.repeat(np.array(size[:2]) * [0.4, 0.23], 2)[:, None]
        )
        heights = self.z(xy + probes)
        if not np.isfinite(heights).all():
            return
        slope = np.linalg.lstsq(probes, heights - heights.mean(), rcond=None)[0]
        if np.linalg.norm(slope) > 0.43:
            return
        rotation = kit.tilt(yaw, slope)
        scale = np.array(size) / kit.SIZE[kind]
        roots = (kit.feet(kind) * scale) @ kit.basis(rotation)
        z = self.z(xy + roots[:, :2]) - roots[:, 2]
        if not np.isfinite(z).all() or np.ptp(z) >= 0.042:
            return
        row = row_for(
            key,
            kind,
            np.r_[xy, z.min() - 0.004],
            "low planting",
            note,
            scale,
            **rotation,
        )
        bounds = outline(row)
        if self.safe(bounds, 0.12):
            return row, bounds

    def cluster(self, name, center, angle, style, label):
        if not sh.contains_xy(self.area, *center):
            return False
        axis, out = directions(angle)
        key = self.prefix + name
        offset = PLAN["hedge_offsets_m"].get(self.code, {}).get(name)
        note = self.proposal(center, label)
        group = []
        for i, (x, y, mesh, size, turn) in enumerate(low_group(style, Random(key))):
            uv = center + axis * x + out * y
            if offset and mesh == low.HEDGE:
                along, outward = offset
                uv += along * axis + outward * out
            fitted = self.fit(f"{key}_{i}", uv, mesh, size, angle + turn, note)
            if fitted is None:
                # A group needs its complete main row. Small front tufts may
                # be omitted where a strip tapers away at the front.
                if mesh == low.CLUMP and style in ("box", "shrub", "pocket"):
                    continue
                return False
            group.append(fitted)
        for row, bounds in group:
            self.added.append(row)
            self.parts.append(bounds)
        return True


@cache
def width(habit):
    _, raw, _ = shared.model(habit)
    radius = np.linalg.norm(raw[:, :2], axis=1).max()
    if habit in ("pink", "white"):
        petals = np.asarray([f[0] for f in shared.flowers(habit)[low.PALETTE]])
        radius = max(radius, np.linalg.norm(petals[:, :, :2], axis=2).max() / 100)
    return radius


def tree(plot, key, center, habit, scale, height, angle):
    xy = center @ GRID
    pos = sh.Point(center)
    radius = width(habit) * scale
    if not sh.contains_xy(plot.area, *center):
        return False
    # Keep even low blossom sprays off the walks and utility poles. A new
    # crown must leave a 2.5 m buffer before any established R8i trunk.
    if (
        near(plot.edge, pos, radius + 0.22)
        or near(plot.blocked, pos, radius + 0.36)
        or near(retained(), pos, radius + 2.55)
        or near(plot.previous, pos, 0.82)
        or any(pos.dwithin(p, radius + r + 0.38) for p, r in plot.crowns)
    ):
        return False
    mesh, raw, _ = shared.model(habit)
    yaw = angle - 26.56505118
    frame = kit.basis({"yaw_deg": yaw, "pitch_deg": 0, "roll_deg": 0})
    scale3 = [scale, scale * 0.96, height]
    roots = (raw[raw[:, 2] < -0.055] * [scale, -scale3[1], height]) @ frame
    ground = plot.z(xy + roots[:, :2]) - roots[:, 2]
    if not np.isfinite(ground).all():
        return False
    base = min(plot.z(xy[None, :])[0], ground.min() - 0.013)
    if not np.isfinite(base) or ground.max() - base >= 0.16:
        return False
    key = plot.prefix + key
    note = plot.proposal(center, habit + " tree")
    xyz = np.r_[xy, base]
    if habit in ("cedar", "spruce"):
        plot.shapes[mesh] = shared.evergreen(habit)
    plot.added.append(
        row_for(key + "_tree", mesh, xyz, "street tree", note, scale3, yaw_deg=yaw)
    )
    if habit in ("white", "pink"):
        crown = shared.PREFIX + habit
        plot.shapes[crown] = shared.flowers(habit)
        plot.added.append(
            row_for(
                key + "_flower",
                crown,
                xyz,
                "flowering crown",
                note,
                scale3,
                yaw_deg=yaw,
            )
        )
    plot.trees.append(pos)
    plot.crowns.append((pos, radius))
    return True


def entrances(plot, profile):
    palettes = {
        "mixed": ("pocket", "shrub", "box", "shrub", "pocket"),
        "formal": ("box", "box", "shrub"),
        "light": ("pocket", "entrance grass", "pocket"),
        "grass": ("sedge", "entrance grass"),
    }
    gardens = PLAN["front_gardens"].get(plot.code, {})
    visited = set()
    for key, door, center, axis, out in plot.doors:
        if key in visited:
            continue
        name = "Walk_" + key.split(":")[-1] + "_" + "_".join(map(str, door.indices))
        rng = Random(plot.prefix + name)
        style = gardens.get(key, rng.choice(palettes[profile]))
        if style == "open":
            continue
        angle = np.degrees(np.arctan2(axis[1], axis[0]))
        side = rng.choice([1, -1])
        # Keep the open center of a front garden. Only use one flank,
        # stepping past a porch projection where there is a deep setback.
        for depth in (1.68, 2.68, 3.69):
            for direction in (side, -side):
                uv = center + axis * direction * (door.w / 2 + 2.31) + out * depth
                if not sh.contains_xy(plot.area, *uv):
                    continue
                p = sh.Point(uv)
                if near(plot.previous, p, 2.8) or any(
                    p.dwithin(part, 3.1) for part in plot.parts
                ):
                    continue
                if plot.cluster(name, uv, angle, style, "entrance planting"):
                    visited.add(key)
                    break
            if key in visited:
                break


def islands(plot):
    # Wells can be shared by an asphalt court and its rim, or split into
    # contiguous sections. Only the finished lawn can carry an understory.
    wells = {}
    for yard in plot.data["yards"].values():
        for u, v, r in yard.get("wells", ()):
            wells[u, v] = (r, 0)
        for u, v, side, turn in yard.get("square_wells", ()):
            wells[u, v] = (side / 2, turn)
    for (u, v), (r, angle) in sorted(wells.items()):
        if r < 1.23:
            continue
        root = np.array([u, v])
        name = "Island_" + str(round(u * 100)) + "_" + str(round(v * 100))
        name = name.replace("-", "m")
        for off in (0, 180, 90, 270):
            _, out = directions(angle + off)
            style = "island" if r >= 1.55 else "tuft"
            center = root + out * (1.17 if style == "island" else 1.01)
            if plot.cluster(
                name + "_" + str(off), center, angle + off, style, "low island border"
            ) and (r < 1.78 or off != 0):
                break


def apply(code: str, site, plants, rows: list[dict], *, extra_fixtures=None):
    """Emit additive placements only. Never mutate the original preview."""
    profile = next(
        (k for k, labels in PLAN["entrances"].items() if code in labels.split()), None
    )
    if not profile:
        if not any(code in labels.split() for labels in PLAN["hold"].values()):
            raise ValueError("Missing planting brief for " + code)
        return [], {}, set()
    plot = Plot(code, site, plants, rows, extra_fixtures=extra_fixtures)
    for name, u, v, habit, scale, height, angle in PLAN["trees"].get(code, ()):
        tree(plot, name, np.array([u, v]), habit, scale, height, angle)
    for name, u, v, angle, style in PLAN["groups"].get(code, ()):
        plot.cluster(name, np.array([u, v]), angle, style, "garden edge")
    if code in PLAN["islands"].split():
        islands(plot)
    entrances(plot, profile)
    return plot.added, plot.shapes, set()
