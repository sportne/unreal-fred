"""Offline checks. Run python -B tools/regional/r19/dryland_test.py."""
import sys
import unittest

import dryland as d

sys.path.insert(0,str(d.trial.ROOT/"Saved/regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh


class Dryland(unittest.TestCase):
    def test_camera_coverage(self):
        lot = sh.union_all([sh.box(*v) for v in d.BOXES])
        for key,pose in d.CAMERAS.items():
            if key.startswith("Sophia"):
                x,y = np.array(pose.split()[:2],float)/100
                self.assertTrue(lot.contains(sh.Point((2*x-y)/np.sqrt(5),(-x-2*y)/np.sqrt(5))))
                self.assertTrue(0<x<250 and 0<y<250)
            else:
                self.assertTrue(-137000 < float(pose.split()[0]) < -113000)

    def test_lot(self):
        sys.path.insert(0,str(d.trial.HERE.parent/"blocks"))
        from hanover.yards import GRAVEL_LOT,DIVIDER
        lot = sh.union_all([sh.box(*v) for v in d.BOXES])-DIVIDER
        self.assertAlmostEqual(lot.symmetric_difference(GRAVEL_LOT).area,0.)

    def test_target_slots(self):
        for path,stock in [(d.TILE,d.STONE),(d.POOL,d.SOIL)]:
            raw = (d.trial.ROOT/"Content"/(path[6:]+".uasset")).read_bytes()
            self.assertIn(stock.encode(),raw)
        self.assertTrue(d.GRAVEL.startswith(d.LOT) and d.RELIEF.startswith(d.LOT))

    def test_tile(self):
        from PIL import Image
        a = d.field()
        self.assertTrue(np.isfinite(a).all())
        self.assertLess(np.abs(a[:,:,:2].mean((0,1))).max(),1e-6)
        self.assertTrue(.2 < a[:,:,2].std() < .45)
        for k in (0,1):
            diff = abs(a-np.roll(a,1,k))
            self.assertTrue(.80 < diff.take(0,axis=k).mean()/diff.mean() < 1.20)
        if d.SOURCE.is_file():
            encoded = np.clip((a+1)*127.5,0,255).round().astype("uint8")
            with Image.open(d.SOURCE) as im:
                np.testing.assert_array_equal(encoded,np.asarray(im))


if __name__ == "__main__":
    unittest.main()
