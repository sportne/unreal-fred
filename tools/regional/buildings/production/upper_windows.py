"""Continue an existing upper sash row above a shallow, attached front strip."""

from automatic import generate_plan as plan


def infer(site, record):
    """Add estimated cuts to the main wall only. Keep all ground bays and owners."""
    observed = record["evidence"].get("observed", {})
    decisions = record["decisions"]
    if (observed.get("floors") != 2 or observed.get("porch") != "full"
            or decisions.get("porch_id") or decisions.get("upper_sashes")
            or any(c.get("applied") for c in decisions.get("combinations", {}).values())):
        return
    volumes = record["volumes"]
    house = volumes[0]
    if house["id"] != "house" or house.get("levels") != 2:
        return
    # Use the same projection depth as generate_entry.bays. A deeper room
    # needs its own elevation reading before extending the bay rhythm.
    front = house["box"][1]
    strips = [v for v in volumes[1:] if v.get("levels") == 1
              and v["box"][3] == front and 0 < front - v["box"][1] <= 1.25]
    if len(strips) != 1:
        return
    strip, = strips
    roof = record["roofs"].get(strip["id"], {})
    shape = roof.get("shape", {})
    if (shape.get("kind") != "flat" or shape.get("parapet") != 0
            or roof["box"] != strip["box"] or roof["eave"] != strip["top"]):
        return

    wall = house["walls"].get("front", [])
    upper = [r for r in wall if r["z"] >= house["top"] / 2]
    if len(upper) != 1 or upper[0]["use"] != "sash":
        return
    sample, = upper
    spec = sample["set"]
    if spec.get("lintel") or not .75 <= spec["width"] <= 1.05:
        return
    head = sample["z"] + spec["height"]
    sill = round(max(sample["z"], strip["top"] + .20), 3)
    height = round(head - sill, 3)
    if height < max(1.10, spec["width"] * 1.2):
        return
    for part in record.get("attachments", {}).values():
        if part["kind"] == "canopy" and part["z"] + part["rise"] <= sill - .20:
            continue
        if part["kind"] != "board_shutter":
            return
    lower = strip["walls"].get("front", [])
    if not lower or any(r["use"] not in ("sash", "entry") or len(r["at"]) != 1 for r in lower):
        return
    centers = sorted(r["at"][0] for r in lower)
    # Ignore only this roof, which is below the proposed sills. Keep all
    # other blockers, including auxiliary outlines and neighboring owners.
    runs = list(plan.exposed([v for v in volumes if v is not strip], 0,
                             plan.obstacles(site), "front", 1.25))
    margin = spec["width"] / 2 + .20
    if any(b - a < 2 * margin for a, b in zip(centers, centers[1:])):
        return
    for x in centers:
        if not any(a + margin <= x <= b - margin for a, b, _ in runs):
            return
        if any(abs(x - p) < margin + 1.10 for r in wall for p in r["at"]):
            return
        for part in record.get("attachments", {}).values():
            if part["kind"] == "board_shutter":
                left, plane = part["at"]
                if abs(plane - front) < .2 and left < x + margin and left + part["width"] > x - margin:
                    return
        for course in record.get("courses", {}).values():
            for l, y, z, r, back, top in course["boxes"]:
                if (l < x + margin and r > x - margin and y < front + .2
                        and back > front - .2 and z < head + .15 and top > sill - .15):
                    return
    wall.append(dict(use="sash", id="over_strip", at=centers, z=sill,
                     set=dict(spec, height=height)))
    decisions["upper_sashes"] = dict(inferred_from=strip["id"], centers=centers)
