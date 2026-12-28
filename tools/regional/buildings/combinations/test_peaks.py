"""Probe the assembled Light skin and openings, including offset and flush roofs."""

import json
import sys
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest import TestCase

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from automatic import generator
from automatic.test_generator import street
from combinations import engine, peaks
from residential.roof_planes import SEAT
from urban.test_roofs import area, contains


def house(kind="side_gable", width=7.4, depth=8.5, rise=2.7):
    site = street(width, depth)
    site["height"] = site["eave"] + rise
    obj = generator.generate(site, {"roof": kind, "floors": 2, "porch": "none"})
    return site, obj["record"]


def faces(model, tag):
    mesh = next(row["mesh"] for row in model["economy"] if row["id"] == tag)
    return model["definitions"][mesh]


def height(skin, x, y):
    """One vertical ray hit, excluding the deliberate overhang of the dormer lip."""
    (points,) = [p for _, p, _ in skin if contains([q[:2] for q in p], (x, y))]
    a, b, c = points[:3]
    dx, dy, dz = (q - p for p, q in zip(a, b))
    ux, uy, uz = (q - p for p, q in zip(a, c))
    return a[2] + (
        (x - a[0]) * (dz * uy - uz * dy) + (y - a[1]) * (dx * uz - ux * dz)
    ) / (dx * uy - ux * dy)


