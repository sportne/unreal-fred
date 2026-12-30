"""Generate camera schedules and exact zero-based elapsed-time intervals for bench.ps1."""

import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGIONAL = HERE.parents[2]
sys.path.insert(0, str(REGIONAL))
from rollout.fast_flight import fast_flight

OUT = REGIONAL.parents[1] / "Saved/regional-rollout/Blocks02/gtx"
PREFIX = (
    "5:r.TSR.History.ScreenPercentage 100,6:r.Shadow.CSM.MaxCascades 2,"
    "7:r.Shadow.MaxCSMResolution 1024,22:r.TSR.History.ScreenPercentage,"
    "23:r.Shadow.CSM.MaxCascades,24:r.Shadow.MaxCSMResolution,"
    "9:r.AntiAliasingMethod 4,12:r.ScreenPercentage,14:r.ShadowQuality,"
    "17:t.MaxFPS,19:r.VSync,21:r.AntiAliasingMethod,28:FOV 78,33:Ghost,"
)


def line(poses, first=234, tail=15, *, diag=False):
    """First pose at 44. First moving pose at first. CSV view follows command by one row."""
    pose0, *poses = poses
    cmds = [f"44:BugItGo {pose0}"]
    cmds.extend(f"{i}:BugItGo {pose}" for i, pose in enumerate(poses, first))
    end = first + len(poses)
    return {
        "commands": PREFIX + ",".join(cmds),
        "frames": end + tail,
        "diag": diag,
        "score": [[first + 1, end + 1]],
    }


def legacy():
    # Preserve the R8i grades and centimetre rounding for every pose in these three walks.
    def track(name, pitch, yaw, first, tail, diag):
        with (HERE / (name + ".csv")).open(newline="") as stream:
            header, *xyz = csv.reader(stream)
        assert header == ["x_cm", "y_cm", "z_cm"]
        return line(
            [" ".join(row) + f" {pitch} {yaw} 0" for row in xyz], first, tail, diag=diag
        )

    town = track("Town", -3, 63, 140, 14, True)
    town["commands"] += ",82:GetAll Actor bHidden,545:GetAll Actor bHidden"
    river = [
        -226250 + round(1050 * math.sin(math.pi * i / 80) ** 2) for i in range(1, 81)
    ]
    low = line(
        [f"{x} -196050 500 1 -90 0" for x in [-226250] + river * 4], 92, 22, diag=True
    )
    low["score"] = [[173, 413]]  # Discard the first out-and-back.

    def glide(x, tail):
        return line(
            [f"{x} {9000 - i * 50} 4100 -27 -90 0" for i in range(361)], 130, tail
        )

    return {
        "Cross": glide(-99000, 17),
        "Join": track("Join", -12, -122, 130, 17, False),
        "Glide": glide(-12500, 22),
        "Town": town,
        "Edge": track("Edge", -3, -117, 140, 14, True),
        "Low": low,
    }


def traverse(start, stop, z, pitch, yaw, ticks=240):
    # Interpolate centimetre capsule positions against equally spaced street grades.
    poses = []
    for i in range(ticks + 1):
        t = i / ticks
        k = t * (len(z) - 1)
        j = min(int(k), len(z) - 2)
        height = z[j] + (z[j + 1] - z[j]) * (k - j)
        x, y = (round(a + t * (b - a)) for a, b in zip(start, stop, strict=True))
        poses.append(f"{x} {y} {round(height)} {pitch} {yaw} 0")
    return line(poses)


def square():
    # MS01?06 from streetscene/preview.py and overview from blocks/viewpoints.py.
    points = [
        "-268.33 916.79 328.47 0 64.032 0",
        "1225.37 4015.98 283.75 6 153.59 0",
        "-2710.11 5983.72 514.27 6 154.772 0",
        "-5867.44 5617 754.81 2 157.703 0",
        "-7200.14 5947.94 966 -6 -4.161 0",
        "-8049.84 4695.74 811.68 -4 -26.565 0",
        "6842.37 7423.75 10181.77 -32 -127.747 0",
    ]
    moves, spans = [], []
    for i, pose in enumerate(points):
        frame = 44 + 180 * i
        moves.append(f"{frame}:BugItGo {pose}")
        spans.append([frame + 80, frame + 160])
    return {
        "commands": PREFIX + ",".join(moves),
        "frames": spans[-1][1] + 16,
        "diag": False,
        "score": spans,
    }


