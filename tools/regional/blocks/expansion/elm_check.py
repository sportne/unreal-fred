"""Read-only checks against the original Elm adoption receipts. Requires NumPy.

elm.json uses the Phase 2 stable material sort in R3a/index_batches.py, including
the original owners from parts 0009 and 0010. Verify every surviving owner's
three streams against the independent hashes in Saved/elm/adoption/prepared.json.
"""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import regional as r

ADOPTION = r.ROOT / "Saved/elm/adoption"


def streams(data):
    n = len(data) // 64
    return (
        np.frombuffer(data, "<f4", 9 * n).reshape(n, 3, 3),
        np.frombuffer(data, "<f4", 6 * n, 36 * n).reshape(n, 3, 2),
        np.frombuffer(data, "<i4", n, 60 * n),
    )


class ElmNeighbors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.batches = json.loads((ADOPTION / "prepared.json").read_bytes())
        cls.adopted = json.loads((ADOPTION / "verify.json").read_bytes())["batches"]

    def tearDown(self):
        r.configure([])

    def test_owner_receipts(self):
        index = r.catalog()[0]
        self.assertEqual(set(self.batches), set(r.elm()))
        for name, receipt in self.batches.items():
            mesh, removed = r.installed(name)
            b, paths, raw = r.packed(name)
            installed = self.adopted[name[-4:]]
            self.assertEqual(mesh, "SM_Neighbors_" + name[-4:])
            self.assertEqual(r.elm()[name]["actor"], installed["near"])
            self.assertEqual(b["ids"], receipt["ids"])
            self.assertEqual(b["materials"], receipt["materials"])
            self.assertEqual(paths, [p.split(".")[0] for p in installed["Near"][0]["materials"]])
            self.assertEqual(removed, set(b["ids"]) - receipt["neighbors"].keys())
            self.assertFalse(set(b["ids"]) & r.context._sources()[0].keys())
            xyz, uv, slots = streams(raw)
            for key, (near, _) in receipt["neighbors"].items():
                spans = index[key]["near"]
                payload = b"".join(
                    values[a:z].tobytes() for values in (xyz, uv, slots) for a, z in spans
                )
                self.assertEqual(r.digest(payload), near, key)
                batch, faces = r.source(key)
                self.assertEqual(batch, name)
                vertices, _, materials = streams(payload)
                expected = (vertices + b["pivot"]) / [100, -100, 100] + [0, 0, 10]
                np.testing.assert_array_equal([tri for _, tri, _ in faces], expected)
                self.assertEqual(
                    [(mat, path) for mat, _, path in faces],
                    [(receipt["materials"][i], paths[i]) for i in materials],
                )

    def test_protected_or_duplicate_aborts_whole_selection(self):
        for receipt in self.batches.values():
            valid = next(iter(receipt["neighbors"]))
            for key in set(receipt["ids"]) - receipt["neighbors"].keys():
                with self.assertRaises(ValueError):
                    r.source(key)
                with self.assertRaises(ValueError):
                    r.configure([valid, key])
                self.assertFalse(r.HIDE)
                self.assertFalse(list(r.placements()))
            with self.assertRaises(ValueError):
                r.configure([valid, valid])
            self.assertFalse(r.HIDE)

    def test_two_cuts_per_batch(self):
        chosen = [key for b in self.batches.values() for key in sorted(b["neighbors"])[:2]]
        self.assertEqual(r.configure(chosen), ["SM_Neighbors_" + n[-4:] for n in self.batches])
        placed = {p["id"]: p for p in r.placements()}
        geometry = r.geometry()
        self.assertEqual(set(placed), set(geometry))
        self.assertEqual(len(placed), len(self.batches))
        for name, receipt in self.batches.items():
            key = "Shared_" + name[-4:]
            self.assertEqual(placed[key]["xyz_cm"], receipt["pivot"])
            self.assertEqual(placed[key]["rotation"], [0, 0, 0])
            self.assertEqual(placed[key]["scale"], [1, 1, 1])
            # Reconstruct the installed neighbor order independently of residual().
            batch, paths, _ = r.packed(name)
            owner = np.full(batch["count"], "", dtype="<U16")
            for k in receipt["neighbors"]:
                for a, z in r.catalog()[0][k]["near"]:
                    owner[a:z] = k
            keep = ~np.isin(owner[owner != ""], chosen)
            installed = (ADOPTION / name[-4:] / "neighbor.bin").read_bytes()
            self.assertEqual(r.digest(installed), receipt["new_near_sha"])
            xyz, uv, slots = streams(installed)
            self.assertEqual(set(geometry[key]), {paths[i] for i in slots[keep]})
            for mat, faces in geometry[key].items():
                mask = keep & (slots == paths.index(mat))
                points, tex, tint = map(np.asarray, zip(*faces))
                self.assertEqual(points.tobytes(), xyz[mask].tobytes())
                self.assertEqual(tex.tobytes(), uv[mask].tobytes())
                self.assertFalse(tint.any())

    def test_no_empty_actor(self):
        receipt = self.batches["SM_Regional02_0123"]
        self.assertEqual(r.configure(receipt["neighbors"]), ["SM_Neighbors_0123"])
        self.assertFalse(list(r.placements()))
        self.assertFalse(r.geometry())


if __name__ == "__main__":
    unittest.main()
