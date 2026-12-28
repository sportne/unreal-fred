"""Fit D and R9 parts to one inferred, street-aligned mass. Estimates only."""

import math
from dataclasses import dataclass
from itertools import pairwise

from fit import Fit, transform
from shapely import LineString, Polygon, box, get_parts, union_all


@dataclass(frozen=True)
class Edge:
    a: tuple
    b: tuple

    @property
    def axis(self):
        return int(self.a[0] == self.b[0])

    @property
    def span(self):
        return sorted((self.a[self.axis], self.b[self.axis]))

    def point(self, u, out):
        """u is the increasing plan coordinate, even on a reverse wall."""
        x, y = self.a
        if self.axis:
            return x + (out if self.b[1] > y else -out), u
        return u, y + (-out if self.b[0] > x else out)

    def strip(self, left, right, near, far):
        return box(*self.point(left, near), *self.point(right, far))

    def samples(self):
        lo, hi = self.span
        n = math.ceil((hi - lo) / 0.5)
        return [lo + (hi - lo) * j / n for j in range(n + 1)]


def bases(ring):
    """Slice at turns so overlapping roof boxes never duplicate foundation faces."""
    for y, top in pairwise(sorted({p[1] for p in ring})):
        cuts = sorted(
            x for (x, a), (_, b) in pairwise(ring + ring[:1]) if min(a, b) < (y + top) / 2 < max(a, b)
        )
        for l, r in zip(cuts[::2], cuts[1::2], strict=True):
            yield l, y, r - l, top - y


def frontage(plan):
    ring = plan["footprint"]
    i = plan["front"]
    x, y = ring[i]
    dx, dy = (u - v for u, v in zip(ring[(i + 1) % len(ring)], ring[i]))
    length = math.hypot(dx, dy)
    c, s = dx / length, dy / length

    def local(p):
        a, b = p[0] - x, p[1] - y
        return (a * c + b * s, b * c - a * s)

    access = plan.get("access") or {}
    target = local(access["door"])[0] if access.get("door") else length / 2
    dest = local(access["destination"]) if access.get("destination") else None
    points = list(map(local, ring))
    blocked = [LineString([points[j], points[(j + 1) % len(points)]]) for j in plan.get("suppress", [])]
    return target, dest, blocked


def bays(edge, front, body, obstacles, blocked, *, bay_count=None):
    """Screen the full casing width, not just the center of the opening."""
    lo, hi = edge.span
    if hi - lo < 1.75:
        return []
    count = bay_count or max(1, round((hi - lo) / (3.0 if front else 3.7)))
    if bay_count and (type(count) is not int or count <= 0 or (hi - lo) / count < 1.55):
        raise ValueError("unsupported bay spacing")
    available = []
    for i in range(count):
        u = lo + (i + 0.5) * (hi - lo) / count
        reach = edge.strip(u - 0.70, u + 0.70, 0.001, 3.0)
        if body.intersects(reach) or obstacles.intersects(reach):
            continue
        if not body.covers(edge.strip(u - 0.67, u + 0.67, -0.24, -0.001)):
            continue
        if any(seg.intersects(edge.strip(u - 0.64, u + 0.64, -0.15, 0.15)) for seg in blocked):
            continue
        available.append(u)
    return available


def inset_porch(mass, front):
    """Only set back a projecting edge with low returns across most of its width."""
    ring, boxes = mass["outline"], mass["boxes"]
    lo, hi = front.span
    y = front.a[1]
    if (
        mass["levels"] < 2
        or mass.get("low_front", 0) < 8
        or mass.get("low_front_span", 0) < (hi - lo) / 2
    ):
        return ring, boxes, 0
    i = ring.index(front.a)
    setback = min(ring[i - 1][1], ring[(i + 2) % len(ring)][1])
    if not (0.80 <= setback - y <= 2.0 and 2.6 <= hi - lo <= 12):
        return ring, boxes, 0
    shifted = [[p[0], setback] if p in (front.a, front.b) else p for p in ring]
    new_ring = [p for p, q in pairwise(shifted + shifted[:1]) if p != q]
    new_boxes = [[l, setback if b == y and lo <= l < r <= hi else b, r, t] for l, b, r, t in boxes]
    if any(t <= b for _, b, _, t in new_boxes):
        return ring, boxes, 0
    return new_ring, new_boxes, setback - y


