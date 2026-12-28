"""Geometry and color estimates from detections. All rules apply to every input.

The main building box is a proxy for the visible front. A return, deep shadow,
occlusion, roof overhang or unrectified perspective can bias these estimates.
"""

import colorsys
from dataclasses import dataclass
from itertools import combinations
from statistics import median

import numpy as np


@dataclass(frozen=True)
class Box:
    label: str
    score: float
    box: tuple

    @property
    def w(self):
        return self.box[2] - self.box[0]

    @property
    def h(self):
        return self.box[3] - self.box[1]

    @property
    def x(self):
        return self.box[0] + self.w / 2

    @property
    def y(self):
        return self.box[1] + self.h / 2

    def u(self, item):
        return (item.x - self.box[0]) / self.w

    def v(self, item):
        return (item.y - self.box[1]) / self.h

    def contains(self, item):
        return 0 < self.u(item) < 1 and 0 < self.v(item) < 1


def facade(hits):
    buildings = [b for b in hits if b.label == "building" and b.w >= .32 and b.h >= .32
                 and b.box[0] < .5 < b.box[2]]
    frame = max(buildings, key=lambda b: b.w * b.h * b.score, default=Box("crop", 0, (0, 0, 1, 1)))
    porches = [b for b in hits if b.label == "porch" and frame.contains(b)
               and frame.v(b) > .5 and b.w > .14 * frame.w and .10 < b.h / frame.h < .69]
    return frame, max(porches, key=lambda b: b.w * b.score, default=None)


def choice(scores, margin=.38):
    """Require separation in SigLIP logit units. No fitted probabilities."""
    if not scores:
        return None
    first, second, *_ = sorted(scores, key=scores.get, reverse=True)
    return first if scores[first] - scores[second] >= margin else None


def bays(row, frame, aspect, use):
    groups = []
    for box in sorted(row, key=lambda b: b.x):
        last = groups[-1][-1] if groups else None
        if (last and box.label == last.label and len(groups[-1]) < (2 if box.label == "door" else 3)
                and .65 < box.h / last.h < 1.54 and .55 < box.w / last.w < 1.82
                and box.box[0] - last.box[2] < .23 * min(last.w, box.w)):
            groups[-1].append(box)
        else:
            groups.append([box])
    result = []
    for group in groups:
        first = group[0]
        ratio = first.w * aspect / first.h
        if first.label == "door":
            kind = "double_door" if len(group) == 2 or .71 < ratio < 1.2 else "door"
        elif use == "shop" and frame.v(first) > .54 and (ratio > .88 or first.w > .22 * frame.w):
            kind = "display"
        else:
            kind = ("window", "paired", "triple")[len(group) - 1]
        result.append([kind, round((frame.u(first) + frame.u(group[-1])) / 2, 4)])
    return result


def opening_rows(hits, frame, aspect, roof, use, dormers):
    # Nested window sets sometimes include the entire bay, individual openings
    # and glazing inside doors. Keep the leaf instances and prefer door frames.
    candidates = [b for b in hits if b.label in ("door", "window") and frame.contains(b)
                  and .012 < b.w / frame.w < .70 and .04 < b.h / frame.h < .8]
    openings = []
    for b in sorted(candidates, key=lambda z: (z.label, -z.score)):
        if b.label == "window":
            children = [c for c in candidates if c.label == "window" and b.contains(c)
                        and c.w < .70 * b.w and c.h > .58 * b.h]
            if len(children) > 1 or any(c.contains(b) or b.contains(c) for c in openings):
                continue
            if any(d.contains(b) for d in dormers):
                continue
        elif frame.v(b) < .43 or any(c.contains(b) for c in openings):
            continue
        openings.append(b)
    if not openings:
        return [], None

    # Estimate small perspective tilt from nearby window heads. Cluster by heads,
    # since a door and a window on the same floor can have very different sills.
    windows = [b for b in openings if b.label == "window"]
    slopes = [(b.box[1] - a.box[1]) / (b.x - a.x) for a, b in combinations(windows, 2)
              if abs(b.x - a.x) > .15 * frame.w and abs(b.box[1] - a.box[1]) < .58 * min(a.h, b.h)]
    tilt = median([v for v in slopes if abs(v) < .30] or [0.])

    def head(b):
        return b.box[1] + .16 * b.h - tilt * (b.x - frame.x)

    levels = []
    for b in sorted(openings, key=head, reverse=True):
        if levels and abs(head(b) - median(map(head, levels[-1]))) < .65 * median(c.h for c in levels[-1]):
            levels[-1].append(b)
        else:
            levels.append([b])
    attic = None
    if len(levels) > 1 and roof in ("front_gable", "cross_gable", "gambrel"):
        if median(frame.v(b) for b in levels[-1]) < .27:
            attic = len(levels.pop())
    if len(levels) > 4:
        return [], attic
    return [bays(row, frame, aspect, use) for row in levels], attic


