"""R11E transfer safeguards and optional full byte comparison of a local verified selection."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import trial_transfer as tr

SCRATCH = tr.OUT / "sanity-transfer"


class Guards(unittest.TestCase):
    def test_placement_identity(self):
        good = {"id": "A/door", "site": "A"}
        self.assertEqual(tr.by_site([good]), {"A": [good]})
        for objects in ([good, good], [dict(good, site="B")]):
            with self.assertRaisesRegex(ValueError, "placement owner"):
                tr.by_site(objects)

    def test_check_receipt(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            folder = Path(tmp)
            (folder / "finishes").mkdir()
            hashes = {}
            for name in (
                "Automatic.blend",
                "inputs.json",
                "results.json",
                "placements.json",
                "checks.json",
                "finishes/test.png",
            ):
                (folder / name).write_bytes(b"test")
                hashes[name] = tr.digest(b"test")
            with self.assertRaises(FileNotFoundError):
                tr.receipt(folder)
            tr.write(folder / "verified.json", hashes)
            tr.receipt(folder)
            for name in hashes:
                with (
                    self.subTest(name=name),
                    self.assertRaisesRegex(ValueError, "unverified"),
                ):
                    (folder / name).write_bytes(b"edit")
                    tr.receipt(folder)
                (folder / name).write_bytes(b"test")
            tr.write(folder / "blocked.json", {})
            with self.assertRaisesRegex(ValueError, "Blocked"):
                tr.receipt(folder)
            with self.assertRaises(FileExistsError):
                tr.write(folder / "verified.json", {})

    def test_owner_spans_must_be_exact(self):
        batch = {"name": "batch", "ids": ["first", "second"], "count": 4}
        names = tr.np.array(["first", "second", "second", "first"])
        index = {
            "first": {"batch": "batch", "near": [[0, 1], [3, 4]]},
            "second": {"batch": "batch", "near": [[1, 3]]},
        }
        tr.validate_owners(names, batch, index)
        for start in (0, 2):
            wrong = {**index, "second": {"batch": "batch", "near": [[start, 3]]}}
            with self.assertRaisesRegex(ValueError, "span"):
                tr.validate_owners(names, batch, wrong)
        with self.assertRaisesRegex(ValueError, "span"):
            tr.validate_owners(names[[1, 0, 2, 3]], batch, index)

    def test_no_empty_or_truncated_batch(self):
        for n, keep in ((128, [False, False]), (127, [True, False])):
            with self.assertRaisesRegex(ValueError, "residual"):
                tr.filter_triangles(bytes(n), tr.np.array(keep))

    def test_masked_batch_rejects_shifted_mask_and_changed_survivors(self):
        label = "SM_Regional02_0173"
        names = ["first", "installed", "third"]
        batch = {
            "name": label,
            "file": "near.bin",
            "ids": names,
            "count": 3,
            "materials": ["cream"],
            "pivot": [0, 0, 0],
        }
        index = {
            key: {"batch": label, "near": [[n, n + 1]]} for n, key in enumerate(names)
        }
        raw = bytes(range(192))
        prior = raw[:36] + raw[72:132] + raw[156:184] + raw[188:]
        original = dict(batch, digest=tr.digest(raw))
        previous = dict(
            batch,
            removed=["installed"],
            near_sha=tr.digest(raw),
            new_near_sha=tr.digest(prior),
        )
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with (
            tempfile.TemporaryDirectory(dir=SCRATCH) as tmp,
            patch.object(tr, "EXPORT", Path(tmp)),
            patch.object(tr, "WORK", Path(tmp)),
        ):
            folder = Path(tmp) / "0173"
            folder.mkdir()
            tr.write(Path(tmp) / "near.bin", raw)
            tr.np.savez(folder / "owners.npz", near=names)
            tr.write(folder / "beforeNear.mask", bytes([1, 0, 1]))
            tr.write(folder / "neighbor.bin", prior)
            args = (batch, ["first"], original, index, previous)
            plan, output = tr.residual(*args)
            self.assertEqual(output, raw[72:108] + raw[156:180] + raw[188:])
            self.assertEqual(plan["near_asset"], "/Game/R3a/SM_Neighbors_0173")
            with self.assertRaisesRegex(ValueError, "Missing cut owners"):
                tr.residual(batch, ["installed"], original, index, previous)
            (folder / "neighbor.bin").write_bytes(prior[::-1])
            with self.assertRaisesRegex(ValueError, "Changed R3a buffer"):
                tr.residual(*args)
            (folder / "neighbor.bin").write_bytes(prior)
            (folder / "beforeNear.mask").write_bytes(bytes([0, 1, 1]))
            with self.assertRaisesRegex(ValueError, "Changed R3a mask"):
                tr.residual(*args)

    def test_source_exclusions(self):
        site = "A"
        plan = {"A": {"plan": {}}}
        base = {
            "candidate": True,
            "zone": "playable",
            "reason": "ordinary",
            "status": "fallback",
            "batch": "SM_Regional02_0145",
        }
        variants = [
            dict(base, batch="SM_Regional02_" + n)
            for n in ("0122", "0123", "0149", "0201", "0166")
        ]
        variants.extend(
            [
                dict(base, status="selected"),
                dict(base, reason="R3 held"),
                dict(base, reason="R3 walk"),
                dict(base, reason="protected mixed batch"),
            ]
        )
        with (
            patch.object(tr, "SOURCES", [("E", "lock", "sha")]),
            patch.object(tr, "load", return_value={site: {}}),
            patch.object(tr, "by_site", return_value={}),
        ):
            for row in variants:
                with (
                    self.subTest(row=row),
                    patch.object(tr, "pinned", side_effect=[{site: row}, [site]]),
                    self.assertRaisesRegex(ValueError, "Protected ID"),
                ):
                    tr.checked_sources(plan, {}, {})


class LocalTransfer(unittest.TestCase):
    def test_all_surviving_bytes_and_materials(self):
        """Compare directly against original streams, skipping both generations of replacements."""
        folder = next(
            (d for d in (tr.OUT, SCRATCH) if (d / "selected/verified.json").is_file()),
            None,
        )
        if not folder:
            self.skipTest("Needs the local R11E verified selection")
        kit, owners = tr.checked_kit(folder / "selected")
        plans, buffers = tr.prepare(owners)
        rows = tr.load(folder / "selected/placements.json")
        self.assertEqual(kit["scenes"][0]["placements"], rows)
        self.assertEqual(kit["meshes"].keys(), {p["mesh"] for p in rows})
        slots = {t[0] for mesh in kit["meshes"].values() for t in mesh["tri"]}
        overrides = {v for p in rows for v in p["overrides"].values()}
        self.assertEqual(kit["materials"].keys(), slots | overrides)
        self.assertEqual(
            owners, {k: label for label, p in plans.items() for k in p["removed"]}
        )
        old = tr.load(tr.WORK / "prepared.json")
        batches = tr.load(tr.EXPORT / "manifest.json")["batches"]
        for label, plan in plans.items():
            no = label[-4:]
            batch = batches[int(no)]
            raw = (tr.EXPORT / batch["file"]).read_bytes()
            with tr.np.load(tr.WORK / no / "owners.npz") as data:
                names = data["near"].tolist()
            skip = set(old.get(label, {}).get("removed", [])) | set(plan["removed"])
            keep = [i for i, name in enumerate(names) if name not in skip]
            self.assertEqual(len(keep), plan["near_after"])
            self.assertEqual(batch["materials"], plan["materials"])
            output = buffers[no]
            self.assertEqual(tr.digest(output), plan["new_near_sha"])
            for offset, width in ((0, 36), (36, 24), (60, 4)):
                src = memoryview(raw)[len(names) * offset :]
                expected = b"".join(src[i * width : (i + 1) * width] for i in keep)
                actual = output[len(keep) * offset : len(keep) * (offset + width)]
                self.assertTrue(actual == expected, (label, offset))
            if (folder / "sites/full/prepared.json").exists():
                self.assertTrue(
                    output == (folder / "sites/full" / no / "neighbor.bin").read_bytes()
                )
        if (folder / "sites/full/prepared.json").exists():
            self.assertEqual(plans, tr.load(folder / "sites/full/prepared.json"))
            self.assertEqual(kit, tr.load(folder / "kit/transfer.json"))


if __name__ == "__main__":
    unittest.main()
