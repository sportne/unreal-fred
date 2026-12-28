"""Upper openings belong to the exposed house wall above a low front roof."""

from copy import deepcopy
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from production import upper_windows
from urban import massing, urban_openings


class UpperWindows(TestCase):
    def setUp(self):
        row = dict(use="sash", id="old", at=[6.2], z=3.77,
                   set=dict(width=.85, height=1.63, pattern="one_over_one"))
        self.house = dict(id="house", box=[0, 1, 7.4, 10], levels=2, top=6.18,
                          z=-.6, walls=dict(front=[row]))
        self.strip = dict(id="wing", box=[0, 0, 5, 1], levels=1, top=4.04, z=-.6,
                          walls=dict(front=[dict(use="sash", at=[1.25]),
                                            dict(use="entry", at=[3.75])]))
        self.shape = dict(kind="flat", parapet=0)
        roof = dict(box=self.strip["box"], shape=self.shape, eave=4.04)
        self.record = dict(evidence=dict(observed=dict(floors=2, porch="full")),
                           decisions={}, volumes=[self.house, self.strip], roofs=dict(wing=roof))

    def test_real_cuts_clear_roof_and_keep_existing_head(self):
        before = deepcopy(self.strip)
        for _ in range(2):
            upper_windows.infer({}, self.record)
        self.assertEqual(self.strip, before)
        cuts = massing.expand(self.house["walls"]["front"], {"sash": {}})
        self.assertEqual(len(cuts), 3)
        self.assertEqual([(o["station"], o["z"], o["top"]) for o in list(cuts.values())[1:]],
                         [(1.25, 4.24, 5.4), (3.75, 4.24, 5.4)])
        hidden = [(0, 5, -.6, 4.04)]
        for o in cuts.values():
            x = o["station"]
            hidden.append((x - .425, x + .425, o["z"], o["top"]))
        self.assertTrue(urban_openings.remaining(0, 7.4, -.6, 6.18, hidden))

    def test_skip_unverified_or_obstructed_wall(self):
        obstacle = dict(id="neighbor", footprint=[[1, 0], [2, 0], [2, -.2], [1, -.2]])
        for site, obj, change in [
            (dict(neighbors=[obstacle]), self.record, {}),
            ({}, self.record["evidence"]["observed"], dict(floors=1)),
            ({}, self.shape, dict(kind="hip")),
            ({}, self.shape, dict(parapet=.35)),
            ({}, self.strip, dict(box=[0, 0, 5, .99])),
            ({}, self.record, dict(courses=dict(trim=dict(boxes=[[1, .95, 4, 2, 1, 5]])))),
            ({}, self.house["walls"]["front"][0], dict(at=[4.9])),
            ({}, self.house["walls"]["front"][0], dict(z=3.4)),
        ]:
            with self.subTest(change=change, site=site):
                with patch.dict(obj, change):
                    before = deepcopy(self.record)
                    upper_windows.infer(site, self.record)
                    self.assertEqual(self.record, before)
