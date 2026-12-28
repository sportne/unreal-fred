"""Fit sunrooms and stacked galleries to a measured low wing or an existing deck.

Use the regular wall cutter for every opening, including the balcony door. Keep
the street entrance on its original wall, with its original ID, steps and path.
All coordinates here are in the host's street frame, in metres.
"""

from copy import deepcopy
from itertools import pairwise

from automatic import generate_plan as plan
from residential.roof_planes import SEAT
from storefronts.form import require
from urban import streetside


def _spec(record, row):
    return record["patterns"][row["use"]] | row.get("set", {})


def _remove(record, room, row):
    """A newly internal opening takes its own shutters with it."""
    require(_spec(record, row)["kind"] in ("sash", "glass"), "Would bury a door")
    room["walls"]["front"].remove(row)
    for i in range(2):
        record["attachments"].pop(f"shutter_{room['id']}_{row['id']}_{i}", None)


def _level(cover, y):
    # streetside.canopy seats its upper edge 15 mm inside the wall.
    distance = y - cover["at"][1] + cover["depth"]
    return cover["z"] + cover["rise"] * distance / (cover["depth"] + 0.015)


def _lights(record, room, level, style, bays, sill, head, sides=()):
    """Two hung sashes per sunroom bay, or larger divided casements."""
    name = room["id"] + "_lights"
    hung = style == "glazed"
    pattern = dict(depth=0.091, height=round(head - sill, 4), level=level, casing=True)
    require(pattern["height"] >= 0.93, "Low head above the gallery sill")
    if hung:
        pattern.update(kind="sash", pattern="six_over_one")
    else:
        pattern.update(kind="glass", transom=0.32 if not level else 0)
    record["patterns"][name] = pattern

    def group(face, index, a, b):
        span = b - a
        center = (a + b) / 2
        count = max(1, round((span - 0.3) / 0.96)) if hung else 1
        width = min(0.98 if hung else 2.48, (span - 0.42 - 0.19 * (count - 1)) / count)
        require(width > 0.49, "No room for the window casings between supports")
        centers = [round(center + (i - (count - 1) / 2) * (width + 0.19), 5)
                   for i in range(count)]
        settings = {"width": round(width, 5)}
        if not hung:
            settings["panes"] = max(1, round(width / (0.71 if level else 0.95)))
        rows = room["walls"].setdefault(face, [])
        rows.append(dict(use=name, id=f"lights_{index}", z=round(sill, 4),
                         at=centers, set=settings))

    for i, (a, b) in enumerate(pairwise(bays)):
        group("front", i, a, b)
    for side in sides:
        group(side, 0, room["box"][1], room["box"][3])


def _setback(record, hints, entry, config):
    """Lower the existing street strip in place. Never add an unmeasured room."""
    house = record["volumes"][0]
    x, y, r, back = house["box"]
    roof = record["roofs"]["house"]
    line = record["decisions"].get("low_front_m")
    require(len(record["volumes"]) == 1 and line and 1.2 <= line - y <= 3.25
            and back - line >= 3.3 and roof["box"] == house["box"]
            and roof["shape"]["kind"] in ("hip", "gable")
            and not any(k in roof["shape"] for k in ("bay", "dormers", "cross"))
            and not hints.get("open_end") and not hints.get("upper_gallery"),
            "Need a measured low front strip on one two-storey body")
    require(not any(a["kind"] != "board_shutter" for a in record["attachments"].values()),
            "Existing cover on the proposed room")
    # Stop just before the nearest upper side casing if the scan break runs
    # through it. Decline a larger shift instead of discarding side windows.
    floor = house["top"] / 2
    wall = line
    for side in ("left", "right"):
        for row in house["walls"].get(side, []):
            if row["z"] > floor:
                wall = min(wall, min(row["at"]) - _spec(record, row)["width"] / 2 - 0.16)
    require(line - wall <= 0.4 and wall - y >= 1.1, "Side openings rule out the setback")
    upper = dict(id="upper_house", box=[x, wall, r, back], levels=1, top=house["top"],
                 walls={})
    for side, rows in house["walls"].items():
        upper["walls"][side] = [row for row in rows if row["z"] >= floor]
        rows[:] = [row for row in rows if row["z"] < floor]
    for row in list(house["walls"]["front"]):
        if row != entry:
            _remove(record, house, row)
    for part in record["attachments"].values():
        if part["z"] > floor and part["at"][1] == y:
            part["at"][1] = wall
    door = _spec(record, entry)
    center = entry["at"][0]
    half = door["width"] / 2 + 0.12
    a, b = (center + half, r) if center < (x + r) / 2 else (x, center - half)
    require(b - a > 0.55 * (r - x), "Enclosed room needs access at an end")
    depth = wall - y + 0.19
    low = max(2.48, entry["z"] + door["height"] + 0.16)
    require(upper["walls"]["front"], "No upper front window band")
    limit = min(row["z"] for row in upper["walls"]["front"]) - 0.25
    rise = min(limit - low, depth * 0.31)
    require(rise > 0.15, "Shed roof crowds the upper sills")
    cover = record["attachments"]["porch"] = dict(
        kind="canopy", at=[x, wall], width=r - x, z=low, depth=depth, rise=rise,
        skin="ink" if hints.get("porch_roof") == "dark" else "lead",
        fascia=record["finishes"]["trim"])
    top = _level(cover, y)
    house.update(top=top, levels=1)
    upper["z"] = top
    record["volumes"].append(upper)
    roof["box"] = upper["box"].copy()
    n = max(1, round((b - a) / 2.45))
    _lights(record, house, 0, hints["front_room"], [a + (b - a) * i / n for i in range(n + 1)],
            0.67, low - 0.24)
    # Relocate the old cornice. Split the two corner boards with the wall.
    trim = record["courses"].get("trim", {}).get("boxes", [])
    for box in list(trim):
        if box[4] == y and box[5] > top:
            if box[2] < top:
                trim.append([*box[:5], top])
                box[2] = top
            box[1] += wall - y
            box[4] = wall
    config["cheeks"] = [x, y, r, wall]
    return "Low strip inside original footprint. Estimated upper setback %.3f m" % (wall - y)


