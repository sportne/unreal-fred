"""R11C driver tests. Small synthetic fits plus optional pinned local replay."""

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock, patch

import batch
from test_observation import fixture


def site(k, x=0):
    return {
        "plan": {
            "id": k,
            "front": 0,
            "footprint": [[x, 0], [x + 6, 0], [x + 6, 5], [x, 5]],
            "access": {"mode": "road", "destination": [x + 3, -13]},
        },
        "neighbor_radius_m": 20,
        "xyz": [[x + 2, 3, 17]],
    }


def fit(record, cue=None, *, baseline=None):
    k = record["plan"]["id"]
    x = record["plan"]["footprint"][0][0]
    return {
        "stage": "visual review",
        "entry": {"door_u": 3, "door_y": 0, "toe_y": -1},
        "mass": {},
        "checks": {"doors": 1, "windows": 1, "issues": [], "triangles": 2},
        "issues": [],
        "audit": {"maturity": 2},
        "placements": [
            {
                "id": k + "/solid",
                "site": k,
                "mesh": "block",
                "loc": [x + 2, 0, 0],
                "scale": [1, 1, 1],
                "yaw": 0,
                "solid": True,
            }
        ],
    }


def run(records, fitter=fit, *, observe=True, batch_name=None):
    ids = list(records)
    tickets, one, identity = {}, {}, {}
    for k in ids:
        tickets[k], one[k], identity[k] = fixture(k)
    data = {
        "ids": ids,
        "one": one if observe else {},
        "identity": identity,
        "warnings": [],
    }
    mesh = batch.np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]])

    def gather(reviews, warnings):
        for row in reviews.values():
            row["batch"] = batch_name
        return records, tickets

    with (
        patch.object(batch, "gather", gather),
        patch.object(batch, "stock", return_value={"block": mesh}),
    ):
        return batch.run(data, fitter)


class Driver(unittest.TestCase):
    def test_empty_and_source_failure(self):
        data = {"ids": [], "one": {}, "identity": {}, "warnings": []}
        fail = Mock(side_effect=AssertionError("no fittings expected"))
        output = batch.run(data, fail)
        self.assertEqual(output["summary"]["attempted"], 0)
        self.assertEqual(output["revised/placements"], [])
        data["ids"] = ["a", "b"]
        with patch.object(batch, "gather", side_effect=ValueError("input changed")):
            report = batch.run(data, fail)
        self.assertEqual(list(report["review"]), data["ids"])
        self.assertEqual(report["summary"]["hold"], 2)
        self.assertIn("input changed", report["summary"]["warnings"][0])

    def test_no_authored_or_reserved_site_reenters(self):
        row = {
            "candidate": True,
            "status": "fallback",
            "reason": "low sill",
            "zone": "playable",
        }
        self.assertIsNone(batch.exclusion(row))
        for status in (
            "selected",
            "absorbed",
            "retired",
            "retained",
            "authored",
            "existing D/B",
        ):
            self.assertIn("protected", batch.exclusion(dict(row, status=status)))
        for reason in batch.RESERVED:
            self.assertIn("protected", batch.exclusion(dict(row, reason=reason)))
        for n in ("0201", "0122", "0123", "0149"):
            self.assertIn("protected", batch.exclusion(dict(row, batch=f"SM_Regional02_{n}")))
        self.assertIsNone(batch.exclusion(dict(row, batch="SM_Regional02_0175")))
        self.assertIsNone(batch.exclusion(dict(row, batch="SM_Regional02_0166")))
        self.assertIn("unknown", batch.exclusion({}))
        self.assertIn("outside", batch.exclusion(dict(row, candidate=False)))
        self.assertIn("outside", batch.exclusion(dict(row, zone="remaining")))

    def test_singleton_can_be_drawn_but_cannot_empty_its_batch(self):
        report = run({"a": site("a")}, batch_name="SM_Regional02_0166")["review"]["a"]
        self.assertEqual(report["disposition"], "review")
        self.assertIn("empty batch 0166", report["integration_hold"])
        self.assertIn("street route unverified", report["warnings"])
        self.assertIn("R3a stairs", report["route_limit"])
        self.assertFalse(report["accepted"])

    def test_bad_evidence_keeps_the_procedural_draft(self):
        ticket, raw, identity = fixture("a")
        for problem in (
            [],
            dict(raw, confidence=[]),
            dict(raw, id="other"),
            {"id": "a"},
        ):
            cue = batch.describe(ticket, problem, identity)
            self.assertEqual(cue["review"]["status"], "rejected")
            self.assertIsNone(cue["roof"])
        self.assertFalse(batch.describe(ticket, raw, {})["verified"])
        fitter = Mock(side_effect=fit)
        output = run({"a": site("a")}, fitter, observe=False)
        self.assertEqual(fitter.call_count, 1)
        self.assertEqual(output["review"]["a"]["observation"], "missing")
        self.assertEqual(output["base/placements"], output["revised/placements"])

    def test_per_id_failure_does_not_stop_the_batch(self):
        def broken(record, cue=None, *, baseline=None):
            k = record["plan"]["id"]
            if k == "a":
                return {
                    "stage": "held",
                    "issues": ["bad roof"],
                    "audit": {"maturity": 2},
                }
            if k == "b" and cue:
                baseline["placements"].clear()
                raise ValueError("component failed")
            result = fit(record)
            if k == "c":
                result["placements"][0]["id"] = "b/crossed"
            if k == "d":
                result["placements"][0]["mesh"] = "missing"
            return result

        records = {k: site(k, 10 * i) for i, k in enumerate("abcdef")}
        records["e"]["xyz"] = []
        records["f"]["plan"]["access"]["destination"] = [53, -21]
        out = run(records, broken)
        self.assertEqual(list(out["review"]), list(records))
        self.assertEqual(out["summary"]["review"], 1)
        self.assertEqual(out["summary"]["accepted"], 0)
        self.assertEqual(list(out["revised/inputs"]), ["b"])
        self.assertEqual(out["base/placements"], out["revised/placements"])
        self.assertIn("failed revision", out["review"]["b"]["issues"][-1])
        for k, reason in zip(
            "acdef", ("bad roof", "ownership", "missing", "returns", "neighborhood")
        ):
            self.assertIn(reason, out["review"][k]["reason"])

    def test_final_approach_detects_a_new_neighbor_beyond_12m(self):
        def change(record, cue=None, *, baseline=None):
            result = fit(record)
            if record["plan"]["id"] == "b" and cue:
                # Only the last 5 cm of the buffer touches this projected stair.
                result["placements"][0]["loc"] = [3.5, -12.9, 0]
            return result

        records = {"a": site("a"), "b": site("b", 13)}
        out = run(records, change)
        self.assertEqual(out["revised/placements"], out["base/placements"])
        self.assertIn("approach conflict", out["review"]["b"]["issues"][-1])
        broken = run(records, lambda r, *a, **kw: change(r, True))
        self.assertEqual(broken["summary"]["hold"], 2)
        self.assertFalse(broken["revised/placements"])

    def test_outputs_keep_the_fitted_plan(self):
        def change(record, cue=None, *, baseline=None):
            result = fit(record)
            if cue:
                result["plan"] = dict(record["plan"], front=1, access={"mode": "yard"})
                result["placements"][0]["loc"] = [6, 3, 0]
            return result

        out = run({"a": site("a")}, change)
        self.assertEqual(out["base/inputs"]["a"]["plan"]["front"], 0)
        self.assertEqual(out["revised/inputs"]["a"]["plan"]["front"], 1)
        self.assertTrue(out["review"]["a"]["changed"])
        self.assertEqual(out["review"]["a"]["approach"], "yard only")


