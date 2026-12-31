"""Offline R16 river checks, including samples across the central C1/C2 join."""
import ast
from pathlib import Path
import sys
import unittest
from PIL import Image

if __package__:
    from . import river as r
else:
    import river as r
sys.path.insert(0, str(r.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np


def address(xy):
    # Independent transcription of the game shader, in Unreal centimetres.
    x, y = np.moveaxis(np.asarray(xy) * .01, -1, 0)
    return ((.75*x + .66*y + 6144)/3).astype(int), ((-.66*x + .75*y + 1280)/3).astype(int)


class River(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shore = np.asarray(Image.open(r.source("Shore")))
        cls.grain = np.asarray(Image.open(r.source("Ripples"))).astype(float)

    def test_pins(self):
        tree = ast.parse(Path(__file__).with_name("river_run.py").read_bytes())
        pins, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and getattr(n.targets[0], "id", None) == "PINS"]
        self.assertEqual(pins, {key:r.digest(r.source(key)) for key in r.SIZES})
        self.assertEqual(self.shore.shape, (1024, 4096, 3))
        self.assertEqual(self.grain.shape, (512, 512, 3))

    def test_banks(self):
        def at(x, y):
            i, j = address([x,y])
            return self.shore[j, i]
        self.assertGreater(at(11000,-15000)[0], 85)
        self.assertLess(at(9500,-15000)[0], 20)
        self.assertLess(at(12300,-15000)[0], 20)
        self.assertGreater(at(12300,-15000)[1], 100)
        self.assertLess(at(21500,-20000)[1], 30)
        for x in range(24200, 25900, 100):
            self.assertLess(at(x,-20000)[1], 20)
        self.assertFalse(self.shore[[0,-1],:,:2].any())
        self.assertFalse(self.shore[:,[0,-1],:2].any())

    def test_meshes(self):
        counts = {}
        for w, pivot in r.geometry():
            xyz = (np.asarray(w["vertices"])+pivot) * [100,-100,100]
            tri = xyz[np.asarray(w["faces"])]
            a, b = tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]
            weights = abs(np.cross(a,b)[:,2])*.00005
            x, y = address(tri.mean(axis=1)[:,:2])
            self.assertTrue(((x > 24) & (x < 4072) & (y > 24) & (y < 1000)).all())
            narrow, broad, variation = np.average(self.shore[y,x], axis=0, weights=weights)
            self.assertTrue(4 < narrow < 35 and 35 < broad < 145 and 90 < variation < 155)
            counts[w["name"]] = weights.sum()
        self.assertEqual(len(counts),12)
        self.assertTrue(1.45e6 < sum(counts.values()) < 1.5e6)

    def test_waves(self):
        self.assertTrue((abs(self.grain.mean((0,1))-128) < 1).all())
        for axis in (0,1):
            step = abs(self.grain - np.roll(self.grain, 1, axis=axis))
            wrap = np.take(step, 0, axis=axis).mean(axis=0)
            self.assertTrue((wrap < step.mean((0,1))*1.5).all())


if __name__ == "__main__":
    unittest.main()
