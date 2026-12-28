"""Matched Unreal cameras for the four-house Wolfe Street test. No source asset edits."""

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "Saved" / "regional-rollout"
OUT = ROOT / "Wolfe6"


def read(path):
    return json.loads(path.read_bytes())


def position(site, x, y, z):
    """Metres right, inward, up from each landing datum to the project UE frame."""
    ox, oy, oz = site["frame"]["origin"]
    a, b = site["frame"]["right"]
    return (
        100 * (ox + a * x - b * y),
        -100 * (oy + b * x + a * y),
        100 * (oz + z - 10),
    )


def view(site, origin, target):
    x, y, z = position(site, *origin)
    tx, ty, tz = position(site, *target)
    pitch = math.degrees(math.atan2(tz - z, math.hypot(tx - x, ty - y)))
    yaw = math.degrees(math.atan2(ty - y, tx - x))
    # BugItGo places the capsule origin. BP_MarketWalker adds its 64 cm eye height.
    return f"{x:.1f} {y:.1f} {z - 64:.1f} {pitch:.2f} {yaw:.2f} 0"


def cameras(sites):
    rows = {}

    def add(key, house, eye, aim):
        rows[key] = view(sites[house], eye, aim)

    add("Odd", 319, (8, -15.8, 1.04), (8.8, 0.5, 3.4))
    add("Even", 320, (13.6, -16.5, 1.4), (14.2, 0.6, 3.6))
    add("West", 319, (-6, -10.9, 1), (5.3, 0, 2.85))
    add("East", 320, (33, -10, 1.15), (20, 0.5, 3))
    add("Front317", 317, (4.9, -11.6, 1.14), (3.5, 0.25, 3.28))
    add("Front319", 319, (3.4, -12.1, 1), (4.55, 0.55, 3.36))
    add("Front320", 320, (6, -11.2, 1.31), (4, 0.35, 3.58))
    add("Front324", 324, (1, -12.2, 1.45), (3.4, 0.7, 3.6))
    add("Walk317", 317, (9.6, -4.75, 1.18), (2.2, 0.3, 2.05))
    add("Walk319", 319, (-2.1, -5.84, 1.04), (3.6, 0.15, 1.91))
    add("Walk320", 320, (11.1, -3.4, 1), (5.1, 1, 2.05))
    add("Walk324", 324, (-3.9, -4.48, 1.3), (2, 1.4, 1.95))
    add("Porch317", 317, (2.48, -4.58, 1.04), (1.84, 0.25, 1.2))
    add("Porch319", 319, (4.6, -5.8, 1.02), (4.66, 0.1, 1.36))
    add("Porch320", 320, (6.0, -3.85, 1.05), (6.27, 2.72, 1.35))
    add("Porch324", 324, (1.78, -4.1, 1.38), (1.57, 2.87, 1.32))
    add("Side324", 324, (13, 9.7, 1.3), (7.2, 13.65, 1.47))
    add("RoofsOdd", 319, (-1, -12, 14), (8, 4, 4))
    add("RoofsEven", 320, (20, -19, 17.5), (14, 4.2, 3.6))
    add("Context", 319, (-29, -10.6, 18.4), (7.9, -10.4, 2.1))
    reference = read(ROOT / "R8i/bench/ViewsI.json")["commands"]
    controls = re.findall(r"BugItGo (.*?),\d+:shot [^,]*?/I(MS\d+)\.png", reference)
    assert [k for _, k in controls] == [f"MS0{i}" for i in range(1, 7)]
    rows.update({key: pose for pose, key in controls})
    rows["Return"] = rows["Odd"]
    return rows


def closeups(sites):
    """Roof checks, neighboring context and the view from the open lot at 324."""
    poses = {}

    def add(key, house, eye, aim):
        poses[key] = view(sites[house], eye, aim)

    add("Seams320", 320, (8.9, -5.7, 5.0), (4.34, 1.3, 3.35))
    add("Seams324", 324, (-2.4, -5.8, 5.05), (3.0, 1.3, 3.15))
    add("Hips317", 317, (14, -7.4, 8.8), (3.9, 3.5, 4.4))
    add("Hips320", 320, (14.5, -7, 9.45), (4.2, 3.9, 4.0))
    add("Hips324", 324, (12.4, -8.5, 8.6), (3.6, 4.5, 3.8))
    add("Lot324", 324, (14, -4.7, 1.32), (5, 3.45, 2.91))
    add("Entry324", 324, (6.2, -4.5, 1.36), (2, 1.65, 1.49))
    add("Entry320", 320, (2, -3.45, 1.4), (5.4, 1.75, 1.33))
    add("Entry319", 319, (7.4, -4.93, 1.09), (7.2, 0.3, 1.35))
    add("Entry317", 317, (-2.4, -4.62, 1.07), (1.57, 0.12, 1.46))
    add("Neighbors", 320, (5, -13.6, 1.29), (13.4, 0.4, 3.0))
    add("Group", 319, (34, -10.18, 1.85), (7.6, -10.18, 2.52))
    add("South", 320, (25, -8.25, 1.39), (20, 1.51, 2.73))
    add("North", 319, (22, -8.1, 1.34), (11, 0.6, 2.44))
    add("Back", 319, (17.4, 28.8, 14), (9.3, 5.4, 3.75))
    # Exact starts used in the packaged BP_MarketWalker runs. 88 cm capsule half-height
    # plus 2.15 cm resting floor clearance. UE supplies the rest of the camera offset.
    for key, door in read(OUT / "probes/light.json")["doors"].items():
        x, y, floor = door["surfaces"]["start"]["point"]
        tx, ty, threshold = door["origin"]
        pitch = math.degrees(
            math.atan2(threshold + 126 - floor - 154.15, math.hypot(tx - x, ty - y))
        )
        poses["At" + key.replace("-", "")] = (
            f"{x:.2f} {y:.2f} {floor + 90.15:.2f} {pitch:.2f} {door['yaw']:.3f} 0"
        )
    return poses


def flights(sites):
    # Continuous lateral pan past each row at about 4 m/s, with no screenshots or cuts
    # inside a measured interval. One update on every simulated frame.
    spans = []
    for house, start, end, y, z, target in (
        (319, -7, 24, -11, 1, 8.45),
        (320, 32, -1, -10, 1.28, 14.05),
    ):
        path = []
        for i in range(240):
            t = i / 239
            x = start + (end - start) * t
            aim = 0.52 * target + 0.48 * x
            path.append(
                view(sites[house], (x, y, z + (t - 0.5) * 0.75), (aim, 0.3, 3.1))
            )
        spans.append(path)
    return spans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT / "views.json")
    parser.add_argument("--closeups", action="store_true")
    args = parser.parse_args()
    sites = {
        n: read(ROOT / f"Transfer5/models/{n}.json")["site"]
        for n in (317, 319, 320, 324)
    }
    poses = closeups(sites) if args.closeups else cameras(sites)
    args.out.write_text(
        json.dumps({"poses": poses, "paths": flights(sites)}, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
