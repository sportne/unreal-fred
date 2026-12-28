"""Two held R11 fits. Write review placements only, never a Blender or Unreal asset.

Coordinates in each recipe are metres from the start of the numbered street
edge, with x along that edge, y inward and z absolute NAVD 88. Roof elevations
and projections interpret the local profiles described in README.md. Window
spacing, trim and steps are estimates. Keep the seed separate from later edits.
"""

import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ROLLOUT = ROOT / "Saved/regional-rollout"
sys.path.insert(0, str(ROOT / "tools/phase4b/residential"))
from layout import transform, wall_uv


class Fit:
    def __init__(self, plan, edge, siding, deck, footing, sills, size):
        self.site = plan["id"]
        a, b = (plan["footprint"][i % len(plan["footprint"])] for i in (edge, edge + 1))
        self.origin = (*a, 0)
        self.angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        self.siding = "d_" + siding
        self.deck = deck
        self.footing = footing
        self.sills = sills
        self.size = size
        self.items = {}

    def place(self, tag, mesh, loc, scale=(1, 1, 1), yaw=0, paint=None, solid=True):
        key = f"{self.site}/{tag}"
        if key in self.items or min(scale) <= 0:
            raise ValueError((key, scale))
        p = self.items[key] = {
            "id": key,
            "site": self.site,
            "mesh": mesh,
            "loc": transform(loc, self.origin, self.angle),
            "scale": scale,
            "yaw": (self.angle + yaw) % 360,
            "overrides": paint or {},
            "solid": solid,
        }
        if mesh in ("wall_unit", "gable"):
            p["overrides"] = {"cream": self.siding}
            width = 2.16 if self.siding == "d_brick" else 2.4
            p["wall_uv"] = wall_uv(p["loc"], p["yaw"], scale, (width, 1.92))

    def box(self, tag, loc, scale, mat="trim", solid=False, yaw=0):
        paint = {"trim": mat} if mat != "trim" else {}
        self.place(tag, "molding", loc, scale, yaw, paint, solid)

    def base(self, tag, x, y, w, d, top=None):
        self.box(
            tag, (x, y, self.footing), (w, d, (top or self.deck) - self.footing), "stone", True
        )

    def stairs(self, u, y, width, risers, rise):
        for i in range(1, risers):
            self.base(f"steps/{i}", u - width / 2, y - 0.31 * i, width, 0.31, self.deck - i * rise)

    def wall(self, tag, start, end, top, bays=(), door=None, sills=None, cornice=True, size=None):
        """Counterclockwise perimeter. Cut the wall at each opening sill and head.

        Bay coordinates increase along the local x or y axis, even on reverse
        edges. Each insert carries its own two jambs, head and threshold.
        """
        dx, dy = (b - a for a, b in zip(start, end))
        length = abs(dx + dy)
        if dx * dy or not length:
            raise ValueError(tag)
        yaw = math.degrees(math.atan2(dy, dx))

        def at(u, z, v=0):
            return transform((u, v, z), (*start, 0), yaw)

        holes = []
        marks = {self.deck, top}
        for j, center in enumerate(bays):
            u = abs(center - start[int(dx == 0)])
            for level, z in enumerate(sills or self.sills):
                entry = center == door and level == 0
                w, h = size or self.size
                mesh = "r9_sash"
                scale = (w / 1.12, 1, h / 1.65)
                if entry:
                    w, h, z = 1, 2.2, self.deck + 0.066
                    mesh, scale = "fitted_door", (1, 1, 1)
                l, r = u - w / 2, u + w / 2
                if not (0.15 < l < r < length - 0.15 and self.deck < z < z + h < top - 0.22):
                    raise ValueError((tag, j, level, l, r, length, z + h, top))
                holes.append((l, r, z, z + h))
                marks.update((z, z + h))
                self.place(f"{tag}/opening/b{j}_l{level}", mesh, at(u, z), scale, yaw)

        for row, (a, b) in enumerate(itertools.pairwise(sorted(marks))):
            cuts = sorted((l, r) for l, r, z, t in holes if z <= a and b <= t)
            cursor = 0
            for j, (l, r) in enumerate(cuts + [(length, length)]):
                self.place(
                    f"{tag}/panel/{row}/{j}",
                    "wall_unit",
                    at(cursor, a),
                    (l - cursor, 1, b - a),
                    yaw,
                )
                cursor = r
        if cornice:
            self.box(tag + "/cornice", at(0, top - 0.17, -0.055), (length, 0.065, 0.17), yaw=yaw)

    def corner(self, tag, x, y, top):
        self.box("corner/" + tag, (x - 0.065, y - 0.065, self.deck), (0.13, 0.13, top - self.deck))

    def hip(self, tag, x0, y0, x1, y1, eave, peak):
        self.place(
            tag, "r9_hip", (x1, y0, eave), ((y1 - y0) / 12, (x1 - x0) / 8, (peak - eave) / 2.45), 90
        )

    def gable(self, tag, start, yaw, width, depth, top, peak, vent=True, overhang=0.16):
        """Gable end faces out. Each pitched plane ends beneath the receiving roof.

        Keep the outer barge only. The inner end has neither trim nor wall.
        The D plane rises 2.5 m plus its 0.12 m thickness at the ridge.
        """
        lip = 0.16
        run = width / 2 + overhang
        sz = (peak - top) / (2.5 + 0.12 * run / (width / 2)) * run / (width / 2)
        rise = peak - top - 0.12 * sz
        low = peak - 2.62 * sz
        self.place(tag + "/peak", "gable", (*start, top), (width, 1, rise), yaw)
        if vent:
            self.place(
                tag + "/vent",
                "r9_vent",
                transform((width / 2, 0, top + 0.26), (*start, 0), yaw),
                yaw=yaw,
                solid=False,
            )
        for i, (x, y, rot, offset) in enumerate(
            ((width + overhang, -lip, 90, 0.012), (-overhang, depth, -90, depth + lip - 0.112))
        ):
            p = transform((x, y, low), (*start, 0), yaw)
            rotation = yaw + rot
            self.place(
                f"{tag}/plane/{i}", "roof_slate", p, ((depth + lip) / 10, run / 5, sz), rotation
            )
            self.place(
                f"{tag}/barge/{i}",
                "barge",
                transform((offset, 0, 0), p, rotation),
                (1, run / 5, sz),
                rotation,
                solid=False,
            )
        self.box(
            tag + "/ridge",
            transform((width / 2 - 0.06, -lip, peak - 0.075), (*start, 0), yaw),
            (0.12, depth + lip, 0.105),
            "iron",
            yaw=yaw,
        )


