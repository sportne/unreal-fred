"""Test a street entrance in an isolated draft. No permission to remove an installed mass."""

from shape_study import HERE, context, load, np, require, returns, sh, shape

# Approximate low roof above local grade. Allow for slope and ground sampling
# around a nominal 2.6 m porch. The kit checks actual stair and door clearance.
MIN_PROJECTION = 2.4


def street_face(plan, cue, roads, ref=None):
    """Match the pinned oblique direction to a wall and the named road edge."""
    if ref is None:
        ref = load(HERE / "fresh_evidence.json").get(plan["id"], {})
    aerial = ref.get("aerial", {})
    street = cue["street"]
    require(
        ref.get("id") == plan["id"]
        and ref.get("verified")
        and ref.get("type") == "house"
        and ref["name"].partition(" ")[2].replace(" Street", " St") == street
        and aerial.get("identified")
        and aerial.get("confidence") == "high"
        and aerial.get("source")
        and aerial.get("pin_check")
        and len(aerial.get("dates", {})) >= 2,
        "street entrance lacks corroboration",
    )
    ring = np.asarray(plan["footprint"])
    require(sh.Polygon(ring).exterior.is_ccw, "invalid footprint orientation")
    options = []
    for i, start in enumerate(ring):
        vec = ring[(i + 1) % len(ring)] - start
        width = np.linalg.norm(vec)
        if width < 3:
            continue
        normal = np.array([vec[1], -vec[0]]) / width
        side = ("N" if normal[1] > 0 else "S") + ("E" if normal[0] > 0 else "W")
        if side != cue.get("porch_side") or min(abs(normal)) < np.sin(np.pi / 8):
            continue
        mid = start + vec / 2
        for key, road in roads.items():
            if road["name"] != street:
                continue
            line = sh.LineString(road["xy"])
            delta = (
                np.array(line.interpolate(line.project(sh.Point(mid))).coords[0]) - mid
            )
            d = np.linalg.norm(delta)
            run = float(d - road["width"] / 2)
            # sample_sites stores neighbors only up to 12 m from the house.
            if 2.9 <= run <= 11.45 and d < 25 and delta @ normal > 0.93 * d:
                options.append((d, i, key, mid, mid + delta * run / d, width, normal))
    require(len({row[1] for row in options}) == 1, "missing or ambiguous street face")
    return min(options, key=lambda row: row[0])


def mapped_porch(plan, plans, neighbors, mid, width, normal, span):
    """Identify one isolated component blocking the entry, never carve up a merged solid."""
    along = np.array([-normal[1], normal[0]])
    body = sh.Polygon(plan["footprint"])
    candidates = []
    nearby = []
    for b in plans:
        if b["id"] == plan["id"] or "footprint" not in b:
            continue
        poly = sh.Polygon(b["footprint"])
        if not sh.dwithin(poly, body, 3.5):
            continue
        nearby.append(poly)
        coords = np.asarray(b["footprint"]) - mid
        u, v = coords @ along, coords @ normal
        lo, hi = v.min(), v.max()
        ratio = np.ptp(u) / width
        full = 0.80 <= ratio <= 1.10 and abs(u.mean()) <= 0.15 * width
        partial = 0.50 <= ratio < 0.80 and 0.10 * width <= u.mean() <= 0.25 * width
        if (
            ((span == "full" and full) or (span == "partial_right" and partial))
            and abs(lo) <= 0.15
            and 1.35 <= hi <= 3.35
            and poly.distance(body) <= 0.10
            and poly.area >= 0.86 * np.ptp(u) * (hi - lo)
            and poly.covers(sh.Point(mid + normal * 0.75).buffer(0.55))
            and any(poly.equals(q) for q in sh.get_parts(neighbors))
        ):
            candidates.append((b, poly, u, full))
    require(len(candidates) == 1, "missing or ambiguous porch outline")
    b, poly, u, full = candidates[0]
    require(
        all(q is poly or poly.intersection(q).area == 0 for q in nearby),
        "overlapping source outlines",
    )
    hits = returns({b["id"]: b})
    hits = hits[sh.contains_xy(poly.buffer(-0.12), hits[:, 0], hits[:, 1])]
    z = hits[:, 2] - plan["ground"]
    # Mixed heights can corroborate a lower projection without establishing its roof.
    low = (z >= MIN_PROJECTION) & (z <= 4.8)
    across = (hits[low, :2] - mid) @ along
    counts = np.histogram(across, bins=np.linspace(u.min(), u.max(), 4))[0]
    require(low.sum() >= max(6, len(z) / 3) and counts.all(), "no broad low projection")
    return b["id"], poly, full, z, counts.tolist()


def orient(record, cue, ref=None):
    """Return a trial copy plus an audit. The caller must separately gate porch fitting."""
    p = record["plan"]
    if p["access"]["mode"] != "yard" or not cue.get("street"):
        return record, {}, cue
    roads, plans = context()
    _, i, key, mid, dest, width, normal = street_face(p, cue, roads, ref)
    if i == p["front"]:
        return record, {}, cue
    run = float(np.linalg.norm(dest - mid))
    route = sh.LineString([mid, dest]).buffer(0.55, cap_style="flat")
    neighbors = shape(record["neighbors"])
    note = {"front": i}
    if neighbors.intersects(route):
        require(cue.get("porch_span"), "obstructed entry without porch evidence")
        source, poly, full, z, counts = mapped_porch(
            p, plans, neighbors, mid, width, normal, cue["porch_span"]
        )
        neighbors = neighbors.difference(poly)
        require(neighbors.disjoint(route), "street route still obstructed")
        depth = round(float(poly.area / width) - 0.10, 2)
        median, upper = float(np.median(z)), float(np.percentile(z, 80))
        note.update(
            attached=source,
            host=p["id"],
            conditional_clearance=(
                "Draft only. Resolve the separate solid and recheck access before installation."
            ),
            low_by_third=counts,
            median_height=round(median, 3),
            p80_height=round(upper, 3),
            samples=len(z),
        )
        # A partial projection cannot supply a full deck depth.
        if not full:
            note["porch_reason"] = "partial porch outline"
        elif len(z) < 10 or not MIN_PROJECTION <= median <= 4.8 or upper > 5:
            note["porch_reason"] = "porch height unsupported"
        elif run < depth + 2.9:
            note["porch_reason"] = "no street approach for porch"
        else:
            note["depth"] = depth
            cue = dict(cue, porch_depth=depth)
        note["porch_allowed"] = "porch_reason" not in note
        cue = dict(cue, attached=source)
        record = dict(record, neighbors=sh.geometry.mapping(neighbors))
    access = {
        "mode": "road",
        "road": cue["street"],
        "road_id": key,
        "door": mid.tolist(),
        "destination": dest.tolist(),
        "distance": run,
    }
    plan = dict(
        p, front=i, suppress=[j for j in p["suppress"] if j != i], access=access
    )
    return dict(record, plan=plan), note, cue
