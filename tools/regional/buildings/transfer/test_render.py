"""Offline camera and model selection checks, without Blender or rollout caches."""

import argparse
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from residential import build as houses
from storefronts import build as shops
from storefronts.test_studio import project
from transfer import render
from urban import build as urban


class TransferViews(unittest.TestCase):
    def test_all_frozen_descriptions(self):
        for builder, sites in (
            (houses, houses.house_sites),
            (shops, shops.sites),
            (urban, urban.urban_sites),
        ):
            records = shops.read(builder.HERE / "buildings.json")
            for key, s in sites.load_sites().items():
                data = builder.assemble(s, records[key])
                site = data["site"]
                site.setdefault("surround", {"ground": "grass"})
                site.setdefault("stations", getattr(sites, "STATIONS", []))
                site.setdefault("walk_gaps", [])
                points = [(x, y, h) for x, y in site["footprint"] for h in (0, 9)]
                for angle in render.studio.ANGLES:
                    with self.subTest(site=key, view=angle):
                        view = render.camera(data, angle, points)
                        self.assertEqual(view, render.camera(data, angle, points[::-1]))
                        x, y, z = view["location"]
                        if angle != "roof":
                            self.assertAlmostEqual(z - sites.grade(site, x, y), 1.65)
                            self.assertEqual(view["direction"][2], 0)
                            self.assertGreaterEqual(view["lens"], 28)
                        targets = points
                        if angle == "entry":
                            sill, top, toe, _, _ = render.entrance(data)
                            grade = sites.grade(site, *toe)
                            targets = [sill, (*sill[:2], top), (*toe, grade)]
                        for p in targets:
                            self.assertLess(max(map(abs, project(view, p))), 0.5)

    def test_prior_only_side_entry_or_no_opening(self):
        site = next(iter(urban.urban_sites.load_sites().values()))
        data = {"site": site, "previous": [{"mesh": "old"}], "definitions": {"old": []}}
        self.assertIn("no identified opening", render.entry_view(data)["focus"])
        # The Phase 2 door is in the right half of the atlas, here facing -X.
        data["definitions"]["old"].append(
            [
                "phase2_Atlascottage",
                [(0, 4, 0), (0, 3, 0), (0, 3, 2), (0, 4, 2)],
                [(0.52, 0), (0.98, 0), (0.98, 1), (0.52, 1)],
            ]
        )
        view = render.entry_view(data)
        self.assertLess(view["location"][0], 0)
        self.assertEqual(view["focus"], "door")
        self.assertLess(max(map(abs, project(view, (0, 3.5, 1)))), 0.5)

    def test_hold_has_no_fabricated_tiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            args = argparse.Namespace(input=folder, sites=None, models=None)
            (folder / "1.json").write_text('{"previous":[{}]}')
            (folder / "2.json").write_text(
                '{"previous":[{}],"design":{"volumes":[]},"economy":[{}],"detailed":[{}]}'
            )
            selected = {a.sites[0]: a.models for a, _ in render.batches(args)}
            self.assertEqual(selected, {"1": ("previous",), "2": render.studio.MODELS})
            args.models = ["detailed"]
            with self.assertRaisesRegex(ValueError, "unavailable"):
                list(render.batches(args))
            args.sites = ["2"]
            self.assertEqual(next(render.batches(args))[0].models, ("detailed",))


if __name__ == "__main__":
    unittest.main()
