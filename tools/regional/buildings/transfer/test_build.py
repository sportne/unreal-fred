"""Regression checks for the ten M5 readings and the rendered comparison set."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transfer import build, context


def read(path):
    return json.loads(path.read_bytes())


class Readings(unittest.TestCase):
    def test_every_selected_site_has_an_attributed_fit(self):
        folder = build.HERE / "fits"
        rows = read(build.HERE / "sample.json")["sites"]
        self.assertEqual(
            {row["ref"] for row in rows}, {p.stem for p in folder.glob("*.json")}
        )
        for row in rows:
            with self.subTest(site=row["ref"]):
                fit = read(folder / (row["ref"] + ".json"))
                evidence = fit["evidence"]
                for field in ("ref", "id", "address"):
                    self.assertEqual(row[field], evidence[field])
                for field in ("source", "viewer", "observed", "estimates"):
                    self.assertTrue(evidence[field])
                self.assertTrue(fit["effort"]["limits"])
                self.assertGreaterEqual(fit["effort"]["attempts"], 1)
                self.assertEqual(fit["family"], "urban")
                with self.assertRaisesRegex(ValueError, "Unexpected reading"):
                    build.assemble(dict(row, ref="wrong"), fit)

    @unittest.skipUnless((context.OUT / "sites.json").exists(), "Run context.py first")
    def test_no_previous_front_piece_or_ground_entrance_lost(self):
        total = 0
        # The comparison scope excludes the separate rear pieces at
        # Winchester and 320 Wolfe from both the original and the new fit.
        fronts = {"T01": "VGIN:2312542", "T02": "VGIN:2312526", "T03": "VGIN:2317003"}
        for site in context.load_sites().values():
            ref = site["ref"]
            with self.subTest(site=ref):
                fit = read(build.HERE / "fits" / (ref + ".json"))
                result = build.assemble(site, fit)
                owners = {site["id"]}
                if ref in fronts:
                    self.assertIn(fronts[ref], {a["id"] for a in site["auxiliary"]})
                    owners.add(fronts[ref])
                self.assertCountEqual(
                    [r["id"] for r in result["previous"]],
                    [key + "/phase2" for key in owners],
                )
                pads = result["design"]["landings"]
                self.assertEqual(len(pads), {"T06": 2, "T07": 2, "T10": 3}.get(ref, 1))
                self.assertEqual(len({p["door"] for p in pads}), len(pads))
                total += len(pads)
        self.assertEqual(total, 14)
