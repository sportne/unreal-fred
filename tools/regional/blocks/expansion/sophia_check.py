"""Check the Sophia hotel, edited export and riverside boundaries."""

import json
import sys
import unittest
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from district import loops
from expansion import pfronts
from expansion import regional as r
from expansion.public import np, sh
from hanover.building_check import intersections


def triangles(owner, material=None):
    mesh, _ = pfronts.group.build(f"VGIN:{owner}")
    faces = mesh.values() if material is None else (mesh[material],)
    xyz = np.asarray([t for group in faces for t, _, _ in group], dtype="<f4")
    return xyz * [0.01, -0.01, 0.01]


class SophiaHotel(unittest.TestCase):
    def test_dormers(self):
        c = pfronts.c
        slate = triangles(2317233, c.SLATE)
        sills = triangles(2317233, c.LIB + "pale")
        for k in range(9):
            # Sample just off the little gable ridge to avoid shared edges.
            v = 257.7 + 5.025 * k + 0.03

            def heights(mesh, u):
                return sorted(intersections(mesh, np.array(c.xyz(u, v, 0)), [0, 0, 1]))

            slope, cap = heights(slate, -89.06)
            bottom, top = heights(sills, -89.06)
            self.assertLess(bottom, slope)
            self.assertLess(slope, top)
            # The little ridge must terminate inside the main slope.
            back, roof = heights(slate, -85.20)
            self.assertAlmostEqual(back, cap, delta=0.001)
            self.assertGreater(roof, cap)

    def test_gallery_access(self):
        panels = pfronts.panels("VGIN:2317233")
        self.assertEqual(
            {p.indices for p in panels if p.indices[0] == 2},
            {(2, k, f) for k in range(12) for f in range(3)},
        )
        decks = {owner: triangles(owner) for owner in (2317225, 2317232)}
        served = set()
        for p in panels:
            if p.mat != "BalconyDoor":
                continue
            i, k, floor = p.indices
            self.assertEqual(i, 2)
            self.assertGreater(p.depth, 0.15)
            owner = 2317225 if k < 6 else 2317232
            for x in (-0.45 * p.w, 0, 0.45 * p.w):
                for depth in (0.22, 1.0):
                    origin = np.array(p.pt(x, 0, p.depth + depth))
                    hits = intersections(decks[owner], origin, [0, 0, 1])
                    self.assertAlmostEqual(
                        max(z for z in hits if z < 0), -0.05, delta=0.001
                    )
                    self.assertGreater(min(z for z in hits if z >= 0), p.h + 0.227)
            served.add((owner, floor))
        self.assertEqual(served, {(owner, f) for owner in decks for f in range(3)})


class SophiaPreview(unittest.TestCase):
    def test_edited_neighbors(self):
        self.addCleanup(r.configure, [])
        name = "SM_Regional02_0201"
        batch, paths, raw = r.packed(name)
        export = r.ROOT / "Saved/stream03/buildings/published/export"
        self.assertEqual(raw, (export / batch["file"]).read_bytes())
        receipt = json.loads((r.ROLL / "R1/ue_report.json").read_bytes())["sophia"]
        self.assertEqual(receipt["edited_ids"], ["VGIN:2317466"])
        self.assertEqual(r.digest(raw), receipt["digest"])
        self.assertEqual(r.installed(name), (name, frozenset()))
        actor = r.catalog()[3][name]
        self.assertEqual(actor["mesh"], f"/Game/World/Regional/Source/Meshes/{name}.{name}")
        self.assertEqual(actor["tri"], batch["count"])
        self.assertEqual(batch["pivot"], [6100, -16200, -100])
        spans = json.loads((r.HERE / "sophia.json").read_bytes())
        hv = {"VGIN:2324641"}
        j = {"VGIN:2317499", "VGIN:2317492", "VGIN:2317463"}
        hulls = {
            key: sh.MultiPoint([p[:2] for _, tri, _ in r.source(key)[1] for p in tri]).convex_hull
            for key in spans
        }
        streets = {}
        for block in ("ij", "ik"):
            streets.update(json.loads((r.HERE / f"{block}street.json").read_bytes())["streets"])
        owners = {
            label: {key for key, hull in hulls.items() if sh.Polygon(ring).covers(hull)}
            for label, ring in loops(streets)
        }
        ij, ik = owners["IJ"], owners["IK"]
        self.assertEqual((len(ij), len(ik)), (8, 9))
        protected = set(spans) - (j | hv | ij | ik)
        self.assertEqual(protected, {"VGIN:2317466", "VGIN:2317407", "VGIN:2317371"})
        for key in protected:
            with self.assertRaisesRegex(ValueError, "101 Amelia"):
                r.configure([2324641, key])
            self.assertFalse(r.HIDE)

        n = batch["count"]
        xyz = np.frombuffer(raw, "<f4", 9*n).reshape(n, 3, 3)
        uv = np.frombuffer(raw, "<f4", 6*n, 36*n).reshape(n, 3, 2)
        slots = np.frombuffer(raw, "<i4", n, 60*n)

        def check_cut(cuts):
            self.assertEqual(r.configure(cuts), [name])
            placement, = r.placements()
            self.assertEqual(placement["id"], "Shared_0201")
            self.assertEqual(placement["mesh"], "Shared_0201")
            self.assertEqual(placement["rotation"], [0, 0, 0])
            self.assertEqual(placement["scale"], [1, 1, 1])
            self.assertEqual(placement["xyz_cm"], batch["pivot"])
            keep = np.zeros(batch["count"], dtype=bool)
            for key in set(spans) - cuts:
                for first, end in spans[key]:
                    keep[first:end] = True
            shape = r.geometry()["Shared_0201"]
            self.assertEqual(set(shape), {paths[i] for i in slots[keep]})
            for path, faces in shape.items():
                mask = keep & (slots == paths.index(path))
                points, tex, _ = zip(*faces)
                self.assertEqual(np.asarray(points).tobytes(), xyz[mask].tobytes())
                self.assertEqual(np.asarray(tex).tobytes(), uv[mask].tobytes())

        groups = (hv, j, ij, ik)
        for size in range(1, len(groups) + 1):
            for selected in combinations(groups, size):
                with self.subTest(cuts=selected):
                    check_cut(set.union(*selected))


if __name__ == "__main__":
    unittest.main()
