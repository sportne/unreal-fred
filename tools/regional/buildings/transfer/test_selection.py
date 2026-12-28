"""Family, prior-use and positive-area checks using small local fixtures."""

import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transfer import selection


def unit(left, *addresses, parent=None):
    return {
        "kind": "part" if parent else "building",
        "addresses": list(addresses),
        "parent": "B:" + parent if parent else None,
        "footprint_local": [[left, 0], [left + 1, 0], [left + 1, 1], [left, 1]],
    }


class Selection(unittest.TestCase):
    def setUp(self):
        self.units = {
            "prior": unit(0, "1 Old Street"),
            "part": unit(1, parent="prior"),
            "host": unit(2, "2 New Street"),
            "cover": unit(3, parent="host"),
        }

    def check_sample(self, targets=("host",), plans=None, prior=("prior",)):
        rows = {
            k: {
                "zone": "playable",
                "status": "fallback",
                "reason": "sample",
                "batch": "unreserved",
            }
            for k in self.units
        }
        return selection.screen(
            self.units, plans or {}, rows, {"trial": set(prior)}, set(), set(targets)
        )[0]

    def test_shared_edge_allowed_but_simplified_overlap_blocks(self):
        self.assertFalse(self.check_sample()["host"]["exclusions"])
        with self.assertRaisesRegex(ValueError, "regional02"):
            self.check_sample(
                plans={"host": {"footprint": unit(1.9999)["footprint_local"]}}
            )

    def test_prior_part_and_own_part(self):
        with self.assertRaisesRegex(ValueError, "trial"):
            self.check_sample(prior=["cover"])
        self.units["cover"] = unit(1.9, parent="host")
        with self.assertRaisesRegex(ValueError, "prior footprint"):
            self.check_sample()

    def test_alias_chain_including_units_on_different_streets(self):
        self.units["link"] = unit(6, "1 OLD ST. #UNIT 1", "2 New St #UNIT 2")
        with self.assertRaisesRegex(ValueError, "shared address"):
            self.check_sample(prior=["part"])

    def test_selected_families_cannot_share_addresses_or_overlap(self):
        self.units["other"] = unit(5, "2 New St.")
        with self.assertRaisesRegex(ValueError, "Repeated address"):
            self.check_sample(("host", "other"))
        self.units["other"] = unit(3.7, "4 New Street")
        with self.assertRaisesRegex(ValueError, "Overlap within sample"):
            self.check_sample(("host", "other"))

    def test_original_sample(self):
        raw = selection.LOCK.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(
            sha256(raw).hexdigest(),
            "f4753d3a0bce2a1f9c6fba5fd9d6eaf35e0e1b011ccf01595b9b63788857b531",
        )
        sites = json.loads(raw)["sites"]
        self.assertEqual(
            [r["id"] for r in sites], [f"VGIN:{n}" for n, _ in selection.ROSTER]
        )
        self.assertEqual(
            sum(bool(selection.HELD.match(r["address"])) for r in sites), 8
        )


if __name__ == "__main__":
    unittest.main()
