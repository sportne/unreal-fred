"""Desktop tests for the offscreen trial. Never launch Unreal."""

import hashlib
import io
import json
import unittest
from unittest.mock import patch

if __package__:
    from . import preview as p
else:
    import preview as p


class PreviewTests(unittest.TestCase):
    row = dict(id="713", mesh="/Game/Streetscape/SM_Fred_StreetTree",
               xyz_m=[-422.5, -620.25, 15.5], yaw_deg=240, scale=[1, 1, 1.04])

    def test_grid_and_rotation(self):
        with patch.object(p.Path, "stat", autospec=True) as stat, \
                patch.object(p.Path, "read_bytes", return_value=b"mesh"):
            stat.return_value.st_size = 5000
            row = p.placement(dict(self.row, pitch_deg=1, roll_deg=-2))
        self.assertEqual(row["xyz_cm"], [-42250, 62025, 550])
        self.assertEqual(row["rotation"], [1, 240, -2])
        self.assertEqual(row["scale"], [1, 1, 1.04])

    def test_bad_rows(self):
        with patch.object(p.Path, "stat", autospec=True) as stat, \
                patch.object(p.Path, "read_bytes", return_value=b"mesh"):
            stat.return_value.st_size = 5000
            for changes in [dict(mesh="/Game/../SM_Test"), dict(mesh="/Game/Level"),
                            dict(yaw_deg=float("nan")), dict(xyz_m=[0, 0, 15]),
                            dict(scale=[1, 0, 1]), dict(roll_deg="2")]:
                with self.subTest(changes), self.assertRaises(ValueError):
                    p.placement(dict(self.row, **changes))

    def test_duplicate_in_second_input(self):
        with patch.object(p, "read", return_value={"placements": [self.row]}), \
                patch.object(p, "placement", return_value=self.row):
            with self.assertRaises(ValueError):
                p.placements()

    def test_prop_without_host(self):
        with patch.object(p, "read", return_value={"placements": [dict(self.row, host="missing")]}):
            with self.assertRaisesRegex(ValueError, "Missing host"):
                p.placements()

    def test_limits(self):
        for name in ["../R12C", "a,b", "test run", "/before", "x:log", ""]:
            with self.subTest(name), self.assertRaises(ValueError):
                p.destination(name)
        self.assertEqual(p.destination("test_2"), p.OUT / "test_2")

    def test_capture_commands(self):
        dest = p.destination("test")
        commands = []
        for side in ["before", "after"]:
            args = p.command(dest / side)
            self.assertEqual(args[:3], [p.ENGINE, p.PROJECT, p.LEVEL])
            self.assertTrue({"-game", "-unattended", "-RenderOffscreen", "-ForceEnablePython",
                             "-NoSplash", "-NoSaveConfig", "-NoTraceServer", "-NoWrite",
                             "-UDPMESSAGING_TRANSPORT_ENABLE=false"} <= set(args))
            csv, = [a for a in args if str(a).startswith("-csvExecCmds=")]
            self.assertEqual(csv.count(":BugItGo "), 14)
            self.assertEqual(csv.count(":shot "), 14)
            for name, pose in p.VIEWS.items():
                self.assertIn(":BugItGo " + pose + ",", csv)
                self.assertIn(f"filename={dest.as_posix()}/{side}/{name}.png", csv)
            commands.append(csv.replace("/" + side + "/", "/"))
        self.assertEqual(*commands)

    def test_camera_height_and_angles(self):
        eye = [-43777, 62016, 846, 3.42, 355.28, 0, 78]
        p.check_camera("Lee", eye)
        for axis in range(7):
            bad = eye.copy()
            bad[axis] += 1
            with self.subTest(axis), self.assertRaises(ValueError):
                p.check_camera("Lee", bad)

    def test_planting_views_append_only(self):
        self.assertEqual(list(p.PLANTING_VIEWS.items())[:14], list(p.VIEWS.items()))
        self.assertEqual(list(p.PLANTING_VIEWS)[14:], ["Hedge713", "Flowers715"])
        p.check_camera("Hedge713", [-42347.11, 62458.32, 756.47, -21, -63.45, 0, 78])
        p.check_camera("Flowers715", [-42885, 61449.28, 719.58, -19, -45.81, 0, 78])
        for side in ("before", "after"):
            args = p.command(p.destination("garden") / side, p.PLANTING_VIEWS)
            csv, = [a for a in args if str(a).startswith("-csvExecCmds=")]
            self.assertEqual(csv.count(":shot "), 16)
            for key in ("Hedge713", "Flowers715"):
                self.assertIn(":BugItGo " + p.PLANTING_VIEWS[key] + ",", csv)
                self.assertIn(f"/{side}/{key}.png", csv)

    def test_comparison_sides(self):
        base, extra = {"tree": 1, "well": 2}, {"plant": 3}
        inputs = dict(placements=base)
        self.assertEqual(p.active_rows(inputs, "before"), {})
        self.assertEqual(p.active_rows(inputs, "after"), base)
        inputs["understory"] = extra
        self.assertEqual(p.active_rows(inputs, "before"), base)
        self.assertEqual(p.active_rows(inputs, "after"), base | extra)
        for invalid in ({}, {"tree": 4}):
            with self.assertRaises(ValueError):
                p.active_rows(dict(placements=base, understory=invalid), "after")

    def test_additive_rows_and_cached_template(self):
        plant = dict(self.row, mesh=p.lowplants.CLUMP, host="well")
        base = {"well": {}}
        with patch.object(p.lowplants, "digest", return_value="sha") as digest:
            extra = p.normalize([plant, dict(plant, id="other")], base)
            digest.assert_called_once_with(p.lowplants.CLUMP, p.CONTENT)
            self.assertEqual(extra["other"]["sha256"], "sha")
            self.assertEqual(set(extra), {"713", "other"})
        with self.assertRaisesRegex(ValueError, "Missing host"):
            p.normalize([plant], {})
        with self.assertRaisesRegex(ValueError, "repeated"):
            p.normalize([dict(plant, id="well")], base)

    def test_preflight_and_stale_stage(self):
        installed = dict(level=p.LEVEL, input_sha="a", sites=p.VIEWS)
        probe = dict(input_sha="a", failures=[])
        snap = dict(profile="R12C", input_sha="b")
        with patch.object(p, "read", side_effect=[installed, probe, installed]), \
                patch.object(p, "verify_transfer") as verify, \
                patch.object(p.Path, "is_file", return_value=True):
            self.assertEqual(p.stage(require_snapshot=False), "a")
            verify.assert_called_once_with(installed)
        with patch.object(p, "read", side_effect=[installed, probe, installed, snap]), \
                patch.object(p.Path, "is_file", return_value=True):
            with self.assertRaisesRegex(ValueError, "snapshot"):
                p.stage()

    def test_stale_live_transfer(self):
        # Install, verify and probe agree, but live has advanced independently.
        installed = dict(level=p.LEVEL, input_sha="a", sites=p.VIEWS)
        probe = dict(input_sha="a", failures=[])
        for receipt in (dict(seal="other"), dict(seal="a", files={"sites.json": "edited"})):
            with self.subTest(receipt=receipt), \
                    patch.object(p, "read", side_effect=[installed, probe, installed, receipt]), \
                    patch.object(p.Path, "is_file", return_value=True):
                with self.assertRaisesRegex(ValueError, "live transfer"):
                    p.stage(require_snapshot=False)

    def test_edited_geometry_with_unchanged_receipt(self):
        sha = hashlib.sha256(b"original").hexdigest()
        sites = {k: {"sha": sha} for k in p.VIEWS if k.startswith("Arc_")}
        receipt = dict(files={f"geometry/{k}.bin": sha for k in sites})
        seal = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest()
        with patch.object(p, "read", return_value=dict(receipt, seal=seal)), \
                patch.object(p.Path, "open", return_value=io.BytesIO(b"edited")):
            with self.assertRaisesRegex(ValueError, "Changed R12C transfer file geometry/Arc_"):
                p.verify_transfer(dict(input_sha=seal, sites=sites))


if __name__ == "__main__":
    unittest.main()