def palette(pixels):
    """Estimate the coarse hue of a representative visible surface in daylight."""
    if len(pixels) < 100:
        return None
    rgb = np.median(pixels, axis=0) / 255.
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    if v < .30:
        return "dark"
    if s < .11:
        return "white" if v > .73 else "gray"
    if h < .043 or h > .94:
        return "red"
    if h < .18:
        if h < .085 and s > .43:
            return "red"
        if s < .26 and v > .72:
            return "cream"
        return "yellow" if h > .102 and s > .38 and v > .68 else "tan"
    if h < .48:
        return "green"
    return "blue" if h < .75 else None


def colors(image, hits, frame):
    sample = image.copy()
    sample.thumbnail((700, 700))
    px = np.asarray(sample).astype(float)
    if np.percentile(np.ptp(px, axis=2), 90) < 15 or np.std(px[:, :, 0] - px[:, :, 2]) < 6:
        return None, None, None
    w, h = sample.size

    def mask(box):
        a, b, c, d = (round(z * n) for z, n in zip(box, (w, h, w, h)))
        out = np.zeros((h, w), dtype=bool)
        out[max(0, b):d, max(0, a):c] = True
        return out

    x, y, r, _ = frame.box
    wall = mask((x + .08 * frame.w, y + .32 * frame.h, r - .08 * frame.w, y + .8 * frame.h))
    trim = np.zeros_like(wall)
    roofs = [b for b in hits if b.label == "roof" and frame.v(b) < .39
             and .4 < b.w / frame.w < 1.2 and b.h > .075 * frame.h and frame.contains(b)]
    for b in hits:
        if b.label in ("window", "door", "column", "shutter", "roof", "awning", "railing"):
            wall &= ~mask(b.box)
        if b.label in ("window", "door") and frame.contains(b):
            l, t, r, d = b.box
            dx, dy = .085 * b.w, .05 * b.h
            trim |= mask((l - dx, t - dy, r + dx, d + dy)) & ~mask((l + dx, t + dy, r - dx, d - dy))
    bright = px[trim]
    if len(bright):
        bright = bright[bright.mean(1) >= np.percentile(bright.mean(1), 60)]
    roof_color = None
    if roofs:
        b = max(roofs, key=lambda b: b.w * b.score)
        roof = mask((b.x - .25 * b.w, b.y - .18 * b.h, b.x + .25 * b.w, b.y + .25 * b.h))
        roof_color = palette(px[roof])
    return palette(px[wall & ~trim]), palette(bright), roof_color


def observe(image, hits, frame, porch, votes):
    def select(key, margin=.38):
        return choice(votes.get(key), margin)

    def items(label, low=0, high=1):
        return [b for b in hits if b.label == label and 0 < frame.u(b) < 1 and low < frame.v(b) < high]

    def presence(key, detections):
        vote = select(key, .68)
        if detections and (vote != "no" or max(b.score for b in detections) >= .40):
            return True
        if not detections and vote == "no":
            return False
        return None

    use, roof = select("use"), select("roof")
    dormers = items("dormer", 0, .38)
    chimneys = items("chimney", -.22, .4)
    dormer_vote = presence("dormers", dormers)
    chimney_vote = presence("chimneys", chimneys)
    rows, attic = opening_rows(hits, frame, image.width / image.height, roof, use,
                               dormers if dormer_vote else [])
    cols = [b for b in items("column", .48) if b.w < .14 * frame.w and b.h > .10 * frame.h]
    span = posts = rail = cover = None
    if porch and (select("porch") != "no" or porch.score > .4 or len(cols) >= 2):
        span = "full" if porch.w >= .70 * frame.w else ("left", "center", "right")[int(3 * frame.u(porch))]
        posts = sum(-.08 < porch.u(b) < 1.08 for b in cols) or None
        rail = presence("rail", items("railing", .5))
        cover = select("cover", .60)
    elif not porch and not cols and select("porch", .68) == "no":
        span = "none"
    color, trim, roof_color = colors(image, hits, frame)
    return {
        "use": use, "floors": len(rows) or None, "rows": rows, "roof": roof,
        "dormers": len(dormers) if dormer_vote is not None else None, "attic": attic,
        "chimneys": sorted(round(frame.u(b), 4) for b in chimneys) if chimney_vote is not None else None,
        "wall": select("wall"), "color": color, "trim": trim, "roof_color": roof_color,
        "shutters": presence("shutters", items("shutter")) if items("window") else None,
        "porch": span, "cover": cover, "posts": posts, "rail": rail, "steps": None,
        "awning": presence("awning", items("awning", .35)),
    }