def entrance(edge, centers, target, dest, mass, grade, body, obstacles, inset, wrap=None, *, raised=False):
    """Prefer the inherited approach. Try one riser on tight or sloping lots."""
    lo, hi = edge.span
    y = edge.a[1]
    for u in sorted(centers, key=lambda x: abs(x - target)):
        if dest:
            path = LineString([(u, y - 0.75), dest]).buffer(0.55)
            if dest[1] >= y or path.intersects(obstacles) or path.intersects(body):
                continue
        # Allow for the full post capitals at both ends and between bays.
        posts = [lo + 0.23, *((a + b) / 2 for a, b in pairwise(centers)), hi - 0.23]
        if (
            inset
            and not wrap
            and (
                max(b - a for a, b in pairwise(posts)) > 4.2
                or any(abs(p - c) <= 0.81 for p in posts for c in centers)
            )
        ):
            raise ValueError("porch post clearance")
        left, right, depth = (lo, hi, inset) if inset else (u - 0.78, u + 0.78, 0.75)
        lip = -0.001 if wrap else 0.07
        envelope = edge.strip(left - lip, right + lip, 0.001, depth + 0.10)
        if body.intersects(envelope) or obstacles.intersects(envelope):
            continue
        landing = y - depth
        n = math.ceil((right - left) / 0.4)
        under = grade(
            [
                (left + j * (right - left) / n, t)
                for j in range(n + 1)
                for t in (landing, y - depth / 2, y)
            ]
        )
        if wrap:
            under.extend(grade(list(wrap.samples())))
        choices = range(2, 7) if wrap else ((2,) if inset else (2, 1))
        if raised and not (wrap or inset):
            choices = (3, 2, 1)
        for risers in choices:
            toe = landing - (risers - 1) * 0.31
            half = 0.55 if risers > 1 else (right - left) / 2
            if dest and toe - dest[1] < 2.5:
                continue
            if wrap:
                stairs = box(u - half, toe, u + half, landing)
                if not stairs.disjoint(obstacles) or body.intersects(stairs):
                    continue
            feet = grade([(u + f * half, toe) for f in (-1, -0.5, 0, 0.5, 1)])
            low, high = min(feet), max(feet)
            tread = (low + high) / 2 + 0.15
            deck = tread + (risers - 1) * 0.165
            storey = (mass["eave"] - deck) / mass["levels"]
            if high - low > 0.11 or deck - max(under) < 0.04 or storey < 2.55:
                continue
            if inset and storey < (2.78 if wrap else 2.86):
                continue
            if any(
                max(grade([(u + x, toe + i * 0.31) for x in (-half, 0, half)]))
                > tread + (i - 1) * 0.165 - 0.025
                for i in range(1, risers)
            ):
                continue
            return {
                "door_u": u,
                "door_y": y,
                "deck": deck,
                "porch": bool(inset),
                "posts": posts if inset else [],
                "porch_basis": "low returns over projection" if inset else "stoop only",
                "left": left,
                "right": right,
                "landing_y": landing,
                "toe_y": toe,
                "risers": risers,
                "toe_grade": feet,
                "first_rise": [tread - high, tread - low],
                "rise": 0.165 if risers > 1 else None,
                "threshold": deck + 0.066,
                "landing_grade": [min(under), max(under)],
                "storey": storey,
            }
    raise ValueError("no clear graded front entrance")


