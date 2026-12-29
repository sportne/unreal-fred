"""Win64 Development smoke test for the regional game. Use a new output directory."""

import argparse
import re
import subprocess
from pathlib import Path

CAPTURES = ("panel", "night")
REGIONAL_MAP = "/Game/World/Regional/L_RegionalStream"
PLAN = {
    65: "open", 90: "noon", 96: "clear", 125: "status", 130: "@panel",
    144: "night", 150: "overcast", 185: "status", 190: "@night",
    205: "trees", 215: "shadows", 225: "reset", 244: "status",
    # The second request arrives in transit and must preserve the return to Market Square.
    255: "market", 305: "status", 310: "bridge", 311: "william", 395: "status",
    400: "back", 465: "status", 470: "sophia", 540: "status",
    545: "alley", 600: "status", 605: "william", 660: "status",
    665: "caroline", 720: "status", 725: "speed 24", 730: "fly",
    735: "close", 760: "status", 765: "walk", 790: "status",
    800: "sunken", 930: "status", 935: "franklin", 1065: "status",
    1070: "shaw", 1200: "status", 1205: "back", 1340: "status",
}


def arguments(out):
    path = out.resolve().as_posix()
    if any(c in path for c in ', "'):
        raise ValueError("Use an output path without spaces, commas or quotes for csvExecCmds")
    actions = []
    for frame, key in PLAN.items():
        command = (f"shot showui -nosuffix filename={path}/{key[1:]}.png"
                   if key.startswith("@") else f"Fred.Dev {key}")
        actions.append(f"{frame}:{command}")
    actions.append("1354:quit")
    return [
        REGIONAL_MAP,
        "-RenderOffscreen", "-windowed", "-ResX=1280", "-ResY=720", "-ForceRes",
        "-NoScreenMessages", "-NoVSync", "-d3d11", "-NoTraceServer",
        "-UDPMESSAGING_TRANSPORT_ENABLE=false", "-unattended", "-NoSound",
        "-NoWrite", "-NoSaveConfig", f"-UserDir={path}/user",
        "-UseFixedTimeStep", "-fps=30", "-ExitAfterCsvProfiling",
        "-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,csvprofile START,csvprofile FRAMES=1361",
        "-csvExecCmds=" + ",".join(actions), f"-abslog={path}/smoke.log",
    ]


def require(valid, detail):
    if not valid:
        raise ValueError(detail)


def check(out):
    lines = (out / "smoke.log").read_text(encoding="utf-8-sig", errors="replace").splitlines()
    events = [s.split("action=", 1)[1] for s in lines if "LogFredDev:" in s and "action=" in s]
    require(events and all(" map=L_RegionalStream " in e for e in events), "Expected the streamed city")
    names = [s.split(" map=")[0] for s in events]
    require(names.count("landed") == 10 and "landing-failed" not in names, names)
    commands = [s for s in events if s.split(" map=")[0] not in ("ready", "landed")]
    expected = [key for key in PLAN.values() if not key.startswith("@")]
    require([s.split(" map=")[0] for s in commands] == expected, names)
    for event in commands:
        require("collision=1" in event, event)
    status = [s for s in commands if s.startswith("status ")]
    for index, held in enumerate(("day=40.00 playing=0 weather=130.00 playing=0",
                                  "day=280.00 playing=0 weather=56.00 playing=0")):
        require("menu=1 cursor=1" in status[index] and held in status[index], status[index])
    trees = commands[expected.index("trees")]
    require(re.search(r"trees=0 hidden=[1-9]", trees), trees)
    require("shadows=0" in commands[expected.index("shadows")], "Shadow toggle failed")
    require(status[2].count("playing=1") == 2 and "trees=1 hidden=0 shadows=1" in status[2], status[2])
    for entry, (x, y) in zip(status[3:10], [
        (-5867, 5617), (38800, -18500), (-5867, 5617), (2825, -17023),
        (1225, 4016), (-8050, 4696), (-268, 917),
    ], strict=True):
        xy = re.search(r"pose=\(X=([-.\d]+) Y=([-.\d]+)", entry)
        require(xy and abs(float(xy[1]) - x) < 5 and abs(float(xy[2]) - y) < 5 and "mode=1 " in entry, entry)
    require("menu=0 cursor=0" in status[10] and "mode=5 collision=1 speed=24.0" in status[10], status[10])
    require("menu=0 cursor=0" in status[11] and "mode=1 " in status[11], status[11])
    for entry, (x, y, mode) in zip(status[12:], [
        (-123196, -4234, 1), (-119949, -21159, 1),
        (62229, 13789, 5), (-119949, -21159, 1),
    ], strict=True):
        xy = re.search(r"pose=\(X=([-.\d]+) Y=([-.\d]+)", entry)
        require(xy and abs(float(xy[1]) - x) < 5 and abs(float(xy[2]) - y) < 5 and f"mode={mode} " in entry, entry)
    images = [(out / f"{name}.png").read_bytes() for name in CAPTURES]
    require(all(data[:4] == b"\x89PNG" and data[16:24] == bytes.fromhex("00000500000002d0")
                for data in images) and images[0] != images[1], "Check the two 1280x720 captures")
    print("Passed the regional command checks. Inspect panel.png and night.png for focus, labels and light.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--run", type=Path, metavar="GAME_EXE")
    group.add_argument("--check", action="store_true")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.run:
        params = arguments(args.out)
        game = args.run.resolve()
        if game.parent.name.lower() != "win64":
            game = game.parent / "Fredericksburg" / "Binaries" / "Win64" / "Fredericksburg.exe"
        require(game.is_file() and game.name.lower() == "fredericksburg.exe", f"Missing inner game executable at {game}")
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "user").mkdir()
        subprocess.run([str(game), *params], cwd=game.parent, check=True, timeout=240,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    if args.run or args.check:
        check(args.out)
    else:
        print(subprocess.list2cmdline(arguments(args.out)))
