"""Estimate a covered porch at an existing R11 street door. Local metres."""

import itertools
import math

from experiment import grade, local_site, np, require, sh, shape
from fit import Fit, transform
from inspect_fit import OPENINGS, ROOFS, axes, inspect_fit, intersects, stock

# isort: split
from assembly import frontage


def _posts(left, right, spans, clearance=0.15, inset=0.23):
    """Keep the larger of capital and pier clear of projected casings and stairs."""
    start, end = left + inset, right - inset
    length = end - start
    intervals = range(math.ceil(length / 4.0), int(length / 1.65) + 1)
    for count in sorted(intervals, key=lambda n: abs(length / n - 2.85)):
        posts = [start + length * i / count for i in range(count + 1)]
        if all(x < a - clearance or x > b + clearance for x in posts for a, b in spans):
            return posts
    raise ValueError("porch post clearance")


def _flexible_posts(left, right, spans, clearance, wall):
    """Fit the stock posts around the full stair and projected casings.

    Keep the estimated deck ends if possible. Otherwise allow up to 10 cm
    of additional deck at either end, still inside the inset wall limits.
    """
    start = max(wall[0], left - 0.10) + clearance
    end = min(wall[1], right + 0.10) - clearance
    # Search a 5 cm grid plus exact limits for narrow gaps between casings.
    points = {start, end, left + clearance, right - clearance, left + 0.23, right - 0.23}
    points.update(start + i * 0.05 for i in range(1, math.ceil((end - start) / 0.05)))
    for a, b in spans:
        points.update((float(a - clearance - 0.001), float(b + clearance + 0.001)))

    # At each post keep the best run reaching it. First minimize deck
    # growth, then favor 23 cm end insets and even bays around 2.85 m.
    runs = {}
    choices = []
    for x in sorted(points):
        if not start <= x <= end or any(a - clearance <= x <= b + clearance for a, b in spans):
            continue
        paths = [
            (growth, cost + (x - prev - 2.85) ** 2, posts + [x])
            for prev, (growth, cost, posts) in runs.items()
            if 1.65 <= x - prev <= 4.0
        ]
        # The first span is the whole stair. Bracket it even on offset decks.
        if x < spans[0][0] and x - left <= 0.90:
            paths.append((max(0, left + clearance - x), (x - left - 0.23) ** 2, [x]))
        if not paths:
            continue
        growth, cost, posts = runs[x] = min(paths)
        if x > spans[0][1] and right - x <= 0.90:
            choices.append(
                (growth + max(0, x - (right - clearance)), cost + (right - x - 0.23) ** 2, posts)
            )
    require(choices, "porch post clearance")
    posts = min(choices)[2]
    return min(left, posts[0] - clearance), max(right, posts[-1] + clearance), posts


def _cover(roofs, left, right, front, y, beam, deck, casing, flexible):
    """Keep the beam on the post heads as the shed roof is lowered.

    Stock roof extends 21 cm below its origin and rises 30 cm above it.
    Keep 5 cm over the high edge and 3 cm under the beam at every scale.
    """
    options = [(beam, 1)]
    if flexible:
        low = max(deck + 2.48, casing + 0.04)
        options.extend((low, z) for z in (0.90, 0.80, 0.70, 0.60, 0.55))
    for height, scale in options:
        lo = np.array([left - 0.09, front - 0.06, height - 0.03])
        hi = np.array([right + 0.09, y + 0.02, height + 0.51 * scale + 0.05])
        if not any(intersects(tri, lo, hi).any() for tri in roofs):
            return height, scale
    raise ValueError("porch meets main roof")


def _rail(h, posts, y, u):
    """Low front rails below the stock sash. Leave the entire stair bay open."""
    for i, (a, b) in enumerate(itertools.pairwise(posts)):
        if a < u < b:
            continue
        tag = f"porch/rail/{i}"
        for name, z in (("bottom", 0.13), ("top", 0.58)):
            h.box(f"{tag}/{name}", (a, y - 0.035, h.deck + z), (b - a, 0.07, 0.06))
        count = math.ceil((b - a) / 0.26)
        for j in range(1, count):
            x = a + (b - a) * j / count
            h.box(f"{tag}/{j}", (x - 0.02, y - 0.02, h.deck + 0.19), (0.04, 0.04, 0.39))


def _samples(grade_at, left, front, right, back):
    def line(a, b):
        n = math.ceil((b - a) / 0.30)
        return [a + (b - a) * i / n for i in range(n + 1)]

    return grade_at([(x, y) for x in line(left, right) for y in line(front, back)])


