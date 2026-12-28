"""M9 offline checks. The synthetic tests do not fit the locked sites."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import approach, generator
from automatic.test_approach import projected
from automatic.test_generator import street
from rehearsal import contacts, geometry, residual
from wolfe import geometry as wolfe

np, sh = geometry.np, geometry.sh


def patch_surface(left, front, right, back, height):
    a, b = (left, front, height), (right, front, height)
    c, d = (right, back, height), (left, back, height)
    return np.array([(a, b, c), (a, c, d)])


def layers(edge=-3.55):
    return {
        "ground": patch_surface(-20, -20, 25, 30, -0.34),
        "SiteSlab": patch_surface(-20, -5.2, 25, edge, -0.33),
    }


def fixture(width=9.7, **kw):
    site = dict(street(width), front_span=[0, width], walk_material="SiteSlab",
                address="1 Test", street="Test")
    return generator.generate(site, kw)


class Surface(unittest.TestCase):
    def test_edge_on_either_side_of_nominal_walk(self):
        model = fixture(entry="paired")
        original = deepcopy(model)
        for edge in (-3.55, -3.45):
            walks, reports = contacts.paving(model, layers(edge))
            self.assertEqual(len(walks), 4)
            self.assertEqual(len(reports), 2)
            for row in reports:
                self.assertEqual(row["nominal_overlap_mm"], [round((edge + 3.5) * 1000)] * 2)
                self.assertEqual(row["overlap_mm"], 8.0)
                self.assertGreater(row["min_embed_mm"], 0)
                self.assertEqual({p[1] for p in row["joint"]}, {edge})
        self.assertEqual(model, original)

    def test_extra_station_clears_short_change_but_rejects_a_steep_bank(self):
        model = fixture()
        for height in (0.012, 0.18):
            ground = patch_surface(-10, -3.5, 25, -3.38, -0.34)
            ground[:, :, 2] += height * (ground[:, :, 1] + 3.5) / 0.12
            surfaces = {
                "ground": np.concatenate([ground, patch_surface(-10, -3.38, 25, 20, -0.34 + height)]),
                "SiteSlab": patch_surface(-10, -5.2, 25, -3.5, -0.34),
            }
            if height > 0.12:
                with self.assertRaisesRegex(ValueError, "slope|grade"):
                    contacts.paving(model, surfaces)
            else:
                _, (report,) = contacts.paving(model, surfaces)
                self.assertTrue(report["extra_station"])
                self.assertGreater(report["lift_mm"][0], 0)

    def test_tiny_slab_end_is_reclipped_without_moving_the_door_axis(self):
        model = fixture()
        (left, y, right, _), = model["site"]["surround"]["paving"]
        z = -0.34
        a, b = (left, -5.2, z), (right, -5.2, z)
        c, d, e = (right, y, z), (left + 0.00012, y, z), (left, y - 0.01, z)
        surfaces = layers()
        surfaces["SiteSlab"] = np.array([(a, b, c), (a, c, d), (a, d, e)])
        _, (report,) = contacts.paving(model, surfaces)
        self.assertEqual(report["inset_each_side_mm"], 5)
        start, end = report["joint"]
        self.assertAlmostEqual(start[0] + end[0], left + right)
        self.assertAlmostEqual(end[0] - start[0], right - left - 0.01)
        self.assertLess(report["steepest_deg"], 44.765)

    def test_lost_slab_and_guarded_approach(self):
        model = fixture(porch="full")
        partial = layers()
        partial.pop("SiteSlab")
        with self.assertRaisesRegex(ValueError, "Missing measured"):
            contacts.paving(model, partial)
        (door,), (pad,) = model["design"]["doors"], model["design"]["landings"]
        x, y = pad["toe"]
        model["site"]["neighbors"] = [{"id": "neighbor", "has_owner": True,
            "footprint": list(sh.box(x + 0.36, y - 0.8, x + 1, y - 0.7).exterior.coords)}]
        with self.assertRaisesRegex(ValueError, "neighbor"):
            contacts.approach(model, door, pad, partial["ground"], None)

    def test_grade_must_support_all_lanes(self):
        model = fixture()
        (door,), (pad,) = model["design"]["doors"], model["design"]["landings"]
        x, _ = pad["toe"]
        ground = patch_surface(x - 0.39, -12, x + 1, 0, -0.34)
        with self.assertRaisesRegex(ValueError, "Missing support"):
            contacts.approach(model, door, pad, ground, None)

    def test_short_yard_does_not_spawn_on_a_curb(self):
        model = fixture()
        (door,), (pad,) = model["design"]["doors"], model["design"]["landings"]
        x, y = pad["toe"]
        ground = layers()["ground"]
        traffic = sh.box(x - 8, y - 4, x + 8, y - 1.15)
        run = contacts.approach(model, door, pad, ground, None, traffic)
        self.assertEqual(run["surface"], "yard")
        self.assertAlmostEqual(run["length_m"], 0.715)
        with self.assertRaisesRegex(ValueError, "clear yard"):
            contacts.approach(model, door, pad, ground, None, traffic.buffer(0.36))
        with self.assertRaisesRegex(ValueError, "Paving enters"):
            contacts.approach(model, door, pad, ground, ground, traffic)

    def test_lost_contact_or_buried_window_cannot_be_hidden_by_a_good_entrance(self):
        model = fixture()
        parts = {p["id"]: p for p in model["economy"]}
        ground = layers()["ground"]
        before = contacts.openings(model, ground, parts)
        self.assertGreater(before["min_cover_above_grade_m"], 0)
        part = parts[model["design"]["windows"][0]["id"]]
        part["loc"][2] = -0.5
        with self.assertRaisesRegex(ValueError, "Window foot"):
            contacts.openings(model, ground, parts)

    def test_moved_last_tread_is_detected(self):
        model = fixture()
        (door,), (pad,) = model["design"]["doors"], model["design"]["landings"]
        rows = {p["id"]: p for p in model["economy"]}
        contacts.steps(door, pad, rows, layers()["ground"], None)
        rows[door["id"] + "/steps/step/1"]["loc"][0] += 0.002
        with self.assertRaisesRegex(ValueError, "Shifted"):
            contacts.steps(door, pad, rows, layers()["ground"], None)

    def test_assembly_contacts_are_not_any_shared_boundary(self):
        shapes = {"a": sh.box(0, 0, 8, 4), "b": sh.box(8, 0, 9, 1)}
        self.assertFalse(geometry.intersections(shapes))
        shapes["c"] = sh.box(1, 3.9, 3, 6)
        self.assertEqual(set(geometry.intersections(shapes)), {"a", "c"})

    @unittest.skipUnless((residual.ROLLOUT / "R9/kit/transfer.json").exists(), "Local stock kit")
    def test_projected_garage_and_recess_keep_separate_approaches(self):
        site = dict(projected(), address="1 Test", street="Test", walk_material="SiteSlab")
        model = approach.refine(site, {"porch": "partial"},
                                dict(steps="left", projection="right", garage="right"))
        with patch.object(contacts, "surfaces", return_value=layers()):
            output, footprint = geometry.bake(site, model["record"], {"synthetic": "batch"}, wolfe.stock())
        raw, row, entry, report = output
        self.assertTrue(footprint.is_valid)
        self.assertEqual(len(raw), row["triangles"] * 64)
        modes = {d.get("role", "entry"): report["stairs"][d["id"]]["surface"]
                 for d in entry["design"]["doors"]}
        self.assertEqual(modes, {"entry": "walk", "garage": "yard"})
        self.assertEqual(len(report["paths"]), 1)


class Ownership(unittest.TestCase):
    def setUp(self):
        labels = {"house": "SM_Regional02_0135", "strip": "SM_Regional02_0136"}
        self.labels = labels
        self.index = {k: {"batch": label, "near": [[0, 1]]} for k, label in labels.items()}
        self.inventory = {k: dict(batch=label, status="fallback", reason="ordinary")
                          for k, label in labels.items()}
        self.links = {"strip": ("house", False)}
        self.site = dict(id="house", owner=self.index["house"], neighbors=[], auxiliary=[
            dict(id="strip", has_owner=True, inventory_parent="house", linked=True, addressed=False)
        ])

    def owners(self, **decisions):
        return residual.ownership(self.site, {"decisions": decisions}, {"house"},
                                  (self.index, self.inventory, self.links))

    def test_explicit_claim_only_across_batch_boundary(self):
        self.assertEqual(self.owners(), {"house": self.labels["house"]})
        self.assertEqual(self.owners(porch_id="strip"), self.labels)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.owners(consumed_ids=["strip"])
        self.inventory["strip"]["status"] = "selected"
        with self.assertRaisesRegex(ValueError, "Protected"):
            self.owners(porch_id="strip")

    def test_unmodeled_stoop_never_cuts_a_near_owner(self):
        del self.index["strip"]
        self.site["auxiliary"][0]["has_owner"] = False
        self.assertEqual(self.owners(consumed_ids=["strip"]), {"house": self.labels["house"]})
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.owners(porch_id="strip")

    def test_observed_neighbor_link_is_not_enough(self):
        for link in [("house", True), ("elsewhere", False)]:
            self.links["strip"] = link
            with self.assertRaisesRegex(ValueError, "Unrelated"):
                self.owners(porch_id="strip")

    def test_protect_earlier_authored_batches(self):
        self.index["house"]["batch"] = self.inventory["house"]["batch"] = "SM_Regional02_0122"
        with self.assertRaisesRegex(ValueError, "Protected"):
            self.owners()


@unittest.skipUnless((residual.OUT / "plans.json").exists(), "Run M9 geometry and residual first")
class Replay(unittest.TestCase):
    def test_recesses_have_jambs_and_heads_but_no_wall_over_the_aperture(self):
        """Reproject each actual baked wall onto its insert plane. Units are metres."""
        _, sites, records = residual.inputs()
        for ref, row in residual.batch.load(residual.GEO / "manifest.json").items():
            key = row["id"]
            model = generator.assemble(sites[key], records[key])
            parts = {p["id"]: p for p in model["economy"]}
            raw = (residual.GEO / (ref + ".bin")).read_bytes()
            xyz = np.frombuffer(raw, "<f4", row["triangles"] * 9).reshape(-1, 3, 3)
            a, b = sites[key]["frame"]["right"]
            local = xyz / wolfe.UE @ [[a, -b, 0], [b, a, 0], [0, 0, 1]]
            for d in model["design"]["windows"] + model["design"]["doors"]:
                host = parts[d["id"]]
                faces = model["definitions"][host["mesh"]]
                returns = np.array([vs for slot, vs, _ in faces
                                    if slot == "dark" and {p[1] for p in vs} == {0, d["depth"]}])
                self.assertEqual(returns.shape, (3, 4, 3), d["id"])
                self.assertGreater(d["depth"], 0.06)
                lo, hi = returns.min((0, 1)), returns.max((0, 1))
                plane = (local - host["loc"]) @ wolfe.axes(host).T
                for face in returns:
                    # Both triangles of the head and each jamb reach the actual frame.
                    for triangle in face[wolfe.triangulate(face)]:
                        delta = abs(plane - triangle).max((1, 2))
                        self.assertLess(delta.min(), 1e-5, d["id"])
                on_wall = (abs(plane[:, :, 1]) < 1e-5).all(1)
                outer = sh.polygons(plane[on_wall][:, :, [0, 2]])
                aperture = sh.box(lo[0] + 0.005, lo[2] + 0.005, hi[0] - 0.005, hi[2] - 0.005)
                self.assertLess(sh.area(sh.intersection(outer, aperture)).sum(), 1e-4, d["id"])

    def test_all_holds_survive_and_all_filtered_faces_reproduce(self):
        load = residual.batch.load
        audit = load(residual.GEO / "audit.json")
        self.assertEqual(audit["inputs"], {p.name: residual.digest(p) for p in residual.INPUTS})
        manifest = load(residual.GEO / "manifest.json")
        owners = residual.checked_owners(manifest, audit["outcomes"], *residual.inputs(), residual.evidence())
        plans, buffers = residual.prepare(owners)
        self.assertEqual(plans, load(residual.OUT / "plans.json"))
        for label, plan in plans.items():
            self.assertEqual(buffers[label[-4:]], (residual.OUT / (label + ".bin")).read_bytes())
            self.assertFalse(set(plan["retained"]) & owners.keys())
            self.assertTrue(set(plan["roof_probes"]) <= set(plan["retained"]))
        held = {v["id"] for v in audit["outcomes"].values() if v.get("hold")}
        lock = load(residual.INPUTS[0])
        allowed = {s["id"] for s in lock["sites"]} - held
        allowed.update(part for s in lock["sites"] if s["id"] not in held for part in s["auxiliary_ids"])
        self.assertTrue(owners.keys() <= allowed)

    def test_actual_bakes_have_finite_uvs_no_unused_faces_and_checked_doors(self):
        load = residual.batch.load
        reports = load(residual.GEO / "contacts.json")
        entries = load(residual.GEO / "entries.json")
        manifest = load(residual.GEO / "manifest.json")
        self.assertEqual(reports.keys(), entries.keys())
        self.assertEqual(reports.keys(), manifest.keys())
        for ref, row in manifest.items():
            raw = (residual.GEO / (ref + ".bin")).read_bytes()
            n = row["triangles"]
            self.assertEqual(len(raw), n * 64)
            self.assertTrue(np.isfinite(np.frombuffer(raw, "<f4", n * 15)).all())
            ids = np.frombuffer(raw, "<i4", n, n * 60)
            self.assertEqual(set(ids), set(range(len(row["slots"]))))
            self.assertEqual({d["id"] for d in entries[ref]["design"]["doors"]},
                             reports[ref]["stairs"].keys())
            self.assertEqual({p["door"] for p in reports[ref]["paths"]},
                             {k for k, s in reports[ref]["stairs"].items() if s["surface"] == "walk"})
