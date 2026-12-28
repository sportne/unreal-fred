"""Fit a low linked porch around one projecting two-storey street room.

Use the straight section for the original bay solver, then fit the entire
mapped L or U against the *built* walls. Only the original survey and the
complete, checked description go to ownership, assembly and street export.
"""

from itertools import pairwise

from automatic import generate_entry as entry, generate_plan as plan, revisit
from storefronts.form import require
from urban.urban_sites import grade

sh = plan.sh
BLOCKED = "Observed cover is blocked by a separate mapped structure"


def _project(site, cues, hints):
    require(cues.get("porch") == "full" and cues.get("floors") == 2
            and not any(hints.get(k) for k in ("front_wing", "front_room", "upper_gallery",
                                              "projection", "garage")),
            "Need an observed full open porch on a two-storey front")
    parts = [p for p in site["neighbors"] + site["auxiliary"]
             if p.get("linked") and min(y for _, y in p["footprint"]) < -0.25]
    require(len(parts) == 1, "Need one linked front strip")
    part, = parts
    require(part.get("has_owner") and part.get("addressed") is False
            and part.get("inventory_parent") == site["id"] and part["id"] != site["id"]
            and 2.3 <= (part.get("eave") or 0) < min(4.2, site["eave"] - 1.25),
            "Separate address, uncertain ownership or tall front part")
    shape = sh.Polygon(part["footprint"])
    l, front, r, back = shape.bounds
    width = site["width"]
    require(shape.is_valid and -2.6 < front < -1.15 and 0.48 < back < 1.8
            and -1.8 < l < 0.3 and width - 0.3 < r < width + 1.8
            and front > site["walk"][1] + 0.3
            and shape.distance(sh.Polygon(site["envelope"])) < 0.04,
            "Need a broad attached strip and short returns clear of the walk")
    # Give the bay and entry solvers only the run against the leading wall.
    # Never change the stored source ring or any other obstacle.
    run = sh.box(max(0, l), front, min(width, r), 0)
    require(run.intersection(shape).area > 0.89 * run.area, "Incomplete street run")
    probe = dict(site)
    for group in ("neighbors", "auxiliary"):
        probe[group] = [dict(p, footprint=list(run.exterior.coords)[:-1]) if p is part else p
                        for p in site[group]]
    model = revisit.describe(probe, cues, hints)
    require(not model.get("hold"), model.get("hold", "No fit for the street run"))
    d = model["decisions"]
    require(d.get("porch_id") == part["id"] and d["porch"] == "full"
            and d["entrance_side"] == "front" and d["paths"] == ["walk"]
            and not any(a["kind"] == "rail" for a in model["record"]["attachments"].values()),
            "Need one clear entrance and an unguarded low deck")
    return model, part, shape


def _landing(site, room, design, record, depth):
    """Refit the stair at the measured projection and reconnect its path."""
    door, = design["doors"]
    pad, = design["landings"]
    x, y, z = door["loc"]
    require(y == 0 and door["side"] == "front", "Entrance is off the leading wall")
    row, = [r for r in room["walls"].get("front", []) if r["use"] == "entry"]
    half = pad["extent"] / 2
    bay = entry.Bay(0, "front", x - half, x + half, y, x)
    result = entry._landing(site, bay, pad["extent"], depth, z)
    require(result, "No supported stair at the mapped projection")
    new, landing, _ = result
    toe = landing["toe"][1]
    require(landing["steps"] <= 3 and toe > site["walk"][1] + 0.1,
            "New stair needs guards or crowds the walk")
    row["set"]["landing"] = new
    path, = record["surround"]["paving"]
    path[3] = toe + 0.04
    return x - half, x + half, toe


def _supports(record, design, limits, stair, face, low, pitch):
    """Move the two end posts to carry the widened beam, clear of the casings."""
    courses = record["courses"]
    a, b = limits
    u, v, _ = stair
    deck = courses["deck"]["boxes"][0][5]
    posts = [(box[0] + box[3]) / 2 for box in courses["posts"]["boxes"]]
    clear = [(w["loc"][0] - w["width"] / 2 - 0.19, w["loc"][0] + w["width"] / 2 + 0.19)
             for w in design["windows"] if w["side"] == "front" and w["loc"][2] < 2]
    posts[0], posts[-1] = a + 0.16, b - 0.16
    for left, right in clear:
        if left < posts[0] < right:
            posts[0] = right
        if left < posts[-1] < right:
            posts[-1] = left
    require(posts[0] - a < 0.65 and b - posts[-1] < 0.65
            and all(0.9 < q - p < 3.6 for p, q in pairwise(posts))
            and all((x < u - 0.1 or x > v + 0.1)
                    and not any(l < x < r for l, r in clear) for x in posts),
            "Porch support would crowd an opening or leave a long span")
    y, seat = face + 0.16, low - 0.14
    require(seat - deck >= 2.18, "Low porch beam")
    courses["beam"]["boxes"] = [[a, y - 0.08, seat, b, y + 0.08, low + pitch * 0.36]]
    courses["posts"]["boxes"] = [
        [x - 0.06, y - 0.06, deck, x + 0.06, y + 0.06, seat] for x in posts]
    courses["collars"]["boxes"] = [
        [x - 0.084, y - 0.084, z, x + 0.084, y + 0.084, top]
        for x in posts for z, top in ((deck, deck + 0.155), (seat - 0.089, seat))]


