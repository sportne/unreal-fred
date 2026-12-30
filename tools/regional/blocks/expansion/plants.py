"""Ground-fitted planting for successive downtown blocks. Dimensions in metres."""

from functools import cache, cached_property

from . import public
from .public import GRID, HERE, np, sh

# isort: split
from blocks import plants as kit
from blocks.charles import plants as charles
from blocks.hanover.plants import flowers
from streetscene import lowplants as low

DATA = kit.load(HERE / "plants.json")
NOTE = " {source} visual reference. Plant sizes, positions and ground limits estimated."
require = kit.require
PREFIX = "/Game/Blocks04/SM_Plant_"


@cache
def evergreen(habit):
    """Add cool needle tips to the outer sprays on the blue-green variant."""
    source = charles.evergreen()
    if habit == "cedar":
        return source
    parts = {material: list(tris) for material, tris in source.items()}
    # Every second four-triangle spray starts near the trunk. Keep those dark.
    leaves = source[low.LEAF]
    for i in range(0, len(leaves), 8):
        _, foot, tip = np.array(leaves[i][0])
        axis = tip - foot
        side = np.array(leaves[i + 2][0][1]) - foot
        for t in (0.48, 0.7, 0.88):
            mid = foot + t * axis
            for sign in (-1, 1):
                outer = mid + sign * side * (0.92 - t * 0.63)
                low.solid(
                    parts,
                    mid,
                    outer + axis * 0.34 + [0, 0, 3],
                    mid + axis * 0.21,
                    ((0.024, 0.062, 0.049), (0.14, 0.29, 0.26), (0.046, 0.113, 0.093)),
                    True,
                )
    return parts