class Peaks(TestCase):
    def build(self, site, record, **hints):
        before = generator.assemble(site, record)
        original = deepcopy((site, record))
        result = peaks.adjust(site, record, hints)
        self.assertEqual(original, (site, record))
        self.assertEqual(result, peaks.adjust(site, result, hints))
        saved = json.loads(json.dumps(result, allow_nan=False))
        model = engine.assemble(site, saved)
        self.assertEqual(result, saved)
        self.assertEqual(model, engine.assemble(site, result))
        for key in ("landings", "doors", "volumes"):
            self.assertEqual(model["design"][key], before["design"][key])
        old = {w["id"] for w in before["design"]["windows"]}
        lights = [w for w in model["design"]["windows"] if w["id"] not in old]
        tag = site["id"] + "/roof/house/"
        skin = faces(model, tag + "skin")
        controls = saved.get("peaks", {})
        self.assertEqual(len(lights), 2 * ("attic_pair" in controls) + ("dormers" in controls))
        for win in lights:
            self.check_light(model, skin, win)
        for _, p, uv in skin:
            self.assertGreater(area(p), 0)
            self.assertGreater(abs(area(uv)), 0)
        extra = sum(area(p) for _, p, _ in skin) - sum(
            area(p) for _, p, _ in faces(before, tag + "skin")
        )
        dormer = controls.get("dormers")
        self.assertAlmostEqual(extra, 0.18 * (dormer["width"] + 0.42) if dormer else 0)
        if dormer:
            ends = [v for _, p, _ in faces(model, tag + "dormer/0/cheeks") for v in p]
            # Both back corners terminate on the original slope.
            back = max(y for _, y, _ in ends)
            seam = {(x, y, z) for x, y, z in ends if abs(y - back) < 1e-6}
            self.assertEqual(len(seam), 2)
            for x, y, z in seam:
                self.assertAlmostEqual(height(faces(before, tag + "skin"), x, y), z)
        if "chimney" in controls:
            rows = {p["id"]: p for p in model["economy"]}
            key = site["id"] + "/roof/chimney/0/"
            shaft = rows[key + "0"]
            x, y, z = shaft["loc"]
            self.assertGreater(z, record["roofs"]["house"]["eave"])
            for u, v in product((0, 0.30, 0.60), (0, 0.34, 0.68)):
                support = height(skin, x + u, y + v)
                self.assertLess(z, support)
                self.assertGreater(rows[key + "crown"]["loc"][2], support + 0.23)
        return model

    def check_light(self, model, skin, win):
        x, y, z = win["loc"]
        w, h, d = win["width"], win["height"], win["depth"]
        wall = faces(model, win["id"].split("/row/")[0] + "/wall")
        panels = [[(u, t) for u, _, t in quad] for _, quad, _ in wall]
        for u, v, solid in (
            (0, h / 2, False), (w / 2 - 0.01, h - 0.01, False),
            (w / 2 + 0.04, h / 2, True), (0, -0.04, True), (0, h + 0.04, True),
        ):
            self.assertEqual(any(contains(p, (x + u, z + v)) for p in panels), solid)
        self.assertGreater(d, 0.06)
        frame = faces(model, win["id"])
        returns = [p for slot, p, _ in frame if slot == "dark" and {q[1] for q in p} == {0, d}]
        self.assertEqual(len(returns), 3)
        self.assertTrue(all(q[1] > d for slot, p, _ in frame if slot == "glass" for q in p))
        for offset in (-0.48 * w, 0, 0.48 * w):
            self.assertGreater(height(skin, x + offset, y + d + 0.09), z + h)

    def test_valleys_end_on_front_slope(self):
        for width, ridge in ((6.6, 3.2), (8.3, 5.2), (12.0, 4.4)):
            with self.subTest(width=width):
                site, record = house(width=width)
                shape = record["roofs"]["house"]["shape"]
                shape.update(ridge=ridge, flush=["right", "rear"])
                model = self.build(site, record, front_peak="center", attic_pair=True, peak_color="cream")
                control = model["record"]["peaks"]["front_peak"]
                tag = site["id"] + "/roof/house/"
                skin = faces(model, tag + "skin")
                plate = record["roofs"]["house"]["eave"]
                pitch = (shape["rise"] - SEAT) / (ridge + shape["overhang"])
                for t in (-0.65, 0, 0.57):
                    x = width / 2 + t * control["width"] / 2
                    h = (control["rise"] - SEAT) * (1 - abs(t))
                    join = h / pitch - shape["overhang"]
                    for delta in (-0.01, 0.01):
                        z = height(skin, x, join + delta)
                        self.assertAlmostEqual(z, plate + SEAT + h + max(0, delta * pitch))
                    tail = (ridge + 8.5) / 2
                    self.assertAlmostEqual(height(skin, x, tail), plate + (shape["rise"] + SEAT) / 2)
                wall = next(p for p in model["economy"] if p["id"] == tag + "edge/0/wall")
                self.assertEqual(wall["overrides"]["cream"], "cream")

    def test_unlit_peak_and_independent_declines(self):
        site, record = house(rise=1.3)
        self.assertEqual(peaks.adjust(site, record, {}), record)
        model = self.build(site, record, front_peak="center")
        self.assertEqual(set(model["record"]["peaks"]), {"front_peak"})
        model = self.build(site, record, front_peak="center", attic_pair=True)
        self.assertFalse(model["decisions"]["combinations"]["attic_pair"]["applied"])
        self.assertEqual(set(model["record"]["peaks"]), {"front_peak"})

    def test_hip_dormer_and_chimney(self):
        for depth, flush in ((7.6, ["front", "right"]), (12.0, [])):
            site, record = house("hip", width=8.6, depth=depth, rise=3.02)
            record["roofs"]["house"]["shape"]["flush"] = flush
            model = self.build(site, record, dormers="single", dormer_color="dark", chimney="offset")
            self.assertEqual(set(model["record"]["peaks"]), {"dormers", "chimney"})
            parts = {p["id"]: p["overrides"] for p in model["economy"]}
            tag = site["id"] + "/roof/house/"
            self.assertEqual(parts[tag + "dormer/0/wall"]["cream"], "lead")
            self.assertEqual(parts[tag + "dormer/0/cheeks"],
                             {"cream": "lead", "trim": record["finishes"]["cornice"]})
            self.assertEqual(parts[tag + "fascia"]["trim"], record["finishes"]["cornice"])
            self.assertEqual(parts[tag + "skin"]["iron"], record["finishes"]["roof"])
        site, record = house("front_gable")
        site["roof_points"] = [[4.7, 5.7, 9.1], [4.9, 6.2, 9.2]]
        model = self.build(site, record, chimney="offset")
        self.assertEqual(model["record"]["peaks"]["chimney"]["shaft"][:2], [4.8, 5.95])

    def test_dark_dormer_street_silhouette(self):
        site, record = house("hip", width=8.75, depth=8.4, rise=3.02)
        main = record["roofs"]["house"]
        main["shape"]["flush"] = ["front", "rear"]
        plain = self.build(site, record, dormers="single")
        dark = self.build(site, record, dormers="single", dormer_color="dark")
        wide, small = (m["record"]["peaks"]["dormers"] for m in (plain, dark))
        for dimension in ("width", "height", "inset", "sill"):
            self.assertLess(small[dimension], wide[dimension])
        # Sightline to the hip crest from a representative sidewalk. Even
        # a physically seated cap can project too far above it in perspective.
        cap = faces(dark, site["id"] + "/roof/house/dormer/0/cheeks")
        lip = min(y for _, p, _ in cap for _, y, _ in p)
        height_at_lip = max(z for _, p, _ in cap for _, y, z in p if y == lip)
        eye = main["eave"] - 6
        crest = main["eave"] + main["shape"]["rise"]
        sightline = eye + (crest - eye) * (16.8 + lip) / (16.8 + 4.2)
        self.assertLess(height_at_lip - sightline, 0.25)

    def test_tall_wing_and_dormer_conflicts(self):
        site, record = house("hip", width=8.6, rise=3.02)
        record["volumes"].append({"id": "wing", "box": [3, -1, 6, 0], "top": 8})
        out = peaks.adjust(site, record, {"dormers": "single"})
        self.assertFalse(out["decisions"]["combinations"]["dormers"]["applied"])
        record["volumes"].pop()
        site["roof_points"] = [[4.5, 2.2, 9.1], [4.7, 2.6, 9.2]]
        model = self.build(site, record, dormers="single", chimney="offset")
        self.assertEqual(set(model["record"]["peaks"]), {"dormers"})
        self.assertFalse(model["decisions"]["combinations"]["chimney"]["applied"])

    def test_incompatible_shapes_leave_the_host_intact(self):
        for kind, rise, cue in (
            ("hip", 1.3, {"dormers": "single"}),
            ("front_gable", 2.8, {"front_peak": "center", "attic_pair": True}),
            ("side_gable", 2.8, {"front_peak": "center", "peak_color": "unknown"}),
            ("side_gable", 2.8, {"attic_pair": True}),
        ):
            site, record = house(kind, rise=rise)
            model = self.build(site, record, **cue)
            self.assertNotIn("peaks", model["record"])
            self.assertTrue(all(not d["applied"] and d["reason"]
                                for d in model["decisions"]["combinations"].values()))
            self.assertEqual(model["economy"], generator.assemble(site, record)["economy"])
        with self.assertRaises(ValueError):
            peaks.adjust(dict(site, id="other"), record, {})

    def test_frozen_replay_when_available(self):
        work = HERE.parents[3] / "Saved/regional-rollout/M9"
        if not (work / "descriptions.json").exists():
            self.skipTest("No local M9 replay")
        records, sites, report = (json.loads((work / (name + ".json")).read_bytes())
                                  for name in ("descriptions", "sites", "report"))
        notes = json.loads((HERE.parent / "rehearsal/observations.json").read_bytes())["readings"]
        changed = {}
        for key, record in records.items():
            ref = report[key]["ref"]
            site, hints = sites[key], notes[ref]["features"]
            if peaks.adjust(site, record, hints) == record:
                continue
            with self.subTest(ref=ref):
                model = self.build(site, record, **hints)
                for name in model["record"]["peaks"]:
                    changed.setdefault(name, []).append(ref)
        self.assertEqual(changed, {
            "front_peak": ["B14", "B15", "B17", "B18"],
            "attic_pair": ["B14", "B17", "B18"],
            "dormers": ["B05", "B06"],
            "chimney": ["B06", "B12", "B28", "B32", "B34"],
        })
