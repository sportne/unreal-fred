"""Optional roof details for the final Light comparison.

An observed stack or front peak enables a control. Dimensions and construction
are estimates in the existing street frame. No changes to the footprint, wall
openings or original roof skins. Reopen the record with generator.assemble.
"""

from copy import deepcopy
from itertools import product
from statistics import median

from automatic import generator, roofs
from residential import roof_planes as planes
from storefronts.form import require
from urban import massing, urban_roofs


def _host(record):
    roof = record["roofs"]["house"]
    volumes = [v for v in record["volumes"] if v["id"] == "house"]
    require(
        len(volumes) == 1
        and volumes[0]["box"] == roof["box"]
        and volumes[0]["top"] == roof["eave"],
        "Main roof needs a matching room below",
    )
    shape = roof["shape"].copy()
    require(
        not any(
            k in shape for k in ("wing", "bay", "rear_start", "cupola", "plant_deck")
        ),
        "Preserve the existing roof junction",
    )
    box = roof["box"]
    flush = set(shape.get("flush", []))
    if shape["kind"] == "hip":
        ring = planes.outline(roofs._bounds(box), shape.get("overhang", 0.23), flush)
        groups = [roofs._hip(ring, shape)]
    else:
        require(
            shape["kind"] == "gable" and shape["axis"] == "x",
            "Need a hip or transverse gable",
        )
        _, ring, groups, _, _ = urban_roofs._slopes(box, shape, flush)
    return box, roof["eave"], shape, ring, groups


def _stack(record, cue, site):
    require(cue in ("left", "offset"), "Unknown chimney position")
    box, plate, shape, _, groups = _host(record)
    require(shape["kind"] == "gable", "Need a transverse ridge")
    require(
        all(v["id"] != "chimney" for v in record["volumes"])
        and not {"crown", "flue"}.intersection(record["courses"]),
        "Preserve the existing stack",
    )
    l, a, r, b = box
    peak = plate + shape["rise"]
    y = shape["ridge"] - 0.48
    method = "Estimated near the left end of the ridge"
    x = l + min(0.98, max(0.66, 0.08 * (r - l)))
    if cue == "offset":
        # A compact high patch can suggest a stack, but a single high return
        # is also consistent with a branch. Only use a patch with a visual cue.
        high = [
            (u, v)
            for u, v, h in roofs._samples(site, box)
            if peak + 0.18 < h < peak + 1.7
        ]
        if len(high) >= 3 and all(max(k) - min(k) < 1.8 for k in zip(*high)):
            xs, ys = zip(*high)
            x = max(median(xs), (l + r) / 2 + 0.025 * (r - l))
            y = median(ys)
            method = "Estimated right of center from a compact patch above the ridge"
        else:
            x = l + 0.78 * (r - l)
            method = "Estimated near the right end of the ridge"
    x, y = round(x, 3), round(y, 3)
    require(
        l + 0.48 < x < r - 0.48 and a + 0.5 < y < b - 0.5,
        "Chimney would leave the roof",
    )
    for row in shape.get("dormers", []):
        n = row.get("count", 1)
        half = (n * row.get("width", 0.85) + (n - 1) * row.get("gap", 0.18)) / 2 + 0.21
        require(
            row["side"] == "front" and abs(row["center"] - x) > half + 0.48,
            "Chimney crowds a dormer",
        )
    # Match the residential stack's nine support probes. Keep the base buried
    # in the roof, and above every occupied room. Brick walls use kit UVs.
    start, end = x - 0.30, x + 0.30
    front, back = y - 0.34, y + 0.34
    heights = [
        plate + planes.height(groups, p)
        for p in product((start, x, end), (front, y, back))
    ]
    bottom = round(min(heights) - 0.18, 3)
    top = round(peak + 0.55, 3)
    require(
        bottom > plate and max(heights) + 0.25 < top,
        "Chimney lacks support or clearance",
    )
    shaft = {
        "id": "chimney",
        "box": [start, front, end, back],
        "z": bottom,
        "top": top,
        "finish": "brick",
    }
    massing.check([*record["volumes"], shaft])
    record["volumes"].append(shaft)
    record["courses"]["crown"] = {
        "finish": "stone",
        "solid": True,
        "boxes": [
            [start - 0.055, front - 0.055, top, end + 0.055, back + 0.055, top + 0.12]
        ],
    }
    record["courses"]["flue"] = {
        "finish": "iron",
        "boxes": [
            [
                start + 0.10,
                front + 0.10,
                top + 0.12,
                end - 0.10,
                back - 0.10,
                top + 0.15,
            ]
        ],
    }
    return {"estimate": method, "center_m": [x, y], "top_m": round(top + 0.15, 3)}


