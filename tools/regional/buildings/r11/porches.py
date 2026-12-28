"""Experimental L-shaped porch estimate in the street-edge frame."""

from dataclasses import dataclass

import numpy as np
from massing import _cover, _profiles
from shapely import LineString, Polygon, box, union_all


@dataclass
class Return:
    rect: list
    landing: list
    extra: list
    evidence: dict
    corner: float
    sign: int

    def samples(self):
        for l, b, r, t in self.extra:
            for x in np.linspace(l, r, 1 + int(np.ceil((r - l) / 0.4))):
                for y in np.linspace(b, t, 1 + int(np.ceil((t - b) / 0.4))):
                    yield float(x), float(y)

    def supports(self, edges, centers, path):
        # Project the full casing, plus a 119 mm capital radius and margin.
        # Include adjacent walls, even for openings beyond the landing.
        l, b, r, t = self.rect
        blocked = [
            edge.strip(u - 0.68, u + 0.68, 0, 3)
            for edge, openings in zip(edges, centers, strict=True)
            for u in openings
        ]
        if path is not None:
            blocked.append(path)

        def run(length, point):
            intervals = max(2, round(length / 2.3))
            result = []
            for i in range(intervals + 1):
                ideal = 0.18 + (length - 0.36) * i / intervals
                for step in sorted(range(-20, 21), key=abs):
                    u = ideal + step * 0.05
                    if not (0.18 <= u <= length - 0.18) or (not i and step):
                        continue
                    if result and not 1.2 <= u - result[-1] <= 3.5:
                        continue
                    x, y = point(u)
                    capital = box(x - 0.12, y - 0.12, x + 0.12, y + 0.12)
                    if all(capital.disjoint(strip) for strip in blocked):
                        result.append(u)
                        break
                else:
                    raise ValueError("porch return post clearance")
            return [point(u) for u in result]

        front = run(r - l, lambda u: (self.corner + self.sign * u, b + 0.18))
        side = run(t - b, lambda u: (self.corner + self.sign * 0.18, b + u))
        return front + side[1:]

    def place(self, h, entry):
        l, b, r, t = self.rect
        for i, (x, y, end, back) in enumerate(self.extra):
            h.base(f"porch/deck/{i}", x, y, end - x, back - y)
        # A single low stock hip crosses the closed wall belt. Leave the
        # second-storey sills clear, even above the buried ridge.
        eave = h.deck + entry["storey"] - 0.09
        beam = eave - 0.21
        h.place(
            "porch/hip",
            "r9_hip",
            (l - 0.06, b - 0.06, eave + 0.09 * 0.24),
            ((r - l + 0.12) / 12, (t - b + 0.12) / 8, 0.24),
        )
        h.box("porch/beam/front", (l + 0.06, b + 0.06, beam), (r - l - 0.12, 0.24, 0.21))
        x = self.corner + self.sign * 0.18
        h.box("porch/beam/side", (x - 0.12, b + 0.30, beam), (0.24, t - b - 0.36, 0.21))
        for i, (x, y) in enumerate(entry["post_xy"]):
            h.place(
                f"porch/post/{i}",
                "r9_post",
                (x, y, h.deck),
                (1, 1, (beam - h.deck) / 2.4),
            )


