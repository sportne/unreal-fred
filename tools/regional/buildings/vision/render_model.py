"""One synthetic studio host. Coordinates are estimates in metres, +Y inward.

Only width and the current observation enter the builder. No site ID, method,
neighbor, alternate reading or source image is available to the fitting rules.
"""

import json
import math
import sys
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r11"))
from fit import Fit

from render_roof import roof

PORCH = json.loads((HERE.parent / "manhattan3/porch_shapes.json").read_bytes())
DOORS = {"door", "double_door"}
WINDOWS = {"window": 1, "paired": 2, "triple": 3}
# Desired overall width and minimum before uniformly compressing a crowded row.
WIDTH = {
    "door": (1.0, .86), "double_door": (1.8, 1.46), "window": (1.06, .69),
    "paired": (1.95, 1.48), "triple": (2.75, 2.05), "display": (2.8, 1.35),
    "passage": (1.82, 1.16),
}


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def positions(row, width):
    """Interpolate only the unknown centres, keeping the given left-right order."""
    x = [float(p) * width if p is not None else None for _, p in row]
    for i, j in pairwise([-1, *(k for k, u in enumerate(x) if u is not None), len(row)]):
        if i + 1 == j:
            continue
        start, end = (0 if i < 0 else x[i]), (width if j == len(row) else x[j])
        a, b = i + .5 * (i < 0), j - .5 * (j == len(row))
        for k in range(i + 1, j):
            x[k] = start + (end - start) * (k - a) / (b - a)
    return list(zip((kind for kind, _ in row), x))


def add_door(bays, width, changes):
    """Use the widest clear interval first. Only replace a bay as a last resort."""
    for slot in (0, 1):
        left = [.22] + [x + WIDTH[k][slot] / 2 + .29 for k, x in bays]
        right = [x - WIDTH[k][slot] / 2 - .29 for k, x in bays] + [width - .22]
        gap, i = max((b - a, i) for i, (a, b) in enumerate(zip(left, right)))
        if gap >= WIDTH["door"][slot]:
            bays.insert(i, ("door", (left[i] + right[i]) / 2))
            changes.append("No main door identified. Added one in widest clear gap.")
            return
    # A small displacement can clear a gap without losing a documented insert.
    budget = sum(WIDTH[k][1] + .29 for k, _ in bays) + .86 + .44
    if budget <= width:
        edges = [0, *(x for _, x in bays), width]
        _, i = max(((b - a) / (1 if 0 in (a, width - b) else 2), i)
                   for i, (a, b) in enumerate(pairwise(edges)))
        bays.insert(i, ("door", (edges[i] + edges[i + 1]) / 2))
        changes.append("No main door identified. Redistributed bays to add one.")
        return
    i = min(range(len(bays)), key=lambda j: (
        bays[j][0] == "passage", WINDOWS.get(bays[j][0], 1), abs(bays[j][1] - width / 2)))
    changes.append(f"No clear door gap. Replaced ground {bays[i][0]} at bay {i + 1}.")
    bays[i] = "door", bays[i][1]


def pack(bays, width, changes, floor):
    """Least squared movement of centers subject to clear casings and end piers."""
    keys, targets = zip(*bays)
    nominal, minimum = zip(*(WIDTH[k] for k in keys))
    gap, edge = .30, .23
    available = width - (len(keys) - 1) * gap - 2 * edge
    if available < sum(minimum):
        # Keep the observed rhythm. The outer trim scales with the insert.
        factor = width / (sum(minimum) + (len(keys) - 1) * gap + 2 * edge)
        gap, edge = gap * factor, edge * factor
        sizes = [v * factor for v in minimum]
        changes.append(f"Row {floor}: compressed below nominal minimum to keep bay count.")
    else:
        blend = clamp((available - sum(minimum)) / (sum(nominal) - sum(minimum)), 0, 1)
        sizes = [a + (b - a) * blend for a, b in zip(minimum, nominal)]
    offsets, cursor = [], edge
    for w in sizes:
        offsets.append(cursor + w / 2)
        cursor += w + gap
    slack = max(0, width - cursor + gap - edge)
    pools = []
    for x, offset in zip(targets, offsets):
        pools.append((x - offset, 1))
        while len(pools) > 1 and pools[-2][0] > pools[-1][0]:
            (b, nb), (a, na) = pools.pop(), pools.pop()
            pools.append(((a * na + b * nb) / (na + nb), na + nb))
    delta = [clamp(v, 0, slack) for v, n in pools for _ in range(n)]
    centers = [o + d for o, d in zip(offsets, delta)]
    worst = max(abs(a - b) for a, b in zip(targets, centers))
    if worst > .005:
        changes.append(f"Row {floor}: moved bay centers by at most {worst:.3f} m for clearance.")
    return list(zip(keys, centers, sizes))