def steps(h, entry, body, obstacles, wrap=None):
    l, r = entry["left"], entry["right"]
    u, y, t = entry["door_u"], entry["door_y"], entry["landing_y"]
    h.base("landing", l, t, r - l, y - t)
    h.stairs(u, t, 1.10, entry["risers"], entry["rise"])
    if wrap:
        wrap.place(h, entry)
    elif entry["porch"]:
        # Stock beam is 21 cm below the roof origin.
        h.place(
            "porch/roof",
            "r9_porch_roof",
            (l - 0.06, t - 0.05, h.deck + 2.67),
            (r - l + 0.12, y - t + 0.06, 1),
        )
        for i, x in enumerate(entry["posts"]):
            h.place(f"porch/post/{i}", "r9_post", (x, t + 0.13, h.deck), (1, 1, 2.46 / 2.4))
    elif entry["storey"] >= 3.12:
        reach = box(u - 1.09, y - 1.04, u + 1.09, y - 0.001)
        if not obstacles.intersects(reach) and not body.intersects(reach):
            h.place("entry/hood", "r9_hood", (u, y, h.deck + 2.46), solid=False)


def join_gables(boxes, specs):
    """Bury an internal wing end under the matching main ridge, when possible."""
    fitted = [list(r) for r in boxes]
    for i, (wing, spec) in enumerate(zip(fitted, specs, strict=True)):
        if spec["kind"] != "gable":
            continue
        along = "xy".index(spec["axis"])
        across = 1 - along
        for body, other in zip(fitted[:i], specs[:i]):
            if (
                other["kind"] != "gable"
                or other["axis"] == spec["axis"]
                or other["peak"] < spec["peak"]
                or not body[across] <= wing[across] < wing[across + 2] <= body[across + 2]
            ):
                continue
            ridge = body[along] + other.get("ridge_fraction", 0.5) * (body[along + 2] - body[along])
            if ridge < wing[along] < body[along + 2]:
                wing[along] = ridge
            if body[along] < wing[along + 2] < ridge:
                wing[along + 2] = ridge
    return fitted


def roof_sections(boxes, specs):
    """Keep overlapping sloped runs, but lay a coplanar flat cap only once."""
    flat = {}
    for i, (rect, spec) in enumerate(zip(boxes, specs, strict=True)):
        if spec["kind"] != "flat":
            yield i, rect, spec
            continue
        level = spec["eave"], spec["peak"]
        previous = flat.get(level, Polygon())
        section = box(*rect)
        flat[level] = previous.union(section)
        if not previous.intersection(section).area:
            yield i, rect, spec
            continue
        # Cut the remaining area into horizontal strips, including any holes.
        rem = section.difference(previous)
        edges = sorted(
            {y for prev in [rect, *boxes[:i]] for y in prev[1::2] if rect[1] <= y <= rect[3]}
        )
        for j, (lo, hi) in enumerate(pairwise(edges)):
            mid = (lo + hi) / 2
            line = LineString([(rect[0], mid), (rect[2], mid)])
            for n, run in enumerate(get_parts(rem.intersection(line))):
                if run.length > 0:
                    yield f"{i}/strip/{j}/{n}", [run.bounds[0], lo, run.bounds[2], hi], spec


