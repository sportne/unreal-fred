"""Offline R16 road coverage and UV check. The historical R2 readbacks are optional."""
import json
from hashlib import sha256
import sys
import unittest

if __package__:
    from . import deck as d
else:
    import deck as d

R2_SHA = "8706cb3e05c2cfa1c141c83af6eb94da7ece0ec58a466d30ad4cab03cb14b126"


class DeckTest(unittest.TestCase):
    def test_targets(self):
        self.assertEqual(d.digest(d.PARENT), d.SOURCE_SHA)
        self.assertEqual(len(d.ROADS), 11)
        self.assertEqual(len({row[1] for row in d.ROADS.values()}), len(d.ROADS))
        for key, (mesh, actor, origin, pin, mesh_sha) in d.ROADS.items():
            self.assertTrue(mesh.split("/")[-1].startswith(key + "_"))
            self.assertEqual(d.digest(mesh), mesh_sha)
            self.assertTrue(actor.startswith(d.EXTERNAL))
            self.assertTrue(d.file(actor).exists())
            self.assertEqual(len(pin), 64)
            self.assertEqual(origin[2], -1000)

    def test_readback(self):
        index = d.ROOT / "Saved/regional-rollout/R2-test/mesh_map.json"
        if not index.exists():
            self.skipTest("Optional R2 geometry readbacks unavailable")
        sys.path.insert(0, str(d.ROOT / "Saved/regional-rollout/R9/sites/lib"))
        import numpy as np

        data = index.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), R2_SHA)
        rows = json.loads(data)
        self.assertEqual({k for k, m in rows.items() if m["kind"] == "road" and "Road" in m["labels"]},
                         d.ROADS.keys())
        total = faces = steep = 0
        for key, (mesh, _, origin, _, mesh_sha) in d.ROADS.items():
            m = rows[key]
            self.assertEqual(m["mesh"].split(".")[0], mesh)
            self.assertEqual(m["installed_sha256"], mesh_sha)
            self.assertEqual(d.digest(mesh), mesh_sha)
            self.assertEqual(tuple(m["actor_origin_ue_cm"]), origin)
            self.assertEqual(m["labels"], ["Road", "Asphalt"])
            payload = (d.ROOT / m["readback"]["path"]).read_bytes()
            self.assertEqual(sha256(payload).hexdigest(), m["readback"]["sha256"])
            raw = np.frombuffer(payload, dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", (3, 2))])
            old = raw[raw["slot"] == 0]
            textured = raw[raw["slot"] == 1]
            self.assertTrue(len(old) and len(textured))
            self.assertTrue(np.all(old["uv"] == [[0, 0], [1, 0], [0, 1]]))
            # The old exporter adds one period to V. Both R16 maps wrap.
            world_uv = (textured["xyz"] + origin)[:, :, :2] / 400.
            self.assertLess(float(abs(textured["uv"] - world_uv - [0, 1]).max()), .0001)
            xyz = old["xyz"].astype("f8")
            n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
            total += np.maximum(-n[:, 2], 0.).sum() / 20000
            faces += len(old)
            steep += int((abs(n[:, 2]) <= .7 * np.linalg.norm(n, axis=1)).sum())
        print(f"Legacy triangles {faces}, projected area {total:.1f} m², steep faces {steep}")
        self.assertAlmostEqual(total, 414352., delta=1)
        self.assertLess(steep / faces, .002)


if __name__ == "__main__":
    unittest.main()
