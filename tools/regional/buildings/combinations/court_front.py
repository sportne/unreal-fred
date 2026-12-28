"""Observed three-bay townhouse fronts on the side of a survey frame.

The approach already picks the entrance wing. Keep its door and threshold.
Only the window grouping and side are cues. Dimensions, profiles and
projections are estimates made with the existing urban opening kit.
"""

from copy import deepcopy

from automatic import generate_entry as entry, generate_plan as plan
from storefronts.form import require
from urban import massing

MIDDLE = ("dark_group", "arched_rail")


def _middle(cfg, rows, style, side, plane, center, width, floor):
    """Fit a divided light behind a projecting surround or a shallow iron guard."""
    sign = 1 if side == "right" else -1
    half = width / 2
    arched = style == "arched_rail"
    bottom = round(floor + (.18 if arched else .53), 3)
    height = round(min(2.76 if arched else 2.31, 2 * floor - .48 - bottom), 3)
    head = bottom + height
    spec = dict(width=width, height=height, panes=4, rows=2)
    if arched:
        spec.update(kind="round", rise=.42, hood=True)
    else:
        spec.update(kind="glass", trim="ink", sash="ink", sill="ink")
    rows.append(dict(use="sash", id="court_middle", at=[center], z=bottom, set=spec))

    def bar(l, r, z, top, depth):
        a, b = sorted((plane - sign * .005, plane + sign * depth))
        return [a, center + l, z, b, center + r, top]

    if arched:
        w = half + .18
        pad = bottom - .075
        cfg["courses"]["court_sill"] = dict(
            finish="cast", boxes=[bar(-w - .07, w + .07, pad - .13, pad, .43)])
        cfg["attachments"]["court_rail"] = dict(
            kind="rail", at=[plane + sign * .35, center - sign * w],
            yaw=sign * 90, width=2 * w, z=pad, finish="ink")
        bars = []
        for x in (-w, w):
            a, b = sorted((plane + sign * .32, plane + sign * .38))
            bars.append([a, center + x - .03, pad, b, center + x + .03, pad + 1.014])
            bars.append(bar(x - .025, x + .025, pad + .948, pad + 1.014, .32))
    else:
        w = half + .17
        bars = [bar(-w, w, bottom - .26, bottom - .067, .23),
                bar(-w, w, head + .072, head + .22, .23),
                bar(-w - .06, w + .06, head + .22, head + .28, .30)]
        for x in (-w, half + .072):
            bars.append(bar(x, x + .098, bottom - .067, head + .072, .18))
    cfg["courses"]["court_trim"] = dict(finish="ink", boxes=bars)


def adjust(site, record, hints):
    side, style = hints.get("court_front"), hints.get("court_middle")
    lower = hints.get("court_lower")
    if not side and not style and not lower:
        return record
    require(side in ("left", "right") and style in (None, *MIDDLE) and lower in (None, "pair"),
            "Specify the observed court elevation and a known middle treatment")
    cfg = deepcopy(record)
    decisions = cfg["decisions"]
    require(side == decisions["entrance_side"] and side in site.get("eligible_sides", ())
            and decisions["roof"] == "flat" and decisions["masonry"]
            and decisions["porch"] == "none", "Need a flat masonry court entrance")
    volumes = cfg["volumes"]
    hosts = [(i, v) for i, v in enumerate(volumes)
             if any(r["use"] == "entry" for r in v["walls"].get(side, []))]
    require(len(hosts) == 1, "Need one entrance wing on the observed elevation")
    index, volume = hosts[0]
    rows = volume["walls"][side]
    require(len(rows) == 1 and len(rows[0]["at"]) == 1 and volume["levels"] == 3,
            "Expected a blank three-storey front apart from one door")
    plane, a, b, _, top = dict(massing.faces(volume))[side]
    span, center, floor = b - a, (a + b) / 2, top / 3
    require(3.95 <= span <= 5.8 and floor >= 3.05, "Court front proportions do not fit")
    require(rows[0]["z"] + cfg["patterns"]["entry"]["height"] < floor - .20,
            "Insufficient headroom over the court entrance")
    visible = plan.exposed(volumes, index, plan.obstacles(site), side, 1.23)
    # The projecting rail sill comes within 7 cm of the end of the wing.
    require(any(l <= a + .025 and r >= b - .025 for l, r, _ in visible),
            "Another structure screens the court front")

    door = rows[0]["at"][0]
    pad = rows[0]["set"]["landing"]
    if pad["depth"] < .58:
        # The walking sweep ends 50 cm out. Leave that station on the pad
        # while keeping the complete stair and nosing inside the 1.2 m run.
        host = entry.Bay(index, side, a, b, plane, door)
        width = cfg["patterns"]["entry"]["width"] + pad["extra"]
        trial = entry._landing(site, host, width, .58, rows[0]["z"])
        require(trial and trial[2] + .028 <= 1.2 and host.clearance >= width / 2 + .05
                and trial[0]["tread"] == pad["tread"], "No clear court landing at this grade")
        pad["depth"] = .58

    pitch = span * .30
    rows.append(dict(use="sash", id="court_top", z=round(2 * floor + .7, 3),
                     at=[round(center + n * pitch, 4) for n in (-1, 0, 1)],
                     set=dict(width=round(min(.99, pitch - .34), 3), height=1.76,
                              pattern="two_over_two", lintel=True)))
    if style or lower:
        # Put the two-light bay on the wider flank of the existing entrance.
        direction = 1 if door < center else -1
        available = max(b - door, door - a)
        width = round(min(2.38, available - .84 - .32), 3)
        require(width >= 1.54, "Insufficient clear width beside the court door")
        bay = round(door + direction * (available + .84 - .32) / 2, 4)
        if lower:
            sash = round(min(.94, (width - .32) / 2), 3)
            stations = [round(bay + n * (width - sash) / 2, 4) for n in (-1, 1)]
            rows.append(dict(use="sash", id="court_lower", at=stations,
                             z=round(rows[0]["z"] + .78, 3),
                             set=dict(width=sash, height=1.62, pattern="two_over_two", lintel=True)))
        if style:
            rows.append(dict(use="sash", id="court_single", at=[door], z=round(floor + .62, 3),
                             set=dict(width=.88, height=1.91, pattern="two_over_two", lintel=True)))
            _middle(cfg, rows, style, side, plane, bay, width, floor)
    decisions.setdefault("combinations", {})["court_front"] = dict(
        cue=side, middle=style, lower=lower, applied=True, volume=volume["id"])
    return cfg
