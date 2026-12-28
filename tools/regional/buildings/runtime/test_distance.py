"""Offline checks for the four Wolfe render LODs. No editor session."""

import sys
import unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import distance as d
from wolfe.test_geometry import unpack

g, np, sh = d.g, d.np, d.g.sh


def faces(raw, record, replace=None):
    xyz, uv, ids = unpack(raw)
    slots = [(replace or {}).get(k, k) for k in record["slots"]]
    return Counter(
        (slots[i], p.tobytes(), t.tobytes())
        for p, t, i in zip(xyz, uv, ids, strict=True)
    )


def silhouette(xyz, center, distance, azimuth, elevation):
    """Perspective coverage in metres at the target. Cull backfaces."""
    a, e = np.deg2rad([azimuth, elevation])
    right = [np.cos(a), np.sin(a), 0]
    forward = [-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), -np.sin(e)]
    up = np.cross(right, forward)
    view = (xyz - center) @ np.array([right, up, forward]).T
    plane = view[:, :, :2] * distance / (view[:, :, 2:] + distance)
    visible = np.linalg.det(np.diff(plane, axis=1)) > 1e-10
    return sh.union_all(sh.polygons(plane[visible]), grid_size=1e-5)


class Reduction(unittest.TestCase):
    def test_stepped_rake_keeps_the_outer_roof_and_inner_wall_edges(self):
        parts = []
        list(
            d.urban_roofs.house_roofs._overhang(
                parts, (0, 0), (4, 0), (-0.2, -0.2), (4.2, -0.2),
                5, [(0, 0.2), (1, 0.7)], False,
            )
        )
        rim, soffit = list(d.fascia(parts))
        self.assertEqual(rim[1][0], parts[0][1][0])
        self.assertEqual(rim[1][-1], parts[1][1][-1])
        self.assertEqual(soffit[1][1:3], parts[-2][1][1:])
        self.assertEqual(rim[1][1:3], [soffit[1][0], soffit[1][-1]])
        with self.assertRaisesRegex(ValueError, "Unexpected roof rim"):
            list(d.fascia(parts[:-1]))
        parts[2], parts[4] = parts[4], parts[2]
        with self.assertRaisesRegex(ValueError, "Disconnected rim"):
            list(d.fascia(parts))

    def test_changed_source_or_registration_fails_before_reduction(self):
        frame = {"right": [1, 0], "origin": [0, 0, 10]}
        model = {
            "site": {"id": "fixture", "frame": frame},
            "economy": [],
            "definitions": {},
        }
        xyz = np.array([[(0, 0, 0), (1, 0, 0), (1, 1, 0)]])
        walks = [("cast", xyz, xyz[:, :, :2])]
        raw, record = g.bake(model, "economy", {}, walks)
        with self.assertRaisesRegex(ValueError, "Light replay mismatch"):
            d.build(model, {}, walks, record, raw[:-1] + b"X")
        with self.assertRaisesRegex(ValueError, "Light replay mismatch"):
            d.build(model, {}, walks, record | {"pivot": [1, 0, 0]}, raw)


