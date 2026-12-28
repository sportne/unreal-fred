"""Conditional R11 draft only. Never consolidate host and projection source IDs."""

from experiment import DEFAULT_RADIUS, neighbor_radius
from shape_study import context, np, require, returns, sh, shape
from split_entry import MIN_PROJECTION


def check_coverage(record, route):
    """Check the whole buffered route against the sampled footprint neighborhood."""
    radius = neighbor_radius(record.get("neighbor_radius_m", DEFAULT_RADIUS))
    area = sh.Polygon(record["plan"]["footprint"]).buffer(radius)
    require(area.covers(route), "approach leaves sampled neighborhood")


def pinned_wall(plan, cue, ref, roads, *, radius=DEFAULT_RADIUS):
    """The pinned wall can be behind a projecting bay on the same street."""
    limit = neighbor_radius(radius) - 0.55
    aerial = ref.get("aerial", {})
    street = cue["street"]
    ring = np.asarray(plan["footprint"])
    i = ref.get("street_edge")
    require(
        ref.get("id") == aerial.get("id") == plan["id"]
        and ref.get("verified")
        and ref.get("type") == "house"
        and ref.get("name", "").partition(" ")[2].replace(" Street", " St") == street
        and ref.get("street") == street
        and aerial.get("identified")
        and aerial.get("confidence") == "high"
        and aerial.get("source")
        and aerial.get("pin_check")
        and len(aerial.get("dates", {})) >= 2
        and type(i) is int
        and 0 <= i < len(ring),
        "missing pinned street wall",
    )
    body = sh.Polygon(ring)
    require(body.is_valid and body.exterior.is_ccw, "invalid footprint orientation")
    start = ring[i]
    vec = ring[(i + 1) % len(ring)] - start
    width = float(np.linalg.norm(vec))
    require(width >= 3, "short street wall")
    normal = np.array([vec[1], -vec[0]]) / width
    side = ("N" if normal[1] > 0 else "S") + ("E" if normal[0] > 0 else "W")
    require(
        side == ref.get("porch_side") == cue.get("porch_side")
        and min(abs(normal)) >= np.sin(np.pi / 8),
        "pinned street direction mismatch",
    )
    mid = start + vec / 2
    options = []
    for key, road in roads.items():
        if road["name"] != street:
            continue
        line = sh.LineString(road["xy"])
        s = line.project(sh.Point(mid))
        delta = np.array(line.interpolate(s).coords[0]) - mid
        tangent = (
            np.array(line.interpolate(s + 1).coords[0])
            - line.interpolate(max(0, s - 1)).coords[0]
        )
        # A road ending opposite the house could otherwise pass the direction test.
        if abs(tangent @ vec) <= 0.93 * width * np.linalg.norm(tangent):
            continue
        distance = np.linalg.norm(delta)
        run = float(distance - road["width"] / 2)
        # Leave space for the buffered route within the sampled neighborhood.
        if 2.9 <= run <= limit and distance < 25 and delta @ normal > 0.93 * distance:
            options.append((distance, key, run, mid + delta * run / distance))
    require(options, "pinned wall misses named road")
    _, key, run, dest = min(options, key=lambda row: row[0])
    access = {
        "mode": "road",
        "road": street,
        "road_id": key,
        "door": mid.tolist(),
        "destination": dest.tolist(),
        "distance": run,
    }
    return access, start, np.column_stack((vec / width, normal)), width


def strip_fit(strip, facade, width, observed):
    """Clip the street-facing portion to this wall. Local y is positive outward."""
    _, back, _, front = strip.bounds
    if abs(back) > 0.1 or not 1.35 <= front <= 3.35:
        return None
    # Demand one continuous contact near the wall, even for a wrap around a bay.
    contact = strip.intersection(sh.LineString([(0, 0.12), (width, 0.12)]))
    if contact.geom_type != "LineString" or contact.length < max(2, width * 0.30):
        return None
    lo, _, hi, _ = contact.bounds
    left, right = max(0.13, lo), min(width - 0.13, hi)
    depth = min(3.0, round(front - 0.10, 2))
    deck = sh.box(left, 0, right, depth)
    shared = deck.intersection(strip).area
    # Exclude strips whose bulk belongs beyond this wall or over another bay.
    if shared < 0.90 * deck.area or shared < 0.73 * strip.area:
        return None
    if deck.intersection(sh.Polygon(facade)).area > 0.001:
        return None
    # Read "right" across the street elevation including any projecting bay.
    x = facade[facade[:, 1] >= -0.10, 0]
    fraction = contact.length / np.ptp(x)
    center = ((lo + hi) / 2 - x.min()) / np.ptp(x)
    if observed == "partial_right" and center <= 0.55:
        return None
    if observed == "full" and fraction < 0.65:
        return None
    note = {
        "mapped_fraction": round(float(fraction), 3),
        "deck_coverage": round(shared / deck.area, 3),
        "outline_used": round(shared / strip.area, 3),
    }
    if (fraction >= 0.8) != (observed == "full"):
        note["span_uncertainty"] = (
            "Visual extent differs from the mapped wall contact."
        )
    if strip.bounds[0] < -0.15 or strip.bounds[2] > width + 0.15:
        note["clipped"] = "Outline continues past wall end. Omit return around bay."
    if 2.8 <= right - left <= 14:
        note.update(span=[left, right], depth=depth)
    else:
        note["porch_reason"] = "unsupported deck width"
    return note


