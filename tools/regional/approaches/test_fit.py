"""Run python -B tools/regional/approaches/test_fit.py with the R11 dependencies."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import fit
from fit import np, sh


def flat(xy):
    return np.zeros(len(np.asarray(xy).reshape(-1, 2)))


def ground(xyz):
    return xyz, sh.STRtree(sh.polygons(xyz[:, :, :2]))


def patch_of_ground(apex=0):
    corners = [[-1, 0, 0], [-1, -4, 0], [1, -4, 0], [1, 0, 0]]
    # An off-centre high point falls between all three sampled lanes.
    return np.array([[c, corners[(i + 1) % 4], [0.23, -2.16, apex]] for i, c in enumerate(corners)])


class Geometry(unittest.TestCase):
    u = np.array([1, 0])
    v = np.array([0, -1])
    origin = np.zeros(2)

    def make_walk(self, finish):
        edge = np.array([[-0.615, -4.0], [0.0, -4.0], [0.615, -4.0]])
        with patch.object(fit, "grade", flat):
            return fit.ribbon(self.origin, self.u, self.v, 4.0, 1.1, finish, edge, np.zeros(3))

    def test_sidewalk_first_hit_and_missing_near_side(self):
        # The second slab is across the road. It must never become the destination.
        slab = patch_of_ground() * [1, -0.35, 1] - [0, 4.4, -7]
        walks = fit.Sidewalks(np.concatenate([slab, slab - [0, 8, 0]]), ["brick"] * 8)
        self.assertAlmostEqual(walks.first(self.origin, self.v, 5.0), 3.0)
        z, finish = walks.sample(np.array([[0, -3.4]]))
        self.assertEqual((z[0], finish), (7, "brick"))
        with self.assertRaisesRegex(ValueError, "same-side sidewalk"):
            walks.first(np.array([0, -5]), self.v, 5.0)
        with self.assertRaisesRegex(ValueError, "ambiguous sidewalk"):
            walks.sample(np.array([[0, -3.4], [2, -3.4]]))

    def test_recessed_joints_flare_uvs_and_winding(self):
        for finish in ("concrete", "brick"):
            grid, joint = self.make_walk(finish)
            self.assertEqual(joint.sum(), 2 if finish == "concrete" else 0)
            self.assertTrue((grid[joint, :, 2] < 0.014).all())
            self.assertAlmostEqual(np.ptp(grid[0, :, 0]), 1.10)
            self.assertAlmostEqual(np.ptp(grid[-1, :, 0]), 1.23)
            self.assertAlmostEqual(grid[-1, 1, 2], 0.004)
            faces = fit.triangles(grid, joint, finish)
            self.assertEqual(sum(f[0] == "joint" for f in faces), joint.sum() * 8)
            geo = np.array([f[1:] for f in faces]).reshape(-1, 3, 5)
            a, b = (geo[:, i] - geo[:, 0] for i in (1, 2))
            n = np.cross(a[:, :3], b[:, :3])
            self.assertTrue((n[:, 2] >= 0).all())
            self.assertTrue((np.linalg.norm(n, axis=1) > 1e-8).all())
            self.assertTrue((abs(a[:, 3] * b[:, 4] - a[:, 4] * b[:, 3]) > 1e-8).all())
            self.assertTrue((n[-4:] @ [*self.v, 0] > 0).all())

    def test_interior_peak_and_missing_support(self):
        faces = fit.triangles(*self.make_walk("concrete"), "concrete")
        stats = fit.verify_surface(faces, self.u, self.v, ground(patch_of_ground()))
        self.assertEqual(stats["cover_mm"], [4, 16])
        with self.assertRaisesRegex(ValueError, "ground bleed"):
            fit.verify_surface(faces, self.u, self.v, ground(patch_of_ground(0.020)))
        with self.assertRaisesRegex(ValueError, "unsupported path"):
            fit.verify_surface(faces, self.u, self.v, ground(patch_of_ground()[:-1]))

    def test_neighbor_and_edge_of_trunk(self):
        shape = sh.box(-0.6, -3, 0.6, 0)
        site = {
            "plan": {"footprint": sh.get_coordinates(sh.box(-2, 1, 2, 4))},
            "neighbors": sh.geometry.mapping(sh.box(3, 0, 4, 3)),
        }
        scene = SimpleNamespace(
            solids=sh.STRtree([sh.box(-1, 0, 1, 1)]),
            ids=["a/landing"],
            trunks=sh.STRtree([sh.Point(0.75, -2)]),
            radii=np.array([0.10]),
        )
        step = {"id": "a/landing"}
        fit.Context.clear(scene, site, step, shape)
        scene.radii[:] = 0.16
        with self.assertRaisesRegex(ValueError, "trunk"):
            fit.Context.clear(scene, site, step, shape)
        scene.ids[0] = "b/steps/1"
        with self.assertRaisesRegex(ValueError, "projecting"):
            fit.Context.clear(scene, site, step, shape)
        site["neighbors"] = sh.geometry.mapping(sh.box(0.59, -3, 1, -2))
        with self.assertRaisesRegex(ValueError, "mapped neighbor"):
            fit.Context.clear(scene, site, step, shape)

    def test_lowest_tread_not_porch_extent(self):
        base = {"mesh": "molding", "solid": True, "yaw": 90}
        steps = [
            {**base, "id": "a/landing", "loc": [0, -2, 3], "scale": [4, 1.8, 0.8]},
            {**base, "id": "a/steps/1", "loc": [0.31, -0.55, 3], "scale": [1.1, 0.31, 0.65]},
            {**base, "id": "a/steps/2", "loc": [0.62, -0.55, 3], "scale": [1.1, 0.31, 0.5]},
        ]
        p, toe, _, v = fit.lowest(steps)
        self.assertEqual(p["id"], "a/steps/2")
        np.testing.assert_allclose(toe, [0.62, 0], atol=1e-8)
        np.testing.assert_allclose(v, [1, 0], atol=1e-8)
        self.assertEqual(fit.lowest(steps[:1])[0]["id"], "a/landing")


@unittest.skipUnless((fit.E / "full/routes.json").is_file(), "needs local R11E and R2–R8i inputs")
class InstalledSelection(unittest.TestCase):
    def test_screen_and_pilot(self):
        paths = fit.screen()
        self.assertEqual(len(paths), 114)
        self.assertEqual(sum(r["status"] == "fit" for r in paths.values()), 51)
        for key, row in paths.items():
            if row["status"] == "hold":
                self.assertTrue(row["reason"], key)
                self.assertNotIn("tri", row)
                continue
            self.assertEqual(row["toe"], row["centerline"][0])
            self.assertEqual(row["end"], row["centerline"][-1])
            self.assertLess(row["hard_fraction"], 0.70)
            self.assertGreater(row["cover_mm"][0], 1)
            self.assertLess(row["cover_mm"][1], 85)
        self.assertEqual(paths["VGIN:2317507"]["material"], "brick")
        self.assertGreater(paths["VGIN:2312442"]["max_running_pct"], 14)
        self.assertEqual(paths["VGIN:2312733"]["reason"], "already close to sidewalk")
        self.assertEqual(paths["VGIN:2321581"]["reason"], "mostly hard ground in R4a")
        self.assertEqual(paths["VGIN:2324555"]["reason"], "no same-side sidewalk")
        transfer = fit.OUT / "paths.json"
        if transfer.is_file():
            self.assertEqual(
                json.dumps(paths, allow_nan=False, separators=(",", ":")), transfer.read_text()
            )


if __name__ == "__main__":
    unittest.main()
