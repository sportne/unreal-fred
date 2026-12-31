"""Run after lee.py with the same local city inputs."""
from copy import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import lee
import lee_check as check
from lee import load, np, sh
import pack
from roads_check import check_plane


class InstalledRow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = lee.Lee()
        cls.scene.verge()
        cls.scene.plant()
        cls.actors = load(lee.ACTORS)
        cls.posts = check.inventory(cls.scene, cls.actors)
        lee.foliage.LIVE = lee.TRANSFER
        cls.fronts = list(lee.foliage.fronts())
        cls.sites = load(lee.TRANSFER/"sites.json")
        cls.desc = load(lee.TRANSFER/"descriptions.json")

    def test_surfaces_and_pack(self):
        # Reopen the actual handoff, verify grade at all vertices, exercise
        # float32 conversion and collision synthesis outside the shared pack.
        files = ("surfaces.npz", "placements.json", "materials.json")
        with np.load(lee.OUT/files[0], allow_pickle=False) as source:
            for k, raw in source.items():
                self.assertTrue(np.array_equal(raw, np.concatenate(self.scene.surfaces[k])))
                xyz = raw[:, :, :3] / [100, -100, 100] + [0, 0, 10]
                if k == "sod":
                    outer = self.scene.station(xyz[:, :, :2])[:, :, 1].mean(axis=1) < lee.EDGE
                    check_plane(xyz[outer], self.scene.terrain["SiteSlab"], lee.SOD)
                    xyz = xyz[~outer]
                check_plane(xyz, self.scene.terrain["ground"], lee.SOD if k == "sod" else lee.SOIL)
        self.assertEqual(load(lee.OUT/files[1]), self.scene.placements())
        with TemporaryDirectory(dir=lee.OUT) as tmp:
            root = Path(tmp)
            (root/"lee").mkdir()
            for f in files:
                (root/"lee"/f).write_bytes((lee.OUT/f).read_bytes())
            result = pack.pack(["lee"], root)
            self.assertEqual(set(result["cells"]), {"X98Y102"})
            for number in lee.STEMS:
                key = "Lee_"+number+"_tree"
                tree = result["placements"][key]
                proxy = result["placements"]["Trunk_"+key]
                self.assertTrue(np.allclose(np.subtract(proxy["xyz_cm"], tree["xyz_cm"]), [0, 0, 110]))
                self.assertEqual(proxy["scale"], [.24, .24, 2.2])

    def test_bn_support(self):
        # Match the walk08 transfer's BN actors, then sample the existing
        # overlays in addition to the R2 slab and R3 substrate checked above.
        from expansion import bnplants

        walk = lee.bn.STREET
        slab = next(r for r in walk.placements() if r["id"] == "Street_BNL_Walk")
        lawn = bnplants.group.lawn(*next(bnplants.lawns()))
        existing = {
            "sod": (walk.geometry()[slab["mesh"]][lee.public.SLAB], slab["xyz_cm"], 1279, .6),
            "loam": (lawn.parts[lee.kit.SOD], (lawn.xyz-[0, 0, 10])*[100, -100, 100], 1776, .9),
        }
        for name, (faces, pivot, count, offset) in existing.items():
            self.assertEqual(len(faces), count)
            tri = np.asarray([t for t, _, _ in faces])+pivot
            probes = np.concatenate(self.scene.surfaces[name])[:, :, :3].mean(axis=1)
            gap = probes[:, 2] - lee._heights(tri, probes[:, :2])
            self.assertTrue(np.allclose(gap, offset, atol=.001), (name, gap.min(), gap.max()))

    def test_duplicate_fixture(self):
        extra = {"asset": "/Game/Streetscape/SM_Fred_TimberPole.SM_Fred_TimberPole",
                 "instances": [[-41348.92, 64368.35, 654.99]]}
        with self.assertRaisesRegex(AssertionError, "Changed street furniture"):
            check.inventory(self.scene, self.actors | {"second": {"components": {"post": extra}}})

    def test_raised_roots(self):
        scene = copy(self.scene)
        key = next(k for k in scene.rows if k.endswith("_Shrub_0"))
        row = scene.rows[key]
        scene.rows = scene.rows | {key: dict(row, xyz_m=np.add(row["xyz_m"], [0, 0, .03]))}
        with self.assertRaisesRegex(AssertionError, "Root off grade"):
            check.garden(scene, np.concatenate(self.fronts))

    def test_old_715_branch_over_drive(self):
        scene = copy(self.scene)
        key = "Lee_715_tree"
        scene.rows = scene.rows | {key: dict(scene.rows[key], yaw_deg=30.)}
        with self.assertRaisesRegex(AssertionError, "Low branch over paving at 715"):
            check.branches(scene, np.concatenate(self.fronts), self.posts)

    def test_entries(self):
        def trace(scene):
            return check.routes(scene, self.posts, self.sites, self.desc, self.fronts)

        self.assertEqual(trace(self.scene), load(lee.OUT/"routes.json"))
        blocked = copy(self.scene)
        blocked.paving = blocked.paving - sh.box(112.3, 8, 113.6, 8.4)
        with self.assertRaisesRegex(AssertionError, "Broken approach VGIN:2311747"):
            trace(blocked)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    unittest.main()