def projection(plan, plans, neighbors, start, frame, width, observed):
    """Only one intact, independent component can be excluded in the trial copy."""
    body = sh.Polygon(plan["footprint"])
    facade = (np.asarray(plan["footprint"]) - start) @ frame
    components = sh.get_parts(neighbors)
    nearby, options = [], []
    for b in plans:
        if b["id"] == plan["id"] or "footprint" not in b:
            continue
        poly = sh.Polygon(b["footprint"])
        if not sh.dwithin(poly, body, 3.5):
            continue
        nearby.append(poly)
        if poly.distance(body) > 0.10 or not any(poly.equals(q) for q in components):
            continue
        strip = sh.Polygon((np.asarray(b["footprint"]) - start) @ frame)
        fit = strip_fit(strip, facade, width, observed)
        if fit:
            options.append((b, poly, strip, fit))
    require(len(options) <= 1, "ambiguous projection")
    if not options:
        return neighbors, {}
    source, poly, strip, note = options[0]
    require(
        all(q is poly or q.intersection(poly).area == 0 for q in nearby)
        and body.intersection(poly).area <= 0.05,
        "overlapping source outlines",
    )
    hits = returns({source["id"]: source})
    hits = hits[sh.contains_xy(poly.buffer(-0.12), hits[:, 0], hits[:, 1])]
    z = hits[:, 2] - plan["ground"]
    low = (z >= MIN_PROJECTION) & (z <= 4.8)
    u = (hits[low, :2] - start) @ frame[:, 0]
    counts = np.histogram(u, bins=np.linspace(strip.bounds[0], strip.bounds[2], 4))[0]
    median = round(float(np.median(z)), 3) if len(z) else None
    upper = round(float(np.percentile(z, 80)), 3) if len(z) else None
    broad = (
        len(z) >= 10 and counts.all() and MIN_PROJECTION <= median <= 4.8 and upper <= 5
    )
    note.update(
        attached=source["id"],
        conditional_clearance="Trial only. Verify separate solid, enclosure and approach before installation.",
        low_by_third=counts.tolist(),
        samples=len(z),
        median_height=median,
        p80_height=upper,
        roof_height="kit estimate, low returns across strip"
        if broad
        else "kit estimate, uncertain returns",
    )
    return neighbors.difference(poly), note


def orient(record, cue, ref):
    """Return a conditional street entry. The caller checks the actual door and stairs."""
    p = record["plan"]
    if p["access"]["mode"] != "yard" or not cue.get("street"):
        return record, {}, cue
    roads, plans = context()
    radius = record.get("neighbor_radius_m", DEFAULT_RADIUS)
    access, start, frame, width = pinned_wall(p, cue, ref, roads, radius=radius)
    i = ref["street_edge"]
    note = {"host": p["id"], "front": i}
    neighbors = shape(record["neighbors"])
    observed = ref.get("porch_span")
    if (
        ref.get("porch")
        and cue.get("porch")
        and ref["aerial"].get("features_confidence") in ("moderate", "high")
        and observed in ("partial_right", "full")
        and cue.get("porch_span") == observed
    ):
        neighbors, match = projection(
            p, plans, neighbors, start, frame, width, observed
        )
        note.update(match)
    route = sh.LineString([access["door"], access["destination"]]).buffer(
        0.55, cap_style="flat"
    )
    check_coverage(record, route)
    require(neighbors.disjoint(route), "street route still obstructed")
    if "attached" in note:
        record = dict(record, neighbors=sh.geometry.mapping(neighbors))
        cue = dict(cue, attached=note["attached"])
        if "span" in note:
            cue.update(porch_depth=note["depth"], silhouette=note["span"])
    else:
        note["porch_reason"] = "no isolated corroborated projection"
    note["porch_allowed"] = "span" in note
    plan = dict(
        p, front=i, suppress=[j for j in p["suppress"] if j != i], access=access
    )
    return dict(record, plan=plan), note, cue
