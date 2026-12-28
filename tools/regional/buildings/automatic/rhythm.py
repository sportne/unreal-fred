"""Supplemental façade observations for editable urban records.

Keep the survey, existing door locations and roof fit. Change the wall cuts
themselves, then reassemble each proposed change before accepting it.
"""

from copy import deepcopy

from automatic import generator
from storefronts.form import require


def _center(row):
    return (min(row["at"]) + max(row["at"])) / 2


def _sashes(record, upper):
    main = record["volumes"][0]
    floor = main["top"] / main["levels"]
    require(not upper or main["levels"] == 2, "Need a two-storey front")
    rows = [
        row
        for row in main["walls"].get("front", [])
        if row["use"] == "sash" and (row["z"] > floor) == upper
    ]
    require(rows, "No suitable front sash")
    return sorted(rows, key=_center)


def _shutters(row):
    name = row.get("id", row["use"])
    return [f"shutter_house_{name}_{i}" for i in (0, 1)]


def _bounds(record, row):
    spec = record["patterns"][row["use"]] | row.get("set", {})
    half = spec["width"] / 2 + 0.123  # include the lintel and jamb casings
    l, r = min(row["at"]) - half, max(row["at"]) + half
    for key in _shutters(row):
        board = record["attachments"].get(key)
        if board:
            x = board["at"][0]
            l, r = min(l, x), max(r, x + board["width"])
    top = row["z"] + spec["height"] + (0.21 if spec.get("lintel") else 0.073)
    return l, r, row["z"] - 0.068, top


def _clear(record, site, replaced, bounds, depth=0):
    """Test the entire dressed opening against other fronts, trim and cover."""
    l, r, low, top = bounds
    volumes = record["volumes"]
    main = volumes[0]
    x, y, right, _ = main["box"]
    blocked = generator.plan.obstacles(site, record["decisions"].get("porch_id"))
    spans = generator.plan.exposed(volumes, 0, blocked, "front", 1.25 + depth)
    require(any(a + 0.03 < l and r < b - 0.03 for a, b, _ in spans), "Blocked front")
    returns = record["roofs"]["house"]["shape"].get("returns", 0)
    limit = main["top"] - (0.31 if min(l - x, right - r) < returns else 0)
    require(top < limit, "Too close to the roof return")

    def overlaps(a, b, z, t):
        return a < r and b > l and z < top and t > low

    for row in main["walls"]["front"]:
        if row not in replaced:
            require(not overlaps(*_bounds(record, row)), "Crowds another opening")
    for course in record["courses"].values():
        for a, u, z, b, v, t in course["boxes"]:
            if u <= y and v > y - depth - 0.12:
                require(not overlaps(a, b, z, t), "Crowds a trim or support")
    for item in record["attachments"].values():
        if item["kind"] == "canopy":
            a, plane = item["at"]
            if plane >= y - depth - 0.12 and plane - item["depth"] <= y:
                z = item["z"]
                require(
                    not overlaps(
                        a,
                        a + item["width"],
                        z - 0.07,
                        z + item.get("rise", 0.16) + 0.09,
                    ),
                    "Crowds a canopy",
                )


def _refit(record, site, row, width, stations, board_width=None):
    row["at"] = [round(c, 4) for c in stations]
    row["set"]["width"] = width
    for i, key in enumerate(_shutters(row)):
        shutter = record["attachments"].get(key)
        if shutter:
            if board_width is not None:
                require(board_width >= 0.216, "Too narrow for shutters")
                shutter["width"] = board_width
            half = width / 2 + 0.123
            x = max(row["at"]) + half if i else min(row["at"]) - half - shutter["width"]
            shutter["at"][0] = round(x, 5)
    _clear(record, site, [row], _bounds(record, row))


def _picture(record, site):
    x, _, r, _ = record["volumes"][0]["box"]
    middle = (x + r) / 2
    rows = [
        row
        for row in _sashes(record, False)
        if abs(_center(row) - middle) < (r - x) * 0.1
    ]
    require(len(rows) == 1, "No unambiguous center window")
    row = rows[0]
    width = round(min(2.84, (r - x) * 0.25), 3)
    require(width >= 2.1, "Front too narrow for a picture window")
    record["patterns"]["picture"] = dict(
        record["patterns"]["sash"], kind="glass", panes=3, rows=1
    )
    row["use"] = "picture"
    row["set"].pop("pattern", None)
    _refit(record, site, row, width, [_center(row)])
    return "Opening width and three equal lights"


def _paint(record, site):
    entries = [
        row
        for v in record["volumes"]
        for row in v["walls"].get("front", [])
        if row["use"] == "entry"
    ]
    require(len(entries) == 1 and len(entries[0]["at"]) == 1, "Need one front entry")
    entries[0].setdefault("set", {})["leaf"] = "oxblood"
    return "Oxblood shade for the red door leaf"