def amelia(plan):
    # C1 terrain at the toe is 14.73–14.82 m. It rises to 15.95 at the
    # northwest corner. Lift the rear openings instead of repeating the front.
    h = Fit(plan, 4, "mist", 15.11, 13.96, (15.79, 18.18), (1.04, 1.45))
    rear = (16.24, 18.18)
    h.base("body/base", 0, 0, 9.75, 5.69)
    h.base("ell/base", 0, 5.69, 4.24, 5.84)
    h.base("landing", 4.02, -0.72, 1.71, 0.72)
    # Center a 1.10 m tread on the metre-wide door. The cross slope gives
    # a first rise of 0.110–0.200 m, then 0.180 m to the wider landing.
    h.stairs(4.875, -0.72, 1.10, 2, 0.18)
    # Front (edge 4) retains the central fallback entrance. The ell is
    # full-height, so edge 0 has a single clear bay beyond the inner corner.
    front, back = 20.97 - 0.83 / 6, 20.34 - 1.46 / 6
    h.wall("body/e4", (0, 0), (9.75, 0), front, (1.87, 4.875, 7.88), 4.875)
    h.wall("body/e5", (9.75, 0), (9.75, 5.69), back, (3.18,))
    h.wall("body/e0", (9.75, 5.69), (4.24, 5.69), back, (7.0,))
    h.wall("ell/e1", (4.24, 5.69), (4.24, 11.53), back, (8.68,), sills=rear)
    h.wall("ell/e2", (4.24, 11.53), (0, 11.53), back, (2.12,), sills=rear)
    h.wall("ell/e3", (0, 11.53), (0, 5.69), back, (7.63, 10.15), sills=rear)
    h.wall("body/e3", (0, 5.69), (0, 0), back, (3.19,), sills=rear)
    # Extend the pale rake panels down to a single horizontal cornice.
    for edge, x in ((3, 0), (5, 9.71)):
        h.box(f"body/e{edge}/fill", (x, 0, back), (0.04, 1.8, front - back))
    for j, (x, y) in enumerate(((0, 0), (9.75, 0), (9.75, 5.69), (4.24, 11.53), (0, 11.53))):
        h.corner(str(j), x, y, front if y == 0 else back)
    # Paired shed pieces meet at a common high edge. Each integral rake
    # closes its own half of the asymmetric gable, including the unequal eaves.
    paint = {"iron": "slate", "stone": "trim"}
    h.place(
        "body/roof/front",
        "r9_shed",
        (9.75, 1.8, 20.97),
        (9.75 / 5, 1.8 / 4, 0.83 / 0.72),
        180,
        paint,
    )
    h.place(
        "body/roof/rear", "r9_shed", (0, 1.8, 20.34), (9.75 / 5, 3.89 / 4, 1.46 / 0.72), 0, paint
    )
    h.box("body/roof/ridge", (-0.045, 1.73, 21.74), (9.84, 0.14, 0.09), "iron")
    h.gable("ell/roof", (4.24, 11.53), 180, 4.24, 9.32, back, 21.50, False, overhang=0)
    h.place("entry/hood", "r9_hood", (4.875, 0, h.deck + 2.43), solid=False)
    return h


