"""R19 west blend and glass offline checks. Run with python -B last_test.py."""

import json
import unittest

import last
import shore
from shore import np


def replay():
    """Reconstruct R18 soil and the installed R19 patch from the study probes."""
    soil = shore.read("soil")
    keep = soil[~np.isin(soil["id"], np.fromfile(shore.BANK / "shore.ids", "<u4"))]
    xyz = keep["xyz"]
    uv = xyz[:, :, :2] / 150
    uv = 0.5 + 0.62 * (uv - (uv.max(1, keepdims=True) + uv.min(1, keepdims=True)) * 0.5) / np.maximum(
        np.ptp(uv, axis=1).max(1)[:, None, None], 0.55
    )
    merged = np.concatenate([xyz, uv, np.zeros_like(xyz[:, :, [0, 0, 0, 0]]), keep["n"]], axis=2)
    patch = np.fromfile(shore.BANK / "shore.bin", "<f4").reshape(-1, 3, 12)
    return [
        (slot, tuple(tuple(p) for p in tri))
        for slot, data in ((1, merged), (3, patch))
        for tri in data.tolist()
    ]


class Finishes(unittest.TestCase):
    def test_glass(self):
        from unittest.mock import patch

        import test_glass

        new = last.shader()
        self.assertEqual(new.replace(last.DAYLIGHT, ""), last.ue_glass.r16.glass("palette"))
        with patch.object(last.ue_glass, "shader", return_value=new):
            test_glass.GlassStudy("test_sm5").test_sm5()

    @unittest.skipUnless((shore.BANK / "shore.bin").exists(), "Requires R19 study soil")
    def test_west(self):
        guide = last.prepare()
        rows = replay()
        removed, new = last.patch(rows, guide)
        assert len(removed) == 152 and len(new) == 360
        t = np.array([tri for _, tri in new])
        assert np.isfinite(t).all()
        assert np.allclose(np.linalg.norm(t[:, :, 9:], axis=2), 1.0)
        terrain = [
            shore.read(name, shore.OUT)["xyz"]
            for name in json.loads((shore.OUT / "actors.json").read_bytes())
            if name.startswith("R8gTerrain_C320_")
        ]
        land = shore.Grade(
            shore.metres(np.concatenate(terrain + [shore.read("SM_R18_Canal_Banks_C320")["xyz"]]))
        )
        pool = shore.Grade(shore.metres(shore.read("water")["xyz"]))
        path = shore.sh.STRtree(shore.sh.polygons(shore.read("path")["xyz"][:, :, :2]))
        assert not path.query(shore.sh.polygons(t[:, :, :2]), predicate="intersects").size
        rear = np.vstack([t[3::4, 0, :3], t[-1, 1, :3]])
        # Check both rails of each blend band. The crest retains a hard
        # normal and two separate UVs at the join to the old split face.
        _, _, ends = last.sections(rows, guide)
        for k in (0, 1):
            uv = {}
            for _, face in new[k * 2 :: 4] + new[k * 2 + 1 :: 4]:
                for p in face:
                    if p[7] >= 1:
                        continue
                    self.assertEqual(uv.setdefault(p[:3], p[3:5]), p[3:5])
                if min(p[7] for p in face) < 1:
                    a, b, c = np.array(face)[:, 3:5]
                    self.assertGreater(abs(np.linalg.det([b - a, c - a])), 0.02)
            self.assertEqual(len(uv), 48)
            for v in ends[0, k]:
                self.assertEqual(uv[v[:3]], v[3:5])
        from unittest.mock import patch

        with patch.object(shore, "FIRST", last.FIRST), patch.object(shore, "LAST", last.LAST):
            shore.check(shore.metres(t[:, :, :3]), land, pool, shore.metres(rear), 1)


if __name__ == "__main__":
    unittest.main()
