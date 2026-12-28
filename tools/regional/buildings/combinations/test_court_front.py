"""Check opt-in windows on bayless side entrances in both directions."""

from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic.test_generator import generator, neighbor, street
from combinations import court_front, engine
from production import fit

CUES = dict(roof="flat", floors=3, porch="none", walls="brick", shutters=False)
HINTS = dict(court_front="right", court_middle="arched_rail", court_lower="pair")


def fixture(side="right"):
    site = street(13, 4.45)
    site.update(eligible_sides=[side], floor_count=3, eave=10.7, height=10.7)
    return site, generator.generate(site, CUES)["record"]


class CourtFront(TestCase):
    def test_reading_gate_and_untouched_drafts(self):
        site, record = fixture()
        note = dict(terms="Test only", date="2026-03-17", source="Fixture",
                    confidence="high", cues=CUES, features=HINTS)
        base, extra = fit.reading(site, note)
        self.assertEqual(extra, HINTS)
        self.assertFalse(base["features"])
        _, extra = fit.reading(site, dict(note, confidence="low"))
        self.assertIs(court_front.adjust(site, record, extra), record)
        with self.assertRaises(ValueError):
            fit.reading(site, dict(note, features={"court_middle": "unknown_style"}))
        top = court_front.adjust(site, record, dict(court_front="right"))
        self.assertEqual(len(engine.assemble(site, top)["design"]["windows"]), 3)

    def test_wall_cuts_and_replay_leave_entrance_and_approach_intact(self):
        for side in ("right", "left"):
            site, record = fixture(side)
            before = deepcopy(record)
            old = engine.for_street(site, record)["design"]
            for style in court_front.MIDDLE:
                hints = dict(HINTS, court_front=side, court_middle=style)
                cfg = court_front.adjust(site, record, hints)
                self.assertEqual(record, before)
                model = engine.for_street(site, cfg)
                self.assertEqual(model, engine.for_street(site, json.loads(json.dumps(cfg))))
                design = model["design"]
                for key in ("doors", "landings"):
                    self.assertEqual(design[key], old[key])
                cuts = design["windows"]
                self.assertEqual(len(cuts), 7)
                self.assertEqual(len([w for w in cuts if w["z"] > 7]), 3)
                low = [w for w in cuts if w["z"] < 2]
                self.assertEqual(len(low), 2)
                door, = old["doors"]
                self.assertTrue(all(w["station"] - w["width"] / 2 > door["station"] + .8
                                    for w in low))
                group, = [w for w in cuts if "court_middle" in w["id"]]
                self.assertEqual(group["panes"], 4)
                self.assertEqual(group["kind"] == "round", style == "arched_rail")
                parts = {p["id"]: p for p in model["economy"]}
                for w in cuts:
                    self.assertEqual(w["side"], side)
                    self.assertGreater(w["depth"], .08)
                    frame = model["definitions"][parts[w["id"]]["mesh"]]
                    returns = [pts for slot, pts, _ in frame if slot == "dark"
                               and {p[1] for p in pts} == {0, w["depth"]}]
                    self.assertGreaterEqual(len(returns), 3)
                    for p in parts.values():
                        if p["mesh"] == "wall_unit" and p["yaw"] == w["yaw"]:
                            _, y, z = p["loc"]
                            width, _, h = p["scale"]
                            distance = (w["station"] - y) * (1 if side == "right" else -1)
                            self.assertFalse(0 < distance < width and z < w["z"] + .4 < z + h)

    def test_reject_wrong_side_occupied_wall_and_blocked_span(self):
        site, record = fixture()
        with self.assertRaises(ValueError):
            court_front.adjust(site, record, dict(HINTS, court_front="left"))
        with self.assertRaises(ValueError):
            court_front.adjust(site, record, {"court_middle": "dark_group"})
        occupied = court_front.adjust(site, record, {"court_front": "right"})
        with self.assertRaisesRegex(ValueError, "blank"):
            court_front.adjust(site, occupied, HINTS)
        site["neighbors"].append(neighbor([[13.25, 3], [14, 3], [14, 4], [13.25, 4]]))
        with self.assertRaisesRegex(ValueError, "screens"):
            court_front.adjust(site, record, HINTS)

    def test_short_landing_covers_last_sweep_station_within_the_clear_run(self):
        site, record = fixture()
        row = record["volumes"][0]["walls"]["right"][0]
        row["set"]["landing"]["depth"] = .46
        for heights in site["grade_mm"]:
            heights[1:] = [-495] * (len(heights) - 1)
        old, = engine.for_street(site, record)["design"]["doors"]
        cfg = court_front.adjust(site, record, HINTS)
        design = engine.for_street(site, cfg)["design"]
        door, = design["doors"]
        self.assertEqual(door["loc"], old["loc"])
        self.assertEqual(door["leaf_ids"], old["leaf_ids"])
        landing, = design["landings"]
        self.assertEqual(landing["steps"], 3)
        self.assertGreater(landing["depth"], .50)
        self.assertLess(abs(landing["toe"][0] - door["loc"][0]) + .028, 1.2)
        for heights in site["grade_mm"]:
            heights[1:] = [-650] * (len(heights) - 1)
        with self.assertRaisesRegex(ValueError, "clear court landing"):
            court_front.adjust(site, record, HINTS)