def _enclose(site, record, config, posts, y, front, z, level, style, flat=None):
    """Seat the infill between the outer posts. Cut away the former exterior."""
    house = record["volumes"][0]
    cover = record["attachments"]["porch"]
    l, r = posts[0] - 0.035, posts[-1] + 0.035
    # Preserve a strip of open deck in front of sunroom glazing. The side
    # lights need a usable return even on shallow porches.
    glazed = style == "glazed" and not level
    gap = min(0.36, y - front - 1.05)
    face = front + gap if glazed and gap >= 0.20 else front - 0.035
    top = flat if flat is not None else _level(cover, face)
    room = dict(id="gallery" if level else "sunroom", box=[l, face, r, y],
                z=z, top=top, levels=1, walls={})
    require(top - z >= 1.96, "Insufficient enclosure height below the shed")
    for row in list(house["walls"]["front"]):
        spec = _spec(record, row)
        half = spec["width"] / 2 + 0.12
        a, b = min(row["at"]) - half, max(row["at"]) + half
        if row["z"] + spec["height"] + 0.12 <= z or row["z"] - 0.07 >= top:
            continue
        if b > l and a < r:
            require(l < a and b < r, "A room return crosses an existing opening")
            _remove(record, house, row)
    blocked = plan.sh.union_all([
        plan.obstacles(site, record["decisions"].get("porch_id")),
        *(plan.sh.box(*v["box"]) for v in record["volumes"][1:]
          if v["z"] < top and v["top"] > z),
    ])
    sides = [s for s, x in (("left", l), ("right", r))
             if not plan.strip(s, x, face, y, 1.2).intersects(blocked)]
    sill = z + (0.69 if glazed else 0.62 if level else 0.54)
    head = min(top - 0.31, z + 2.23) if glazed else top - 0.31
    _lights(record, room, level, style, posts, sill, head, sides)
    record["volumes"].append(room)
    if flat is None:
        config["cheeks"] = room["box"].copy()
    return face


def _guards(record, group, line, face):
    """Return existing high-deck guards to the wall, leaving the approach open."""
    parts = record["attachments"]
    for key, rail in list(parts.items()):
        x, y = rail["at"]
        if rail["kind"] != "rail" or abs(y - line) >= 0.01 or not group[0] <= x < group[-1]:
            continue
        if face - line < 0.20:
            del parts[key]
            continue
        # Fit the return only where a front run actually ends at a post.
        for i, (end, post) in enumerate(((x - 0.06, group[0]),
                                        (x + rail["width"] + 0.06, group[-1]))):
            if abs(end - post) < 0.001:
                parts[f"sunroom_return_{i}"] = dict(
                    rail, yaw=90, at=[post, line + 0.06], width=face - line - 0.06)


