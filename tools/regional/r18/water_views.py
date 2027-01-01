"""Matched water shader stills and moving views from the R18 review cook.

    python -B tools/regional/r18/water_views.py R18Water
    python -B tools/regional/r18/water_views.py R18Final --final

Use the Development materials built with review switches. The final materials
ignore r.GeneralPurposeTweak. Fixed-step ghost captures are for visual review.
"""

import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from r15 import views
from r15.views import playtest

FPS, FRAMES = 24, 60
SIZE = (1280, 720)
TWEAK = "r.GeneralPurposeTweak"
CLOCK = "r.Test.OverrideTimeMaterialExpressions"
MODES = {"Original": -180, "Flow": -181, "Tint": -182, "Reflection": -183, "NoFoam": -184, "Full": 1}
# Same ghost poses as R18Start, R18Angles and R18Details. The last pose
# of each batch also starts its clip, keeping both command lines short.
DECK = {
    "River": [
        ("BankClose", "10600 -15000 -715 -14 -25 0", tuple(MODES)),
        ("UpperIsland", "-34500 -131000 8300 -36 -123 0", tuple(MODES)),
        ("RockRise", "-87800 -175600 -590 -11.2 -17.1 0", ("NoFoam", "Full")),
    ],
    "Canal": [("PondCross", "-118900 -54460 810 -5.1 -26.3 0", ("Full",))],
}


def schedule(out, batch, final=False):
    events = [
        "24:FOV 78",
        "28:Ghost",
        "32:Fred.Dev noon",
        "34:Fred.Dev clear",
        f"36:{CLOCK} 4",
        f"37:{CLOCK}",
    ]
    poses, shots, modes = {}, {}, {}

    def shot(name, pose, tick):
        poses[name] = pose
        shots[name] = tick
        events.extend([f"{tick}:LogLoc", f"{tick}:shot -nosuffix filename={out.as_posix()}/{name}.png"])

    tick = 50
    for site, pose, variants in DECK[batch][-1:] if final else DECK[batch]:
        for i, variant in enumerate(("Full",) if final else variants):
            name = f"{site}_{variant}"
            events.append(f"{tick}:BugItGo {pose}")
            if not final:
                modes[name] = MODES[variant]
                events.extend([f"{tick}:{TWEAK} {modes[name]}", f"{tick + 1}:{TWEAK}"])
            tick += 160 if not shots else 104 if not i else 16
            shot(name, pose, tick)
            tick += 4

    # Restore game time and allow temporal history to settle before moving.
    events.extend([f"{tick}:{CLOCK} -1", f"{tick + 1}:{CLOCK}"])
    tick += 32
    x, y, rotation = pose.split(maxsplit=2)
    # Track left across the rock face or advance toward the canal bridge.
    angle = math.radians(float(pose.split()[4]) - (90 if batch == "River" else 0))
    # A one-second stationary lead-in separates actual flow from camera motion.
    hold = FPS if final else 0
    for i in range(hold + FRAMES):
        distance = 96 * max(0, i + 1 - hold) / FPS
        point = f"{float(x) + distance * math.cos(angle):.2f} {float(y) + distance * math.sin(angle):.2f} {rotation}"
        events.append(f"{tick}:BugItGo {point}")
        shot(f"Frame{i:03}", point, tick)
        tick += 1
    events.append(f"{tick + 10}:quit")
    return dict(poses=poses, shots=shots, modes=modes, events=events, frames=tick + 18)


