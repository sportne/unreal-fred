"""Regional ground and previous street work used by the R16 traffic survey."""
import io
import json
import re
from collections import defaultdict

from network import ROOT, np, sh
from roads import INDEX, checked

GRID = np.array([[2, 1], [-1, 2]]) / np.sqrt(5)
GRADE = "0843b1b0c7becb2c9cc4f9a1c52bda79b6dd07d155c4cd7aa9551af064c6f393"
SEEDS = "96fccd8f0276540c71dd1e3df50dba7e16af037afd2b13127f9a592eb2835612"
TREES = "1c0f11033e12c27af1b6d2d5f1231e3d904692344e11feb0ab0442b3176f6a65"
BLOCKS = ROOT / "tools/regional/blocks"


def block_data():
    """Preserve the 01 survey frame. The later layouts use the same grid."""
    streets = []
    signals = {}
    crossings = []
    for path in sorted(BLOCKS.glob("**/*street.json")):
        data = json.loads(path.read_bytes())
        for row in data.get("fixtures", []):
            if isinstance(row, dict):
                key, kind, xy = row["id"], row["role"], row["xy"]
            else:
                key, kind, *xy = row
            streets.append(xy)
            if kind == "signal":
                signals[key] = xy @ GRID
        for key, group in data.get("crossings", {}).items():
            if path == BLOCKS / "street.json":
                group = [(key[1], *group[1:], 12)]
            for axis, x, y, count, *bearing in group:
                if axis in ("parallel", "angled"):
                    angle = np.deg2rad(bearing[0]) + (np.pi/2 if axis == "parallel" else 0)
                    tangent = np.array([np.cos(angle), np.sin(angle)])
                else:
                    tangent = np.eye(2)[0 if axis in "GWAHx" else 1]
                half = count / 2 if axis == "parallel" else (count - 1) * .425 + .20
                crossings.append(([x, y] @ GRID, tangent @ GRID, half))
    for path in sorted(BLOCKS.glob("**/*plants.json")):
        for row in json.loads(path.read_bytes()).get("trees", []):
            streets.append(row[1:3])
    return np.array(streets) @ GRID, signals, crossings


def driveways():
    """The local apron convention follows expansion/yards.Yards.apron."""
    drives = []
    for path in sorted((BLOCKS / "expansion").glob("*street.json")):
        d = json.loads(path.read_bytes())
        for key, (depth, lo, hi) in d["aprons"].items():
            direction = d.get("apron_normals", {}).get(key)
            dx, dy = direction or d["faces"][key.partition("_")[0]][0]
            if direction is None and dx - dy < 0:
                lo, hi = -hi, -lo
            basis = np.array([[dx, dy], [-dy, dx]]) @ GRID
            drives.append(sh.LineString([[depth, lo], [depth, hi]] @ basis))
    return sh.STRtree(drives)


def walk_plans(links):
    """Intended overlays, before the lawn, curb, driveway and later cuts.

    Use the signed alignment and setbacks from blocks/expansion/street,
    sharing the already verified plan across more than a thousand strips.
    These polygons indicate a proposal for a finish, never ground support.
    """
    plans = []
    for path in sorted(BLOCKS.glob("**/*street.json")):
        data = json.loads(path.read_bytes())
        for row in data["walks"].values():
            material, bounds = row[-2:]
            if material in ("asphalt", "gravel"):
                continue
            if isinstance(bounds, list):
                plans.append(sh.transform(sh.box(*bounds), lambda p: p @ GRID))
            elif "links" in bounds:
                parts = [links[abs(i)]["xy"][::1 if i > 0 else -1] for i in bounds["links"]]
                path_line = sh.LineString([pt for part in parts for pt in part])
                start, end = bounds["trim"]
                if start or end:
                    from shapely.ops import substring
                    path_line = substring(path_line, start, path_line.length - end)
                inner, outer = bounds["offset"]
                if path_line.is_ring:
                    island = sh.Polygon(path_line)
                    patch = island.buffer(-inner, join_style="mitre") - island.buffer(-outer, join_style="mitre")
                else:
                    patch = (path_line.buffer(outer, single_sided=True, join_style="mitre")
                             - path_line.buffer(inner, single_sided=True, join_style="mitre"))
                plans.append(patch)
    return sh.STRtree(plans)


