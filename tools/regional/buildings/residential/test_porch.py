"""Offline porch exercises independent of the curated building dimensions."""

import math
import sys
from collections import Counter
from pathlib import Path
from unittest import TestCase

sys.path.append(str(Path(__file__).resolve().parents[1]))
from storefronts import form

if __package__:
    from . import house_porch as porch
    from . import house_sites as sites
else:
    import house_porch as porch
    import house_sites as sites


def street(ground=lambda x, y: -0.64):
    ys = [-16, -12, -9, -7.9, -6.5, -5.95, -4, -2, -1, 0, 2, 4, 7, 12]
    return {
        "id": "fixture",
        "width": 9,
        "envelope": [[0, 0], [9, 0], [9, 12], [0, 12]],
        "grade_mm": [
            [y, *(round(ground(x, y) * 1000) for x in sites.STATIONS)] for y in ys
        ],
        "curb_y": -8.16,
        "walk": [-7.98, -6.22],
        "walk_gaps": [],
    }


def fit(cfg, site=None, detail="economy"):
    site = site or street()
    f = form.Assembly(site, {}, detail)
    porch.add(
        f,
        dict(
            {"x": 3.8, "width": 1, "top": 2.15, "walk_y": site["walk"][1] - 0.35}, **cfg
        ),
    )
    return f


def geometry(f, tag):
    row = f.items[f.site["id"] + "/porch/" + tag]
    return f.parts[row["mesh"]]


def covers(face, x, z):
    hits = sum(
        (a > z) != (b > z) and x < u + (v - u) * (z - a) / (b - a)
        for (u, _, a), (v, _, b) in form.edges(face)
    )
    return hits % 2 == 1


WRAP = {
    "kind": "wrap",
    "owner": "mapped return",
    "stair_x": 3.2,
    "stair": 1.4,
    "outline": [
        [5, 0],
        [0.1, 0],
        [0.1, -3],
        [11, -3],
        [11, 4],
        [9, 4],
        [9, -1],
        [5, -1],
    ],
    "posts": [0.31, 2.14, 4.55, 7.8, 10.79],
}
ARCH = {"kind": "arch", "span": 3.4, "beam": 2.38, "depth": 1.2}
HOOD = {
    "kind": "hood",
    "side": "left",
    "side_start": 2.4,
    "reach": 3.13,
    "return_depth": 1.83,
    "owner": "mapped portico",
}