def intervals(a, b, holes):
    for x, y in sorted(holes):
        if x < a - 1e-5 or y > b + 1e-5:
            raise ValueError(("Opening exceeds panel", a, b, x, y))
        if x > a + 1e-5:
            yield a, x
        a = y
    if b > a + 1e-5:
        yield a, b


class Draft(Fit):
    def __init__(self, width, obs):
        self.obs = obs
        self.changes = []
        self.defaults = {}
        self.w = float(width)
        self.d = clamp(width * 1.12, 8.2, 11.5)
        self.shop = obs.get("use") == "shop"
        self.floors = int(self.value("floors", max(1, len(obs.get("rows") or []))))
        self.steps = int(self.value("steps", 0))
        self.h = 3.60 if self.shop else 3.31
        self.finish = self.value("wall", "plain")
        color = self.value("color", "red" if self.finish == "brick" else "neutral")
        self.trim = self.value("trim", "white")
        self.covering = self.value("roof_color", "dark")
        plan = {"id": "Study", "footprint": [(0, 0), (self.w, 0)]}
        super().__init__(plan, 0, f"{self.finish}_{color}", self.steps * .155 + .015,
                         -.03, (), None)
        self.eave = self.deck + self.h + (self.floors - 1) * 2.94
        self.openings, self.rows, self.faces = [], [], []
        self.fitted = {"width": self.w, "depth": self.d, "deck": self.deck,
                       "eave": self.eave, "storeys": self.floors, "rows": self.rows,
                       "openings": self.openings}

    def value(self, key, default):
        if self.obs.get(key) is not None:
            return self.obs[key]
        self.defaults[key] = default
        return default

    def insert(self, tag, style, x, y, bottom, w, h):
        kind, nw, nh = {
            "door": ("fitted_door", 1, 2.2), "double_door": ("pair_door", 2, 2.2),
            "window": ("fitted_window", 1.12, 1.65), "sash": ("r9_sash", 1.12, 1.65),
            "display": ("r9_display", 2.40, 2.18),
        }[style]
        self.place(tag, kind, (x, y, bottom), (w / nw, 1, h / nh))
        self.openings.append(dict(tag=tag, type=style, x=x, y=y, z=bottom, w=w, h=h))
        return x - w / 2, x + w / 2, bottom, bottom + h

    def panels(self, tag, left, right, y, z, top, cuts, rear=False, slope=None):
        """Fit D panels to the actual holes. Facet the edges of a pierced gable."""
        marks = sorted({z, top, *(k for cut in cuts for k in cut[2:])})
        for j, (a, b) in enumerate(pairwise(marks)):
            if b - a < 1e-6:
                continue
            holes = [(l, r) for l, r, s, t in cuts if s <= a and b <= t]
            inset = (b - z) / slope if slope else 0
            if slope:
                low = (a - z) / slope
                for outer, inner in [(left + low, left + inset), (right - low, right - inset)]:
                    pts = [(outer, y, a), (inner, y, a), (inner, y, b)]
                    self.faces.append((self.siding[2:], pts if outer < inner else pts[::-1]))
            for i, (l, r) in enumerate(intervals(left + inset, right - inset, holes)):
                self.place(f"{tag}/panel/{j}/{i}", "wall_unit", (r if rear else l, y, a),
                           (r - l, 1, b - a), 180 if rear else 0)

    def row(self, level):
        rows = self.obs.get("rows") or []
        row = rows[level] if level < len(rows) else None
        if not row:
            n = 2 if self.w < 6.5 else 3
            row = [["window", (i + .5) / n] for i in range(n)]
            if not level:
                row[(n - 1) // 2][0] = "door"
            self.changes.append(f"Row {level}: hidden or missing, estimated {n} bays"
                                + (" including main door." if not level else "."))
        if any(x is None for _, x in row):
            self.changes.append(f"Row {level}: interpolated unknown bay stations.")
        bays = positions(row, self.w)
        if level == 0 and not any(k in DOORS for k, _ in bays):
            add_door(bays, self.w, self.changes)
        bays = pack(bays, self.w, self.changes, level)
        self.rows.append(bays)
        datum = self.deck if not level else self.deck + self.h + (level - 1) * 2.94
        holes = []
        for i, (kind, x, w) in enumerate(bays):
            tag = f"front/{level}/{i}"
            if kind in DOORS:
                holes.append(self.insert(tag, kind, x, 0, datum + .066, w, 2.2))
                if level:
                    self.changes.append(f"Row {level}: upper door has no inferred balcony.")
            elif kind == "display":
                holes.append(self.insert(tag, kind, x, 0, datum + .37, w, 2.18))
            elif kind == "passage":
                holes.append((x - w / 2, x + w / 2, 0 if not level else datum, datum + 2.48))
            else:
                n = WINDOWS[kind]
                size = w / (n + .225 * (n - 1))
                sill, height = datum + .80, 1.56 if not level else 1.51
                for j in range(n):
                    u = x + (j - (n - 1) / 2) * size * 1.225
                    holes.append(self.insert(f"{tag}/{j}", "window" if n == 1 else "sash",
                                             u, 0, sill, size, height))
                if self.obs.get("shutters"):
                    self.shutters(tag, bays, i, sill, height)
        return holes

    def shutters(self, tag, bays, i, sill, height):
        _, x, w = bays[i]
        a, b = x - w / 2, x + w / 2
        l = (a + bays[i-1][1] + bays[i-1][2] / 2) / 2 if i else .12
        r = (b + bays[i+1][1] - bays[i+1][2] / 2) / 2 if i+1 < len(bays) else self.w - .12
        sw = min(.415, a - l - .12, r - b - .12)
        if sw < .14:
            self.changes.append(f"{tag}: shutters omitted due to pier width.")
            return
        for j, u in enumerate((a - .116 - sw, b + .116)):
            self.place(f"{tag}/shutter/{j}", "shutter", (u, 0, sill),
                       (sw / .42, 1, height / 1.65), paint={"pine": "iron"})

    def shell(self):
        cuts, tunnels = [], []
        for level in range(self.floors):
            for a, b, z, top in self.row(level):
                if z <= self.deck and top > self.deck:
                    # Passage is an actual tunnel through the base and rear wall.
                    tunnels.append((a, b, self.deck, top))
                    for x, yaw, y in ((a, 90, 0), (b, -90, self.d)):
                        self.place(f"tunnel/{len(tunnels)}/{yaw}", "wall_unit", (x, y, self.deck),
                                   (self.d, 1, top - self.deck), yaw)
                    self.box(f"tunnel/{len(tunnels)}/ceiling", (a, 0, top),
                             (b - a, self.d, .08), "stone")
                cuts.append((a, b, max(z, self.deck), top))
        for j, (l, r) in enumerate(intervals(0, self.w, [p[:2] for p in tunnels])):
            self.base(f"base/{j}", l, 0, r - l, self.d)
        self.panels("front", 0, self.w, 0, self.deck, self.eave, cuts)
        self.panels("rear", 0, self.w, self.d, self.deck, self.eave, tunnels, True)
        for i, (x, y, yaw) in enumerate(((self.w, 0, 90), (0, self.d, -90))):
            self.place(f"side/{i}", "wall_unit", (x, y, self.deck),
                       (self.d, 1, self.eave - self.deck), yaw)
            if self.finish == "siding":
                self.corner(str(i), x, 0, self.eave)
                self.corner("rear" + str(i), x, self.d, self.eave)

    def build(self):
        self.shell()
        roof(self)
        from render_porch import frontage
        frontage(self)
        return self

    def report(self):
        optional = ("attic", "dormers", "chimneys", "shutters", "porch", "cover",
                    "posts", "rail", "awning")
        return {"defaults": self.defaults, "changes": self.changes, "estimated": self.fitted,
                "omitted_unknowns": [k for k in optional
                                     if self.obs.get(k) is None and k not in self.defaults]}