def _steps(entry, left, right, dest, grade_at, blocked, half, depth_hint, raised=False):
    """Preserve the door and deck elevation. Sample each actual tread width."""
    u, y, deck = entry["door_u"], entry["door_y"], entry["deck"]
    a, b = u - half, u + half
    require(left < a < b < right, "stairs outside landing")
    require(1.15 <= depth_hint <= 3.0, "unsupported porch depth")
    depths = [depth_hint, *(d for d in (1.85, 1.60, 1.35, 1.15) if d < depth_hint)]
    for depth in depths:
        front = y - depth
        if blocked.intersects(
            sh.box(left - 0.09, front - 0.06, right + 0.09, y - 0.001)
        ):
            continue
        under = _samples(grade_at, left, front, right, y)
        if deck - max(under) < 0.04 or deck - min(under) > 0.85:
            continue
        for count in (3,) if raised else (2, 3, 4):
            toe = front - 0.31 * (count - 1)
            # The destination lies at the road edge. Leave room for a public walk.
            if toe - dest[1] < 2.5:
                continue
            path = sh.LineString([(u, toe), dest]).buffer(0.55)
            if blocked.intersects(path) or blocked.intersects(sh.box(a, toe, b, front)):
                continue
            feet = grade_at([(u + half * i / 3, toe) for i in range(-3, 4)])
            rise = (deck - (min(feet) + max(feet)) / 2) / count
            first = [deck - (count - 1) * rise - z for z in (max(feet), min(feet))]
            if not (0.12 <= rise <= 0.19 and 0.08 <= first[0] <= first[1] <= 0.21):
                continue
            low = min(under + feet)
            for i in range(1, count):
                t = front - 0.31 * i
                samples = _samples(grade_at, a, t, b, t + 0.31)
                low = min(low, min(samples))
                if deck - rise * i - max(samples) < 0.025:
                    break
            else:
                return dict(
                    entry,
                    left=left,
                    right=right,
                    landing_y=front,
                    toe_y=toe,
                    toe_grade=feet,
                    landing_grade=[min(under), max(under)],
                    risers=count,
                    first_rise=first,
                    rise=rise,
                    stair_width=half * 2,
                    porch_footing=min(entry["footing"], low - 0.20),
                )
    raise ValueError("no clear graded porch and approach")


