"""Run locally with python -B -m unittest discover -s tools/regional/buildings/production.

Set R12A_LOCAL=1 to exercise the real surveys, geometry, retained owners and caches.
"""

from contextlib import redirect_stdout
from hashlib import sha256
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generate_plan
from production import run
from production.run import batch, describe, fit, inventory, write

WORK = run.HOME / "work"
CHOICE = {"action": "revert", "reason": "Keep earlier porch pending inspection"}
NOTE = dict(source="Test notes", date="2026-03-26", terms="test only", confidence="medium",
            cues={"walls": "brick", "entry": "unknown"},
            features={"dormers": "single", "dormer_color": "dark", "open_end": None})


class Controls(unittest.TestCase):
    def test_retained_linked_frontage(self):
        # Rounded house corner, a side entrance and a full linked street strip.
        house = dict(id="house", box=[-0.002, 0, 12, 8], top=3.75, levels=1,
                     walls={"left": [{"use": "entry"}]})
        record = dict(volumes=[house], decisions=dict(bays=0, entrance_side="left"))
        part = dict(id="strip", linked=True, has_owner=True, eave=14.31,
                    footprint=[[0, 0], [0, -1.37], [12, -1.37], [12, 0]])
        site = dict(auxiliary=[part], neighbors=[])
        self.assertIn("strip", fit.blocked_frontage(site, record, {"home"}))
        self.assertIsNone(fit.blocked_frontage(site, record, {"home", "strip"}))
        self.assertIsNone(fit.blocked_frontage(dict(site, auxiliary=[]), record, {"home"}))
        for change in (dict(eave=2.7), dict(linked=False), dict(has_owner=False),
                       dict(footprint=[[0, 0], [0, -1], [10, -1], [10, 0]]),
                       dict(footprint=[[0, 0], [0, -1], [12, -1], [12, -.6], [5, -.6], [5, 0]]),
                       dict(footprint=[[0, 8], [0, 10], [12, 10], [12, 8]])):
            with self.subTest(change=change):
                self.assertIsNone(fit.blocked_frontage(dict(site, auxiliary=[part | change]),
                                                         record, {"home"}))
        house.update(levels=2, top=6.4)
        part.update(eave=3.6)
        self.assertIn("strip", fit.blocked_frontage(site, record, {"home"}))
        record["decisions"]["bays"] = 2
        self.assertIsNone(fit.blocked_frontage(site, record, {"home"}))

    def test_one_reading(self):
        row = dict(id="VGIN:1", ref="Test_1")
        with self.subTest("original and combination controls"):
            note, extra = fit.reading(row, NOTE)
            self.assertEqual(note["features"], {"dormers": "single"})
            self.assertEqual(extra, {"dormer_color": "dark"})
        for value in ({}, dict(NOTE, confidence="unknown"), dict(NOTE, confidence="low")):
            note, extra = fit.reading(row, value)
            self.assertEqual(extra, {})
            accepted = describe.guidance([row], {row["ref"]: note})[row["ref"]]
            self.assertEqual((accepted["features"], accepted["cues"]), ({}, {}))
        for change in (dict(source=None), dict(terms=""), dict(date=None), dict(id="wrong"),
                       dict(features={"front_wing": "left"}), dict(features={"upper_gallery": True}),
                       dict(cues={"floors": True}), dict(geometry={})):
            with self.assertRaises(ValueError):
                fit.reading(row, NOTE | change)

    def test_shared_approaches(self):
        shape = fit.sh.box(0, 0, 1, 1)
        self.assertEqual(fit.overlaps({"A": shape, "B": fit.sh.box(1, 0, 2, 1)}), {})
        conflicts = fit.overlaps({"A": shape, "B": fit.sh.box(.8, 0, 2, 1),
                                  "C": fit.sh.box(7, 0, 8, 1)})
        self.assertEqual(set(conflicts), {"A", "B"})

    def test_previous_owner_and_decisions_are_guarded(self):
        active = dict(batch="A", operator={}, reading="notes", mesh="original")
        reverted = dict(active, operator=CHOICE, mesh=None)

        def check(old, current, replace=(), drop=()):
            return run.changes({"sites": {"X": old}, "batches": ["A"]},
                               ["A"] if current else [], {"X": current} if current else {},
                               drop, replace)
        self.assertEqual(check(active, reverted)["revised"], ["X"])
        self.assertEqual(check(active, None, drop=["A"])["removed"], ["X"])
        self.assertEqual(check(active, dict(active, mesh="new"), ["X"])["revised"], ["X"])
        release = dict(active, operator={"action": "draft", "reason": "checked"})
        self.assertEqual(check(reverted, release, ["X"])["revised"], ["X"])
        for new in (None, dict(active, mesh=None), dict(active, mesh="new"),
                    dict(active, reading=None), dict(active, batch="B")):
            with self.assertRaises(ValueError):
                check(active, new)
        with self.assertRaises(ValueError):
            check(reverted, active, ["X"])
        with self.assertRaises(ValueError):
            check(reverted, release)

    def test_changed_cached_controls(self):
        WORK.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=WORK) as tmp:
            path = Path(tmp) / "cache.dat"
            fit.store(path, NOTE)
            self.assertEqual(fit.cached(path), NOTE)
            path.write_bytes(path.read_bytes().replace(b"brick", b"white"))
            with self.assertRaisesRegex(ValueError, "Changed draft"):
                fit.cached(path)


