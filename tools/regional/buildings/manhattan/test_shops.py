"""Development regressions. Do not open the transfer sample or a deployed scene."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

import shop_examples as refs
import shops

from facade_parts import wall_uv
from inspect_fit import axes, intersects, stock

np = shops.exp.np
KIT = shops.exp.ROLLOUT / "R9/kit/transfer.json"


def triangles(p):
    return stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"]


def continuous(tris, height, left, right, slope):
    """Cut triangles with a horizontal plane, project the cuts onto the street.

    Every ray starts on y=0 and runs in (slope, 1, 0). A gap between two
    projected intervals is an actual missing surface along that sightline.
    """
    z = tris[..., 2] - height
    t = tris[(z.min(1) < 0) & (z.max(1) > 0)]
    e = np.roll(t, 1, axis=1)
    mask = (t[..., 2] < height) != (e[..., 2] < height)
    a, b = t[mask], e[mask]
    cut = a + (b - a) * ((height - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
    hits = (cut[:, 0] - slope * cut[:, 1]).reshape(-1, 2)
    for start, end in sorted(zip(hits.min(1), hits.max(1))):
        if start > left + 0.0001:
            break
        left = max(left, end)
    return left >= right - 0.0001


class Contracts(unittest.TestCase):
    def test_decline_returns_fresh_copy(self):
        bad = dict(issues=["held shell"], placements=[dict(site="held")])
        rows, note = shops.apply({"plan": {}}, bad)
        self.assertFalse(note["applied"])
        rows[0]["site"] = "other"
        self.assertEqual(bad["placements"][0]["site"], "held")

    def test_oblique_probe_detects_missing_return(self):
        # A vertical seam can be invisible straight on. The two surfaces
        # below meet in elevation but end at different depths.
        def face(x, y):
            a, b, c, d = (x, y, 0), (x + 1, y, 0), (x + 1, y, 2), (x, y, 2)
            return [[a, b, c], [c, d, a]]

        gap = np.array(face(0, 0) + face(1, 0.9))
        self.assertTrue(continuous(gap, 1, 0.1, 1.9, 0))
        self.assertFalse(continuous(gap, 1, 0.1, 1.9, -0.5))

    def test_warning_identity(self):
        before = dict(distant_hits={"window": ["wing"]}, facing_neighbors=[], eave_gap_samples=[])
        shops._warnings(before, before)
        with self.assertRaisesRegex(ValueError, "new distant"):
            shops._warnings(before, dict(before, distant_hits={"window": ["wing", "other"]}))


@unittest.skipUnless(KIT.exists(), "needs the pinned R9 kit")
class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = {}
        cls.kit = json.loads(KIT.read_bytes())["meshes"]
        for ex in refs.examples():
            before = deepcopy(ex)
            rows, note = shops.apply(ex["record"], ex["result"], ex["cues"])
            if before != ex or not note["applied"]:
                raise AssertionError((ex["id"], note))
            cls.pairs[ex["id"]] = (ex, rows, note)

    def test_authored_and_stock_versions(self):
        self.assertEqual(len(self.pairs), 5)
        for key, (ex, rows, notes) in self.pairs.items():
            with self.subTest(key=key):
                detailed = refs.detailed(key)
                self.assertTrue({t[0] for t in detailed} <= shops.COL.keys())
                self.assertGreater(len(detailed), notes["checks"]["triangles"])
                self.assertTrue(any(p["mesh"] == "r9_display" for p in ex["cheap"]))
                self.assertNotEqual(ex["cheap"], rows)
                json.dumps([ex, rows, notes], allow_nan=False)

    def test_ownership_materials_uv_and_unchanged_nonfront(self):
        for key, (ex, rows, notes) in self.pairs.items():
            with self.subTest(key=key):
                self.assertEqual(len(rows), len({p["id"] for p in rows}))
                for p in rows:
                    self.assertEqual(p["site"], key)
                    self.assertTrue(p["id"].startswith(key + "/"))
                    self.assertGreater(min(p["scale"]), 0)
                    slots = {t[0] for t in self.kit[p["mesh"]]["tri"]}
                    self.assertTrue(p["overrides"].keys() <= slots)
                    for m in p["overrides"].values():
                        self.assertIn(m.removeprefix("d_"), shops.COL)
                    if p["mesh"] == "wall_unit":
                        tile = shops.TILE[p["overrides"]["cream"].removeprefix("d_")]
                        self.assertEqual(p["wall_uv"], wall_uv(p["loc"], p["yaw"], p["scale"], tile))
                for p in ex["result"]["placements"]:
                    if "/wall/0/" not in p["id"]:
                        self.assertIn(p, rows)
                for p in ex["cheap"]:
                    if p["mesh"] == "wall_unit":
                        self.assertEqual(p["wall_uv"], wall_uv(p["loc"], p["yaw"], p["scale"],
                                                              shops.TILE[ex["cues"]["wall"]]))
                self.assertFalse(notes["checks"]["issues"])
                self.assertFalse(notes["checks"]["warnings"])

    def test_door_and_bay_stations(self):
        for key, (ex, rows, notes) in self.pairs.items():
            with self.subTest(key=key):
                design, host = notes["design"], ex["result"]["entry"]
                (door,) = [p for p in rows if p["mesh"] == "fitted_door"]
                self.assertAlmostEqual(door["loc"][0], host["door_u"])
                self.assertAlmostEqual(door["loc"][1], ex["cues"].get("depth", 0))
                self.assertEqual(sum(p["mesh"] == "r9_sash" for p in rows),
                                 ex["cues"]["bays"] * (ex["levels"] - 1))
                self.assertEqual(design["entry"], ex["cues"]["entry"])
                self.assertTrue(all(-0.001 < v < 0.22 for v in notes["checks"]["rises_m"]))
                self.assertAlmostEqual(notes["checks"]["toe_above_grade_m"][0], host["deck"])
        stepped = self.pairs["William_04"][2]["design"]["segments"]
        self.assertEqual(len(stepped), 8)
        self.assertTrue(all(x == a or y == b for (x, y), (a, b) in stepped))
        self.assertEqual(len(self.pairs["William_05"][2]["design"]["cuts"]), 2)

    def test_oblique_joints_and_uncapped_display_glass(self):
        for key, (ex, rows, notes) in self.pairs.items():
            front = [p for p in rows if "/wall/0/" in p["id"]]
            tris = np.concatenate([triangles(p) for p in front])
            walls = np.concatenate([triangles(p) for p in front if p["mesh"] == "wall_unit"])
            start, end = notes["design"]["left"], notes["design"]["right"]
            for slope in (-0.84, -0.38, 0, 0.38, 0.84):
                for z in (0.381, 1.461, 2.221, 2.651):
                    with self.subTest(key=key, slope=slope, z=z):
                        self.assertTrue(continuous(tris, z, start, end, slope))
            for p in front:
                if not p["id"].endswith("/glass"):
                    continue
                # Glass is 94 mm behind the corner line. A unit wall in
                # front would hide the glazing even with continuous coverage.
                length, _, height = p["scale"]
                lo = np.array([0.25 * length, -0.116, 0.20 * height])
                hi = np.array([0.75 * length, -0.001, 0.80 * height])
                self.assertFalse(intersects((walls - p["loc"]) @ axes(p).T, lo, hi).any(), p["id"])

    def test_single_storey_square_returns_and_low_heads(self):
        for height in (2.82, 3.25, 4.25):
            rec, base, _ = refs._host("synthetic", 6.80, height, 1, 0.5, "brick")
            for entry in ("square", "flush", "splayed"):
                with self.subTest(height=height, entry=entry):
                    rows, notes = shops.apply(rec, base, {"entry": entry})
                    self.assertTrue(notes["applied"], notes)
                    self.assertFalse(notes["checks"]["issues"])
                    self.assertTrue(any(p["mesh"] == "r9_display" for p in rows))

    def test_wide_front_keeps_neighboring_bays(self):
        site, stock, _ = refs._host("compound", 19.4, 7.2, 2, 0.50, "white")
        rows, notes = shops.apply(site, stock)
        self.assertTrue(notes["applied"], notes)
        d = notes["design"]
        self.assertTrue(d["partial"])
        self.assertLessEqual(d["right"] - d["left"], 8.701)
        for old in stock["placements"]:
            if old["mesh"] == "r9_sash":
                self.assertIn(old, rows)
        self.assertFalse(notes["checks"]["warnings"])

    def test_new_sill_uses_actual_corner_grade(self):
        ex, _, _ = self.pairs["Caroline_01"]
        # A local hump reaches the far outside corner of a widened display.
        # R11's original sill probes do not reach this point.
        def hump(points):
            return [0.47 if abs(x - 0.30) < 0.01 and abs(y + 0.066) < 0.01 else 0
                    for x, y in points]

        with patch.object(shops.exp, "grade", hump):
            rows, note = shops.apply(dict(ex["record"], flat_fixture=False), ex["result"], ex["cues"])
        self.assertFalse(note["applied"])
        self.assertIn("low display sill", note["reason"])
        self.assertEqual(rows, ex["result"]["placements"])

    def test_added_plate_across_custom_glass(self):
        _, rows, _ = self.pairs["William_04"]
        pane = next(p for p in rows if p["id"].endswith("/glass"))
        block = dict(pane, id="William_04/error", loc=shops._at(pane, 0, -0.06))
        with self.assertRaisesRegex(ValueError, "blocked display"):
            shops._display_checks(rows + [block], refs.flat)

    def test_held_conflicts_and_reapplication(self):
        rec, stock, _ = refs._host("synthetic", 7.20, 7.1, 2, 0.50, "white")
        proposal, notes = shops.apply(rec, stock)
        self.assertTrue(notes["applied"])
        for site, result, cues in (
            (rec, dict(stock, placements=proposal), {}),
            (rec, dict(stock, entry=dict(stock["entry"], porch=True)), {}),
            (rec, stock, {"bays": 18}),
            (rec, stock, {"trim": "invented"}),
            (rec, stock, {"trim": "glass"}),
            (rec, stock, {"entry": "unsupported"}),
            (dict(rec, plan=dict(rec["plan"], suppress=[0])), stock, {}),
            (dict(rec, neighbors=shops.exp.sh.geometry.mapping(shops.exp.sh.box(3, -3, 4, -1))), stock, {}),
        ):
            rows, note = shops.apply(site, result, cues)
            self.assertFalse(note["applied"])
            self.assertEqual(rows, result["placements"])
