"""Shared streets remain owned by the first block to dress them."""

from functools import cache
from math import atan2, degrees

from .public import (
    FORMED,
    GRAVEL,
    GRID,
    GROUND,
    REGION,
    SLAB,
    WALK,
    Surface,
    actor,
    central,
    kit,
    np,
    sh,
)

DATA = REGION
PARTS = {**kit.PARTS, "bench": ("RibbonBench", 0.91, 0.335)}
MATERIALS = {"brick": kit.BRICK, "concrete": kit.CONCRETE, "asphalt": kit.ASPHALT}
MATERIALS["gravel"] = GRAVEL
MATERIALS.update(slab=SLAB, formed=FORMED)


def ladder(axis, x, y, count, bearing=0):
    """Axis along the street, bars spanning the width of the crossing."""
    if axis == "parallel":
        # Conventional two-line crossing. Bearing runs curb to curb and
        # count gives the span in metres instead of a number of rungs.
        a = np.deg2rad(bearing)
        across = np.array([np.cos(a), np.sin(a)])
        along = np.array([-across[1], across[0]])
        return sh.MultiPolygon(
            [
                kit.rect([x, y] + i * along, across, along, count / 2, -0.102, 0.102)
                for i in (-1.14, 1.14)
            ]
        )
    if axis == "angled":
        # Rotate the ladder with the local street tangent.
        a = np.deg2rad(bearing)
        over = np.array([np.cos(a), np.sin(a)])
    else:
        over = np.eye(2)["xy".index(axis)]
    along = np.array([-over[1], over[0]])
    return sh.MultiPolygon(
        [
            kit.rect([x, y] + i * 0.85 * along, over, along, 1.10, -0.20, 0.20)
            for i in np.arange(count) - (count - 1) / 2
        ]
    )


@cache
def alignment(links):
    """Recover the signed street run in the common survey grid."""
    from .public import ROOT, json

    source = json.loads((ROOT / "Saved/roads6/plan/region.json").read_bytes())["links"]
    coords = []
    for lid in links:
        points = source[str(abs(lid))]["xy"][:: 1 if lid > 0 else -1]
        if coords and coords[-1] != points[0]:
            raise ValueError("Discontinuous street " + str(lid))
        coords.extend(points[1:] if coords else points)
    return sh.LineString(np.asarray(coords) @ GRID.T)


def island(bounds):
    """Round both ends of a planted traffic island with one continuous walk."""
    radius = bounds.get("rounding", 3.21)
    outside = sh.Polygon(bounds["island"]).buffer(-radius).buffer(radius)
    return outside, outside.buffer(-bounds["width"])


def layout(bounds):
    """Use a left offset along a CCW block for oblique or bending walks."""
    if isinstance(bounds, list):
        return sh.box(*bounds)
    if "island" in bounds:
        outside, inside = island(bounds)
        return outside - inside
    line = alignment(tuple(bounds["links"]))
    start, end = bounds.get("trim", (0, 0))
    if start or end:
        from shapely.ops import substring

        line = substring(line, start, line.length - end)
    inner, outer = bounds["offset"]

    if line.is_ring:
        # Single-sided line buffers can cancel at a closed junction (Shaw
        # Court). Use the two polygon insets for a complete inward walk.
        loop = sh.Polygon(line)
        if not loop.exterior.is_ccw:
            raise ValueError("A closed street walk must run counterclockwise")
        return loop.buffer(-inner, join_style="mitre") - loop.buffer(
            -outer, join_style="mitre"
        )

    def strip(depth):
        return line.buffer(depth, single_sided=True, join_style="mitre")

    return strip(outer) - strip(inner)