class HousePorch(TestCase):
    def test_both_tiers_share_deck_stair_and_cover(self):
        for cfg in ({"kind": "steps"}, WRAP, ARCH, HOOD):
            simple, rich = fit(cfg), fit(cfg, detail="detailed")
            route = simple.design["approach"]
            self.assertEqual(route, rich.design["approach"])
            self.assertGreater(len(rich.items), len(simple.items))
            self.assertEqual(route["landing_z"], -0.03)
            self.assertEqual(geometry(simple, "deck"), geometry(rich, "deck"))
            previous = route["front"]
            for i, step in enumerate(route["steps"]):
                self.assertAlmostEqual(step["back"], previous)
                previous = step["front"]
                light_tread = geometry(simple, f"step/{i}")
                self.assertTrue(
                    any(y < 0 and z == 1 for _, p, _ in light_tread for x, y, z in p)
                )
                self.assertIn(f"fixture/porch/step/{i}/nosing", rich.items)
                for f in (simple, rich):
                    row = f.items[f"fixture/porch/step/{i}"]
                    self.assertAlmostEqual(row["loc"][1], previous, places=5)
                    self.assertAlmostEqual(
                        row["loc"][2] + row["scale"][2], step["z"], places=5
                    )
            self.assertEqual(route["toe_y"], previous)
            if cfg["kind"] != "steps":
                self.assertEqual(geometry(simple, "roof"), geometry(rich, "roof"))
                for tag in ["roof", "side/roof"] if "side" in cfg else ["roof"]:
                    boundary = Counter()
                    for slot, points, uv in geometry(simple, tag):
                        self.assertEqual(len(points), len(uv))
                        boundary.update(form.edges(points))
                        if slot == "iron":
                            area = sum(
                                x * v - y * u
                                for (x, y, _), (u, v, _) in form.edges(points)
                            )
                            self.assertGreater(area, 0)
                    for (a, b), count in boundary.items():
                        self.assertEqual(boundary[b, a], count, (tag, a, b))

    def test_grade_changes_toe_and_probes_the_full_width(self):
        road = street(lambda x, y: -0.51 + 0.08 * y + 0.024 * (x - 4))
        short = fit({"kind": "steps", "depth": 0.66}, road).design["approach"]
        long = fit({"kind": "steps", "depth": 1.94, "stair": 1.65}, road).design[
            "approach"
        ]
        self.assertLess(long["toe_y"], short["toe_y"])
        self.assertGreater(long["risers"], short["risers"])
        for run in (short, long):
            z = run["steps"][-1]["z"]
            for x, rise in (
                (run["left"], run["toe_rises"][0]),
                (run["right"], run["toe_rises"][-1]),
            ):
                self.assertAlmostEqual(
                    rise, z - sites.grade(road, x, run["toe_y"]) - 0.018
                )
                self.assertTrue(0 < rise <= 0.180001)
        with self.assertRaisesRegex(ValueError, "crosses"):
            fit({"kind": "steps", "x": 8.7})
        with self.assertRaisesRegex(ValueError, "Buried deck"):
            fit(WRAP, street(lambda x, y: 0.12 if x == 10 and y == 2 else -0.63))

    def test_gap_keeps_walk_unbuilt_until_both_margins_reach_paving(self):
        site = next(s for s in sites.load_sites().values() if s["ref"] == "H20")
        for target in (5.8, 3.4):
            f = fit({"kind": "hood", "x": 5.8, "walk_x": target}, site)
            self.assertIsNone(f.design["approach"]["walk_y"])
            self.assertFalse(any(k.endswith("/walk") for k in f.items))
        f = fit({"kind": "hood", "x": 5.8, "walk_x": 2.9}, site)
        run = f.design["approach"]
        self.assertLess(run["max_grade"], 0.14)
        top = [p for _, face, _ in geometry(f, "walk") if len(face) == 3 for p in face]
        for station, x, lift in [
            (run["walk_y"], 2.9, 0.007),
            (run["toe_y"], 5.8, 0.018),
        ]:
            ends = [(u, z) for u, v, z in top if v == station]
            self.assertAlmostEqual(min(ends)[0] + max(ends)[0], 2 * x)
            for u, z in ends:
                self.assertAlmostEqual(z - sites.grade(site, u, station), lift)
        steep = street(lambda x, y: -0.64 + min(0, y + 4) * 0.21)
        self.assertIsNone(fit({"kind": "steps"}, steep).design["approach"]["walk_y"])

    def test_wrap_keeps_second_gap_and_turns_the_rail(self):
        for depth in (2.5, 3.6):
            points = [[x, -depth if y == -3 else y] for x, y in WRAP["outline"]]
            f = fit(dict(WRAP, outline=points))
            run = f.design["approach"]
            self.assertEqual(run["owner"], WRAP["owner"])
            self.assertAlmostEqual(run["front"], -depth)
            self.assertLess(WRAP["posts"][1] + 0.181, run["left"])
            self.assertGreater(WRAP["posts"][2] - 0.181, run["right"])
            self.assertNotIn("fixture/porch/front/1/rail/0", f.items)
            self.assertEqual(f.items["fixture/porch/return/0/rail/0"]["yaw"], 90)
            self.assertEqual(f.items["fixture/porch/roof"]["owner"], run["owner"])
            self.assertNotIn("owner", f.items["fixture/porch/walk"])
        with self.assertRaisesRegex(ValueError, "Post blocks"):
            fit(dict(WRAP, stair_x=2.7))

    def test_arch_is_open_on_both_faces_and_has_an_intrados(self):
        for h in (0.31, 0.67):
            f = fit(dict(ARCH, arch_rise=h))
            cover = f.design["approach"]["cover"]
            x, z = cover["arch"][1]
            self.assertAlmostEqual(z, cover["spring"] + h)
            front, back, *returns = geometry(f, "pediment")
            for _, points, _ in (front, back):
                self.assertFalse(covers(points, x, z - 0.05))
                self.assertTrue(covers(points, x, z + 0.05))
            self.assertTrue(
                any(
                    max(p[1] for p in pts) - min(p[1] for p in pts) > 0.25
                    and sum(p[2] == z for p in pts) == 2
                    for _, pts, _ in returns
                )
            )
        recessed = dict(ARCH, inset_left=1.4, inset_end=3.1, inset_eave=2.9)
        f = fit(recessed)
        self.assertFalse(any("/pier/0/side/" in p for p in f.items))
        with self.assertRaisesRegex(ValueError, "closes"):
            fit(dict(recessed, depth=0.58, inset_end=2.88))

    def test_mirror_side_stair_and_gable(self):
        for side, sign in (("left", -1), ("right", 1)):
            f = fit(dict(HOOD, side=side, side_rise=0.62, side_beam=2.51))
            deck = f.design["approach"]["side"]
            self.assertAlmostEqual(deck["peak"], 2.51 + 0.215 + 0.62)
            self.assertTrue(
                0 < min(deck["toe_rises"]) <= max(deck["toe_rises"]) <= 0.18
            )
            row = f.items[f"fixture/porch/side/step/{deck['risers'] - 2}"]
            self.assertEqual(row["owner"], HOOD["owner"])
            self.assertEqual(row["yaw"], 90 * sign % 360)
            self.assertAlmostEqual(row["loc"][0], deck["toe"][0])
            ridge = {
                p
                for slot, pts, _ in geometry(f, "side/roof")
                if slot == "iron"
                for p in pts
                if math.isclose(p[2], deck["peak"])
            }
            self.assertEqual(len(ridge), 2)
            self.assertEqual({p[1] for p in ridge}, {deck["toe"][1]})

    def test_inset_ceiling_faces_down_and_reaches_walls_and_beams(self):
        for mode in ("economy", "detailed"):
            for depth, end, eave in ((1.4, 3.1, 2.9), (2.0, 3.16, 2.88)):
                cfg = dict(ARCH, inset_left=depth, inset_end=end, inset_eave=eave)
                f = fit(cfg, detail=mode)
                ((slot, pts, _),) = geometry(f, "inset/soffit")
                deck = f.design["approach"]["inset"]["outline"]
                self.assertEqual(slot, "trim")
                self.assertEqual({p[:2] for p in pts}, set(deck))
                self.assertEqual({p[2] for p in pts}, {eave})
                self.assertLess(
                    sum(x * v - u * y for (x, y, _), (u, v, _) in form.edges(pts)), 0
                )
                for edge in ("beam", "return"):
                    bar = f.items["fixture/porch/inset/" + edge]
                    self.assertAlmostEqual(bar["loc"][2] + bar["scale"][2], eave)
            self.assertNotIn("fixture/porch/inset/soffit", fit(ARCH, detail=mode).items)
