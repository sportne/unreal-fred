"""A duplicate inventory address is insufficient without a matching observed porch."""

from copy import deepcopy
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic.test_generator import neighbor, street
from production import fit
from rehearsal import contacts, residual
from rehearsal.test_export import layers


class DuplicatePorch(TestCase):
    def setUp(self):
        self.parent = dict(kind="building", id="B:synthetic", addresses=["1 Test Street"])
        self.child = dict(kind="part", source_feature="other", parent="B:synthetic",
                          addresses=["1 Test Street"], mass={"provisional": False})
        self.labels = {"synthetic": "SM_Regional02_0135", "other": "SM_Regional02_0136"}
        index = {k: dict(batch=v, near=[[0, 1]]) for k, v in self.labels.items()}
        inventory = {k: dict(batch=v, status="fallback", reason="ordinary")
                     for k, v in self.labels.items()}
        self.sources = index, inventory, {"other": ("synthetic", True)}
        self.part = neighbor([[.4, 0], [.4, -1.9], [6.8, -1.9], [6.8, 0]], linked=True,
                             addressed=True, has_owner=True, inventory_parent="synthetic")
        self.site = dict(street(), address="1 Test Street", owner=index["synthetic"],
                         eligible_sides=["left", "right", "rear"], auxiliary=[self.part],
                         street="Test St", walk_material="SiteSlab", front_span=[0, 7.2])
        self.row = dict(id="synthetic", ref="unit", address="1 Test Street", auxiliary_ids=["other"])
        self.note = dict(cues=dict(floors=2, porch="full"), date="2026-03-26",
                         confidence="medium", source="Test", terms="Test only")
        self.principals = {"synthetic"}
        self.enterContext(patch.object(residual, "evidence", return_value=self.sources))
        self.enterContext(patch.object(residual, "_inventory_links", side_effect=lambda: (
            self.sources[2], residual._duplicate_addresses([self.parent, self.child]))))

    def draft(self):
        with patch.object(contacts, "surfaces", return_value=layers()), patch.object(residual, "write"):
            return fit.draft(self.row, self.site, self.note, self.principals,
                             fit.geometry.wolfe.stock(), Path("test.dat"))

    def test_exact_duplicate_bakes_one_entrance_and_keeps_original_flags(self):
        before = deepcopy(self.site)
        result = self.draft()
        self.assertEqual(self.site, before)
        self.assertEqual(result["mesh"]["owners"], list(self.labels))
        self.assertEqual(len(result["entry"]["design"]["doors"]), 1)
        self.assertEqual(len(result["contact"]["paths"]), 1)
        self.assertEqual(residual.ownership(self.site, result["record"], self.principals,
                                            self.sources), self.labels)

    def test_separate_units_aliases_and_provisional_parts_are_excluded(self):
        for unit in (self.child, self.parent):
            for addresses in ([], ["1 Test Street A"], ["1 Test Street", "1 Test Street B"]):
                with self.subTest(addresses=addresses), patch.dict(unit, addresses=addresses):
                    self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)
        with patch.dict(self.row, aliases=["1 Test Street B"]):
            self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)
        self.child["mass"]["provisional"] = True
        self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)

    def test_observation_and_exclusive_frontage_required(self):
        for changes in (dict(porch="partial"), dict(entry="paired"), dict(floors=1)):
            with self.subTest(changes=changes), patch.dict(self.note["cues"], changes):
                self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)
        for features in (dict(garage="right"), dict(upper_entry="left"), dict(front_room="glazed"),
                         dict(upper_gallery="open"), dict(front_wing=fit.wings.ROOM)):
            with self.subTest(features=features), patch.dict(self.note, features=features):
                self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)
        for changes in (dict(eave=6), dict(linked=False), dict(inventory_parent="another"),
                        dict(has_owner=False)):
            with self.subTest(changes=changes), patch.dict(self.part, changes):
                self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)
        with patch.dict(self.site, neighbors=[dict(self.part, id="second")]):
            self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)
        self.principals.add("other")
        self.assertEqual(self.draft()["record"]["hold"], fit.returns.BLOCKED)

    def test_ownership_rechecks_address_wall_canopy_and_single_door(self):
        record = self.draft()["record"]
        room = record["volumes"][0]
        for obj, changes in ((self.child, dict(addresses=["2 Test Street"])),
                             (record["evidence"]["observed"], dict(porch="partial")),
                             (record["attachments"]["porch"], dict(depth=.5)),
                             (room, dict(box=[0, .4, 7.2, 13])),
                             (room["walls"], dict(left=[dict(use="entry", at=[3])]))):
            with self.subTest(changes=changes), patch.dict(obj, changes), self.assertRaises(ValueError):
                residual.ownership(self.site, record, self.principals, self.sources)
