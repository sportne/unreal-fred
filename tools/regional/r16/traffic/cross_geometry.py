"""Traffic-paint primitives on the same signed road faces as R16 striping."""
from collections import defaultdict

import network as n
from network import OUT, roads, np, sh, unit
from network_ground import GRID, Surface, block_data, driveways, surfaces, walk_plans
import roads_check

# The earlier base square and its stop bars are covered by one protected
# envelope. These are the other two independently placed near-end bars.
OLD_BARS = {"353072s": 13.5, "353419s": 8.21}
CM = np.array([100., -100., 100.])
# Same-grade overlapping approaches. Road 06 apportions each triangle to
# just one record. The joined areas must be disjoint even at the split.
SHARED = {"353669s": (353668,), "353469e": (353115,), "353123s": (353531,),
          "353683e": (353714, 353850)}
PAINT_MARGIN = 10


def pavement(aid, links, mesh, ext):
    parents = [int(aid[:-1]), *SHARED.get(aid, ())]
    return np.concatenate([roads.support(i, links[i], mesh, ext, links) for i in parents])


def frame(axis, s):
    p = np.array(axis.interpolate(s).coords[0])
    out = unit(np.subtract(axis.interpolate(s + .25).coords[0], axis.interpolate(s - .25).coords[0]))
    return p, out, np.array([-out[1], out[0]])


def regular(point, along, across, half, lo, hi):
    return sh.Polygon([point + x * along + y * across
                       for x, y in ((-half, lo), (half, lo), (half, hi), (-half, hi))])


def crossing_frame(aid, axis, station, width):
    """One frame for paint and both end probes, including joined roads."""
    if aid == "353683e":
        # The walk follows Princess Anne across a flared three-street mouth.
        # The measured road edges are 21.42 m apart along that line.
        angle = np.deg2rad(17)
        along = np.array([np.cos(angle), np.sin(angle)])
        right = np.array([-along[1], along[0]])
        return np.array(axis.coords[0]) + [3.56, 10.58], along, right, 10.71, 10.71
    center, along, right = frame(axis, station)
    # Blue Gray's north side includes the Lafayette merge.
    return center, along, right, width / 2, 6.14 if aid == "353123s" else width / 2


def ladder(axis, station, width, skew=0., split=False, aid=None):
    # Keep the 40 cm by 2.2 m rungs from Blocks01. A skew keeps the rungs
    # parallel to arriving vehicles while the crossing follows the walkers.
    p, out, right, _, _ = crossing_frame(aid, axis, station, width)
    count = int((width - 1.15) / .85) + 1
    # College at Payne. Straddle the R16 yellow pair at its measured
    # location rather than placing a central rung through both stripes.
    if split:
        count -= count % 2
    if aid == "353683e":
        count = 22
    along = right + skew * out
    pitch = .9 if split else .85
    if aid in ("353010s", "353123s"):
        pitch = .83  # Clear the retained white and yellow edge lines.
    first = -3 if aid == "353123s" else 0
    return sh.union_all([regular(p + i * pitch * along, out, right, 1.10, -.20, .20)
                         for i in np.arange(first, count) - (count - 1) / 2])


def parallel(axis, station, width):
    """Conventional pair matching the two existing R14 approaches."""
    p, out, right = frame(axis, station)
    end = width / 2 - .40
    return sh.union_all([regular(p + i * out, out, right, .102, -end, end)
                         for i in (-1.14, 1.14)])


def stop_line(axis, station, arm):
    p, out, right = frame(axis, station)
    # Dixon at Charles already has white and yellow edge paint 40 cm
    # inboard on the approach to the channelized turn.
    end = arm["width"] / 2 - {"353668s": .62, "353010s": .65}.get(arm["id"], .43)
    return regular(p, out, right, .255, .26 if arm["outgoing"] else -end, end)


def old_marks():
    """Regenerate R16 stripes in scratch, preserving the build cache."""
    destination = roads.OUT
    try:
        roads.OUT = OUT / "retained"
        roads.build()
        with np.load(roads.OUT / "surfaces.npz") as data:
            prior = np.concatenate(list(data.values()))[:, :, :2] / CM[:2]
        if len(prior) != 97028:
            raise ValueError("Changed baseline paint")
    finally:
        roads.OUT = destination
    masks = list(sh.polygons(prior))
    masks.extend(sh.transform(roads_check.protected(), lambda xy: xy @ GRID).geoms)
    # Protect full envelopes, including unpainted space between old rungs.
    for pos, tangent, half in block_data()[2]:
        cross = np.array([-tangent[1], tangent[0]])
        masks.append(regular(pos, tangent, cross, 1.35, -half, half))
    return sh.STRtree(masks)


def painted_area(t):
    return abs(np.linalg.det(np.diff(t[:, :, :2] / CM[:2], axis=1))).sum() / 2


