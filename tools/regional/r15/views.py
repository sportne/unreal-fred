"""Record matched, untimed views from the current Windows Development game.

    python -B tools/regional/r15/views.py before
    python -B tools/regional/r15/views.py trial --only Lafayette IPorch MS01

The on-disk game is identified by its verified package receipt so the previous
game can still be photographed while the editor prepares the next trial.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "blocks/hanover/gtx"),
                str(HERE.parent / "blocks/expansion/gtx")]
import playtest
import routes
import holds


def poses(route):
    return [piece.split("BugItGo ")[1] for piece in route["commands"].split(",") if ":BugItGo " in piece]


def cameras():
    city, walks = routes.city(), routes.walking()
    square = poses(city["Square"])
    result = {f"MS{i+1:02}": pose for i, pose in enumerate(square[:6])}
    result["Skyline"] = square[6]
    for name, i in (("WilliamWalk", 110), ("GablesWalk", 60), ("TerraceWalk", 120)):
        result[name] = poses(walks[name])[i]
    result.update({
        "IPorch": holds.VIEWS["IPorch"],
        "City": poses(city["City"])[108],
        "Lee": "-43777 62016 782 3.42 -4.72 0",
        "LeeWalk": "-42532 62099 714 3.63 30.08 0",
        "LeePorches": "-43695 61690 810 -0.43 -59.31 0",
        "LeeLength": "-44540 60287 611 8.50 44.64 0",
        "LeeClose": "-42347.11 62458.32 692.47 -21 -63.45 0",
        "Lafayette": poses(city["Lafayette"])[51],
        "LafayetteEnd": poses(city["Lafayette"])[225],
        "EWShop": holds.VIEWS["EWShop"],
        "River": holds.VIEWS["HVChatham"],
    })
    return result


@playtest.exclusive()
def record(tag, views, lighting, weather, extra, startup, width, fov="78", lamp_status=False):
    stage = playtest.stage.LOCAL_PLAYTEST
    receipt = json.loads((stage / "city.json").read_bytes())
    if receipt["package"] != playtest.fingerprint():
        raise RuntimeError("Current game does not match its city receipt")
    exe = stage / "Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    level = "/Game/MarketSquare/L_MarketSquare_Main" if startup else playtest.CITY
    out = ROOT / "Saved/R15/views" / tag
    if not re.fullmatch(r"[A-Za-z0-9_-]+", tag) or out != out.resolve():
        raise ValueError(tag)
    out.mkdir(parents=True)
    events = ["28:Ghost", f"32:Fred.Dev {lighting}", f"34:Fred.Dev {weather}"]
    if fov != "default":
        events.insert(0, f"24:FOV {fov}")
    tick = 50
    shots = {}
    last = None
    for name, pose in views.items():
        x, y = map(float, pose.split()[:2])
        events.append(f"{tick}:BugItGo {pose}")
        far = last is None or (last[0] - x)**2 + (last[1] - y)**2 > 20_000**2
        tick += 160 if last is None else 104 if far else 55
        last = (x, y)
        if lamp_status:
            events.append(f"{tick-2}:Fred.Lighting.Status")
        events.append(f"{tick-1}:LogLoc")
        events.append(f"{tick}:shot -nosuffix filename={(out / name).as_posix()}.png")
        shots[name] = tick
        tick += 4
    tick += 6
    events.append(f"{tick}:quit")
    commands = [*playtest.CITY_COMMANDS, "t.IdleWhenNotForeground 0", "r.MotionBlurQuality 0",
                "r.VSync 0", *extra, "csvprofile START", f"csvprofile FRAMES={tick+8}"]
    height = width * 9 // 16
    args = [str(exe), level, "-RenderOffscreen", "-windowed", f"-ResX={width}", f"-ResY={height}",
            "-ForceRes", "-NoScreenMessages", "-NoVSync", "-d3d11", "-NoTraceServer", "-NoSplash",
            "-UDPMESSAGING_TRANSPORT_ENABLE=false", "-unattended", "-NoSound", "-NoWrite", "-NoSaveConfig",
            f"-UserDir={out}/user", "-UseFixedTimeStep", "-fps=30", "-ExitAfterCsvProfiling",
            "-ExecCmds="+",".join(commands), "-csvExecCmds="+",".join(events), f"-abslog={out}/capture.log"]
    if len(subprocess.list2cmdline(args)) > 16000:
        raise ValueError("Split into smaller batches")
    report = dict(game=receipt, poses=views, shots=shots, lighting=lighting, weather=weather,
                  level=level, size=[width, height], commands=commands, fov=fov, lamp_status=lamp_status)
    (out / "views.json").write_text(json.dumps(report, indent=2))
    t = time.monotonic()
    subprocess.run(args, check=True, cwd=exe.parent, creationflags=subprocess.CREATE_NO_WINDOW)
    verify(out)
    print(tag, receipt["package"][:16], len(views), "views in", round(time.monotonic() - t, 1), "s")


def verify(out):
    report = json.loads((out / "views.json").read_bytes())
    shots, (width, height) = report["shots"], report["size"]
    log = (out / "capture.log").read_text(encoding="utf-8-sig", errors="replace")
    seen = re.findall(r'CsvExecCommand : shot -nosuffix filename=.*/(\w+)\.png" \[Frame (\d+)\]', log)
    if seen != [(k, str(v)) for k, v in shots.items()] or log.count("LogCheatManager: BugItGo to:") != len(shots):
        raise RuntimeError(f"Shot schedule changed. Check {out}/capture.log")
    if report.get("lamp_status"):
        checks = re.findall(r"LogFredLighting: (?:Display: )?status (sky=\d+ [^\r\n]+)", log)
        if len(checks) != len(shots):
            raise RuntimeError(f"Missing lighting status. Check {out}/capture.log")
        details = {key: dict(x.split("=") for x in status.split()) for key, status in zip(shots, checks)}
        (out / "lighting.json").write_text(json.dumps(details, indent=2))
    locations = re.findall(r"\?BugLoc=X=([\d.-]+) Y=([\d.-]+) Z=([\d.-]+)\?BugRot=P=([\d.-]+) Y=([\d.-]+) R=([\d.-]+)", log)
    for name, loc in zip(shots, locations, strict=True):
        errors = [float(a)-float(b) for a, b in zip(report["poses"][name].split(), loc, strict=True)]
        if any(abs(x) > 0.1 for x in errors[:3]) or any(abs((a+180) % 360-180) > .01 for a in errors[3:]):
            raise RuntimeError(f"Camera miss {name} {loc}")
        with (out / f"{name}.png").open("rb") as file:
            if struct.unpack(">II", file.read(24)[16:]) != (width, height):
                raise RuntimeError(f"Bad image {name}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--points", type=Path, help="Additional named BugItGo poses in a JSON object")
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--light", choices=("noon", "night", "dawn", "dusk"), default="noon")
    parser.add_argument("--weather", choices=("clouds", "clear", "overcast"), default="clouds")
    parser.add_argument("--extra", action="append", default=[])
    parser.add_argument("--startup", action="store_true")
    parser.add_argument("--lamp-status", action="store_true", help="Capture FredLighting status at each pose")
    parser.add_argument("--width", type=int, choices=(1280, 1600, 1920), default=1920)
    parser.add_argument("--fov", choices=("78", "90", "default"), default="78",
                        help="Use default to leave the player camera's FOV unchanged")
    args = parser.parse_args()
    selected = cameras()
    if args.points:
        additions = json.loads(args.points.read_bytes())
        for name, pose in additions.items():
            if name in selected or not re.fullmatch(r"[A-Za-z0-9_]+", name):
                parser.error(f"Invalid or duplicate point name {name}")
            coords = list(map(float, pose.split()))
            if len(coords) != 6 or not all(map(math.isfinite, coords)):
                parser.error(f"Invalid coordinates for {name}")
            selected[name] = pose
    if args.only:
        if set(args.only) - selected.keys():
            parser.error(f"Unknown cameras. Available {list(selected)}")
        selected = {key: selected[key] for key in args.only}
    record(args.tag, selected, args.light, args.weather, args.extra, args.startup, args.width, args.fov, args.lamp_status)
