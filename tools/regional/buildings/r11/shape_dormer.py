"""Fit observed attic openings to the placed R11 roof. All dimensions are estimates."""

from experiment import require
from fit import Fit


def _trio(h, rows, box):
    hip = next((p for p in rows if p["id"] == h.site + "/roof/0/hip"), None)
    require(hip and hip["mesh"] == "r9_hip", "missing street hip")
    left, _, right, depth = box
    mid = (left + right) / 2
    # Derive the actual street pitch and lip from the scaled R9 hip.
    sx, sy, sz = hip["scale"]
    lip = (12 * sx - depth) / 2
    run, rise = 3.8 * sx, 2.45 * sz
    slope = rise / run
    require(0.24 <= slope <= 0.85, "unsupported street pitch")
    front, half, overhang = 0.75, 1.19, 0.09
    base = hip["loc"][2] + slope * (lip + front)
    top = base + 1.14
    # The main hip must swallow the whole rear edge of the cap and both
    # cheeks. Its side planes fall away from the ridge by rise / (4 * sy).
    cap_half = half + overhang
    back = front + 1.60 / slope
    require(
        back + lip < run and rise * (1 - cap_half / (4 * sy)) > top - hip["loc"][2] + 0.06,
        "too little hip above dormer",
    )
    h.deck = base - 0.04
    a, b = mid - half, mid + half
    h.wall(
        "dormer/front",
        (a, front),
        (b, front),
        top,
        [mid - 0.74, mid, mid + 0.74],
        sills=[base + 0.21],
        cornice=False,
        size=(0.56, 0.68),
    )
    h.wall("dormer/right", (b, front), (b, back), top, cornice=False)
    h.wall("dormer/left", (a, back), (a, front), top, cornice=False)
    # Close the underside of the overhang with a continuous fascia.
    y = front - overhang
    h.box(
        "dormer/fascia",
        (mid - cap_half, y, top - 0.09),
        (2 * cap_half, back - y, 0.09 - 0.09 * 0.31 / 2.45),
    )
    h.hip("dormer/hip", mid - cap_half, y, mid + cap_half, back, top, top + 0.31)
    return {
        "status": "added",
        "windows": 3,
        "estimated": "hip cap, setback and sash size",
    }


def _pair(h, rows, box):
    end = h.site + "/roof/0/end/0"
    vent = h.site + "/roof/0/vent/0"
    face = next((p for p in rows if p["id"] == end), None)
    plane = next((p for p in rows if p["id"] == h.site + "/roof/0/plane/0"), None)
    require(
        face and face["mesh"] == "gable" and plane and plane["mesh"] == "roof_slate",
        "missing symmetric street gable",
    )
    left, _, right, depth = box
    require(plane["scale"][0] * 10 >= depth + 0.06, "attic panel needs rake overhang")
    mid = (left + right) / 2
    width, _, rise = face["scale"]
    h.deck = face["loc"][2]
    # Stock triangles follow the two rakes. Their inner halves sit behind
    # the central wall and end 0.90 m off center, clear of both inserts.
    wing = width / 2 - 0.90
    height = rise * wing / width
    require(height > 1.16, "shallow attic")
    top = h.deck + height
    a, b = left + wing / 2, right - wing / 2
    for side, x in (("left", left), ("right", right - wing)):
        h.place("attic/" + side, "gable", (x, 0, h.deck), (wing, 1, height))
    h.wall(
        "attic/front",
        (a, -0.015),
        (b, -0.015),
        top,
        [mid - 0.42, mid + 0.42],
        sills=[h.deck + 0.23],
        cornice=False,
        size=(0.67, min(0.94, height - 0.46)),
    )
    h.place("attic/peak", "gable", (a, -0.015, top), (b - a, 1, rise - height))
    for side, x in (("left", a), ("right", b - 0.045)):
        h.box("attic/trim/" + side, (x, -0.03, h.deck), (0.045, 0.035, height))
    kept = [p for p in rows if p["id"] not in (end, vent)]
    return kept + list(h.items.values()), {
        "status": "added",
        "windows": 2,
        "estimated": "attic sash size, spacing and trim",
    }


def add_dormer(record, result, rows, cue):
    """Keep the draft untouched when the roof cannot take the requested opening."""
    pair = cue.get("attic_pair")
    if not cue.get("dormer") and not pair:
        return rows, {"status": "no cue"}
    try:
        require(not pair or not cue.get("dormer"), "ambiguous attic cues")
        require(pair or cue["dormer"] == 3, "unsupported dormer count")
        plan, mass = record["plan"], result["mass"]
        require(len(mass["boxes"]) == 1 and mass["boxes"][0][1] == 0, "complex street roof")
        roof = mass["roofs"][0]
        kind = "gable" if pair else "hip"
        require(roof["axis"] == "y" and roof["kind"] == kind, "unsupported street roof")
        if any("/dormer/" in p["id"] or "/attic/" in p["id"] for p in rows):
            return rows, {"status": "existing"}
        h = Fit(plan, plan["front"], result["entry"]["finish"], 0, 0, [], None)
        if pair:
            return _pair(h, rows, mass["boxes"][0])
        note = _trio(h, rows, mass["boxes"][0])
        return rows + list(h.items.values()), note
    except ValueError as exc:
        return rows, {"status": "held", "reason": str(exc)}
