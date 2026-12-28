"""Offline checks for the M6 buffers and source contacts. No UE session."""

import sys
import unittest
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wolfe import geometry as g

np, sh = g.np, g.sh


def unpack(raw):
    n = len(raw) // 64
    return (
        np.frombuffer(raw, "<f4", 9 * n).reshape(n, 3, 3),
        np.frombuffer(raw, "<f4", 6 * n, 36 * n).reshape(n, 3, 2),
        np.frombuffer(raw, "<i4", n, 60 * n),
    )


class Export(unittest.TestCase):
    def test_scaled_wall_turns_with_the_site_and_keeps_metric_uvs(self):
        wall = ["cream", [(0, 0, 0), (1, 0, 0), (1, 0, 1)], [(0, 0), (1, 0), (1, 1)]]
        row = {
            "site": "fixture",
            "id": "fixture/wall",
            "mesh": "panel",
            "loc": [1, -2, 0.5],
            "yaw": 90,
            "scale": [2, 1, 3],
            "overrides": {"cream": "d_white"},
            "wall_uv": [1.25, 2, 0.4, -0.5],
        }
        frame = {"origin": [12, -20, 15], "right": [0, 1]}
        model = {
            "site": {"id": "fixture", "frame": frame},
            "definitions": {"panel": [wall]},
            "economy": [row],
        }
        raw, record = g.bake(model, "economy", {}, [])
        xyz, uv, ids = unpack(raw)
        self.assertEqual(record["slots"], ["white"])
        self.assertEqual(record["pivot"], [1200, 2000, 500])
        self.assertEqual(ids.tolist(), [0])
        np.testing.assert_allclose(
            xyz[0], [[200, -100, 50], [0, -100, 50], [0, -100, 350]], atol=1e-5
        )
        np.testing.assert_allclose(uv[0], [[0.4, 1.5], [1.65, 1.5], [1.65, -0.5]])
        row["scale"][0] = -1
        with self.assertRaisesRegex(ValueError, "fixture/wall"):
            g.bake(model, "economy", {}, [])

    def test_concave_section_preserves_winding_and_inner_corner(self):
        profile = np.array([(0, 0), (3, 0), (3, 3), (2, 3), (2, 1), (0, 1)])
        for points in (profile, profile[::-1]):
            face = np.column_stack((np.zeros(len(points)), points))
            triangles = points[g.triangulate(face)]
            region = sh.Polygon(points)
            pieces = sh.polygons(triangles)
            self.assertTrue(sh.union_all(pieces).equals(region))
            self.assertTrue(
                all(p.exterior.is_ccw == region.exterior.is_ccw for p in pieces)
            )
            self.assertAlmostEqual(sum(p.area for p in pieces), region.area)

    def test_bad_sidewalk_margin_and_buried_riser_fail(self):
        def surface(x, z, depth=0.5):
            a, b, c, d = (0, 0, z), (x, 0, z), (x, depth, z), (0, depth, z)
            return np.array([(a, b, c), (a, c, d)])

        pad = {"door": "entry", "yaw": 0, "toe": [1, 2], "first": 0.14}
        site = {"walk_material": "slab", "surround": {"paving": [[0.5, 0.1, 1.5, 2.5]]}}
        model = {"site": site, "design": {"landings": [pad]}}
        layers = {"ground": surface(2, 0, 3), "slab": surface(1.49, 0)}
        with self.assertRaisesRegex(ValueError, "sidewalk"):
            g.paving(model, layers)
        layers["slab"] = surface(2, 0.01)
        _, (check,) = g.paving(model, layers)
        self.assertEqual(check["rise_m"], [0.126, 0.126])
        pad["first"] = 0.01
        with self.assertRaisesRegex(ValueError, "step above path"):
            g.paving(model, layers)

    def test_skewed_slab_preserves_the_middle_grade_break_and_buries_the_end(self):
        a, b, c = (0, 0, 0), (1, 0, 0.005), (2, 0, 0.002)
        d, e, f = (0, 0.5, 0), (1, 0.6, 0.005), (2, 0.55, 0.002)
        slab = np.array([(a, b, e), (a, e, d), (b, c, f), (b, f, e)])
        ground = np.array(
            [[(0, 0, 0), (2, 0, 0), (2, 3, 0)], [(0, 0, 0), (2, 3, 0), (0, 3, 0)]]
        )
        pad = {"door": "entry", "yaw": 0, "toe": [1, 2], "first": 0.14}
        site = {"walk_material": "slab", "surround": {"paving": [[0.5, 0.1, 1.5, 2.5]]}}
        model = {"site": site, "design": {"landings": [pad]}}
        walks, (check,) = g.paving(model, {"slab": slab, "ground": ground})
        top = walks[0][1]
        np.testing.assert_allclose(
            check["joint"], [(0.5, 0.55, 0.0025), e, (1.5, 0.575, 0.0035)]
        )
        xs = np.linspace(0.5, 1.5, 101)
        line = np.column_stack((xs, np.interp(xs, [0, 1, 2], [0.5, 0.6, 0.55])))
        z = g.survey._heights(slab, line - [0, 1e-6])
        np.testing.assert_allclose(g.survey._heights(top, line), z, atol=1e-6)
        self.assertTrue((g.survey._heights(top, line - [0, 0.004]) < z).all())
        self.assertFalse(np.isfinite(g.survey._heights(top, line - [0, 0.009])).any())