def _gallery(record, hints, config, beam, posts, y, front, aligned_entry=None):
    house = record["volumes"][0]
    l, _, _, r, _, _ = beam
    x, _, right, _ = house["box"]
    floor = house["top"] / 2
    deck = floor - 0.012
    require(deck - beam[2] >= 0.23, "Insufficient floor depth over the lower posts")
    beam[5] = deck - 0.145
    cover = record["attachments"]["porch"]
    shape = record["roofs"]["house"]["shape"]
    steep = hints.get("porch_pitch") == "steep"
    high = house["top"] - 0.145
    rise = cover["depth"] * (0.49 if steep else 0.19)
    if steep and shape["kind"] == "gable" and shape.get("axis") == "x":
        # Continue the metal skin at its change of slope. A horizontal eave
        # between the two planes would interrupt the shed.
        require(abs(l - x) < 0.1 and abs(right - r) < 0.1 and not shape.get("bay"),
                "Steep gallery roof needs the whole transverse eave")
        shape["flush"] = sorted(set(shape.get("flush", [])) | {"front"})
        high = house["top"] + SEAT - 0.085 + rise * 0.015 / (cover["depth"] + 0.015)
    if shape.get("returns"):
        length = min(shape["returns"], l - x - 0.065, right - r - 0.065)
        if length >= 0.12:
            shape["returns"] = length
        else:
            del shape["returns"]
    if hints.get("porch_roof") == "metal":
        cover["skin"] = "zinc"
    cover.update(z=high - rise, rise=rise)
    face = record["courses"]["deck"]["boxes"][0][1]
    config["deck"] = [l, face, r, y, beam[5], deck]
    if hints["upper_gallery"] == "enclosed":
        require(not hints.get("upper_entry"), "An external door needs an open gallery")
        return
    require(_level(cover, front) - deck >= 2.16, "Low head over the upper rail")
    config["frame"] = dict(posts=posts, front=front)
    choice = hints.get("upper_entry")
    candidates = sorted((row for row in house["walls"]["front"] if row["z"] > floor),
                        key=lambda row: min(row["at"]))
    if choice is None and aligned_entry is not None and len(candidates) == len(posts) - 1:
        ends = (("left", candidates[0]), ("right", candidates[-1]))
        matches = [side for side, row in ends if row["at"] == aligned_entry["at"]]
        require(len(matches) == 1, "No single end sash above the entrance")
        choice = matches[0]
        record["evidence"].setdefault("estimates", {})["upper_entry"] = choice
    require(choice in ("left", "right") and candidates, "No supported upper door location")
    row = candidates[0 if choice == "left" else -1]
    c = row["at"][0]
    require(len(row["at"]) == 1 and posts[0] + 0.73 < c < posts[-1] - 0.73
            and min(abs(p - c) for p in posts) > 0.62, "Upper door misses clear deck bay")
    _remove(record, house, row)
    record["patterns"]["balcony_entry"] = dict(kind="door", level=1, width=0.96, height=2.15,
                                               depth=0.145, casing=True, lights=[2, 3])
    house["walls"]["front"].append(dict(use="balcony_entry", at=[c], z=floor))