def caroline(plan):
    # The two street edges include the porch. Keep the single estimated
    # entrance on the recessed Caroline wall, clear of the projecting bay.
    h = Fit(plan, 9, "burgundy", 13.96, 12.65, (14.77, 17.98), (1.05, 1.68))
    h.base("body/base", 1.74, 2.48, 9.60, 10.29)
    h.base("east/base", 4.54, 0.90, 6.30, 1.58)
    h.base("south/base", 0.74, 6.72, 1.00, 5.80)
    h.base("west/base", 0.99, 12.52, 0.75, 0.25)
    h.base("west/wing", 0.99, 12.77, 7.49, 5.06)
    h.base("shed/base", 8.48, 12.77, 1.04, 5.06)
    h.base("porch/front", 0, 0, 6.66, 0.90)
    h.base("porch/landing", 0, 0.90, 4.54, 1.58)
    h.base("porch/side", 0, 2.48, 1.74, 4.24)
    h.siding = "d_brick"
    for name, x, y, width, yaw in (
        ("front", -0.015, -0.015, 6.69, 0),
        ("side", -0.015, 6.735, 6.75, -90),
        ("return", 6.675, -0.015, 0.90, 90),
        ("end", 0.725, 6.735, 0.74, 180),
    ):
        h.place(
            "porch/brick/" + name,
            "wall_unit",
            (x, y, h.footing),
            (width, 1, h.deck - 0.09 - h.footing),
            yaw,
            solid=False,
        )
        h.box(
            "porch/cap/" + name,
            transform((0, -0.012, h.deck - 0.09), (x, y, 0), yaw),
            (width, 0.025, 0.09),
            "stone",
            yaw=yaw,
        )
    # Continue the same brick courses around the street-facing returns.
    # The base above the veneer supplies the 90 mm stone band. Stop at
    # the corners before the neighboring buildings and uncertain rear walls.
    for name, x, y, width, yaw in (
        ("east", 6.675, 0.885, 4.18, 0),
        ("east-return", 10.855, 0.885, 1.58, 90),
        ("shoulder", 10.855, 2.465, 0.485, 0),
        ("shoulder-end", 11.34, 2.465, 0.015, 90),
        ("south", 0.725, 12.535, 5.80, -90),
        ("south-return", 0.975, 12.535, 0.25, 180),
        ("west", 0.975, 17.83, 5.295, -90),
        ("west-end", 0.99, 17.83, 0.015, 180),
    ):
        h.place(
            "foundation/brick/" + name,
            "wall_unit",
            (x, y, h.footing),
            (width, 1, h.deck - 0.09 - h.footing),
            yaw,
            solid=False,
        )
    h.siding = "d_burgundy"
    # SM_WP_C1_terrain_block varies from 12.92 to 12.95 at the lowest tread.
    h.stairs(3.10, 0, 1.92, 6, 0.17)
    top = 20.09
    h.wall("body/e9", (1.74, 2.48), (4.54, 2.48), top, (3.10,), 3.10)
    h.wall("east/left", (4.54, 2.48), (4.54, 0.90), top)
    h.wall("east/e1", (4.54, 0.90), (10.84, 0.90), top, (6.64, 7.69, 8.74), size=(0.83, 1.68))
    h.wall("east/right", (10.84, 0.90), (10.84, 2.48), top)
    h.wall("body/shoulder", (10.84, 2.48), (11.34, 2.48), top)
    h.wall("body/e2", (11.34, 2.48), (11.34, 12.77), top, (4.15, 7.56, 10.97))
    h.wall("body/e3", (11.34, 12.77), (8.48, 12.77), top)
    h.wall("west/e4", (8.48, 12.77), (8.48, 17.83), top)
    # The NW shed nearly touches the next footprint. No windows or roof
    # overhang on the boundary, and no speculative rear entrance.
    h.wall("shed/e4", (9.52, 12.77), (9.52, 17.83), 16.975, cornice=False)
    h.place("shed/roof", "r9_shed", (8.48, 17.83, 17.05), (5.06 / 5, 1.04 / 4, 0.45 / 0.72), -90)
    h.siding = "d_mist"
    h.wall("shed/e5", (9.52, 17.83), (8.48, 17.83), 16.975)
    h.wall("west/e5", (8.48, 17.83), (0.99, 17.83), top)
    h.siding = "d_burgundy"
    h.wall("west/e6", (0.99, 17.83), (0.99, 12.52), top, (15.14,))
    h.wall("south/back", (0.99, 12.52), (0.74, 12.52), top)
    h.wall("south/e6", (0.74, 12.52), (0.74, 6.72), top, (8.34, 10.90))
    h.wall("south/front", (0.74, 6.72), (1.74, 6.72), top)
    h.wall("body/e8", (1.74, 6.72), (1.74, 2.48), top, (3.56, 5.62))
    for j, (x, y) in enumerate(
        (
            (1.74, 2.48),
            (4.54, 0.90),
            (10.84, 0.90),
            (11.34, 2.48),
            (11.34, 12.77),
            (8.48, 17.83),
            (0.99, 17.83),
            (0.74, 12.52),
            (0.74, 6.72),
        )
    ):
        h.corner(str(j), x, y, top)
    # Interlock the two hips. Each extends beneath the adjacent slopes, with
    # fascia at the same elevation as the exposed wall tops.
    h.hip("body/hip", 0.89, 2.28, 11.54, 12.97, 20.24, 24.60)
    h.hip("west/hip", 0.86, 9.45, 8.66, 18.03, 20.21, 23.65)
    h.siding = "d_cream"
    h.gable("east/roof", (4.54, 0.90), 0, 6.30, 5.65, top, 22.86)
    h.gable("south/roof", (0.74, 12.52), -90, 5.80, 5.28, top, 23.22)
    h.siding = "d_mist"
    h.gable("west/roof", (8.48, 17.83), 180, 5.12, 3.60, top, 22.56, False, overhang=0)
    # A single shallow hip spans the L-shaped deck. Its buried quadrant
    # passes through the closed belt between the two window levels.
    h.place(
        "porch/hip",
        "r9_hip",
        (6.75, -0.15, 17.17),
        (6.97 / 12, 6.90 / 8, 0.62 / 2.45),
        90,
        {"slate": "door"},
    )
    h.box("porch/beam/front", (0.06, 0.055, 16.94), (6.57, 0.21, 0.21))
    h.box("porch/beam/side", (0.055, 0.265, 16.94), (0.21, 6.455, 0.21))
    for i, (x, y) in enumerate(
        (
            (0.16, 0.16),
            (1.83, 0.16),
            (4.37, 0.16),
            (6.02, 0.16),
            (0.16, 2.31),
            (0.16, 4.46),
            (0.16, 6.56),
        )
    ):
        h.place(f"porch/post/{i}", "r9_post", (x, y, h.deck), (1, 1, (16.94 - h.deck) / 2.4))
    return h


def main():
    path = "Saved/phase4b/procedural/regional02/plan.json"
    raw = (ROOT / path).read_bytes()
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    if hashlib.sha256(raw).hexdigest() != pins[path]:
        raise ValueError("Review the changed footprint and frontage before fitting")
    plans = {r["id"]: r for r in json.loads(raw)["buildings"]}
    kit = json.loads((ROLLOUT / "R9/kit/transfer.json").read_bytes())
    items = []
    for key, recipe in (("VGIN:2317416", amelia), ("VGIN:2317425", caroline)):
        rows = list(recipe(plans[key]).items.values())
        if sum(p["mesh"] == "fitted_door" for p in rows) != 1:
            raise ValueError("Verify estimated entrance " + key)
        unknown = {p["mesh"] for p in rows} - kit["meshes"].keys()
        if unknown:
            raise ValueError(unknown)
        items.extend(rows)
        print(
            key,
            len(rows),
            "placements,",
            sum(p["mesh"] == "r9_sash" for p in rows),
            "windows, held",
        )
    dest = ROLLOUT / "R11/fit/placements.json"
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(json.dumps(items, allow_nan=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
