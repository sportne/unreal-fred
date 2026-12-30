"""Offline integration checks on small synthetic preview rows."""
from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from tools.regional.baseline import blocks_pack as pack
from tools.regional.baseline.blocks_build import batches

np = pack.np


def sample():
    faces = np.zeros((3, 3, 8), dtype="<f4")
    faces[0, :, :2] = [(-88, 0), (50, 12), (-40, 25)]
    faces[1, :, :2] = [(0, 0), (45, 0), (45, 100)]
    faces[2, :, :2] = [(130000, -180000), (130001, -180001), (130002, -180000)]
    faces[:, :, 3:] = np.arange(45).reshape(3, 3, 5)
    return faces


class BlockPack(TestCase):
    def test_whole_faces_at_negative_boundary_and_on_distant_site(self):
        pos = [0., 0., -1000.]
        faces = sample()
        pieces = list(pack.split_site([("stone", faces)], pos))
        self.assertEqual(len(pieces), 3)
        rebuilt = []
        for name, pivot, blocks, offset in pieces:
            self.assertEqual(pack.cell(pivot)[0], name)
            for material, data in blocks:
                self.assertEqual(material, "stone")
                local = data.copy()
                local[:, :, :3] += offset
                self.assertLess(abs(local[:, :, :2]).max(), pack.CELL*.5+100)
                local[:, :, :3] += np.subtract(pivot, pos)
                rebuilt.extend(tri.tobytes() for tri in local)
        self.assertEqual(Counter(rebuilt), Counter(tri.tobytes() for tri in faces))

    def test_collapsed_seam_does_not_remove_an_ordinary_skinny_face(self):
        faces = sample()
        faces[0, 0, :3] = faces[0, 2, :3]
        faces[1, 1, 0] = .001
        cleaned, removed = pack.clean_surface({"a": [faces[:1]], "b": [faces[1:]]})
        self.assertEqual(removed, 1)
        self.assertEqual(set(cleaned), {"b"})
        np.testing.assert_array_equal(cleaned["b"][0], faces[1:])

    def test_section_and_commandlet_limits_never_repeat_faces(self):
        faces = sample()
        with patch.object(pack, "MAX_FACES", 2):
            sections = list(pack.sections([((0, 0), "lot", [("a", faces)], None)]))
        self.assertEqual([len(sec["a"][0]) for sec in sections], [2, 1])
        np.testing.assert_array_equal(np.concatenate([s["a"][0] for s in sections]), faces)
        plan = dict(meshes={name: dict(triangles=n) for name, n in zip("abcde", [8, 4, 5, 4, 6])})
        self.assertEqual(list(batches(plan, 1, None, 10)), [(1, 3), (3, 5)])

    def test_rack_is_anchored_at_one_end_and_leaves_planting_permeable(self):
        row = dict(role="rack", xyz_cm=[500, 800, 30], rotation=[0, 90, 0], scale=[1]*3)
        prism = pack.barrier(row, [500, 800, 30])
        self.assertEqual(len(prism), 12)
        self.assertAlmostEqual(prism[:, :, 0].min(), 0, places=4)
        self.assertAlmostEqual(prism[:, :, 0].max(), 89, places=4)
        self.assertIsNone(pack.barrier(dict(row, role="low planting"), [0]*3))
