"""Offline checks only. No Unreal or project package writes."""
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prop_lod as p
from prop_shape import measure, check_shape


def tree_data(name):
    path = p.ROOT / "Saved/phase4a1/transfer" / (name.removeprefix("SM_Fred_") + ".json")
    m, = json.loads(path.read_bytes())["meshes"]
    vertices = [(x*100, -y*100, z*100) for x, y, z in m["vertices"]]
    origin = [(max(v)+min(v))/2 for v in zip(*vertices)]
    bounds = dict(origin=origin, extent=[(max(v)-min(v))/2 for v in zip(*vertices)],
                  radius=max(math.dist(v, origin) for v in vertices))
    faces = [(slot, [vertices[i] for i in f], [m["uv0"][i] for i in f], [m["normals"][i] for i in f])
             for slot, f in zip(m["slots"], m["faces"], strict=True)]
    return bounds, faces


class Checks(unittest.TestCase):
    def test_backup_and_restore(self):
        # Synthetic bytes exercise the rollback rules in an isolated directory.
        with tempfile.TemporaryDirectory(dir=p.HERE) as temp:
            def fake_package(k):
                return Path(temp) / (k + ".bin")
            for k in p.NAMES:
                fake_package(k).write_bytes(k.encode())
            pins = {k: p.digest(fake_package(k)) for k in p.NAMES}
            with patch.multiple(p, OUT=Path(temp)/"trial", package=fake_package):
                p.prepare(pins)
                with self.assertRaises(FileExistsError):
                    p.prepare(pins)
                for k in p.NAMES:
                    fake_package(k).write_bytes(b"candidate")
                    p.report(k, dict(before=pins[k], after=p.digest(fake_package(k))))
                last = fake_package(p.NAMES[-1])
                last.write_bytes(b"unexpected")
                with self.assertRaises(AssertionError):
                    p.restore(pins)
                self.assertEqual(last.read_bytes(), b"unexpected")
                last.write_bytes(b"candidate")
                self.assertTrue(all(fake_package(k).read_bytes() == b"candidate" for k in p.NAMES))
                p.restore(pins)
                self.assertTrue(all(fake_package(k).read_bytes() == k.encode() for k in p.NAMES))

    def test_coverage(self):
        from PIL import Image
        with Image.open(p.ROOT / "Art/MarketSquare/3I/T_MSG_Sprays.png") as image:
            alpha = image.getchannel("A").tobytes()
        self.assertEqual(p.sha256(alpha).hexdigest(), p.ALPHA)
        for name in p.TREES:
            _, faces = tree_data(name)
            near = measure(faces, True, alpha)
            self.assertEqual(near[0]["triangles"], p.COUNTS[name])
            check_shape(near, 1, near)
            # Preserve every triangle and section but lose the alpha cutouts.
            with self.assertRaises(AssertionError):
                check_shape(near, 2, measure(faces, True, bytes(len(alpha))))
            with self.assertRaises(AssertionError):
                measure([f for f in faces if f[0] == 1], True, alpha)

    def test_handoff(self):
        path = p.ROOT / "Saved/regional-rollout/R5a/trees/placements.json"
        rows = json.loads(path.read_bytes())["placements"]
        self.assertEqual(len(rows), 337813)
        for key, count in zip(p.TREES, (17087, 258590)):
            b, _ = tree_data(key)
            size = p.levels(True, b)[1][1]
            scales = [r["scale"] for r in rows if r["mesh"] == key]
            self.assertEqual(len(scales), count)
            for lens in (4/3, (4/3)/math.tan(math.radians(39))):
                distances = [math.hypot(*(a*s for a, s in zip(b["extent"], scale)))*lens/size -
                             math.hypot(*(a*s for a, s in zip(b["origin"], scale))) for scale in scales]
                print(f"{key} projection {lens:.4f}, earliest ISM change at least {min(distances)/100:.2f} m")
                self.assertGreater(min(distances), 8000)

    def test_lamp(self):
        b = dict(origin=[0, 0, 182.95], radius=184.12)
        size = p.levels(False, b)[1][1]
        self.assertAlmostEqual(p.PLAYER_PROJECTION*b["radius"]/size - 182.95, 2400, delta=35)
        row = dict(triangles=[8228, 8, 476], bounds=[[[1, 2]]]*3, stem=[[[1, 2]]])
        for dropped in ([200, 6, 120], [200, 8, 1]):
            with self.assertRaises(AssertionError):
                check_shape((row, []), 2, (dict(row, triangles=dropped), []))


if __name__ == "__main__":
    unittest.main()
