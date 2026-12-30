"""Offline timing checks for block comparison commands."""

import unittest

import compare


class Timing(unittest.TestCase):
    def test_schedule(self):
        views = {"CKShop": "12 34 56 7 8 0", "MS01": "98 76 54 3 2 0"}
        # A retake can move the second camera to the start of the route.
        for route in (views, {"MS01": views["MS01"]}):
            self.check_route(route)

    def check_route(self, views):
        script = (compare.HERE / "compare_ue.py").as_posix()
        for block in ("Blocks03", "Blocks04"):
            for side in ("before", "after"):
                out = compare.preview.ROLL / block / "trial" / side
                args = compare.capture_command(out, views)
                events = next(a for a in args if a.startswith("-csvExecCmds="))
                timeline = events.split("=", 1)[1].split(",")
                warm = block == "Blocks04"
                first = 120 if warm else 55
                expected = ["28:FOV 78", "33:Ghost"]
                if warm:
                    expected.extend([
                        f"36:BugItGo {next(iter(views.values()))}",
                        f"100:py {script} setup",
                        "101:Fred.Dev noon",
                        "102:Fred.Dev clouds",
                    ])
                else:
                    expected.insert(0, f"43:py {script} setup")
                for i, (name, pose) in enumerate(views.items()):
                    frame = first + 72 * i
                    expected.extend([
                        f"{frame}:BugItGo {pose}",
                        f"{frame+65}:py {script} {name}",
                        f"{frame+66}:shot -nosuffix filename={out.as_posix()}/{name}.png",
                    ])
                expected.append(f"{frame+76}:quit")
                self.assertEqual(timeline, [
                    "5:r.TSR.History.ScreenPercentage 100",
                    "6:r.Shadow.CSM.MaxCascades 2",
                    "7:r.Shadow.MaxCSMResolution 1024",
                    "9:r.AntiAliasingMethod 4",
                    *expected,
                ])
                profile = next(a for a in args if a.startswith("-ExecCmds="))
                self.assertTrue(profile.endswith(f"csvprofile FRAMES={frame+85}"))


if __name__ == "__main__":
    unittest.main()