class Streets:
    def __init__(self, data, ground, planting):
        self.data, self.ground, self.planting = data, ground, planting
        self.out = {key: direction for key, (direction, _) in data["faces"].items()}
        self.walks = cache(self.walks)
        self.lawns = cache(self.lawns)
        self._build = cache(self._build)

    def evidence(self, key):
        return self.data["source"] + " " + self.data["faces"][key.partition("_")[0]][1]

    def frame(self, key, x, y):
        out = self.out[key.partition("_")[0]] @ GRID
        return [x, y] @ GRID, np.array([-out[1], out[0]]), out

    def lawns(self):
        return sh.union_all([area for _, area, *_ in self.planting()])

    def walks(self):
        """Infill after driveways with no coplanar overlap. Keep retained curb faces."""
        plans = {}
        taken = (
            self.lawns()
            | sh.union_all(self.ground.footprints("Road"))
            | self.reserved()
        )
        for key, (_, bounds) in self.data["walks"].items():
            plan = layout(bounds)
            plans[key] = plan - taken
            taken |= plan
        return plans

    def reserved(self):
        """Existing paving, including landings carried across a shared street."""
        return sh.union_all(
            [sh.box(*bounds) for bounds in self.data.get("reserved", [])]
            + [sh.Polygon(ring) for ring in self.data.get("retained_paths", [])]
        )

    def seat(self, key, kind, xy, along, out):
        """Fit the same sloped lantern casting as Charles, sampling the local tile."""
        z, label = self.ground.surface(xy)
        if label not in WALK:
            raise ValueError(f"{key} stands on {label}")
        if kind == "bench":
            # Four cast iron feet. Hold the rigid seat level and bury each
            # shoe in the surveyed support, including the two downhill pads.
            points = [
                xy + a * along - b * out
                for a in (-0.89, -0.81, 0.81, 0.89)
                for b in (-0.257, -0.155, 0.13, 0.232)
            ]
            grade = [self.ground.surface(p)[0] for p in points]
            if max(np.abs(np.asarray(grade) - z)) > 0.046:
                raise ValueError("Bench crossfall " + key)
            return z, None
        radius = PARTS[kind][1]
        foot = kit.rect(xy, along, out, radius, -radius, radius)
        tri = dict(self.ground.patch(xy, radius * 1.5))[label]
        cuts = sh.intersection(sh.polygons(tri[:, :, :2]), foot)
        if foot.difference(sh.union_all(cuts)).area > 1e-7:
            raise ValueError("Incomplete seat " + key)
        points = xy + (sh.get_coordinates(cuts) - xy) * 0.999995
        heights = central._heights(tri, points)
        if not np.isfinite(heights).all():
            raise ValueError("Missing pedestal grade " + key)
        if kind == "lamp" and np.ptp(heights) > 0.030:
            grade = np.linalg.lstsq(points - xy, heights - z, rcond=None)[0]
            size = 1.22
            scale = size * np.linalg.norm(grade) / np.hypot(-0.052037, 0.166537)
            yaw = degrees(atan2(0.166537, -0.052037) - atan2(grade[1], grade[0]))
            return z, (yaw, [size, size, scale])
        if kind in ("pole", "bin", "signal", "rack"):
            if max(abs(heights - z)) > 0.031:
                raise ValueError("Skirt depth " + key)
            return z, None
        return min(heights) - 0.0005, None

    def fixtures(self):
        for key, kind, x, y in self.data["fixtures"]:
            xy, along, out = self.frame(key, x, y)
            z, shoe = self.seat(key, kind, xy, along, out)
            z += kit.LIFT
            name = "Street_" + key
            path = (
                "/Game/MarketSquare/StreetLife/SM_MSI_"
                if kind in ("bin", "rack", "bench")
                else "/Game/Streetscape/SM_Fred_"
            )
            if shoe:
                angle, scale = shoe
                base = actor(
                    name + "_Shoe",
                    "shoe",
                    path + "PlazaShoe",
                    np.r_[xy, z - 10] * [100, -100, 100],
                    self.evidence(key),
                    angle,
                )
                base["scale"] = scale
                yield base
                z += 0.040 * scale[2]
            direction = -out if kind == "bench" else along
            part = actor(
                name,
                kind,
                path + PARTS[kind][0],
                np.r_[xy, z - 10] * [100, -100, 100],
                self.evidence(key),
                degrees(atan2(-direction[1], direction[0])),
            )
            yield part
            yield from kit.mounts(part, xy, z, along, out)

    def _build(self):
        rows, meshes = list(self.fixtures()), {}
        for face, normal in self.out.items():
            if not any(key.partition("_")[0] == face for key in self.walks()):
                continue  # Island seats face inward from multiple compass sides.
            mesh = Surface(
                "Street_" + face + "_Walk", "sidewalk", self.evidence(face), self.ground
            )
            for key, plan in self.walks().items():
                if key.partition("_")[0] == face:
                    mat = MATERIALS[self.data["walks"][key][0]]
                    mesh.lay(
                        plan, WALK, mat, turn=bool(normal[0]),
                        texture_angle=self.data.get("texture_angles", {}).get(key, 0),
                    )
            mesh.emit(rows, meshes)
        for key, items in self.data["crossings"].items():
            mesh = Surface(
                "Street_" + key + "_Bars", "crossing", self.evidence(key), self.ground
            )
            mesh.lay(
                sh.union_all([ladder(*item) for item in items]),
                ["Road", "Asphalt"],
                kit.STRIPE,
                lift=0.014,
            )
            mesh.emit(rows, meshes)
        return rows, meshes

    def placements(self):
        return self._build()[0]

    def geometry(self):
        return self._build()[1]


def planting():
    from . import plants

    return plants.lawns()


SITE = Streets(DATA, GROUND, planting)
frame, walks, lawns = SITE.frame, SITE.walks, SITE.lawns
placements, geometry = SITE.placements, SITE.geometry
OUT = SITE.out