def _fit(site, record, hints):
    house = record["volumes"][0]
    upper, lower = hints.get("upper_gallery"), hints.get("front_room")
    require(house["id"] == "house", "Need a principal street wall")
    if upper or "porch" not in record["attachments"]:
        require(house["levels"] == 2, "Need a two-storey street wall")
    require((upper or lower) and upper in (None, "open", "enclosed")
            and lower in (None, "glazed", "enclosed")
            and not hints.get("gallery_side"), "Unsupported enclosure or partial gallery")
    front = house["walls"].get("front", [])
    entries = [row for row in front if row["use"] == "entry"]
    require(len(entries) == 1 and len(entries[0]["at"]) == 1,
            "Need one unambiguous street entrance")
    entry = entries[0]
    config = record["porch_combination"] = {}
    cover = record["attachments"].get("porch")
    if not cover and lower:
        return _setback(record, hints, entry, config)
    courses = record["courses"]
    require(cover and cover["kind"] == "canopy" and cover["at"][1] == house["box"][1]
            and all(courses.get(k, {}).get("boxes") for k in ("beam", "posts", "deck")),
            "No existing supported front deck")
    beam, = courses["beam"]["boxes"]
    y = cover["at"][1]
    line = (beam[1] + beam[4]) / 2
    posts = sorted((a + b) / 2 for a, _, _, b, _, _ in courses["posts"]["boxes"])
    spans = [b - a for a, b in pairwise(posts)]
    # A full open gallery can span wider bays when every observed bay has
    # a supporting post at each side. Allow for the inset of the end posts.
    regular = (upper == "open" and not lower and record["decisions"]["porch"] == "full"
               and record["roofs"]["house"]["shape"]["kind"] == "flat"
               and len(spans) >= 2 and record["evidence"]["observed"].get("bays") == len(spans)
               and max(spans) - min(spans) <= 0.20)
    require(y - line >= 1.05 and len(posts) >= 3 and max(spans) < (4.0 if regular else 3.2),
            "Insufficient depth or post support")
    require(all(a < line < b and abs(top - beam[2]) < 1e-6
                for _, a, _, _, b, top in courses["posts"]["boxes"])
            and all(a < line and b == y and abs(z - entry["z"] + 0.012) < 1e-6
                    for _, a, _, _, b, z in courses["deck"]["boxes"]),
            "The existing posts, beam and deck do not align")
    if upper:
        _gallery(record, hints, config, beam, posts, y, line, entry if regular else None)
        if upper == "enclosed":
            _enclose(site, record, config, posts, y, line, config["deck"][-1], 1, upper)
    if lower:
        if not upper:
            beam[5] = _level(cover, beam[4]) + 0.004
        side, c = hints.get("open_end"), entry["at"][0]
        require(side in ("left", "right"), "Need the open end of the lower porch")
        a, b = posts[:2] if side == "left" else posts[-2:]
        door = _spec(record, entry)
        half = (door["width"] + door["landing"]["extra"]) / 2
        require(a < c < b and (c + half + 0.15 < b if side == "left" else c - half - 0.15 > a),
                "Enclosure would obstruct the landing")
        group = posts[1:] if side == "left" else posts[:-1]
        face = _enclose(site, record, config, group, y, line, entry["z"] - 0.012, 0, lower,
                        config["deck"][-2] if upper else None)
        _guards(record, group, line, face)
    if upper == "open":
        return "Estimated gallery height, rails and pitch. Upper door replaces an end sash"
    return "Estimated enclosure, window divisions and pitch on the existing porch framing"


def adjust(site, record, hints):
    """Apply a compatible stack atomically. A decline leaves the old geometry intact."""
    from combinations import engine
    candidate = deepcopy(record)
    keys = [k for k in ("front_room", "upper_gallery") if hints.get(k) is not None]
    if not keys or "hold" in record or "porch_combination" in record:
        return candidate
    require(site["id"] == record["evidence"]["id"], "Survey and description differ")
    try:
        reason = _fit(site, candidate, hints)
        candidate["decisions"].setdefault("combinations", {}).update(
            {k: dict(cue=hints[k], applied=True, reason=reason) for k in keys})
        engine.assemble(site, candidate)
    except ValueError as exc:
        candidate = deepcopy(record)
        candidate["decisions"].setdefault("combinations", {}).update(
            {k: dict(cue=hints[k], applied=False, reason=str(exc)) for k in keys})
    return candidate


def add(f, cfg):
    """Close pitched returns and frame the open gallery above its supporting beam."""
    config = cfg.get("porch_combination")
    if not config:
        return
    cover = cfg["attachments"]["porch"]
    trim = f.mat["trim"]
    if "cheeks" in config:
        l, face, r, back = config["cheeks"]
        for side, a, yaw, mesh in (("left", (l, back), -90, "sf_fall"),
                                   ("right", (r, face), 90, "sf_rise")):
            f.panel("porch/return/" + side, a, yaw, 0, back - face, _level(cover, face),
                    _level(cover, back), f.mat[side], mesh)
    if "deck" not in config:
        return
    l, face, r, back, bottom, floor = config["deck"]
    f.bar("porch/floor", trim, l, r, face, back, bottom, floor, solid=True)
    if "frame" not in config:
        return
    frame = config["frame"]
    front, posts = frame["front"], frame["posts"]
    top = _level(cover, front)
    run = streetside.Run(f, "porch/upper", (0, 0), 0)
    run.piece("beam", trim, l, r, front - 0.08, front + 0.08, top - 0.17, top + 0.024)
    for i, center in enumerate(posts):
        run.piece(f"post/{i}", trim, center - 0.06, center + 0.06, front - 0.06,
                  front + 0.06, floor, top - 0.17, True)
    for i, (a, b) in enumerate(pairwise(posts)):
        streetside.rail(run, f"rail/{i}", a + 0.06, b - 0.06, front, floor, trim)
    for i, x in enumerate((posts[0], posts[-1])):
        end = streetside.Run(f, f"porch/end/{i}", (x, front), 90)
        streetside.rail(end, "rail", 0.06, back - front - 0.08, 0, floor, trim)
        end.piece("post", trim, back - front - 0.08, back - front, -0.05, 0.05,
                  floor, floor + 1.064, True)