def roof(h, i, rect, spec, obstacles, body):
    """Close each gable at both ends. Keep hidden intersections for this study."""
    tag = f"roof/{i}"
    x, y, r, t = rect
    top, peak = spec["eave"], spec["peak"]
    rise = peak - top
    if rise <= 0:
        raise ValueError("nonpositive roof depth")
    if spec["kind"] == "flat":
        h.box(tag + "/cap", (x, y, top), (r - x, t - y, rise), "iron", True)
        return
    lip = 0.15 if obstacles.disjoint(box(x - 0.16, y - 0.16, r + 0.16, t + 0.16)) else 0
    if spec["axis"] == "y":
        a, yaw, width, depth = (x, y, 0), 0, r - x, t - y
    else:
        a, yaw, width, depth = (r, y, 0), 90, t - y, r - x

    def at(u, v, z):
        return transform((u, v, z), a, yaw)

    if spec["kind"] == "hip":
        sz = rise / (2.45 + 0.09)
        h.place(
            tag + "/hip",
            "r9_hip",
            at(width + lip, -lip, top + 0.09 * sz),
            ((depth + 2 * lip) / 12, (width + 2 * lip) / 8, sz),
            yaw + 90,
        )
        return
    if spec["kind"] != "gable":
        raise ValueError("unsupported roof")
    fraction = spec.get("ridge_fraction", 0.5)
    if fraction != 0.5:
        # The gable insert is symmetric. For displaced ridges use the closed
        # rake on each shed mesh. Both halves meet at their local high edge.
        split = width * fraction
        sz = rise / (0.72 + 0.12)
        for j, (v, angle, run) in enumerate(((0, 90, split), (depth, -90, width - split))):
            h.place(
                f"{tag}/shed/{j}",
                "r9_shed",
                at(split, v, top + 0.12 * sz),
                (depth / 5, run / 4, sz),
                yaw + angle,
                {"iron": "slate", "stone": "trim"},
            )
        h.box(
            tag + "/ridge",
            at(split - 0.06, 0, peak - 0.09),
            (0.12, depth, 0.10),
            "iron",
            yaw=yaw,
        )
        return
    # Stock slope rises 2.5 m plus 12 cm of thickness. Bring its underside
    # down to the wall top exactly at the wall, including any overhang.
    run = width / 2 + lip
    sz = rise / (0.12 + 2.5 * width / (2 * run))
    for j, (u, v, angle) in enumerate(((width + lip, -lip, 90), (-lip, depth + lip, -90))):
        h.place(
            f"{tag}/plane/{j}",
            "roof_slate",
            at(u, v, peak - 2.62 * sz),
            ((depth + 2 * lip) / 10, run / 5, sz),
            yaw + angle,
        )
    for j, (u, v, sign) in enumerate(((0, 0, -1), (width, depth, 1))):
        h.place(
            f"{tag}/end/{j}",
            "gable",
            at(u, v, top),
            (width, 1, rise - 0.12 * sz),
            yaw + j * 180,
        )
        m = width / 2
        zone = box(*at(m - 0.4, v + sign * 0.01, 0)[:2], *at(m + 0.4, v + sign * 0.4, 0)[:2])
        if (
            (rise - 0.12 * sz) * (1 - 0.4 / m) > 0.90
            and zone.disjoint(body)
            and zone.disjoint(obstacles)
        ):
            h.place(
                f"{tag}/vent/{j}",
                "r9_vent",
                at(m, v, top + 0.23),
                yaw=yaw + j * 180,
                solid=False,
            )
    h.box(
        tag + "/ridge",
        at(width / 2 - 0.06, -lip, peak - 0.09),
        (0.12, depth + 2 * lip, 0.10),
        "iron",
        yaw=yaw,
    )


def exterior(h, tag, e, top, openings, door, grade, obstacles, storey):
    deck, height = h.deck, h.size[1]
    sill = list(h.sills)
    if openings:
        ground = grade(
            [e.point(c + d, v) for c in openings for d in (-0.62, 0, 0.62) for v in (0, 0.12)]
        )
        sill[0] = max(sill[0], max(ground) + 0.29)
        if sill[0] + height > deck + storey - 0.34:
            if door is not None:
                raise ValueError("front sill grade")
            sill = [z for z in sill[1:] if z >= max(ground) + 0.29]
            if not sill:
                openings = []
    cornice = top - deck > 2.59 and obstacles.disjoint(e.strip(*e.span, 0, 0.06))
    h.wall(tag, e.a, e.b, top, openings, door, sill, cornice)


