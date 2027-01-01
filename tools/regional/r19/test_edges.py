"""Offline geometry checks. R12C Hverify or live enables the two site checks."""
from collections import Counter
import struct
import unittest

import ue_edges as edges


def transfer(path):
    """R12C 64-byte faces, with distinct dummy pigments keyed by source slot."""
    data = path.read_bytes()
    n = len(data) // 64
    xyz = list(struct.iter_unpack("<3f", data[:36*n]))
    uv = list(struct.iter_unpack("<2f", data[36*n:60*n]))
    slots = struct.unpack_from(f"<{n}i", data, 60*n)
    return [(0, tuple(xyz[i]+uv[i]+(slot/32, .5, .25, .65) for i in range(k*3, k*3+3)))
            for k, slot in enumerate(slots)]


class EdgeStudy(unittest.TestCase):
    def test_closed_clockwise_profile(self):
        for n, axis, left, right, depth in edges.HOUSES.values():
            width = right-left+2.4
            faces = list(edges.nosing(0, width, 0, 0))
            self.assertEqual(len(faces), 16)
            directed = Counter((t[i-1], t[i]) for t in faces for i in range(3))
            self.assertTrue(all(directed[b, a] == v == 1 for (a, b), v in directed.items()))
            volume = 0
            for (x, y, z), (a, b, c), (d, e, f) in faces:
                volume -= (x*(b*f-c*e) - y*(a*f-c*d) + z*(a*e-b*d))/6
            self.assertAlmostEqual(volume, width*(5.3*4.6-.7*.7/2))

    def test_arc_export(self):
        base = edges.STUDY.parents[1] / "regional-rollout/R12C"
        for path, house in edges.HOUSES.items():
            with self.subTest(path=path):
                ref = path.split("SM_")[1].rsplit("_", 1)[0]
                src = next((p for d in ("Hverify", "live")
                            if (p := base/d/"geometry"/(ref+".bin")).is_file()), None)
                if not src:
                    self.skipTest(f"No R12C transfer for {ref}")
                rows = transfer(src)
                removed, new_faces = edges.recut(rows, house)
                out = [v for i, v in enumerate(rows) if i not in removed] + new_faces
                old, new = edges.canonical(rows), edges.canonical(out)
                self.assertEqual(sum((old-new).values()), 26)
                self.assertEqual(sum((new-old).values()), 36)
                a, b = house[1]
                for _, tri in out[-4:]:
                    for p in tri:
                        y = -b*p[0]+a*p[1]-house[-1]
                        self.assertIn(round(y, 3), [0, 4, 29])
                        self.assertAlmostEqual(p[6], .44 if y < 1 else .5)
                        self.assertAlmostEqual(p[8], .65)
                        self.assertEqual(p[9:], (0., 0., 1.))
                with self.assertRaises(AssertionError):
                    edges.recut(out, house)


if __name__ == "__main__":
    unittest.main()