class Files(unittest.TestCase):
    def setUp(self):
        scratch = batch.STUDIES / "C/driver-test"
        scratch.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_locks_malformed_sources_and_duplicates(self):
        lock = self.root / "lock.json"
        malformed = self.root / "bad.json"
        malformed.write_text('{"a":NaN}')
        for text in ('["a","b"]', '{"selected":["a","b"]}', '{"a":{},"b":{}}'):
            lock.write_text(text)
            request = batch.request(lock, malformed, self.root / "missing.json")
            self.assertEqual(request["ids"], ["a", "b"])
            self.assertFalse(request["one"] or request["identity"])
            self.assertEqual(len(request["warnings"]), 2)
        for text in ('["a","a"]', '{"a":1,"a":2}', "[1]", "null", "["):
            lock.write_text(text)
            with self.assertRaises(ValueError):
                batch.request(lock)

    def test_replay_never_overwrites_or_uses_a_saved_scene(self):
        first = self.root / "first"
        data = run({"a": site("a")})
        batch.save(first, data)
        scene = first / "revised/Automatic.blend"
        scene.write_bytes(b"owned")
        with self.assertRaises(FileExistsError):
            batch.save(first, data)
        with self.assertRaisesRegex(ValueError, "under Saved"):
            batch.save(batch.ROOT / "Content", data)
        repeat = run({"a": site("a")})
        batch.save(self.root / "repeat", repeat, first)
        changed = deepcopy(repeat)
        changed["review"]["a"]["accepted"] = True
        with self.assertRaisesRegex(ValueError, "Replay changed review"):
            batch.save(self.root / "bad", changed, first)
        self.assertEqual(scene.read_bytes(), b"owned")
        self.assertFalse((self.root / "bad").exists())


B = batch.STUDIES / "B"


@unittest.skipUnless((B / "one.json").exists(), "local R11B evidence required")
class Replay(unittest.TestCase):
    def test_pinned_source_and_both_drafts(self):
        from batch_fit import fit as real_fit

        request = batch.request(B / "tickets.json", B / "one.json", B / "identity.json")
        request["ids"].extend(
            [
                "VGIN:2317466",
                "VGIN:2317361",
                "VGIN:2304868",
                "VGIN:2306367",
                "VGIN:2315645",
                "unknown",
            ]
        )
        out = batch.run(request, real_fit)
        self.assertEqual(out["summary"]["review"], 8)
        self.assertEqual(out["summary"]["hold"], 6)
        self.assertIn("0201", out["review"]["VGIN:2317361"]["reason"])
        self.assertIn("0166", out["review"]["VGIN:2315645"]["integration_hold"])
        self.assertEqual(out["summary"]["accepted"], 0)
        self.assertIn("terrain", out["review"]["VGIN:2306367"]["reason"])
        for name in ("base/inputs", "base/placements"):
            self.assertEqual(json.loads(json.dumps(out[name])), batch.load(B / (name + ".json")))
        for k, cue in batch.load(B / "observations.json").items():
            self.assertEqual(cue, out["observations"][k])
        self.assertEqual(set(out["revised/inputs"]), set(out["base/inputs"]))


if __name__ == "__main__":
    unittest.main()