@unittest.skipUnless((d.OUT / "manifest.json").exists(), "Run runtime/distance.py")
class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.near = g.load(d.LIGHT / "manifest.json")
        cls.far = g.load(d.OUT / "manifest.json")
        cls.models = dict(d.models())

    def test_replay_preserves_registration_siding_roof_and_approaches(self):
        kit = g.stock()
        self.assertEqual(self.far.keys(), g.SITES.keys())
        for stem, model in self.models.items():
            with self.subTest(site=stem):
                source = (d.LIGHT / (stem + ".bin")).read_bytes()
                raw = (d.OUT / (stem + ".bin")).read_bytes()
                near, far = self.near[stem], self.far[stem]
                walks, _ = g.paving(model, g.survey.surfaces(model["site"]))
                self.assertEqual(d.build(model, kit, walks, near, source), (raw, far))
                self.assertEqual(near["id"], far["id"])
                self.assertEqual(near["pivot"], far["pivot"])
                self.assertLess(far["triangles"] * 2, near["triangles"])
                self.assertEqual(len(raw), 64 * far["triangles"])
                self.assertEqual(sha256(raw).hexdigest(), far["sha"])
                self.assertTrue(set(far["slots"]) <= set(near["slots"]))
                xyz, uv, ids = unpack(raw)
                self.assertTrue(np.isfinite(xyz).all() and np.isfinite(uv).all())
                self.assertGreater(abs(np.linalg.det(np.diff(uv, axis=1))).min(), 0)
                self.assertEqual(set(ids), set(range(len(far["slots"]))))
                keep = [
                    r for r in model["economy"]
                    if r["mesh"] == "wall_unit" or r["id"].endswith(("/skin", "/cover"))
                ]
                protected = g.bake(model | {"keep": keep}, "keep", kit, walks)
                paint = {"slate": "lead"}
                if stem == "320":
                    paint["brick"] = "barn_red"
                self.assertFalse(faces(*protected, paint) - faces(raw, far))

    def test_all_openings_are_recessed_closed_and_keep_their_panes(self):
        counts = Counter()
        for model in self.models.values():
            rows = {r["id"]: r for r in model["economy"]}
            design = model["design"]
            for spec in design["doors"] + design["windows"]:
                row = rows[spec["id"]]
                parts = model["definitions"][row["mesh"]]
                with self.subTest(opening=spec["id"]):
                    reduced = list(d.simplify(row, parts, design, rows))
                    w, h = spec["width"] / 2, spec["height"]
                    front, returns, panes = [], 0, []
                    for slot, points, _ in reduced:
                        p = np.asarray(points)
                        if p[:, 1].max() < 0:  # projecting casing
                            continue
                        n = np.cross(p[1] - p[0], p[2] - p[0])
                        if p[:, 1].min() == 0:
                            returns += 1
                            self.assertGreater(n @ ([0, 0, h / 2] - p.mean(0)), 0)
                        else:
                            self.assertGreater(p[:, 1].min(), 0.09)
                            self.assertLess(n[1], 0)
                            front.append(sh.Polygon(p[:, [0, 2]]))
                        if slot == "glass":
                            panes.append(p[:, [0, 2]].tolist())
                    self.assertEqual(returns, 4)
                    self.assertAlmostEqual(sum(t.area for t in front), 2 * w * h)
                    cut = sh.box(-w, 0, w, h)
                    delta = sh.union_all(front).symmetric_difference(cut).area
                    self.assertLess(delta, 1e-9)
                    expected = [
                        np.asarray(p)[:, [0, 2]].tolist()
                        for slot, p, _ in parts if slot == "glass"
                    ]
                    self.assertEqual(panes, expected)
                    counts["lights"] += len(panes)
                    counts["doors" if spec["kind"] == "door" else "windows"] += 1
        self.assertEqual(counts, {"doors": 6, "windows": 22, "lights": 42})

    def test_front_side_and_aerial_coverage(self):
        for stem, model in self.models.items():
            a, b = model["site"]["frame"]["right"]
            rotation = np.array([[a, -b, 0], [b, a, 0], [0, 0, 1]])
            near, far = [
                unpack((folder / (stem + ".bin")).read_bytes())[0] / g.UE @ rotation
                for folder in (d.LIGHT, d.OUT)
            ]
            center = (near.min((0, 1)) + near.max((0, 1))) / 2
            for az, el in [(0, -2), (43, -2), (90, 0), (-57, 23), (145, 28)]:
                for metres in (60, 150):
                    with self.subTest(stem=stem, az=az, el=el, distance=metres):
                        a = silhouette(near, center, metres, az, el)
                        b = silhouette(far, center, metres, az, el)
                        self.assertLess(a.symmetric_difference(b).area / a.area, 0.005)


if __name__ == "__main__":
    unittest.main()