def _three(record, site):
    main = record["volumes"][0]
    x, _, r, _ = main["box"]
    rows = _sashes(record, True)
    require(
        len(rows) == 2 and all(len(w["at"]) == 1 for w in rows),
        "Need two upper singles",
    )
    step = (r - x) / 3
    width = round(min(0.92, step * 0.455), 3)
    require(width >= 0.68, "Too narrow for three windows")
    board = round(min(0.40, (step - width) / 2 - 0.176), 4)
    front = main["walls"]["front"]
    for row in rows:
        front.remove(row)
    new = deepcopy(rows[-1])
    new["id"] = "third_upper"
    for old, key in zip(_shutters(rows[-1]), _shutters(new)):
        if old in record["attachments"]:
            record["attachments"][key] = deepcopy(record["attachments"][old])
    # Keep the identities of the two outside openings.
    for i, row in enumerate([rows[0], new, rows[1]]):
        _refit(record, site, row, width, [x + (i + 0.5) * step], board)
        front.append(row)
    return "Even upper spacing, sash and shutter widths"


def _pair(record, site, upper):
    rows = _sashes(record, upper)
    if not upper:
        rows = rows[:1]
        x, _, r, _ = record["volumes"][0]["box"]
        require(_center(rows[0]) < x + 0.35 * (r - x), "No left sash")
    for row in rows:
        require(len(row["at"]) == 1, "Preserve grouped openings")
        c = _center(row)
        # Leave a pier between the two independent sill and lintel returns.
        offset = 0.51 if row["set"].get("lintel") else 0.486
        _refit(record, site, row, 0.77, [c - offset, c + offset])
    return "Sash widths and separation at the existing bay centers"


def _bay(record, site):
    """A shallow stacked room, with its rear contact cut by urban.massing."""
    main = record["volumes"][0]
    x, y, right, _ = main["box"]
    rows = _sashes(record, True)
    require(len(rows) == 4, "Need two inner and two outer upper openings")
    inner = rows[1:3]
    require(
        all(
            len(row["at"]) == 1
            and not any(k in record["attachments"] for k in _shutters(row))
            for row in inner
        ),
        "Preserve grouped or shuttered openings",
    )
    bounds = [_bounds(record, row) for row in inner]
    l = round(bounds[0][0] - 0.16, 4)
    r = round(bounds[1][1] + 0.16, 4)
    require(abs(l + r - x - right) < 0.15 * (right - x), "Off-center upper group")
    base = round(min(b[2] for b in bounds) - 0.235, 4)
    top = round(max(b[3] for b in bounds) + 0.215, 4)
    porch = record["attachments"].get("porch")
    require(
        porch
        and porch["kind"] == "canopy"
        and porch["at"][1] == y
        and porch["at"][0] < l
        and r < porch["at"][0] + porch["width"]
        and porch["depth"] >= 1.2,
        "Need a sheltered span above a deep porch",
    )
    depth = 0.58
    _clear(
        record, site, inner, (l - 0.12, r + 0.12, base - 0.06, top + 0.04), depth + 0.12
    )
    box = [l, round(y - depth, 4), r, y]
    for row in inner:
        main["walls"]["front"].remove(row)
    record["volumes"].append(
        {
            "id": "upper_bay",
            "box": box,
            "z": base,
            "top": top,
            "levels": 1,
            "walls": {"front": inner},
        }
    )
    record["courses"]["bay_floor"] = {
        "finish": record["finishes"]["trim"],
        "boxes": [[l, box[1], base - 0.052, r, y, base]],
    }
    record["roofs"]["upper_bay"] = {
        "box": box,
        "eave": top,
        "shape": {
            "kind": "flat",
            "parapet": 0,
            "flush": ["rear"],
            "cornice": {
                "sides": ["front", "left", "right"],
                "depth": 0.11,
                "height": 0.125,
            },
            "finishes": {"roof": "lead"},
        },
    }
    return "Centered rectangular two-window projection, depth, floor and flat cap"


CONTROLS = {
    "picture": ("center", _picture),
    "door_paint": ("red", _paint),
    "upper_count": (3, _three),
    "upper_pairs": (True, lambda r, s: _pair(r, s, True)),
    "left_pair": (True, lambda r, s: _pair(r, s, False)),
    "upper_bay": (True, _bay),
}


def adjust(record, hints, site):
    """Return a portable copy. A failed adjustment keeps the prior geometry."""
    result = deepcopy(record)
    requested = {k: deepcopy(hints[k]) for k in CONTROLS if k in hints}
    if not requested:
        return result
    applied, declined, estimated = {}, {}, {}
    for key, value in requested.items():
        expected, action = CONTROLS[key]
        try:
            require(
                type(value) is type(expected) and value == expected,
                "Unsupported reading",
            )
            candidate = deepcopy(result)
            estimate = action(candidate, site)
            generator.assemble(site, candidate)
        except ValueError as exc:
            declined[key] = str(exc)
        else:
            result = candidate
            applied[key] = value
            estimated[key] = estimate
    result["evidence"]["rhythm"] = requested
    result["decisions"]["rhythm"] = {
        "applied": applied,
        "declined": declined,
        "estimated": estimated,
    }
    return result