class Paint:
    def __init__(self, junctions, source):
        self.links, _, self.mesh, self.ext = source
        self.arms = {a["id"]: a for j in junctions for a in j["arms"]}
        self.previous = old_marks()
        self.area = n.playable().buffer(PAINT_MARGIN)
        self.footprints = []
        self.parts = defaultdict(list)
        self.rows = []
        self.count = defaultdict(int)
        self.ground = Surface(surfaces(), np.asarray([j["xy"] for j in junctions]), 45)
        self.drives = driveways()
        self.walks = walk_plans(self.links)
        self.prepared = {}

    def approach(self, aid):
        if aid not in self.prepared:
            a = self.arms[aid]
            i = a["rcl"]
            p = self.links[i]
            axis = sh.LineString(p["xy"][::1 if a["end"] == "s" else -1])
            tri = pavement(aid, self.links, self.mesh, self.ext)
            self.prepared[aid] = (axis, tri, sh.polygons(tri[:, :, :2]))
        return self.prepared[aid]

    def transitions(self, aid, s, skew=0.):
        """Estimate entry to each walk. Compare the edge of the carriageway
        with the first supported landings, including a probe either side.
        """
        axis, tri, _ = self.approach(aid)
        center, out, right, plus, minus = crossing_frame(aid, axis, s, self.arms[aid]["width"])
        sides = {}
        for sign, side, half in ((1, "right", plus), (-1, "left", minus)):
            road = center + sign * (half - .35) * (right + skew * out)
            probes = np.arange(-.8, 1., .4)[:, None] * out
            edge = road + probes
            # The road input uses relative metres; the walk uses NAVD88.
            base, _ = Surface([("road", tri)], np.array([road]), 2).probe(edge)
            # Gutter, back of curb, and two points on the landing.
            sample = np.array([.58, .89, 1.05, 1.65])
            pos = edge[:, None] + sign * sample[None, :, None] * right
            grade, labels = self.ground.probe(pos.reshape(-1, 2))
            grade, labels = grade.reshape(-1, 4), labels.reshape(-1, 4)
            supported = np.isfinite(grade[:, 2:]).all(axis=1) & np.isfinite(base)
            walk = np.isin(labels[:, 2:], ["SiteBrick", "SiteSlab"]).all(1)
            planned = np.zeros((5, 2), dtype=bool)
            q, _ = self.walks.query(sh.points(pos[:, 2:].reshape(-1, 2)), predicate="intersects")
            planned.ravel()[q] = True
            curb = np.isfinite(grade[:, 1]) & (labels[:, 0] == "Gutter")
            with np.errstate(invalid="ignore"):
                delta = np.where(curb, grade[:, 1] - grade[:, 0], grade[:, 2] - (base + 10))
            clear = supported & (abs(delta) < .05)
            if len(self.drives.query(sh.Point(pos[2, 2]), predicate="dwithin", distance=1.4)):
                status = "driveway"
            elif not supported[2] or supported.sum() < 3:
                status = "missing landing"
            elif np.max(abs(delta[supported])) > .28:
                status = "steep verge"
            elif (walk | planned.all(1)).sum() < 3:
                status = "no confirmed walk"
            elif not clear[2] or clear.sum() < 4:
                status = "raised curb" if curb[2] else "grade change"
            else:
                status = "near flush"
            sides[side] = dict(xy=pos[2, 2].tolist(), status=status, finish=labels[2, 2],
                               planned_walk=bool(planned[2].all()), gutter=bool(curb[2]),
                               step=round(delta[2], 4) if supported[2] else None)
        return sides

    def fit(self, aid, shape):
        if not self.area.covers(shape):
            return None, "outside boundary"
        if len(self.previous.query(shape, predicate="dwithin", distance=.07)):
            return None, "retained paint"
        if self.footprints and sh.dwithin(shape, self.footprints, .10).any():
            return None, "earlier traffic paint"
        _, tri, polys = self.approach(aid)
        match = sh.intersects(polys, shape)
        if not match.any():
            return None, "missing road"
        # Older resurfacing on Market Square approaches raises asphalt 8 mm.
        lift = .014 if self.arms[aid]["reason"] == "Market Square approach" else .006
        faces = polys[match]
        if aid == "353683e":
            # Independently quantized parent edges can overlap by a few
            # microns where the Amaret ladder spans all three records.
            # Give each patch to the first surface before triangulation.
            first, later = sh.STRtree(faces).query(faces, predicate="intersects")
            for i, j in zip(first, later):
                if i < j and faces[j].intersection(faces[i]).area > 1.e-10:
                    faces[j] = faces[j].difference(faces[i])
        t = roads.fit(tri[match], faces, shape, lift)
        if not len(t) or not .999 < painted_area(t) / shape.area < 1.0001:
            return None, "incomplete road"
        return t, None

    def add(self, aid, role, shape, t, color="white", **data):
        self.footprints.append(shape)
        self.parts[color].append(t)
        row = dict(arm=aid, role=role, color=color, first=self.count[color], count=len(t),
                   area_m2=round(painted_area(t), 6), **data)
        self.count[color] += len(t)
        self.rows.append(row)
        return row