def obstacles(streets, area):
    # Use the original seed outlines including subordinate parts. These can
    # overestimate obstructions after a building has been replaced.
    rows = json.loads(checked("Saved/phase4c/references/inventory/buildings.json", SEEDS))
    buildings = []
    for r in rows["units"]:
        ring = r.get("footprint_local")
        if ring and r["kind"] in ("building", "part"):
            poly = sh.Polygon(ring)
            if area.intersects(poly):
                buildings.append(poly if poly.is_valid else poly.convex_hull)
    # Only two fields of a large inventory. Check the complete file including
    # field order so the compact scan cannot silently omit a moved tree.
    raw = checked("Saved/regional-rollout/R5a/trees/placements.json", TREES)
    xy = np.asarray(re.findall(rb'"x":([-0-9.]+),"y":([-0-9.]+),', raw), dtype=float)
    if len(xy) != raw.count(b'"id":'):
        raise ValueError("Unexpected tree inventory layout")
    trunks = sh.points(xy)
    return [(sh.STRtree(buildings), 1.50), (sh.STRtree(sh.points(streets)), 1.55),
            (driveways(), 1.45),
            (sh.STRtree(trunks[sh.covers(area, trunks)]), 1.8)]


def surfaces():
    """NAVD88 metres. The R3 terrain omits the raised R2 street materials."""
    meshes = json.loads(checked("Saved/regional-rollout/R2-test/mesh_map.json", INDEX))
    for m in meshes.values():
        if m["kind"] == "terrain":
            pin = m["readback"]
            a = np.frombuffer(checked(pin["path"], pin["sha256"]),
                              dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", 6)])
            for slot, label in enumerate(m["labels"]):
                if label != "Terrain":
                    yield label, ((a["xyz"][a["slot"] == slot] + m["actor_origin_ue_cm"])
                                  / [100, -100, 100] + [0, 0, 10])
    index = json.loads(checked("Saved/regional-rollout/R3/grade/index.json", GRADE))
    for m in index.values():
        if not m["far"]:
            pin = m["xyz"]
            yield "ground", np.load(io.BytesIO(checked(pin["path"], pin["sha256"])))


class Surface:
    """Index only triangles inside the requested survey windows."""
    def __init__(self, groups, xy, radius=26):
        parts = defaultdict(list)
        boxes = sh.STRtree(sh.box(*(xy - radius).T, *(xy + radius).T))
        for label, tri in groups:
            # Bound by tile first to avoid loading millions of polygons.
            lo, hi = tri[:, :, :2].min(1), tri[:, :, :2].max(1)
            near = np.zeros(len(tri), dtype=bool)
            for k in boxes.query(sh.box(*lo.min(0), *hi.max(0))):
                near |= ((lo[:, 0] <= xy[k, 0] + radius) & (hi[:, 0] >= xy[k, 0] - radius)
                         & (lo[:, 1] <= xy[k, 1] + radius) & (hi[:, 1] >= xy[k, 1] - radius))
            if near.any():
                parts[label].append(tri[near])
        xyz = np.concatenate([t for group in parts.values() for t in group])
        labels = np.repeat(list(parts), [sum(map(len, group)) for group in parts.values()])
        normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
        valid = abs(normal[:, 2]) > 1e-10
        self.xyz, self.labels = xyz[valid], labels[valid]
        self.gradient = -normal[valid, :2] / normal[valid, 2:]
        self.tree = sh.STRtree(sh.polygons(self.xyz[:, :, :2]))

    def probe(self, xy):
        """Highest grade at each point. -inf denotes no projecting surface."""
        q, f = self.tree.query(sh.points(xy), predicate="intersects")
        a = self.xyz[f, 0]
        z = a[:, 2] + ((xy[q] - a[:, :2]) * self.gradient[f]).sum(1)
        top = np.full(len(xy), -np.inf)
        np.maximum.at(top, q, z)
        labels = np.full(len(xy), "", dtype=self.labels.dtype)
        highest = z == top[q]
        labels[q[highest]] = self.labels[f[highest]]
        return top, labels