@unittest.skipUnless((g.OUT / "contacts.json").exists(), "Run geometry.py first")
class WolfeReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {s: g.load(g.build.OUT / (s + ".json")) for s in g.SITES}
        cls.manifests = {p: g.load(g.OUT / p / "manifest.json") for p in g.PROFILES}
        cls.contacts = g.load(g.OUT / "contacts.json")

    def test_profiles_reuse_the_same_site_buffers_and_keep_every_face(self):
        counts = {
            "317": (1092, 2322),
            "319": (1362, 2576),
            "320": (1422, 3930),
            "324": (1362, 2588),
        }
        for stem, pair in counts.items():
            same = "light" if stem in ("317", "319") else "detailed"
            self.assertEqual(self.manifests["mixed"][stem], self.manifests[same][stem])
            for profile, manifest in self.manifests.items():
                with self.subTest(stem=stem, profile=profile):
                    record = manifest[stem]
                    self.assertEqual(record["id"], self.models[stem]["site"]["id"])
                    base = pair[record["tier"] == "detailed"]
                    self.assertEqual(
                        record["triangles"],
                        base + self.contacts[stem]["path_triangles"],
                    )
                    raw = (g.OUT / profile / (stem + ".bin")).read_bytes()
                    self.assertEqual(len(raw), 64 * record["triangles"])
                    self.assertEqual(sha256(raw).hexdigest(), record["sha"])
                    xyz, uv, ids = unpack(raw)
                    self.assertTrue(np.isfinite(xyz).all() and np.isfinite(uv).all())
                    self.assertTrue((np.diff(ids) >= 0).all())
                    self.assertEqual(set(ids), set(range(len(record["slots"]))))
                    self.assertFalse(any(k.startswith("d_") for k in record["slots"]))
                    self.assertGreater(abs(np.linalg.det(np.diff(uv, axis=1))).min(), 0)

    def test_site_frame_reverses_the_original_regional02_extraction(self):
        """Replay the old geometry through the same exporter and compare in UE space."""
        index, _, batches = g.context._sources()
        for stem, model in self.models.items():
            with self.subTest(stem=stem):
                owner = index[model["site"]["id"]]
                (batch,) = [b for b in batches if b["name"] == owner["batch"]]
                source = (g.context.urban.PHASE2 / batch["file"]).read_bytes()
                xyz, uv, ids = unpack(source)
                take = [i for a, b in owner["near"] for i in range(a, b)]
                take.sort(key=lambda i: batch["materials"][ids[i]])
                raw, record = g.bake(model, "previous", {}, [])
                baked_xyz, baked_uv, baked_ids = unpack(raw)
                self.assertEqual(
                    record["pivot"], self.manifests["light"][stem]["pivot"]
                )
                np.testing.assert_allclose(
                    baked_xyz + record["pivot"],
                    xyz[take] + batch["pivot"],
                    rtol=0,
                    atol=0.0002,
                )
                np.testing.assert_allclose(baked_uv, uv[take], rtol=0, atol=1e-6)
                self.assertEqual(
                    [record["slots"][j] for j in baked_ids],
                    ["phase2_" + batch["materials"][ids[i]] for i in take],
                )

    def test_real_streets_and_foundations(self):
        self.assertEqual(sum(len(m["stairs"]) for m in self.contacts.values()), 6)
        self.assertEqual(sum(len(m["paths"]) for m in self.contacts.values()), 5)
        for stem, data in self.contacts.items():
            with self.subTest(stem=stem):
                self.assertEqual(data["street"]["front"], "Wolfe St")
                self.assertGreater(data["foundation"]["min_cover_m"], 0)
                for path in data["paths"]:
                    self.assertIn(path["door"], data["stairs"])
                    self.assertEqual(path["walk_hits"], 101)
                    self.assertEqual(path["overlap_mm"], 8)
                    self.assertGreater(path["min_embed_mm"], 0)
                    self.assertGreater(path["old_overlap_mm"][0], 250)
                    self.assertGreater(path["lift_mm"][0], 0)
                    self.assertLess(path["lift_mm"][1], 35)
                    self.assertGreater(path["rise_m"][0], 0)
                    self.assertLess(path["rise_m"][1], 0.22)

    def test_projected_roofs_clear_each_other_and_reserved_rear_part(self):
        # Project the actual buffer, including the roof overhangs. In particular,
        # check the two NEW roofs across the narrow passage at 317 and 319.
        for profile, manifest in self.manifests.items():
            plans = {}
            for stem, record in manifest.items():
                xyz, _, _ = unpack((g.OUT / profile / (stem + ".bin")).read_bytes())
                xy = (xyz[:, :, :2] + record["pivot"][:2]) / [100, -100]
                faces = sh.polygons(xy)
                plans[record["id"]] = sh.union_all(faces[sh.area(faces) > 1e-8])
            for model in self.models.values():
                site = model["site"]
                for other in site["neighbors"] + site["auxiliary"]:
                    outline = plans.get(other["id"])
                    if outline is None:
                        outline = sh.Polygon(
                            [
                                g.context.world(site, [x, y, 0])[:2]
                                for x, y in other["footprint"]
                            ]
                        )
                    with self.subTest(
                        profile=profile, house=site["id"], near=other["id"]
                    ):
                        self.assertTrue(plans[site["id"]].disjoint(outline))

    @unittest.skipUnless(
        (g.ROLLOUT / "R8i/trunks.bin").exists(), "Need R8i trunk transforms"
    )
    def test_r8i_trunk_collision_clearance(self):
        trunks = np.fromfile(g.ROLLOUT / "R8i/trunks.bin", "<f8").reshape(-1, 6)
        self.assertEqual(len(trunks), 337813)
        for stem, model in self.models.items():
            frame = model["site"]["frame"]
            a, b = frame["right"]
            delta = trunks[:, :2] / [100, -100] - frame["origin"][:2]
            near = np.linalg.norm(delta, axis=1) < 100
            points = sh.points(delta[near] @ [[a, -b], [b, a]])
            radius = trunks[near, 3] * 0.5
            houses = [v["box"] for v in model["design"]["volumes"] if v["z"] < 0]
            for box in houses + model["site"]["surround"]["paving"]:
                self.assertGreater(
                    (sh.distance(points, sh.box(*box)) - radius).min(), 0.4, stem
                )


if __name__ == "__main__":
    unittest.main()
