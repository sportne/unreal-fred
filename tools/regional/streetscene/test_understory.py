"""Desktop placement and geometry controls. No stage or Unreal required."""
from dataclasses import replace
from math import cos, radians, tan
import unittest
from unittest.mock import patch

if __package__:
    from . import lowplants, understory as u
else:
    import lowplants
    import understory as u

from automatic.survey import _tile

np, sh = u.np, u.sh


class PlantingTests(unittest.TestCase):
    def test_cluster_gap_moves_only_grass_roots(self):
        p, = [p for p in u.POCKETS if p.cluster_gap]
        self.assertEqual((p.house, p.name), ("713", "border"))
        bed = dict(id="Lee_713_border_soil", scale=[p.length/1.56, p.depth/1.24, 1],
                   xyz_m=[0, 0, 0], **u.tilt(0., np.zeros(2)))
        roots = []
        for old, new in zip(u.group(replace(p, cluster_gap=0.), bed), u.group(p, bed), strict=True):
            if old["mesh"] == lowplants.CLUMP:
                roots.append(new["xyz_m"])
                old["xyz_m"] = new["xyz_m"]
            self.assertEqual(old, new)
        x, y, _ = np.array(roots).T
        self.assertEqual(len(x), 6)
        self.assertEqual(np.flatnonzero(np.diff(x) > .8).tolist(), [1])
        self.assertGreater(np.ptp(y), .18)

    def test_clipped_terrain(self):
        # The four corners agree, but the middle is too high to seat a flat strip.
        corners = [[-1., -1., 0.], [1., -1., 0.], [1., 1., 0.], [-1., 1., 0.]]
        faces = np.array([[a, b, [0., 0., .05]] for a, b in zip(corners, corners[1:]+corners[:1])])
        for tris, reason in ((faces, "rim"), (faces[:-1], "Missing grade")):
            with self.assertRaisesRegex(ValueError, reason):
                u.fit(np.zeros(2), 0, sh.box(-1, -1, 1, 1), tris)

    def test_adjustable_row(self):
        p = u.POCKETS[1]
        bed = dict(id="bed", scale=[p.length/1.56, p.depth/1.24, 1],
                   xyz_m=[0, 0, 0], **u.tilt(-112, np.array([.03, -.05])))
        rows = list(u.group(p, bed))
        self.assertEqual(rows, list(u.group(p, bed)))
        denser = list(u.group(replace(p, spacing=.72), bed))
        self.assertEqual(len(denser), len(rows)+1)
        with self.assertRaisesRegex(ValueError, "Root outside"):
            u.plant(bed, "Clump", 0, 0, p.depth, 0, (.4, .4, .3))


@unittest.skipUnless((u.LIVE/"geometry/manifest.json").is_file(), "Requires R12C live transfers")
class LeeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = u.placements()
        cls.hosts = {r["id"]: r for r in u.load(u.HERE/"street.json")["placements"]+cls.rows}

    def test_repeat(self):
        self.assertEqual(self.rows, u.placements())
        self.assertEqual(set(r["mesh"] for r in self.rows), {u.SOIL, *u.SIZE})
        self.assertEqual(sum(r["mesh"] == u.SOIL for r in self.rows), len(u.POCKETS))

    def test_approach_and_slab_controls(self):
        p = u.POCKETS[0]
        for change in [dict(inset=4.4), dict(setback=-1.)]:
            with patch.object(u, "POCKETS", [replace(p, **change)]), self.assertRaises(ValueError):
                u.placements()

    def test_soil_against_world_grade(self):
        terrain, lo, hi = _tile("C314")["ground"]
        for bed in self.rows:
            if bed["mesh"] != u.SOIL:
                continue
            x, y, z = bed["xyz_m"]
            xy = np.array([x, y])
            ground = terrain[((lo <= xy+3) & (hi >= xy-3)).all(axis=1)]
            area = u.project(bed, (1.56, 1.24, .02), -.014)
            points = sh.get_coordinates(sh.intersection(u.plan(ground), area))
            a, b = u.axes(bed["yaw_deg"])
            p, r = radians(bed["pitch_deg"]), radians(bed["roll_deg"])
            dz = z + (points-xy) @ (a*tan(p)-b*tan(r)/cos(p)) - u._heights(ground, points)
            self.assertGreater(dz.min(), 0)
            self.assertLess(dz.max(), .011)

    def test_all_stem_bases_in_loam(self):
        roots = {}
        for mesh in u.SIZE:
            xyz = np.array([p for tri, _, _ in lowplants.geometry(mesh)[lowplants.PALETTE]
                            for p in tri])/100
            roots[mesh] = xyz[xyz[:, 2] == 0]
            self.assertGreater(len(roots[mesh]), 0)
        for row in self.rows:
            if row["mesh"] == u.SOIL:
                continue
            host = self.hosts[row["host"]]
            xyz = roots[row["mesh"]]*row["scale"] @ u.basis(row) + row["xyz_m"]
            local = (xyz-host["xyz_m"]) @ u.basis(host).T / host["scale"]
            self.assertLess(abs(local[:, 2]).max(), 1e-8)
            self.assertTrue((abs(local[:, :2]) < [.75, .59]).all(), row["id"])

    def test_tree_reserve(self):
        mesh = u.load(u.ROLLOUT.parent/"phase4a1/transfer/StreetTree.json")["meshes"][0]
        for tree in u.load(u.HERE/"foliage.json")["placements"]:
            faces = (np.array(mesh["vertices"])*tree["scale"])[mesh["faces"]]
            low = faces[faces[:, :, 2].min(axis=1) <= 2]
            self.assertLess(np.linalg.norm(low[:, :, :2], axis=2).max(), .36)


if __name__ == "__main__":
    unittest.main()