def assemble(plan, mass, grade, obstacles, xyz=None, *, entry_depth=0.0, front_bays=None, raised=False):
    """Fit the kit. Optional world ENZ points must be the same training set as infer."""
    ring, top, levels = mass["outline"], mass["eave"], mass["levels"]
    body = Polygon(ring)
    if not body.is_valid or not body.exterior.is_ccw or levels < 1:
        raise ValueError("invalid mass")
    if body.intersection(obstacles).area > 1e-6:
        raise ValueError("neighbor overlap")
    edges = [Edge(a, b) for a, b in pairwise(ring + ring[:1])]
    target, dest, blocked = frontage(plan)
    candidates = [
        e
        for e in edges
        if e.b[0] > e.a[0] and abs(e.a[1] - entry_depth) <= 0.25 and e.a[0] <= target <= e.b[0]
    ]
    if not candidates:
        raise ValueError("missing frontage")
    front = min(candidates, key=lambda e: abs(e.a[1] - entry_depth))
    ring, boxes, inset = inset_porch(mass, front)
    wrap = None
    if inset:
        if xyz is not None:
            from porches import corner_return

            estimate = corner_return(plan, mass, front, xyz, obstacles)
            if estimate:
                mass, wrap = estimate
                ring, boxes, top = mass["outline"], mass["boxes"], mass["eave"]
                x, y, r, t = wrap.landing
                front, inset = Edge([x, y], [r, y]), t - y
        body = Polygon(ring)
        edges = [Edge(a, b) for a, b in pairwise(ring + ring[:1])]
        front = next(
            (
                e
                for e in edges
                if e.axis == 0 and e.span == front.span and math.isclose(e.a[1], front.a[1] + inset)
            ),
            None,
        )
        if front is None or not body.is_valid:
            raise ValueError("invalid porch setback")
    boxes = join_gables(boxes, mass["roofs"])
    if body.symmetric_difference(union_all([box(*r) for r in boxes])).area > 1e-6:
        raise ValueError("roof coverage")
    centers = [
        bays(e, e is front, body, obstacles, blocked, bay_count=front_bays if e is front else None)
        for e in edges
    ]
    entry = entrance(
        front,
        centers[edges.index(front)],
        target,
        dest,
        mass,
        grade,
        body,
        obstacles,
        inset,
        wrap,
        raised=raised,
    )
    if wrap:
        path = None
        if dest:
            path = LineString([(entry["door_u"], entry["door_y"] - 0.75), dest]).buffer(0.55)
        posts = wrap.supports(edges, centers, path)
        entry.update(
            porch_basis="low returns over both corner projections",
            porch_return=wrap.evidence,
            post_xy=posts,
            posts=[x for x, y in posts if y == posts[0][1]],
            enclosed_outline=ring,
            fitted_eave=top,
            roof_specs=mass["roofs"],
        )
    deck, storey = entry["deck"], entry["storey"]
    perimeter = grade([e.point(u, 0) for e in edges for u in e.samples()])
    footing = min(*perimeter, *entry["toe_grade"], entry["landing_grade"][0]) - 0.25
    finish = plan.get("siding") or {
        "Clay": "cream",
        "Blue": "mist",
        "Plum": "burgundy",
    }.get(plan.get("finish"), "taupe")
    height = min(1.65, storey - 1.09)
    sills = [deck + j * storey + 0.69 for j in range(levels)]
    h = Fit(plan, plan["front"], finish, deck, footing, sills, (1.04, height))
    for i, rect in enumerate(bases(ring)):
        h.base(f"base/{i}", *rect)
    steps(h, entry, body, obstacles, wrap)
    for i, (e, openings) in enumerate(zip(edges, centers)):
        door = entry["door_u"] if e is front else None
        exterior(h, f"wall/{i}", e, top, openings, door, grade, obstacles, storey)
        x, y = e.a
        if edges[i - 1].axis != e.axis and obstacles.disjoint(
            box(x - 0.07, y - 0.07, x + 0.07, y + 0.07)
        ):
            h.corner(str(i), x, y, top)
    for i, rect, spec in roof_sections(boxes, mass["roofs"]):
        roof(h, i, rect, spec, obstacles, body)
    rows = list(h.items.values())
    if not any(p["mesh"] == "r9_sash" for p in rows):
        raise ValueError("no clear window bays")
    return rows, dict(
        **entry,
        footing=footing,
        finish=finish,
        levels=levels,
        roof_boxes=boxes,
        windows=sum(p["mesh"] == "r9_sash" for p in rows),
        entrance="inferred",
        route="check in scene",
    )
