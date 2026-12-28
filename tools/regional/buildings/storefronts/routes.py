"""Check the walk from the sampled R2 paving strip to each closed shop door.

This is a plan and grade check. It never asserts navigation or player collision.
"""

import math
from itertools import pairwise

if __package__:
    from . import sites
else:
    import sites


def intersects(poly, left, right, near, far):
    """Clip an arbitrary neighbour polygon to an axis-aligned approach strip."""
    for axis, edge, sign in [(0, left, 1), (0, right, -1), (1, near, 1), (1, far, -1)]:
        result = []
        for a, b in pairwise([*poly, *poly[:1]]):
            d, e = sign * (a[axis] - edge), sign * (b[axis] - edge)
            if d >= 0:
                result.append(a)
            if d * e < 0:
                result.append([x + (y - x) * d / (d - e) for x, y in zip(a, b)])
        poly = result
    return bool(poly)


def approaches(site, design):
    """Connect the actual opening stations, including the estimated second door."""
    # The fourth and fifth grade rows are on the sampled sidewalk near the
    # curb and at its inner edge. Use the middle of that known paving.
    walk = sum(r[0] for r in site["grade_mm"][3:5]) / 2
    if not site["curb_y"] < walk < 0:
        raise ValueError("Missing sidewalk in front of the shop")
    routes = {}
    for name, code in [("entry", "shop/landing"), ("service", "shop/service/landing")]:
        door = design[name]
        if door is None:
            continue
        landing_id = site["id"] + "/" + code
        landing = next(s for s in design["landings"] if s["id"] == landing_id)
        step = next((s for s in design["steps"] if s["id"] == landing_id + "/step"), None)
        toe = step or landing
        x = door["center"]
        depth = door.get("depth", 0.0)
        if not walk < toe["front"] <= landing["front"] <= depth < landing["back"]:
            raise ValueError("Landing does not connect to door and walk")
        # Carry the R11 1.10 m approach screen to the landing, then narrow
        # to the actual opening. It is a clearance probe, not a surveyed path.
        if any(
            intersects(n["footprint"], x - 0.55, x + 0.55, walk, depth) for n in site["neighbors"]
        ):
            raise ValueError("Adjacent footprint blocks approach")
        if not (landing["left"] <= x - 0.55 and x + 0.55 <= landing["right"]):
            raise ValueError("Landing misses route")
        if step and not (
            step["front"] < step["back"]
            and abs(step["back"] - landing["front"]) <= 0.01
            and step["left"] <= x - 0.55
            and step["right"] >= x + 0.55
        ):
            raise ValueError("Step must reach the landing across the approach")
        for other in design["landings"]:
            if (
                other is not landing
                and other["left"] < landing["right"]
                and other["right"] > landing["left"]
            ):
                raise ValueError("Overlapping approaches")
        grades = []
        rises = []
        for dx in (-0.55, 0.0, 0.55):
            rows = [
                walk,
                *(r[0] for r in site["grade_mm"] if walk < r[0] < toe["front"]),
                toe["front"],
            ]
            z = [sites.grade(site, x + dx, y) for y in rows]
            grades.extend(
                abs((v - u) / (b - a)) for (a, b), (u, v) in zip(pairwise(rows), pairwise(z))
            )
            rises.append(toe["z"] - z[-1])
        if step:
            rises.append(landing["z"] - step["z"])
        if min(rises) <= 0 or max(rises) > 0.18 or not all(map(math.isfinite, grades + rises)):
            raise ValueError("Unsupported grade change")
        routes[name] = {
            "walk": [x, walk, sites.grade(site, x, walk)],
            "toe": [x, toe["front"], toe["z"]],
            "door_plane": [x, depth, landing["z"]],
            "risers": 1 + bool(step),
            "max_rise_m": round(max(rises), 4),
            "max_approach_grade": round(max(grades), 4),
        }
    return routes
