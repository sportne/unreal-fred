"""Offline M5 checks. Stage context.py first for the local survey replay."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transfer import context as ctx


class GridAdapter(unittest.TestCase):
    def test_fixed_stations_are_exact_independent_subsets(self):
        xs = sorted(set(ctx.house_sites.STATIONS + ctx.shops.STATIONS + [1.25]))
        source = {"stations": xs, "grade_mm": [[0, *range(len(xs))]]}
        for name, family in (
            ("residential", ctx.house_sites),
            ("storefronts", ctx.shops),
        ):
            site = ctx.for_family(source, name)
            self.assertEqual(site["stations"], family.STATIONS)
            self.assertEqual(
                site["grade_mm"][0][1:], [xs.index(x) for x in family.STATIONS]
            )
            site["grade_mm"][0][1] = 999
        self.assertEqual(source["grade_mm"][0][1], 0)
        self.assertEqual(source, ctx.for_family(source, "urban"))
        with self.assertRaises(ValueError):
            ctx.for_family(dict(source, stations=xs[1:]), "residential")


@unittest.skipUnless(
    (ctx.OUT / "sites.json").exists(), "Stage the local M5 survey first"
)
class ContextReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites = ctx.load_sites()
        cls.by_ref = {s["ref"]: s for s in cls.sites.values()}

    def test_scope_exceptions_and_ownership(self):
        for row in ctx._sample()["sites"]:
            site = self.by_ref[row["ref"]]
            self.assertEqual(site["id"], row["id"])
            expected = set(row["auxiliary_ids"])
            if site["ref"] == "T03":
                expected.add("VGIN:2317003")
                (part,) = site["auxiliary"]
                self.assertTrue(part["contested"])
                self.assertEqual(part["inventory_parent"], "VGIN:2317000")
            self.assertEqual(expected, {p["id"] for p in site["auxiliary"]})
            other = {p["id"] for p in site["neighbors"]}
            self.assertFalse(other & expected)
            self.assertNotIn("VGIN:2321883", other)
        self.assertEqual(self.by_ref["T10"]["omitted"][0]["id"], "VGIN:2321883")
        self.assertEqual(len(self.by_ref["T08"]["holes"][0]), 4)

    def test_grid_frame_and_samples(self):
        samples = ctx.roof_points()
        self.assertEqual(sum(map(len, samples.values())), 2133)
        for key, s in self.sites.items():
            self.assertEqual(s["lidar"]["count"], len(samples[key]))
            a, b = s["front_span"]
            self.assertAlmostEqual(s["frontage"], b - a)
            for x, y in s["envelope"]:
                p = [x, y, 1.65]
                self.assertLess(math.dist(p, ctx.local(s, ctx.world(s, p))), 1e-9)
            for y, *zs in s["grade_mm"]:
                for x, z in zip(s["stations"], zs, strict=True):
                    self.assertAlmostEqual(ctx.grade(s, x, y), z / 1000)

    def test_original_host_and_projection_meshes(self):
        palette = {}
        ctx.comparator_finishes(palette)
        previous = ctx.comparator(self.sites)
        parts = {"T01": 152, "T02": 120, "T03": 120}
        for row in ctx._sample()["sites"]:
            key = row["id"]
            site = self.sites[key]
            meshes = ctx.comparator_definitions(site)
            rows = previous[key]
            self.assertEqual(set(meshes), {p["mesh"] for p in rows})
            self.assertEqual(len(meshes[rows[-1]["mesh"]]), row["earlier"]["triangles"])
            self.assertEqual(
                sum(len(meshes[p["mesh"]]) for p in rows[:-1]), parts.get(row["ref"], 0)
            )
            for faces in meshes.values():
                self.assertLessEqual({m for m, v, uv in faces}, palette.keys())
            doors = [
                v
                for m, v, uv in meshes[rows[-1]["mesh"]]
                if m.startswith("phase2_Atlas") and min(u for u, _ in uv) > 0.5
            ]
            self.assertEqual(len(doors), 2 * row["earlier"]["doors"])
            if doors:
                sill = min(ctx.world(site, p)[2] for tri in doors for p in tri)
                self.assertAlmostEqual(sill, site["source"]["prior_ground"], places=3)


if __name__ == "__main__":
    unittest.main()