def corner_return(plan, mass, front, xyz, obstacles):
    """Consider only a fallback corner with two mapped shoulders.

    Estimate recesses from the extent of the low band and the start of
    higher returns. These can also be wall or foliage hits. Keep the simpler
    front porch when either leg lacks independent evidence.
    """
    l, r = front.span
    b = front.a[1]
    for rect, spec in zip(mass["boxes"][1:], mass["roofs"][1:], strict=True):
        if rect[:3] == [l, b, r] and spec.get("fallback"):
            break
    else:
        return None
    t = rect[3]
    w, d = r - l, t - b
    if not (4 <= min(w, d) and max(w, d) <= 10 and 0.6 <= w / d <= 1.65):
        return None
    main = mass["boxes"][0]
    if main[3] <= t or not 0.8 <= main[1] - b <= 2:
        return None
    if l < main[0] < r < main[2]:
        corner, sign, shoulder = l, 1, main[0] - l
    elif main[0] < l < main[2] < r:
        corner, sign, shoulder = r, -1, r - main[2]
    else:
        return None
    if not 0.5 <= shoulder <= 2:
        return None
    # An overlapping roof rectangle can have the same dimensions even
    # when another wing hides the shoulder. Require an exposed turn in plan.
    original = Polygon(mass["outline"])
    turn = LineString([(corner, b), (corner, t), (round(corner + sign * shoulder, 3), t)])
    if not original.boundary.covers(turn):
        return None
    roof_bounds = box(l - 0.06, b - 0.06, r + 0.06, t + 0.06)
    if not roof_bounds.disjoint(obstacles):
        return None

    pts = np.asarray(xyz, dtype=float)
    if pts.size == 0:
        return None
    if pts.ndim != 2 or pts.shape[1] != 3 or not np.isfinite(pts).all():
        raise ValueError("invalid porch points")
    q = np.asarray(plan["footprint"], dtype=float)
    i = plan["front"]
    along = q[(i + 1) % len(q)] - q[i]
    along /= np.linalg.norm(along)
    xy = (pts[:, :2] - q[i]) @ np.column_stack((along, [-along[1], along[0]]))
    x, y = (xy[:, 0] - corner) * sign, xy[:, 1] - b
    z = pts[:, 2]
    low = (3 <= z - plan["ground"]) & (z - plan["ground"] <= 5)
    low &= (0 <= x) & (x <= w) & (0 <= y) & (y <= d)
    step = main[1] - b
    face = low & (y < step)
    flank = low & (y >= step) & (x < shoulder)
    for mask, coord, span, minimum in (
        (face, x, w - shoulder, 6),
        (flank, y, d - step, 4),
    ):
        if mask.sum() < minimum or np.ptp(coord[mask]) < span / 2 or np.ptp(z[mask]) > 0.8:
            return None
    if abs(np.median(z[face]) - np.median(z[flank])) > 0.5:
        return None

    sides = x[low & (y >= 3) & (x <= 2.5)]
    depths = y[low & (x >= 2) & (x <= 0.7 * w) & (y <= 3)]
    if len(sides) < 4 or len(depths) < 6:
        return None
    side, depth = (round(float(np.quantile(values, 0.9)), 1) for values in (sides, depths))
    high = x[(z >= mass["eave"]) & (step <= y) & (y <= depth - 0.75) & (side <= x) & (x <= w + 1.0)]
    if len(high) < 4 or side < max(1.2, shoulder + 0.3) or depth < step + 0.6:
        return None
    end = round(float(np.quantile(high, 0.1)), 1)
    if end - side < 2.2 or w - end < 0.5 or d - depth < 2:
        return None

    def band(a, y0, c, y1):
        u, v = sorted((corner + sign * a, corner + sign * c))
        return [round(u, 3), round(b + y0, 3), round(v, 3), round(b + y1, 3)]

    landing = band(side, 0, end, depth)
    extra = [band(0, 0, side, d), band(end, 0, w, step)]
    deck = union_all([box(*a) for a in (landing, *extra)])
    if not original.covers(deck):
        return None
    body = original.difference(deck).simplify(0)
    if not isinstance(body, Polygon) or body.interiors:
        return None
    outline, boxes, iou, _ = _cover(body, np.array(body.exterior.coords[:-1]), None)
    if iou < 0.999999 or not Polygon(outline).equals(body):
        return None
    roofs = joint_roofs(boxes, xy, z, plan["ground"], mass["eave"])
    if not roofs:
        return None
    eave = roofs[0]["eave"]
    basis = "2022 3DEP upper surface of intersecting roofs, per-box counts include overlaps"
    evidence = {
        "front_low": int(face.sum()),
        "side_low": int(flank.sum()),
        "shoulder_high": len(high),
        "side_depth": side,
        "front_depth": depth,
        "rect": rect,
        "roof_basis": basis,
    }
    return dict(mass, outline=outline, boxes=boxes, roofs=roofs, eave=eave), Return(
        rect, landing, extra, evidence, corner, sign
    )


def joint_roofs(boxes, xy, z, ground, prior):
    """Refit simple pitched parts over the recessed body.

    Changing the footprint changes which roof covers each return. Compare
    the upper envelope across overlaps. Two coordinate-descent passes per
    shared eave limit cost. Clip residuals at 1.5 m to bound canopy influence.
    """
    if len(boxes) > 4:
        return None
    masks = np.array([((r[:2] <= xy) & (xy <= r[2:])).all(1) for r in boxes])
    use = masks.any(0) & (z >= ground + 2.2)
    masks, heights = masks[:, use], z[use]
    profiles = [
        [p for p in _profiles(rect, xy[use][mask]) if p.ridge_fraction == 0.5 and p.kind != "flat"]
        for rect, mask in zip(boxes, masks, strict=True)
    ]
    if not all(profiles):
        return None
    grid = [np.array([p.estimated for p in parts]) for parts in profiles]
    best = None
    for eave in np.arange(prior - 0.4, prior + 1.51, 0.1):
        levels = np.zeros(masks.shape)
        choices = [None] * len(boxes)
        for i in list(range(len(boxes))) * 2:
            levels[i] = 0
            mask = masks[i]
            skin = levels.max(0)[mask]
            error = abs(np.maximum(grid[i], skin) - heights[mask] + eave)
            pick = np.minimum(error, 1.5).sum(axis=1).argmin()
            levels[i, mask] = grid[i][pick]
            choices[i] = profiles[i][pick]
        err = abs(levels.max(0) - heights + eave)
        score = np.minimum(err, 1.5).sum()
        if not best or score < best[0]:
            best = score, eave, choices, err
    _, eave, choices, err = best
    if (err <= 0.45).sum() < max(8, len(err) * 0.2):
        return None
    roofs = []
    for p, mask in zip(choices, masks, strict=True):
        error = abs(p.estimated - heights[mask] + eave)
        support = int((error <= 0.45).sum())
        if support < 5:
            return None
        roofs.append(
            {
                "axis": p.axis,
                "kind": p.kind,
                "eave": round(float(eave), 3),
                "peak": round(float(eave + p.rise), 3),
                "support": support,
                "samples": len(error),
                "ridge_fraction": 0.5,
                "fallback": False,
            }
        )
    return roofs