def approach():
    # Exact M9 inbound path, framing and scoring used by buildings/runtime/results.py.
    pitch = math.degrees(math.atan2(-101, math.hypot(-172, 230)))
    yaw = math.degrees(math.atan2(-230, -172))
    poses = [
        f"{-39000 + i * 180} {102000 + i * 240} 9336 {pitch:.2f} {yaw:.2f} 0"
        for i in range(239, -1, -1)
    ]
    plan = line([poses[0]] + poses)
    plan["score"] = [[243, 463]]
    return plan


def city():
    # Caroline and William use 1.68 m nominal eye height sampled from street_ground.
    # Lee passes the four installed Arc house cameras at about 3.5 m/s.
    return {
        "Square": square(),
        "North": traverse(
            (-581, -492),
            (-5054, -9436),
            [318, 316, 316, 316, 316, 316, 338, 346, 353, 363, 369],
            8,
            -84,
        ),
        "West": traverse(
            (-4517, -9705),
            (-45, -760),
            [367, 354, 352, 340, 334, 305, 305, 305, 305, 305, 297],
            9,
            99,
        ),
        "South": traverse(
            (4696, 10062),
            (224, 1118),
            [258, 262, 263, 269, 276, 282, 291, 278, 298, 301, 312],
            8,
            -84,
        ),
        "William": traverse(
            (-8095, 4383),
            (-939, 805),
            [809, 752, 694, 637, 586, 534, 478, 423, 379, 352, 332],
            8,
            -55,
        ),
        "Lee": traverse((-42507, 63512), (-43978, 61094), [743, 721, 695, 655], 7, -36),
        "City": traverse((0, 45000), (0, -45000), [3600, 3600], -14, -90, 300),
        "Lafayette": approach(),
    }


def walking():
    # Twelve metres at 1.5 m/s. Follow the baseline AW, BC and CC lanes and
    # the LeeWalk tangent. Heights sample the street every two metres.
    return {
        "WilliamWalk": traverse(
            (-5416, 1690), (-4342, 1154), [563, 552, 536, 522, 505, 491, 479], 7, -55
        ),
        "GablesWalk": traverse(
            (-1628, -5112), (-2165, -6185), [300, 299, 299, 304, 308, 315, 325], 7, -84
        ),
        "TerraceWalk": traverse(
            (4105, 6333), (3569, 5259), [269, 268, 270, 271, 270, 270, 272], 7, -84
        ),
        "LeeWalk": traverse(
            (-42811, 61568), (-42253, 62630), [685, 692, 701, 707, 713, 718, 722], 4, 30
        ),
    }


def batches():
    old, new = legacy(), city()
    fast = fast_flight(PREFIX)
    fast["score"] = [fast["sections"][1]]
    return {
        "first": old,
        "flight": {"Fast": fast},
        "citya": new,
        "second": dict(reversed(old.items())),
        "cityb": dict(reversed(new.items())),
        "walka": walking(),
        "flightb": {"Fast": fast},
        "walkb": dict(reversed(walking().items())),
        "repeat": {"Lafayette": approach()},
    }


def prepare():
    """Record the unchanged local source and package before transferring the game."""
    import playtest

    with playtest.exclusive():
        package = playtest.fingerprint()
        stage = playtest.stage
        if package != stage.current_playtest().read_text().strip():
            raise ValueError("The packaged city differs from the active playtest")
        playtest.verify_city(stage.REPO / "Fredericksburg.uproject", package)
        files = stage.inventory(stage.LOCAL_PLAYTEST / "Windows", True)
        if stage.digest(files) != package:
            raise ValueError("Package changed during verification")
        inputs = stage.read(stage.LOCAL_PLAYTEST / "city.json")
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "package_files.json").write_text(
        json.dumps(files, indent=2), encoding="ascii"
    )
    (OUT / "inputs.json").write_text(json.dumps(inputs, indent=2), encoding="utf-8")
    print("Verified package", package, "sources", inputs["sources"])


if __name__ == "__main__":
    prepare()
    for name, plans in batches().items():
        (OUT / (name + ".json")).write_text(json.dumps(plans), encoding="ascii")
