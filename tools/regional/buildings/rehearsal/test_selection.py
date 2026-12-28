"""Synthetic selection checks plus identity checks on the public M9 lock."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rehearsal import selection as s


def unit(area=80, addresses=("1 Main Street",), tagged=False):
    return dict(area_m2=area, minor=area < 40, addresses=list(addresses),
                place_names=["place"] if tagged else [])


class Selection(unittest.TestCase):
    def test_only_anonymous_minor_untagged_detached_roots_are_accessories(self):
        self.assertTrue(s.accessory(unit(39, ())))
        self.assertFalse(s.accessory(unit(40, ())))
        self.assertFalse(s.accessory(unit(22)))
        self.assertFalse(s.accessory(unit(24, (), tagged=True)))
        for area in (55, 230):
            self.assertTrue(s.house(unit(area)))
        for item in (unit(54), unit(231), unit(addresses=()), unit(tagged=True),
                     unit(addresses=("1 A Street", "3 A Street"))):
            self.assertFalse(s.house(item))

    def test_shared_addresses_propagate_prior_to_all_families(self):
        owner = {k: k for k in "ABCD"} | {"piece": "A"}
        addresses = {"A": {"a"}, "B": {"a", "b"}, "C": {"b"}, "D": set()}
        self.assertEqual(s.related({"piece"}, owner, addresses), set("ABC"))
        self.assertEqual(s.related(set(), owner, addresses, {"a"}), set("ABC"))

    def test_rank_never_drops_unknowns_and_counts_prior_only_once(self):
        units = {i: unit() for i in range(35)}
        units[32] = unit(88, ())
        units[33] = unit(200, tagged=True)
        prior = {"study": {0}, "another": {0}}
        self.assertLess(s.rank(range(1, 35), units, prior), s.rank(range(30), units, prior))
        self.assertLess(s.rank(range(1, 35), units, prior), s.rank(range(1, 30), units, prior))
        self.assertLess(s.rank(range(1, 31), units, prior), s.rank(range(1, 35), units, prior))
        self.assertEqual(s.rank(range(35), units, prior)[0], 1)
        self.assertEqual(s.rank(reversed_list := list(range(34, -1, -1)), units, prior)[-1],
                         sorted(reversed_list))

    def test_noded_partial_segments_are_included_but_cross_streets_are_not(self):
        # Two slightly rounded interpolated corners are not exactly collinear.
        ring = s.sh.box(0, 0, 8, 12)
        roads = {
            "a": s.sh.LineString([(-10, 0), (9, 1e-11)]),
            "b": s.sh.LineString([(8, -10), (8, 12), (0, 12), (0, 0)]),
            "cross": s.sh.LineString([(4, -3), (4, 17)]),
        }
        self.assertEqual(s.boundary_sources(ring, roads), ["a", "b"])
        del roads["a"]
        with self.assertRaisesRegex(ValueError, "Open road"):
            s.boundary_sources(ring, roads)

    def test_accessory_with_own_linked_part_is_protected(self):
        units = {"shed": {}, "stoop": {"parent": "B:shed"}, "house": {}, "deck": {"parent": "B:house"}}
        entries = [{"id": "house", "auxiliary_ids": ["deck"]}]
        self.assertEqual(s.audit_units(units, entries, ["shed"], set(units)), {"stoop": "shed"})
        entries[0]["auxiliary_ids"] = ["stoop"]
        with self.assertRaisesRegex(ValueError, "Missing or repeated"):
            s.audit_units(units, entries, ["shed"], set(units))

    def test_frozen_sites_complete_and_identical_to_first_draw(self):
        block = json.loads(s.LOCK.read_bytes())
        sites = block["sites"]
        digest = sha256(json.dumps(sites, sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest, "9344a21bd05b0e040d4ebd49d1e05d3eac9f40813e5c345ca09b87a0e3fe2ead")
        self.assertEqual([r["ref"] for r in sites], [f"B{i:02}" for i in range(1, 35)])
        covered = [*block["accessories"], *block["accessory_parts"]]
        for row in sites:
            covered.extend([row["id"], *row["auxiliary_ids"]])
        self.assertEqual(len(covered), 97)
        self.assertEqual(Counter(covered), Counter({k: 1 for k in block["all_units"]}))
        self.assertLessEqual(set(block["accessory_parts"].values()), set(block["accessories"]))
        self.assertEqual(sum(r["house_proxy"] for r in sites), 26)
        self.assertEqual(sum(bool(r["prior"]) for r in sites), 4)
        self.assertEqual(sum(bool(r["address"]) for r in sites), 30)
        self.assertEqual(sum(len(r["aliases"]) for r in sites), 1)
        self.assertEqual(set(block["grade_separated_links"]), {"626105", "650640"})
        self.assertEqual(len(block["roads"]), 11)
        self.assertTrue(s.sh.Polygon(block["ring_en_m"]).is_valid)