def original_clearance():
    """The archived trials stopped after the original 25 cm pass."""
    def unchanged(original, rooms, *args, **kwargs):
        return rooms

    return patch.multiple(generate_plan, _clear_corners=unchanged, _clear_edge=unchanged)


@unittest.skipUnless(os.getenv("R12A_LOCAL") == "1", "Set R12A_LOCAL=1 with pinned local inputs")
class Regional(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        temp = TemporaryDirectory(dir=WORK)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def check_reverted(self, before, after, claimed):
        self.assertLessEqual(claimed, {k for p in before.values() for k in p["removed"]})
        expected = {label: set(p["removed"]) - claimed for label, p in before.items()}
        self.assertEqual(set(after), {label for label, owners in expected.items() if owners})
        for label, plan in after.items():
            self.assertCountEqual(plan["removed"], expected[label])
            self.assertLessEqual(claimed.intersection(before[label]["removed"]), set(plan["retained"]))

    def test_lafayette_direct_from_readings(self):
        from combinations import run as study
        rows = batch.load(describe.LOCK)["sites"]
        notes = batch.load(describe.OBSERVATIONS)
        extras = batch.load(run.HERE.parent / "combinations/cues.json")
        holds = batch.load(describe.HERE / "holds.json")
        target = batch.load(run.HERE.parent / "combinations/assessment.json")["sites"]
        readings, decisions = {}, {}
        for row in rows:
            key, ref = row["id"], row["ref"]
            note = notes["readings"][ref]
            readings[key] = dict(note, source=notes["source"], terms=notes["terms"],
                                 features=note["features"] | extras.get(ref, {}))
            if ref in holds:
                decisions[key] = {"action": "hold", "reason": holds[ref]}
        sites, _ = fit.surveys(rows, self.folder, "study")
        _, _, results, outcomes, _ = fit.build(rows, sites, readings, decisions, self.folder, "study")
        # B21 clears its neighbor after moving both rear corner walls inward 4 mm.
        self.assertEqual(results["B21"][1]["owners"], ["VGIN:2309302"])
        self.assertEqual(results["B21"][1]["triangles"], 1998)
        historical = {k: v[1] for k, v in results.items() if k != "B21"}
        self.assertEqual({k: mesh["triangles"] for k, mesh in historical.items()},
                         {k: row["m10_tri"] for k, row in target.items()})
        self.assertEqual(sum(bool(v.get("hold")) for v in outcomes.values()), 6)
        self.assertEqual(sum(len(mesh["owners"]) for mesh in historical.values()), 43)
        # Replay the frozen two-step study without the later corner correction.
        with original_clearance():
            records, reports, _ = describe.describe(rows, sites, notes["readings"])
        self.assertEqual(reports["VGIN:2309302"]["hold"], "Squared walls would enter a neighbor")
        baseline = {r["ref"]: reports[r["id"]] for r in rows if r["ref"] in target}
        study.replay(rows, sites, records, baseline, reports, extras)
        original, _ = run.geometry.exports(rows, sites, records, holds,
                                           assemble=fit.engine.for_street,
                                           owners_for=fit.wings.ownership)
        self.assertEqual(original.keys(), target.keys())
        for ref in original:
            self.assertEqual(results[ref][1]["sha"], original[ref][1]["sha"], ref)
            self.assertEqual(results[ref][2], original[ref][2], ref)

        # The unfamiliar selections have no claimed strips. Exercise a whole
        # linked family here using the original survey and real near batches.
        def plans_for(exports, prior):
            index = run.residual.evidence()[0]
            owners = {k: index[k]["batch"] for _, mesh, _, _ in exports.values()
                      for k in mesh["owners"]}
            run.remaining(self.folder, owners, prior)
            return batch.load(self.folder / "plans.json")

        before = plans_for(results, {})
        linked = max((v[1] for v in results.values()), key=lambda mesh: len(mesh["owners"]))
        self.assertGreater(len(linked["owners"]), 1)
        decisions[linked["id"]] = CHOICE
        _, _, kept, _, rebuilt = fit.build(rows, sites, readings, decisions, self.folder, "study")
        self.assertEqual(rebuilt, [])
        self.check_reverted(before, plans_for(kept, before), set(linked["owners"]))

    def test_incremental_revert_and_restoration(self):
        root, out = self.folder / "inputs", self.folder / "exports"
        # Recreate the trial before R12B marks these owners as prior selections.
        with patch.object(inventory, "PROFILE", "R12A"):
            inv = inventory.Inventory()
        validate = inventory.validate_batches
        trials = batch.load(inventory.HERE / "trial.json")
        for name, trial in trials.items():
            path = root / name / "batch.json"
            sites = [inv.ticket(name, k) for k in trial["ids"]]
            inventory.write(path, dict(name=name, pins=inv.pins, sites=sites), lock=True)
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), trial["batch_sha256"])

        def build(*names, **kw):
            with patch.object(inventory, "validate_batches", lambda x: validate(x, inv)), \
                    redirect_stdout(io.StringIO()):
                return run.run(names, root, out, **kw)

        first = build("Sunken")
        key = next(k for k, v in first["sites"].items() if v["mesh"])
        label = first["sites"][key]["ref"]
        mesh = out / "geometry" / (label + ".bin")
        modified = mesh.stat().st_mtime_ns
        with patch.object(fit, "draft", wraps=fit.draft) as draft:
            second = build("Franklin", "Sunken")
            self.assertEqual(draft.call_count, 8)
        self.assertEqual(second["changes"]["revised"], [])
        self.assertEqual(mesh.stat().st_mtime_ns, modified)
        all_names = ("Franklin", "Shaw", "Sunken")
        third = build(*all_names)
        self.assertEqual(build(*reversed(all_names)), third)
        recovered = "VGIN:2310718"  # 1417 Sunken Road failed the original path grade check.
        contacts = batch.load(out / "geometry/contacts.json")
        refined = [(ref, path["refined_spacing_m"]) for ref, report in contacts.items()
                   for path in report["paths"] if "refined_spacing_m" in path]
        self.assertEqual(refined, [("Sunken_2310718", 0.25)])
        path, = contacts["Sunken_2310718"]["paths"]
        self.assertGreater(path["lift_mm"][0], 0)
        self.assertLess(path["lift_mm"][1], 35)
        self.assertEqual(third["sites"][recovered]["outcome"]["triangles"], 2688)
        exports = {k for k, v in third["sites"].items() if v["mesh"]}
        shaw = "VGIN:2317722"
        self.assertEqual(third["sites"].keys() - exports, {
            "VGIN:2310678", "VGIN:2310858", "VGIN:2310912", "VGIN:2317718"})
        self.assertEqual(len(exports - {recovered, shaw}), 18)
        # 707 Shaw's 26 cm retreat clears the skewed right neighbor.
        # Check the house and its yard stair in the same frame as the survey.
        draft = third["sites"][shaw]
        self.assertEqual(draft["outcome"]["owners"], [shaw])
        self.assertEqual(draft["outcome"]["triangles"], 1560)
        site = batch.load(out / "sites.json")[shaw]
        record = batch.load(out / "descriptions.json")[shaw]
        self.assertEqual(record["volumes"][0]["box"], [-0.545, 0, 5.4, 12.98])
        self.assertEqual(record["decisions"]["outline_iou"], 0.9187)
        contact = contacts[draft["ref"]]
        self.assertEqual(contact["paths"], [])
        stair, = contact["stairs"].values()
        self.assertEqual(stair["surface"], "yard")
        self.assertGreater(contact["openings"]["min_cover_above_grade_m"], 0)
        occupied = run.geometry.footprint(fit.engine.for_street(site, record), [])
        a, b = site["frame"]["right"]
        neighbors = run.geometry.affine_transform(
            generate_plan.obstacles(site), [a, -b, b, a, *site["frame"]["origin"][:2]])
        self.assertGreater(occupied.distance(neighbors), 0)
        screened = third["sites"]["VGIN:2310678"]["outcome"]
        self.assertEqual(screened["stage"], "frontage")
        self.assertIn("VGIN:2310672", screened["hold"])
        before = batch.load(out / "residual/plans.json")
        claimed = set(third["sites"][key]["outcome"]["owners"])
        franklin = {k for site in third["sites"].values()
                    if site["batch"] == "Franklin" and site["mesh"]
                    for k in site["outcome"]["owners"]}
        self.assertTrue(franklin)
        shared = "SM_Regional02_0118"
        self.assertLessEqual(franklin | claimed, set(before[shared]["removed"]))
        decisions = root / "Sunken/decisions.json"
        write(decisions, {key: CHOICE})
        with patch.object(fit, "draft", side_effect=AssertionError("unnecessary fit")):
            reverted = build(*all_names)
            self.assertEqual(reverted["changes"]["revised"], [key])
            self.assertFalse(mesh.exists())
            self.assertNotIn(label, batch.load(out / "geometry/manifest.json"))
            after = batch.load(out / "residual/plans.json")
            self.check_reverted(before, after, claimed)
            self.assertLessEqual(franklin, set(after[shared]["removed"]))
            decisions.unlink()
            with self.assertRaisesRegex(ValueError, "Missing earlier decision"):
                build(*all_names)
            write(decisions, {key: dict(action="draft", reason="Checked")})
            with self.assertRaisesRegex(ValueError, "--replace"):
                build(*all_names)
            restored = build(*all_names, replace=[key])
            self.assertEqual(restored["sites"][key]["mesh"], third["sites"][key]["mesh"])
            self.assertEqual(restored["files"]["residual/plans.json"], third["files"]["residual/plans.json"])
        with patch.object(fit, "draft", wraps=fit.draft) as draft:
            write(root / "Sunken/readings.json", {key: NOTE})
            revised = build(*all_names, replace=[key])
            self.assertEqual(draft.call_count, 1)
            self.assertEqual(revised["changes"]["revised"], [key])
        with self.assertRaisesRegex(ValueError, "--drop"):
            build("Sunken")
        emptied = build(drop=all_names)
        self.assertEqual(emptied["sites"], {})
        self.assertEqual(batch.load(out / "residual/plans.json"), {})
        self.assertFalse(list((out / "geometry").glob("*.bin")))
        self.assertFalse(list((out / "residual").glob("*.bin")))

        # Replaying the recorded decisions must preserve the 15 reviewed R12A drafts.
        (root / "Sunken/readings.json").unlink()
        for name, trial in trials.items():
            write(root / name / "decisions.json", trial["decisions"])
        current = build(*all_names)["sites"]
        reviewed = exports - {recovered, shaw, "VGIN:2310651", "VGIN:2310758", "VGIN:2310783"}
        self.assertEqual({k for k, v in current.items() if v["mesh"]}, reviewed | {shaw})
        # Fresh output keeps current cached drafts out of the historical replay.
        out = self.folder / "historical"
        with original_clearance():
            replay = build(*all_names)["sites"]
        self.assertEqual(replay[shaw]["outcome"]["hold"], "Squared walls would enter a neighbor")
        self.assertEqual({k for k, v in replay.items() if v["mesh"]}, reviewed)
        for k in reviewed:
            self.assertEqual(replay[k]["mesh"], current[k]["mesh"], k)
        self.assertEqual(replay[recovered]["outcome"]["stage"], "hold")
        self.assertEqual(sum(v["outcome"]["triangles"] for v in replay.values() if v["mesh"]), 29080)
        write(out / "descriptions.json", {"manual": True})
        with self.assertRaisesRegex(ValueError, "manually edited"):
            build("Sunken")


if __name__ == "__main__":
    unittest.main()
