"""Street and roof framing checks. No Blender installation or local cache needed."""

import math
import unittest

if __package__:
    from . import sites, studio
else:
    import sites
    import studio


def project(view, point):
    """Fraction of a frame, measured from its centre."""
    x, y, z = (a - b for a, b in zip(point, view["location"], strict=True))
    u, v, w = view["direction"]
    horizontal = math.hypot(u, v)
    depth = x * u + y * v + z * w
    scale = view["lens"] / (36 * depth)
    right = (x * v - y * u) / horizontal
    up = z * horizontal - w * (x * u + y * v) / horizontal
    dx, dy = view["shift"]
    return (right * scale - dx), (up * scale - dy) * view["aspect"]


def landmarks(site):
    pts = [(x, y, 0) for x, y in site["footprint"]]
    pts.extend(p for roof in site["roofs"] for f in roof["faces"] for p in f)
    # Preserve the R11 projecting steps in the framing test, at their real
    # local position. Include deeply buried corners that must not skew a view.
    toe = -0.29 if site["entry"] else -1.06
    pts.extend([(site["width"] / 2 + dx, toe, -0.45) for dx in (-0.55, 0.75)])
    return pts


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.shops = sites.load_sites()

    def assert_in_frame(self, view, point):
        self.assertLess(max(map(abs, project(view, point))), 0.5, (view, point))

    def test_ground_and_group_order(self):
        for s in self.shops.values():
            pts = landmarks(s)
            for name in studio.ANGLES:
                v = studio.camera(s, name, pts, sites.grade)
                self.assertEqual(v, studio.camera(s, name, pts[::-1], sites.grade))
                self.assertGreater(v["lens"], 16)
                x, y, z = v["location"]
                if name == "roof":
                    self.assertGreater(y, max(p[1] for p in pts))
                    self.assertLess(v["direction"][2], 0)
                    continue
                self.assertAlmostEqual(z - sites.grade(s, x, y), 1.65)
                self.assertEqual(v["direction"][2], 0)
                if name != "front":
                    self.assertGreater(y, s["curb_y"])
                    self.assertLess(y, -1.1)

    def test_whole_front_and_stepped_roof(self):
        for s in self.shops.values():
            pts = landmarks(s)
            for name in ("front", "roof"):
                view = studio.camera(s, name, pts, sites.grade)
                for p in pts:
                    if p[2] >= 0:
                        self.assert_in_frame(view, p)

    def test_walk_and_threshold(self):
        for s in self.shops.values():
            pts = landmarks(s)
            for name in ("entry", "left", "right"):
                view = studio.camera(s, name, pts, sites.grade)
                for x, y, _ in pts[-2:]:
                    self.assert_in_frame(view, (x, y, sites.grade(s, x, y)))
                for dx in (-1.18, 1.18):
                    self.assert_in_frame(view, (s["width"] / 2 + dx, 0, 3.2))
                if name == "left" and s["passages"]:
                    self.assert_in_frame(view, (0, 5.5, 5.1))

    def test_william_service_step(self):
        site = self.shops["VGIN:2317293"]
        toe = (0.5402, -0.88, -0.48)
        view = studio.camera(site, "entry", [*landmarks(site), toe], sites.grade)
        self.assert_in_frame(view, (*toe[:2], sites.grade(site, *toe[:2])))
        self.assert_in_frame(view, (5.7255, 0, 3.1))

    def test_reject_reversed_camera(self):
        with self.assertRaises(ValueError):
            studio.fit_frame([0, 0, 0], [0, 1, 0], [[0, -1, 1]], 1, 0.88)

    def test_model_provenance(self):
        data = {
            "site": {"id": "shop"},
            "previous": [{"site": "shop", "mesh": "stock"}],
            "detailed": [{"site": "shop", "mesh": "custom"}],
            "definitions": {"custom": [1]},
        }
        models = ("previous", "detailed")
        before = studio.model_hashes(data, models)
        data["definitions"]["custom"][0] = 2
        after = studio.model_hashes(data, models)
        self.assertEqual(before["previous"], after["previous"])
        self.assertNotEqual(before["detailed"], after["detailed"])
        data["site"]["id"] = "different"
        with self.assertRaises(ValueError):
            studio.model_hashes(data, models)


if __name__ == "__main__":
    unittest.main()