def command(out, exe, report):
    width, height = SIZE
    commands = [
        *playtest.CITY_COMMANDS,
        "t.IdleWhenNotForeground 0",
        "r.MotionBlurQuality 0",
        "r.VSync 0",
        "csvprofile START",
        f"csvprofile FRAMES={report['frames']}",
    ]
    report.update(
        commands=commands, level=playtest.CITY, size=SIZE, fps=FPS, fov=78, lighting="noon", weather="clear"
    )
    args = [
        str(exe),
        playtest.CITY,
        "-RenderOffscreen",
        "-windowed",
        f"-ResX={width}",
        f"-ResY={height}",
        "-ForceRes",
        "-NoScreenMessages",
        "-NoVSync",
        "-d3d11",
        "-NoTraceServer",
        "-NoSplash",
        "-UDPMESSAGING_TRANSPORT_ENABLE=false",
        "-unattended",
        "-NoSound",
        "-NoWrite",
        "-NoSaveConfig",
        f"-UserDir={out}/user",
        "-UseFixedTimeStep",
        f"-fps={FPS}",
        "-ExitAfterCsvProfiling",
        "-ExecCmds=" + ",".join(commands),
        "-csvExecCmds=" + ",".join(report["events"]),
        f"-abslog={out}/capture.log",
    ]
    if len(subprocess.list2cmdline(args)) > 16000:
        raise ValueError("Use a shorter checkout path or tag")
    return args


def verify(out):
    report = views.verify(out)  # Logged poses, shot order, frame numbers and PNG dimensions.
    log = (out / "capture.log").read_text(encoding="utf-8-sig", errors="replace")
    seen = re.findall(r'CSVEvent "CsvExecCommand : ([^"]+)" \[Frame (\d+)\]', log)
    if [f"{frame}:{cmd}" for cmd, frame in seen] != report["events"]:
        raise RuntimeError(f"Unexpected CSV events in {out}/capture.log")
    for key, expected in [(TWEAK, list(report["modes"].values())), (CLOCK, [4, -1])]:
        values = re.findall(re.escape(key) + r' = "([^"]+)"\s+LastSetBy:', log)
        if list(map(float, values)) != expected:
            raise RuntimeError(f"Unexpected {key} in {out}/capture.log: {values}")
    for name in report["shots"]:
        with Image.open(out / f"{name}.png", formats=["PNG"]) as image:
            image.verify()


@playtest.exclusive()
def capture(root, final, batches):
    stage = playtest.stage.LOCAL_PLAYTEST
    receipt = json.loads((stage / "city.json").read_bytes())
    if receipt["package"] != playtest.fingerprint():
        raise RuntimeError("Current game does not match its city receipt")
    exe = stage / "Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    root.mkdir(parents=True)
    for batch in batches:
        out = root / batch
        out.mkdir()
        report = dict(game=receipt, **schedule(out, batch, final))
        args = command(out, exe, report)
        (out / "views.json").write_text(json.dumps(report, indent=2))
        print(batch, receipt["package"][:16], len(report["shots"]), "shots", flush=True)
        subprocess.run(
            args, cwd=exe.parent, check=True, timeout=900, creationflags=subprocess.CREATE_NO_WINDOW
        )
        verify(out)


def encode(root, batch, final):
    frames = FRAMES + (FPS if final else 0)
    output = root / f"{batch}.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-framerate",
            str(FPS),
            "-i",
            str(root / batch / "Frame%03d.png"),
            "-frames:v",
            str(frames),
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "12",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )
    count = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=nb_read_frames",
            "-of",
            "csv=p=0",
            str(output),
        ]
    )
    if int(count) != frames:
        raise RuntimeError(f"Incomplete video {output}")
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", nargs="?", default="R18Water")
    parser.add_argument("--final", action="store_true", help="Capture just the shipped materials")
    parser.add_argument("--batch", choices=tuple(DECK), help="Limit a revision check to one water body")
    args = parser.parse_args()
    batches = (args.batch,) if args.batch else tuple(DECK)
    tag = args.tag
    root = views.ROOT / "Saved/R18WaterReview" / tag
    if not re.fullmatch(r"[A-Za-z0-9_-]+", tag) or root != root.resolve() or re.search(r'[\s,"]', str(root)):
        parser.error("Use a simple tag and a checkout path without whitespace, quotes or commas")
    if root.exists():
        parser.error(f"Choose a fresh tag. Already exists: {root}")
    if not all(shutil.which(tool) for tool in ("ffmpeg", "ffprobe")):
        parser.error("Add ffmpeg and ffprobe to PATH")
    capture(root, args.final, batches)
    for batch in batches:
        encode(root, batch, args.final)