def recover(site, cues, hints):
    model, part, shape = _project(site, cues, hints)
    record, design = model["record"], model["design"]
    rooms = record["volumes"]
    house = rooms[0]
    j, back, k, _ = house["box"]
    leading = [v for v in rooms if v["box"][1] < back]
    require(len(leading) == 1 and leading[0]["box"][1] == 0
            and leading[0]["box"][3] == back and leading[0]["levels"] == house["levels"] == 2
            and abs(back - shape.bounds[3]) < 0.15,
            "Need one projecting room ending at the back of the return")
    room, = leading
    x, _, end, _ = room["box"]
    l, front, r, _ = shape.bounds
    # A few centimetres of skew at the back of a return need no projecting lip.
    l, r = max(l, j), min(r, k)
    require(max(x - l, r - end) > 0.35 and min(x - l, r - end) > -0.35,
            "No short return along the leading room")
    roof = sh.box(l, front, r, back) - sh.box(*room["box"])
    iou = roof.intersection(shape).area / roof.union(shape).area
    require(iou >= 0.90, "Stepped canopy differs from the occupied outline")
    # A wide front can conceal a poor match at either end. Check each
    # return separately, including the short one on a two-sided porch.
    for start, stop in ((l, x), (end, r)):
        if stop > start:
            arm = sh.box(start, 0, stop, back)
            require(arm.intersection(shape).area >= 0.8 * arm.area,
                    "No mapped support for the full return")
    porch = record["attachments"].pop("porch")
    low, pitch = porch["z"], porch["rise"] / porch["depth"]
    high = low + (back - front) * pitch + 0.12
    require(all(w["top"] + 0.14 < low or w["z"] > high + 0.16
                for w in design["doors"] + design["windows"]),
            "Canopy would crowd an opening")
    record["wing_canopy"] = dict(
        outline=sh.get_coordinates(sh.orient_polygons(roof))[:-1].tolist(),
        z=low, front=front, pitch=pitch, trim=porch["fascia"],
        skin={"dark": "ink", "metal": "zinc"}.get(hints.get("porch_roof"), porch["skin"]))

    a, face, b = l + 0.09, front + 0.09, r - 0.09
    stair = _landing(site, room, design, record, -face)
    u, v, toe = stair
    blocked = plan.obstacles(site, part["id"])
    require(a < u < v < b and not blocked.intersects(roof)
            and not blocked.intersects(sh.box(u - 0.03, site["walk"][1], v + 0.03, 0)),
            "Porch or approach enters another outline")
    base, deck = room["z"], record["decisions"]["entry_shift_m"] - 0.012
    boxes = [[a, face, base, u, 0, deck], [v, face, base, b, 0, deck]]
    for start, stop in ((a, x), (end, b)):
        if stop > start:
            require(stop - start > 0.16, "Sliver at end of porch")
            boxes.append([start, 0, base, stop, back, deck])
    record["courses"]["deck"]["boxes"] = boxes
    _supports(record, design, (a, b), stair, face, low, pitch)
    occupied = sh.union_all([sh.box(p, y, q, t) for p, y, _, q, t, _ in boxes]
                            + [sh.box(u, toe, v, 0)])
    coverage = occupied.intersection(shape).area / shape.area
    require(coverage >= 0.85, "Deck and steps miss too much of the linked strip")
    # Include interior grade stations. Bilinear interpolation on each
    # survey cell puts its extrema at the clipped corners.
    for p, y, _, q, t, _ in boxes + [[u, face, base, v, 0, deck]]:
        xs = [p, q, *(s for s in site["stations"] if p < s < q)]
        ys = [y, t, *(s[0] for s in site["grade_mm"] if y < s[0] < t)]
        levels = [grade(site, px, py) for px in xs for py in ys]
        require(base < min(levels) and max(levels) < deck - 0.015 and deck - min(levels) < 0.43,
                "Return deck misses grade or requires a guard")
    record["decisions"].setdefault("combinations", {})["front_wing"] = dict(
        applied=True, cue="short_porch_returns", linked_eave_m=part["eave"],
        outline_iou=round(iou, 4), deck_and_stair_coverage=round(coverage, 4),
        estimate="Low linked porch around the projecting front room")
    return record