def _right_wing(record, box, plate):
    """Require a real projecting room, its flat cap and a main wall behind."""
    l, a, r, _ = box
    matches = []
    for room in record["volumes"]:
        x, y, right, back = room["box"]
        cover = record["roofs"].get(room["id"])
        if (
            back == a
            and y < a - 0.65
            and x + right > l + r
            and 0 <= plate - room["top"] < 0.75
            and cover
            and cover["box"] == room["box"]
            and cover["eave"] == room["top"]
            and cover["shape"]["kind"] == "flat"
            and cover["shape"].get("parapet") == 0
        ):
            matches.append(room)
    require(len(matches) == 1, "Need one supported right-hand projection")
    return matches[0]


def _front_peak(record, cue, site, color):
    """A closed kit pediment runs into the front pitch, hiding its rear face."""
    require(cue in ("right", "center"), "Unknown peak position")
    require(
        "front_peak" not in record["attachments"], "Preserve the existing front peak"
    )
    box, plate, shape, ring, groups = _host(record)
    require(not shape.get("dormers"), "Preserve existing dormers")
    l, a, r, _ = box
    front = ring[0][1]
    peak = plate + shape["rise"]
    if cue == "right":
        require(shape["kind"] == "gable", "Need a transverse main roof")
        room = _right_wing(record, box, plate)
        x, y, right, _ = room["box"]
        start, end = max(x, l) + 0.14, min(right, r) - 0.14
        require(end - start > 2.8, "Not enough overlap for a cross gable")
        face, base = y - 0.04, room["top"] - 0.015
        # Trim high outliers at the host peak. The upper decile of the
        # projection and first metre behind it estimates the cross ridge.
        levels = sorted(
            h
            for u, v, h in site.get("roof_points", [])
            if start < u < end and y <= v < a + 1 and base < h < peak
        )
        height = base + 0.16 * (end - start) + 0.134
        if len(levels) >= 12:
            height = levels[round(0.90 * (len(levels) - 1))] + 0.07
        top = min(peak - 0.19, height)
        support = room["id"]
    else:
        require(
            shape["kind"] == "hip" and "front" not in shape.get("flush", []),
            "Need an exposed hip at the street",
        )
        start, end = l + 0.27 * (r - l), r - 0.27 * (r - l)
        require(end - start > 1.65, "Not enough frontage for the accent")
        face, base = front - 0.04, plate + 0.12
        top = min(peak - 0.20, base + 0.36 * (end - start) + 0.134)
        support = "house"
    # The standard pediment skin is 134 mm above the triangular face.
    rise = round(top - base - 0.134, 3)
    require(rise > 0.12 * (end - start), "Too little rise to join the main roof")
    pitch = next(dy for group in groups for _, _, dy in group if dy > 0)
    back = round(front + (top - plate - planes.SEAT + 0.08) / pitch, 3)
    require(back > front and back < box[3], "Peak extends past the host")
    for v in record["volumes"]:
        if v["id"] == "chimney":
            left, near, right, far = v["box"]
            require(
                right < start - 0.16
                or left > end + 0.16
                or near > back + 0.06
                or far < face - 0.14,
                "Cross gable crowds a chimney",
            )
        if v["id"] == support:
            cuts = massing.expand(
                v.get("walls", {}).get("front", []), record["patterns"]
            )
            require(
                all(cut["top"] < base - 0.25 for cut in cuts.values()),
                "Peak ledge crowds an opening",
            )
    for u in (start - 0.097, (start + end) / 2, end + 0.097):
        require(
            plate + planes.height(groups, (u, back)) > top + 0.03,
            "Peak back would emerge through the roof",
        )
    trim = record["finishes"]["cornice"]
    if color:
        require(color in generator.WALLS, "Unknown pediment finish")
        trim = generator.WALLS[color]
    record["attachments"]["front_peak"] = {
        "kind": "pediment",
        "at": [start, back],
        "width": end - start,
        "depth": back - face,
        "z": base,
        "rise": rise,
        "skin": record["finishes"]["roof"],
        "fascia": trim,
    }
    return {
        "estimate": "Closed pediment let into the main pitch",
        "support": support,
        "top_m": round(top, 3),
        "color": color,
    }


def adjust(record, hints, site):
    """Apply each observed feature independently, retaining any declined cue."""
    result = deepcopy(record)
    require(record["evidence"]["id"] == site["id"], "Survey and description differ")
    for name in ("chimney", "front_peak"):
        cue = hints.get(name)
        if not cue:
            continue
        decisions = result["decisions"].setdefault("accents", {})
        if name in decisions:
            continue
        try:
            details = (
                _stack(result, cue, site)
                if name == "chimney"
                else _front_peak(result, cue, site, hints.get("peak_color"))
            )
        except ValueError as exc:
            decisions[name] = {"cue": cue, "applied": False, "reason": str(exc)}
        else:
            decisions[name] = {"cue": cue, "applied": True, **details}
    return result
