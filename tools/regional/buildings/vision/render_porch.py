"""Pilot 3 porch proportions on a flat, estimated test plot."""

import math
from itertools import pairwise

from render_model import DOORS, PORCH, clamp
from render_roof import gable


def supports(h, left, right, doors):
    """Favor even spans, leave the opening clear, then penalize window overlap."""
    wanted = h.value("posts", max(2, round((right - left) / 2.55) + 1))
    if wanted == 0:
        return []
    length = right - left
    steps = math.ceil(length / .045)
    points = [left + .15 + (length - .30) * j / steps for j in range(steps + 1)]
    clear = [p for p in points if all(abs(p - x) > w / 2 + .16 for x, w in doors)]
    windows = [(x, w) for k, x, w in h.rows[0] if k not in DOORS]
    for n in range(wanted, 0, -1):
        paths = {}
        for i in range(n):
            new = {}
            target = (left + right) / 2 if n == 1 else left + .20 + (length - .4) * i / (n - 1)
            for x in clear:
                choices = [item for prev, item in paths.items() if x - prev >= .72] if i else [(0, [])]
                if choices:
                    cost, path = min(choices)
                    obscures = any(abs(x - u) < w / 2 + .12 for u, w in windows)
                    new[x] = (cost + (x - target) ** 2 + .32 * obscures, path + [x])
            paths = new
        if paths:
            posts = min(paths.values())[1]
            if n < wanted:
                h.changes.append(f"Reduced posts from {wanted} to {n} to keep doors clear.")
            if any(abs(x - u) < w / 2 for u, w in windows for x in posts):
                h.changes.append("Projected post overlaps a lower window or passage.")
            return posts
    h.changes.append("Omitted posts without room outside the door.")
    return []


def handrail(h, tag, a, b, bearing, side=False):
    length = b - a
    if length < .35:
        return

    def piece(key, x, z, run, w, height):
        loc = (bearing + w / 2, a + x) if side else (a + x, bearing - w / 2)
        h.box(f"rail/{tag}/{key}", (*loc, h.deck + z), (run, w, height), yaw=90 if side else 0)

    piece("top", 0, .683, length, .090, .062)
    piece("foot", 0, .09, length, .065, .049)
    n = math.ceil(length / .15)
    for j in range(n):
        piece(str(j), (j + .5) * length / n - .018, .139, .036, .036, .544)


def porch(h, span, doors):
    w = h.w
    run = w - .20 if span == "full" else min(w - .25, max(2.63, min(4.95, w * .43)))
    left = {"left": .12, "right": w - run - .12, "center": (w - run) / 2, "full": .10}[span]
    right = left + run
    # Fit the whole landing to a nearby door, including its stair and rim.
    # Otherwise a separate stoop can intersect the side of the porch or
    # leave a railing between the covered deck and its only entrance.
    for x, size in doors:
        half = size / 2 + .37
        if span != "full" and left - half <= x <= right + half:
            old = left
            left = clamp(clamp(left, x + half - run, x - half), .09, w - run - .09)
            right = left + run
            if abs(left - old) > .005:
                h.changes.append(f"Shifted partial porch {left - old:+.3f} m to clear landing.")
    template = PORCH["spans"]["full" if span == "full" else "one"]
    depth = template["narrow_depth" if span == "full" and w < 6.7 else "depth"]
    cover = h.value("cover", "shed")
    rise = PORCH["roofs"][cover]["rise"]
    bearing = -depth + .15
    posts = supports(h, left, right, doors)
    beam = h.deck + 2.54
    if h.steps:
        h.base("porch/deck", left, -depth, run, depth, h.deck - .114)
    h.box("porch/rim", (left - .012, -depth - .03, h.deck - .114),
          (run + .024, depth + .03, .114), "tread")
    for i, x in enumerate(posts):
        h.place(f"porch/post/{i}", "r9_post", (x, bearing, h.deck),
                (1, 1, (beam - h.deck) / 2.4))
    h.box("porch/header", (left, bearing - .105, beam), (run, .21, .18))
    a, front = left - .09, -depth - .055
    width, length = run + .18, .016 - front
    if cover == "gable":
        gable(h, "porch/roof", (a, front), 0, width, length, beam + .18, rise, lip=.073)
    elif cover == "hip":
        h.place("porch/roof", "r9_hip", (a, front, beam + .18 + .09 * rise / 2.45),
                (width / 12, length / 8, rise / 2.45))
    elif cover == "flat":
        h.box("porch/cover", (a, front, beam + .18), (width, length, .112))
        h.box("porch/edge", (a - .018, front - .034, beam + .272),
              (width + .036, length + .034, .057), "iron")
    else:
        h.place("porch/roof", "r9_porch_roof", (a, front, beam + .22),
                (width, length, rise / .30))
    if h.obs.get("rail"):
        for i, (a, b) in enumerate(pairwise(posts)):
            if not any(a - size / 2 <= u <= b + size / 2 for u, size in doors):
                handrail(h, i, a, b, bearing)
        if len(posts) >= 2:
            for i, x in enumerate((posts[0], posts[-1])):
                handrail(h, f"side{i}", bearing, 0, x, True)
        else:
            h.changes.append("Rail omitted, insufficient supporting posts.")
    h.fitted["porch"] = dict(left=left, right=right, depth=depth, cover=cover, posts=posts)
    return left, right, depth


def frontage(h):
    doors = [(x, w) for kind, x, w in h.rows[0] if kind in DOORS]
    span = h.obs.get("porch")
    left = right = depth = 0
    if span and span != "none":
        left, right, depth = porch(h, span, doors)
    elif h.obs.get("posts") or h.obs.get("cover") or h.obs.get("rail"):
        h.changes.append("Porch details omitted without a porch span.")
    for i, (x, w) in enumerate(doors):
        if not h.steps:
            continue
        width = w + .29
        on_deck = left < x < right
        reach = depth if on_deck else .83
        for j in range(1 if on_deck else 0, h.steps):
            a = -reach - .31 * j
            length = .31 if j else reach
            top = h.deck - j * .155
            h.base(f"steps/{i}/{j}", x - width / 2, a, width, length, top - .046)
            h.box(f"steps/{i}/{j}/nosing", (x - width / 2 - .022, a - .035, top - .046),
                  (width + .044, length + .035, .046), "tread")
    if h.obs.get("awning"):
        if depth:
            h.changes.append("Separate awning omitted above occupied porch.")
        else:
            for i, (kind, x, w) in enumerate(h.rows[0]):
                if kind == "passage" or (not h.shop and kind not in DOORS and kind != "display"):
                    continue
                start = x - w / 2 - .11
                h.place(f"canopy/{i}", "r9_awning", (start, 0, h.deck + 2.82),
                        ((w + .22) / 2.5, 1.22, 1.16), paint={"door": "pine"})