def _fit(record, result, rows, cue):
    plan, entry = record["plan"], result["entry"]
    u, y, deck = entry["door_u"], entry["door_y"], entry["deck"]
    doors = [p for p in rows if p["mesh"] == "fitted_door"]
    require(len(doors) == 1, "expected one door")
    door = doors[0]
    h = Fit(plan, plan["front"], entry["finish"], deck, entry["footing"], [], ())
    anchor = transform((u, y, entry["threshold"]), h.origin, h.angle)
    require(
        math.dist(anchor, door["loc"]) < 0.001
        and abs(math.remainder(h.angle - door["yaw"], 360)) < 0.001,
        "door off frontage",
    )
    root = door["id"].split("/opening/")[0]
    wall = next((p for p in rows if p["id"] == root + "/panel/0/0"), None)
    require(wall is not None, "missing door wall")
    frame = axes(door).T
    offset = np.array([u, y, entry["threshold"]]) - door["loc"] @ frame
    start = float((wall["loc"] @ frame + offset)[0])
    left, right = start + 0.12, start + wall["scale"][0] - 0.12
    wall_limits = left, right
    limits = cue.get("silhouette")
    if limits is not None:
        require(
            isinstance(limits, (list, tuple))
            and len(limits) == 2
            and all(isinstance(x, (float, int)) and math.isfinite(x) for x in limits)
            and left - 0.001 <= limits[0] < limits[1] <= right + 0.001,
            "porch silhouette outside frontage",
        )
        # Allow millimetre rounding of the transformed wall, retaining its inset.
        left, right = max(left, limits[0]), min(right, limits[1])
    require(2.8 <= right - left <= 14, "unsupported porch span")
    half = 0.75
    dest = frontage(plan)[1]
    require(
        dest is not None and plan["front"] not in plan.get("suppress", []),
        "no verified street approach",
    )
    grade_at, neighbors = local_site(record)
    body = sh.Polygon(result["mass"]["outline"])
    blocked = body.union(neighbors)
    canopy = cue.get("canopy")
    raised = cue.get("raised", False)
    flexible = cue.get("flexible_posts") and not canopy
    clearance = 0.20 if raised else 0.15
    beam = deck + min(2.72, max(2.50, entry["storey"] - 0.76))
    spans = [(u - half, u + half)]
    roofs = []
    casing = deck
    for p in rows:
        if p["mesh"] not in OPENINGS | ROOFS:
            continue
        tri = (stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"]) @ frame + offset
        if p["mesh"] in ROOFS:
            roofs.append(tri)
        elif p["id"].startswith(root + "/opening/") and tri[..., 2].min() < beam + 0.56:
            casing = max(casing, float(tri[..., 2].max()))
            require(casing < beam - 0.03, "porch meets casing")
            spans.append((tri[..., 0].min(), tri[..., 0].max()))
    if flexible:
        # On a tight landing try a 1.20 m tread only if the full width
        # cannot be bracketed. The door casing remains a separate span.
        try:
            left, right, posts = _flexible_posts(left, right, spans, clearance, wall_limits)
        except ValueError:
            half = 0.60
            spans[0] = (u - half, u + half)
            left, right, posts = _flexible_posts(left, right, spans, clearance, wall_limits)
        require(right - left <= 14, "unsupported porch span")
    if canopy:
        require(
            not cue.get("porch") and not raised, "conflicting canopy and porch cues"
        )
        require(
            any(
                p["mesh"] == "r9_display" and p["id"].startswith(root + "/opening/")
                for p in rows
            ),
            "no street display",
        )
        front = y - 1.15
        require(
            front - dest[1] >= 2.5
            and blocked.disjoint(
                sh.box(left - 0.06, front - 0.06, right + 0.06, y - 0.001)
            ),
            "canopy over obstacle or street",
        )
        info = dict(entry, canopy=True, canopy_depth=y - front)
    else:
        depth = cue.get("porch_depth") or 1.85
        info = _steps(entry, left, right, dest, grade_at, blocked, half, depth, raised)
        front = info["landing_y"]
    beam, roof_scale = _cover(roofs, left, right, front, y, beam, deck, casing, flexible)
    if canopy:
        # A continuous light fascia with a shallow metal cap, cantilevered
        # over the existing recessed door and display heads. Keep the stoop.
        width = right - left
        h.box("canopy/band", (left, front, beam), (width, y - front + 0.01, 0.30))
        h.box(
            "canopy/coping",
            (left - 0.035, front - 0.035, beam + 0.30),
            (width + 0.07, y - front + 0.045, 0.055),
            "iron",
        )
        retained = [p for p in rows if p["id"] != h.site + "/entry/hood"]
        return retained + list(h.items.values()), info
    # The stock capital reaches 119 mm. A 150 mm inset clears the deck
    # edge and keeps the end post outside the offset porch's last window.
    inset = 0.15 if limits is not None and not raised else 0.23
    if not flexible:
        posts = _posts(left, right, spans, clearance, inset)
    h.footing = info["porch_footing"]
    h.base("landing", left, front, right - left, y - front)
    h.stairs(u, front, 2 * half, info["risers"], info["rise"])
    h.place(
        "porch/roof",
        "r9_porch_roof",
        (left - 0.08, front - 0.025, beam + 0.21 * roof_scale),
        (right - left + 0.16, y - front + 0.035, roof_scale),
        paint={"iron": "cream"} if cue.get("light_porch") else None,
    )
    post_y = front + (0.18 if raised else 0.14)
    for i, x in enumerate(posts):
        if raised:
            # Decorative masonry wraps the stock base. Keep the solid post
            # continuous from deck to beam through the casing.
            h.box(
                f"porch/pier/{i}",
                (x - 0.15, post_y - 0.15, deck),
                (0.30, 0.30, 0.55),
                "stone",
            )
            h.box(
                f"porch/cap/{i}",
                (x - 0.17, post_y - 0.17, deck + 0.55),
                (0.34, 0.34, 0.06),
            )
        h.place(
            f"porch/post/{i}",
            "r9_post",
            (x, post_y, deck),
            (1, 1, (beam - deck) / 2.4),
        )
    if cue.get("railing"):
        _rail(h, posts, post_y, u)
    info.update(
        porch=True,
        posts=posts,
        porch_basis="observed porch, estimated extent and grade",
    )
    retained = [
        p
        for p in rows
        if p["id"] not in (h.site + "/landing", h.site + "/entry/hood")
        and not p["id"].startswith(h.site + "/steps/")
    ]
    return retained + list(h.items.values()), info


def add_porch(record, result, rows, cue):
    """Return the unchanged draft on an unsupported or failed correction."""
    entry = result.get("entry", {})
    if entry.get("porch") or entry.get("canopy"):
        return rows, entry, {"status": "existing"}
    if not cue.get("porch") and not cue.get("canopy"):
        return rows, entry, {"status": "no cue"}
    try:
        require(entry and rows and not result.get("issues"), "held input")
        proposal, updated = _fit(record, result, rows, cue)
        checks = inspect_fit(proposal, shape(record["neighbors"]), grade)
        flags = checks["issues"] + sorted(
            set(checks["warnings"]) - set(result["checks"]["warnings"])
        )
        require(not flags, ", ".join(flags))
    except ValueError as exc:
        return rows, entry, {"status": "held", "reason": str(exc)}
    if updated.get("canopy"):
        return (
            proposal,
            updated,
            {"status": "added", "depth": updated["canopy_depth"], "posts": 0},
        )
    return (
        proposal,
        updated,
        {
            "status": "added",
            "depth": entry["door_y"] - updated["landing_y"],
            "posts": len(updated["posts"]),
            "route": "check in scene",
        },
    )