@cache
def model(habit):
    if habit not in ("cedar", "spruce"):
        return kit.model(habit != "street")
    raw = np.array([tri for slot in evergreen(habit).values() for tri, _, _ in slot])
    return (
        PREFIX + habit,
        raw.reshape(-1, 3) / [100, -100, 100],
        np.arange(raw.size // 3).reshape(-1, 3),
    )


class Bed(kit.Bed):
    """Blocks01 loam, grates and tilted planting across tile seams."""

    def __init__(
        self, public, name, area, evidence, layer="ground", source="March 2026"
    ):
        self.name, self.evidence = name, evidence + NOTE.format(source=source)
        self.uv = np.array(area.centroid.coords[0])
        self.xy = self.uv @ GRID
        self.shape = sh.transform(area, lambda coords: coords @ GRID)
        self.rows, self.parts = [], {}
        radius = max(np.linalg.norm(sh.get_coordinates(area) - self.uv, axis=1))
        self.world = dict(public.patch(self.xy, radius + 1))[layer]
        self.terrain = sh.polygons(self.world[:, :, :2] @ GRID.T)
        # A lane can split a court into separate strips and put the common
        # centroid over a road gap. Only move unsupported mesh origins.
        height = kit._heights(self.world, [self.xy])[0]
        if not np.isfinite(height):
            self.uv = np.array(area.representative_point().coords[0])
            self.xy = self.uv @ GRID
            height = self.height([self.xy])[0]
        self.xyz = np.r_[self.xy, height]

    def test(self, outline):
        require(self.shape.contains(outline), self.name + " outside planted area")

    def finish(self, rows, geometry):
        path = PREFIX + self.name
        rows.append(
            kit.actor(self.name, path, self.xyz, "planting surface", self.evidence)
        )
        geometry[path] = self.parts
        rows.extend(self.rows)


def yard_limits(site, *extra):
    """Reserve drives and paths before public finishes are clipped to lawns."""
    from .yards import curve

    plans = list(extra)
    for spec in site.DATA["yards"].values():
        plans.extend(sh.box(*bounds) for bounds in spec["boxes"])
        if "curve" in spec:
            plans.append(curve(*spec["curve"]))
    return sh.union_all(plans)


class Planting:
    """One block in the shared Sophia (+u) and Amelia (+v) street grid.

    A tree ID starts with its lawn name or, for a grated well, a street
    face. Tree rows give ID, u, v, clockwise degrees, XYZ scale and habit.
    Lawn rectangles are unioned before subtracting the paths in 'cuts'.
    Hedges use u, v, section count, height, direction and optional width.
    """

    def __init__(self, public, data, exclusions=None):
        self.exclusions = exclusions
        self.public = public
        self.data = data
        self.source = data.get("source", "March 2026")

    def tree(self, entry, shapes):
        name, u, v, angle, sx, sy, sz, habit = entry
        group = name.rstrip("0123456789")
        uv = np.array([u, v])
        well = group not in self.data["lawns"]
        require(
            habit in ("street", "broad", "cedar", "spruce", "white", "pink"),
            name + " crown",
        )
        radius = 0.49 if well else 0.73
        area = sh.Point(uv).buffer(radius, quad_segs=12)
        z, layer = self.public.surface(uv @ GRID)
        require(layer in self.public.WALK, name + " in road")
        bed = Bed(
            self.public, name, area, self.data["groups"][group], layer, self.source
        )
        if well:
            kit.grate(bed, uv, radius)
        else:
            bed.surface(area, kit.SOIL, 0.015)

        mesh, raw, _ = model(habit)
        if habit in ("cedar", "spruce"):
            shapes[mesh] = evergreen(habit)
        yaw = angle - 26.56505118
        scale = [sx, sy, sz]
        frame = kit.basis({"yaw_deg": yaw, "pitch_deg": 0, "roll_deg": 0})
        xyz = np.r_[bed.xy, z + 0.012]
        roots = (raw[raw[:, 2] < -0.055] * [sx, -sy, sz]) @ frame + xyz
        depth = bed.height(roots[:, :2]) + 0.015 - roots[:, 2]
        sink = max(0, 0.011 - min(depth))
        # The steep rear divide rises up to 40 cm across the root flare.
        # Keep trunks upright, seating their downhill edge into the bed.
        bank = self.data["lawns"].get(group, {}).get("bank", False)
        limit = 0.42 if bank else 0.17
        require(max(depth) + sink < limit and sink < 0.15, name + " tree base")
        xyz[2] -= sink
        bed.rows.append(
            kit.actor(
                name + "_tree", mesh, xyz, "street tree", bed.evidence, scale, yaw
            )
        )
        if habit in ("white", "pink"):
            key = PREFIX + habit
            if habit == "pink" and self.data.get("pale_blossom"):
                key += "_pale"
                shapes[key] = {
                    low.PALETTE: [
                        (xyz, uv, [(r, g * 0.68, b * 0.79) for r, g, b in cols])
                        for xyz, uv, cols in flowers("white")[low.PALETTE]
                    ]
                }
            else:
                shapes[key] = flowers(habit)
            bed.rows.append(
                kit.actor(
                    name + "_flower",
                    key,
                    xyz,
                    "flowering crown",
                    bed.evidence,
                    scale,
                    yaw,
                )
            )
        return bed

    def lawns(self):
        for name, spec in self.data["lawns"].items():
            area = sh.union_all([sh.box(*box) for box in spec["boxes"]])
            for cut in spec.get("cuts", []):
                area = area.difference(sh.box(*cut))
            if self.exclusions:
                area = area.difference(self.exclusions())
            clusters = [charles.drift(*group) for group in spec.get("drifts", [])]
            yield name, area, self.data["groups"][name], clusters

    def lawn(self, name, area, evidence, clusters):
        bed = Bed(self.public, name, area, evidence, source=self.source)
        bed.surface(area, kit.SOD, 0.008)
        # Give each flowering drift a continuous bed on the local slope. The
        # lower sprays can overhang the edge, but their roots must reach loam.
        borders = [
            sh.MultiPoint([(u, v) for u, v, _ in group]).convex_hull.buffer(0.41)
            for group in clusters
        ]
        spec = self.data["lawns"][name]
        borders.extend(sh.box(*b) for b in spec.get("mulch", []))
        if spec.get("mulch_hedges"):
            # Keep each angled border continuous beneath clipped sections,
            # but stop short of the adjacent stoop and entrance path.
            for u, v, count, _, angle, *width in spec["hedges"]:
                a = np.radians(angle)
                along = np.array([np.cos(a), np.sin(a)])
                side = (
                    along[::-1] * [-1, 1] * ((width[0] if width else 0.69) / 2 + 0.13)
                )
                start = [u, v] - along * 0.73
                end = [u, v] + along * ((count - 1) * 1.18 + 0.73)
                borders.append(
                    sh.Polygon([start + side, end + side, end - side, start - side])
                )
        if borders:
            soil = sh.union_all(borders)
            require(area.contains(soil), name + " mulch outside bed")
            bed.surface(soil, kit.SOIL, 0.015)
        for i, group in enumerate(clusters):
            kit.drift(bed, f"border{i}", group, 0.015)
        if "tufts" in spec:
            kit.drift(bed, "tuft", spec["tufts"], 0.015)
        for j, (u, v, count, height, angle, *width) in enumerate(
            self.data["lawns"][name].get("hedges", [])
        ):
            require(-180 <= angle <= 180 and len(width) <= 1, name + " hedge layout")
            # Plan bearings increase toward +v. Unreal yaw turns the other way.
            # Keep the existing quarter-turn orientation of north-south runs.
            radians = np.radians(angle)
            du, dv = np.round([np.cos(radians), np.sin(radians)], 12)
            yaw = 90 if angle == 90 else -angle
            for i in range(count):
                center = (u + i * 1.18 * du, v + i * 1.18 * dv)
                bed.plant(
                    f"hedge{j}_{i}",
                    center,
                    low.HEDGE,
                    (1.22, width[0] if width else 0.69, height),
                    yaw,
                    0.008,
                )
        return bed

    @cached_property
    def _transfer(self):
        rows, shapes = [], {}
        for spec in self.lawns():
            self.lawn(*spec).finish(rows, shapes)
        for entry in self.data["trees"]:
            self.tree(entry, shapes).finish(rows, shapes)
        require(len(rows) == len({r["id"] for r in rows}), "Duplicate planting ID")
        return rows, shapes

    def build(self):
        return self._transfer

    def placements(self):
        return self.build()[0]

    def geometry(self):
        return self.build()[1]


group = Planting(public, DATA)
tree, lawn, lawns = group.tree, group.lawn, group.lawns
build, placements, geometry = group.build, group.placements, group.geometry
