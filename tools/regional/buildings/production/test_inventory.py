"""Run with the same local sources as inventory.py, without touching the selection locks."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from production import inventory as I


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv = I.Inventory()

    def draw(self, name, *args, prior=()):
        options = I.parser().parse_args(["--name", name, *args])
        batch = I.select(self.inv, options, prior)
        I.validate_batches([*prior, batch], self.inv)
        return batch

    def test_summary(self):
        summary = I.summary(self.inv)
        self.assertEqual(summary, json.loads((I.HERE / "inventory_summary.json").read_bytes()))
        totals = summary["combined"]
        self.assertEqual(totals["records"], totals["principal"] + totals["possible accessory"]
                         + totals["part"])
        for key, number in totals.items():
            self.assertEqual(number, sum(summary[z][key] for z in I.ZONES))
        self.assertEqual(len(self.inv.records), len(set(self.inv.order)))
        self.assertTrue(all(r["zone"] in I.ZONES for r in self.inv.records.values()))

    @unittest.skipUnless(I.PROFILE == "R12A", "Rebuild the original tickets before excluding them")
    def test_compact_trial_recreates_locks(self):
        trials = I.B.load(I.HERE / "trial.json")
        self.assertEqual(set(trials), {"Sunken", "Franklin", "Shaw"})
        for name, row in trials.items():
            with self.subTest(name=name):
                self.assertEqual(len(row["ids"]), 8)
                self.assertTrue(row["decisions"].keys() <= set(row["ids"]))
                batch = dict(name=name, pins=self.inv.pins,
                             sites=[self.inv.ticket(name, k) for k in row["ids"]])
                raw = (json.dumps(batch, indent=2, allow_nan=False) + "\n").encode()
                self.assertEqual(sha256(raw).hexdigest(), row["batch_sha256"])

    def test_optional_trial_locks(self):
        expected = I.trial_ids()
        with TemporaryDirectory() as temp, patch.object(I, "TRIAL_LOCKS", Path(temp)):
            self.assertEqual(I.trial_ids(), expected)
            trials = I.B.load(I.HERE / "trial.json")
            trials["Sunken"]["ids"][0] = "VGIN:9999999"
            with patch.object(I.B, "load", return_value=trials):
                with self.assertRaisesRegex(ValueError, "Changed R12A exclusions"):
                    I.trial_ids()
            I.write(Path(temp) / "Shaw/batch.json", {})
            with self.assertRaisesRegex(ValueError, "Changed R12A batch Shaw"):
                I.trial_ids()

    @unittest.skipUnless(I.PROFILE in ("R12B", "R12C"), "Requires R12A exclusions")
    def test_fresh_core(self):
        trial = I.trial_ids()
        self.assertTrue(trial <= self.inv.exposed)
        with self.assertRaisesRegex(ValueError, "Unavailable"):
            self.draw("Prior", "--id", "VGIN:2310678", "--fresh")
        batch = self.draw("Core", "--fresh", "--zone", "playable", "--limit", "100")
        rows = batch["sites"]
        self.assertEqual(len(rows), 100)
        self.assertTrue(all(r["house_proxy"] and not (r["prior"] or r["screened"]) for r in rows))
        addresses = set().union(*(self.inv.names[k] for k in trial))
        self.assertTrue(all(addresses.isdisjoint(r["address_keys"]) for r in rows))
        raw = (json.dumps(batch, indent=2, allow_nan=False) + "\n").encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         "cc2d2aacd0a9659b3ab5ed95013c0c0b0554db568c1ec73748ff0bd90bde39d0")

    @unittest.skipUnless(I.PROFILE == "R12C", "Requires the R12C profile")
    def test_ring_follows_all_core_owners(self):
        filters = ("--fresh", "--zone", "playable", "--limit")
        core = self.draw("Core", *filters, "100")
        ring = self.draw("Ring", *filters, "50", prior=[core])
        self.assertEqual(len(ring["sites"]), 50)
        sites = core["sites"] + ring["sites"]
        ids = [s["id"] for s in sites]
        self.assertEqual(len(set(ids)), 150)
        self.assertEqual(ids, [s["id"] for s in self.draw("Whole", *filters, "150")["sites"]])
        self.assertTrue(self.inv.exposed.isdisjoint(ids))
        self.assertTrue(all(s["house_proxy"] and s["zone"] == "playable" for s in sites))
        raw = (json.dumps(ring, indent=2, allow_nan=False) + "\n").encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         "97e5c789ecec6e121c85fb279866a52b613e6cb123c4896eacb7c549b56afbb2")

    def test_selection_and_reuse(self):
        filters = ("--fresh", "--regional-batch", "SM_Regional02_0118", "--street", "Sunken Rd.")
        first = self.draw("First", *filters, "--limit", "4")
        second = self.draw("Second", *filters, "--limit", "4", prior=[first])
        sites = first["sites"] + second["sites"]
        self.assertEqual(len(sites), 8)
        self.assertEqual([s["id"] for s in sites], [s["id"] for s in
                         self.draw("Whole", *filters, "--limit", "8")["sites"]])
        self.assertTrue(any("workshop proxy" in s["flags"] for s in sites))
        self.assertTrue(any(s["auxiliary_ids"] for s in sites))
        self.assertFalse(any(s["prior"] or s["screened"] for s in sites))
        site = sites[0]
        address = site["address"].replace("Road", "RD.") + " #12"
        self.assertEqual(self.draw("Alias", "--address", address)["sites"][0]["id"], site["id"])
        with self.assertRaises(ValueError):
            self.draw("Duplicate", "--address", address, prior=[first])
        with self.assertRaises(ValueError):
            self.draw("first", "--id", sites[-1]["id"], prior=[first])

    def test_cumulative_guards(self):
        batch = self.draw("Target", "--limit", "2", "--within", "800")
        for field, value in (("address", "wrong"), ("batch", "wrong"), ("address_keys", [])):
            bad = deepcopy(batch)
            bad["sites"][0][field] = value
            with self.assertRaises(ValueError):
                I.validate_batches([bad], self.inv)
        with self.assertRaises(ValueError):
            I.validate_batches([dict(batch, pins={})], self.inv)
        with self.assertRaises(ValueError):
            I.validate_batches([batch, self.draw("Again", "--limit", "1")], self.inv)
        for name in ("../escape", "a/b", "nul", "un-safe"):
            with self.assertRaises(ValueError):
                I.safe_name(name)
        held = {r["hold"]: k for k, r in self.inv.records.items() if r["hold"]}
        for reason in ("protected", "protected family or address", "part", "unknown address",
                       "possible accessory", "no named road within 120 m"):
            with self.assertRaises(ValueError):
                self.draw("Held", "--all-principals", "--id", held[reason])

    def test_different_owners_same_number(self):
        with self.assertRaises(ValueError):
            self.draw("Ambiguous", "--address", "1314 Depot Ln")
        a = self.draw("One", "--id", "VGIN:2308440")
        b = self.draw("Two", "--id", "VGIN:2308451")
        self.assertIn("shared address", a["sites"][0]["flags"])
        with self.assertRaises(ValueError):
            I.validate_batches([a, b], self.inv)
        with self.assertRaises(ValueError):
            self.draw("Two", "--id", "VGIN:2308451", prior=[a])

    def test_ambiguity_across_scope_boundary(self):
        for alias in ("1011 Rampart Drive", "1313 Trestle Dr"):
            with self.subTest(alias=alias), self.assertRaisesRegex(ValueError, "ambiguous"):
                self.draw("Boundary", "--address", alias, "--all-principals")

    def test_invalid_geographic_filters(self):
        for flags in (("--street", ""), ("--street", "   "), ("--street", "."),
                      ("--regional-batch", ""), ("--within", "nan"), ("--within", "inf"),
                      ("--within", "-1"), ("--bounds", "0", "0", "inf", "3"),
                      ("--bounds", "nan", "0", "5", "6"), ("--bounds", "6", "0", "1", "1")):
            with self.subTest(flags=flags), self.assertRaisesRegex(ValueError, "Empty|Invalid"):
                self.draw("Invalid", "--limit", "1", *flags)

    def test_bounds_and_lock(self):
        site = self.draw("Shaw", "--street", "Shaw Court", "--zone", "scenery200",
                         "--limit", "1")["sites"][0]
        x, y = self.inv.records[site["id"]]["centroid"]
        bounds = map(str, (x - 1, y - 1, x + 1, y + 1))
        batch = self.draw("Shaw", "--bounds", *bounds)
        self.assertEqual(batch["sites"], [site])
        with TemporaryDirectory() as temp:
            path = Path(temp) / "batch.json"
            I.write(path, batch, lock=True)
            I.write(path, batch, lock=True)
            with self.assertRaises(ValueError):
                I.write(path, {}, lock=True)
            self.assertEqual(json.loads(path.read_bytes()), batch)


if __name__ == "__main__":
    unittest.main()
