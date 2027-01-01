"""Offline checks for R19's visual canal edge."""
from collections import Counter
import unittest

import shore
from shore import np
import ue_shore


def edges(tris):
    return Counter((tuple(t[i-1, :3]), tuple(t[i, :3])) for t in tris for i in range(3))


class Shore(unittest.TestCase):
    def test_rounded_turn(self):
        y = np.abs(np.arange(-16, 17)) * .25
        eased = shore.soften(y, .58)
        self.assertAlmostEqual(eased[0], eased[-1])
        self.assertLess(np.max(abs(np.diff(eased, n=2))), .1)
        self.assertLess(eased[16], .5)

    @unittest.skipUnless((shore.BANK/"soil.bin").is_file(), "Needs isolated edge_probe")
    def test_pond_banks(self):
        before = shore.read("soil")
        removed, new = shore.build()
        self.assertEqual(len(removed), 1024)
        self.assertEqual(len(new), 5120)
        self.assertTrue(np.allclose(np.linalg.norm(new[:, :, 9:], axis=-1), 1))
        self.assertGreater(new[:, :, 11].min(), .7)
        self.assertLess(new[:, :, 6].min(), 0)
        self.assertGreater(new[:, :, 6].max(), .45)
        kept = edges(before["xyz"][~np.isin(before["id"], removed)])
        changed = edges(new)
        self.assertEqual(max(changed.values()), 1)
        # Four ends with two shared edges each. Only the submerged or
        # buried outside rails may lack a matching reversed edge.
        self.assertEqual(sum((b, a) in kept for a, b in changed), 8)
        outer = [(a, b) for a, b in changed if (b, a) not in changed and (b, a) not in kept]
        self.assertEqual(len(outer), 4 * 640)
        self.assertTrue(all((a[2] < 1514 and b[2] < 1514) or a[2] == b[2] == 1519.5 for a,b in outer))

        rows = {t["id"]: (1, t["xyz"]) for t in before}
        data = before.tobytes(), removed.tobytes(), new.tobytes()
        selected, triangles = ue_shore.transfer(rows, *data)
        self.assertEqual(selected, set(removed))
        self.assertTrue(all(slot == 3 for slot, _ in triangles))
        rows[removed[0]] = (0, rows[removed[0]][1])
        with self.assertRaises(AssertionError):
            ue_shore.transfer(rows, *data)
