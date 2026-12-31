"""Photograph the experiment in the Development game using the GTX profile."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE.parents[1] / "r15"))
import views
from views import playtest

MODES = ("control", "sprite", "directional", "groves", "batched", "cut", "off", "sham")
EXTRA = {
    "LafayetteMiddle": "-17400 130800 9336 -19.38 -126.79 0",
    "RiverBend": "23400 -18650 1850 -12 -136 0",
    "JQGrove": views.holds.VIEWS["JQGrove"],
    "Wood": "-66500 127500 15000 -13 180 0",
    "Overhead": "-112500 127500 54800 -88 180 0",
    "TreeLine": "94000 22500 13400 -11 0 0",
    "High": "-112500 127500 91600 -88 180 0",
    "Pole": "132000 30600 80300 -89 105 0",
    "Banks": "10700 5200 21600 -14 3 0",
    "LongWood": "-21700 126500 17500 -11 179 0",
}
POSES = {**views.cameras(), **EXTRA}
SUITES = {
    "smoke": ["LafayetteMiddle", "RiverBend", "Wood", "Overhead"],
    "city": ["Lafayette", "LafayetteMiddle", "LafayetteEnd", "Wood", "Overhead", "TreeLine",
             "JQGrove", "River", "RiverBend", "City", "Skyline", "WilliamWalk", "LeeWalk",
             "High", "Pole", "Banks", "LongWood",
             *(f"MS0{i}" for i in range(1, 7))],
}


def approach(t):
    return (-11200-90*t, 139100-120*t, 9336, -19.38, -126.79, 0)


def handoff(t):
    return (-60600-150*t, 127500, 15000, -13, 180, 0)


def zenith(t):
    return (125500+150*t, 30600, 80300, -89, 90+.45*t, 0)


def bank(t):
    return (23400 - 30*t, -18650 - 29*t, 1850, -7, -136, 0)


def climb(t):
    # Rise through the 450 m grouping distance over the same stand as Wood.
    return (-96900 - 50*t, 127500, 40200 + 140*t, -69 - .22*t, 180, 0)


def route_clip(plan, midpoint):
    # The timed routes run at 30 simulation steps/s. Use the same center
    # and speed at 60 steps/s, interpolating every other photographic pose.
    poses = [tuple(map(float, p.split())) for p in views.poses(plan)]

    def sample(frame):
        offset, half_step = divmod(frame - 40, 2)
        i = midpoint + offset
        if not half_step:
            return poses[i]
        return tuple((a + b) / 2 for a, b in zip(poses[i], poses[i + 1], strict=True))

    return sample


MOVES = {"approach": approach, "handoff": handoff, "zenith": zenith, "bank": bank, "climb": climb,
         "walk": route_clip(views.routes.walking()["WilliamWalk"], 110),
         "glide": route_clip(views.routes.legacy()["Glide"], 180)}


def sequence(suite):
    if suite in MOVES:
        return {f"f{i:02}": " ".join(f"{v:g}" for v in MOVES[suite](i)) for i in range(80)}
    return {k: POSES[k] for k in SUITES[suite]}


VELOCITY = "r.Velocity.EnableVertexDeformation"


def run(mode, suite, shots, package, *, motion=False, skip_velocity=False):
    out = ROOT / "Saved/Canopy" / suite / (mode + ("NoVel" if skip_velocity else ""))
    assert out.resolve() == out
    out.mkdir(exist_ok=True, parents=True)
    exe = playtest.stage.LOCAL_PLAYTEST / "Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    events = ["24:FOV 78", "28:Ghost", "32:Fred.Dev noon", "34:Fred.Dev clouds", f"60:Fred.Canopy {mode}"]
    if skip_velocity:
        events.extend([f"38:{VELOCITY} 0", f"69:{VELOCITY}"])
    tick, frames = 80, {}
    for key, pose in shots.items():
        events.append(f"{tick}:BugItGo {pose}")
        tick += 160 if not frames else 0 if motion else 106
        # LogLoc reads the updated position immediately, but rotation still
        # reflects the previous camera update. Check turns after the shot,
        # before issuing the next frame's BugItGo.
        events.extend([f"{tick}:shot -nosuffix filename={(out / key).as_posix()}.png",
                       f"{tick + 1}:LogLoc"])
        frames[key] = tick
        tick += 1 if motion else 4
    events.extend([f"{tick+2}:Fred.Canopy.Status", f"{tick+7}:quit"])
    commands = [*playtest.gtx_commands(), "t.IdleWhenNotForeground 0", "r.VSync 0",
                "csvprofile START", f"csvprofile FRAMES={tick+14}"]
    args = [str(exe), playtest.CITY, "-RenderOffscreen", "-windowed", "-ResX=1920", "-ResY=1080",
            "-ForceRes", "-NoScreenMessages", "-NoVSync", "-d3d11", "-NoTraceServer", "-NoSplash",
            "-UDPMESSAGING_TRANSPORT_ENABLE=false", "-unattended", "-NoSound", "-NoWrite", "-NoSaveConfig",
            f"-UserDir={out}/user", "-UseFixedTimeStep", "-fps=60", "-ExitAfterCsvProfiling",
            "-ExecCmds="+",".join(commands), "-csvExecCmds="+",".join(events), f"-abslog={out}/capture.log"]
    assert len(subprocess.list2cmdline(args)) < 16200, len(subprocess.list2cmdline(args))
    report = dict(package=package, mode=mode, poses=shots, shots=frames, lighting="noon", weather="clouds",
                  skip_velocity=skip_velocity,
                  level=playtest.CITY, size=[1920, 1080], commands=commands, fov=78)
    (out / "views.json").write_text(json.dumps(report, indent=2))
    t = time.monotonic()
    subprocess.run(args, check=True, cwd=exe.parent, creationflags=subprocess.CREATE_NO_WINDOW, timeout=480)
    log = (out / "capture.log").read_text(encoding="utf-8-sig", errors="replace")
    states = re.findall(r'LogFredCanopy: Display: (applied|status) ([^\r\n]+)', log)
    errors = [line[:310] for line in log.splitlines() if "Error:" in line or "Failed to compile" in line]
    if errors or len(states) != 2 or states[0][1] != states[1][1] or "mode="+mode+" " not in states[1][1]:
        raise RuntimeError((mode, states, errors[:4]))
    if skip_velocity and f'{VELOCITY} = "0"' not in log:
        raise RuntimeError("Velocity override was not confirmed")
    views.verify(out)
    print(suite, states[1][1], round(time.monotonic()-t,1), "s", flush=True)


@playtest.exclusive()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=list(SUITES)+list(MOVES))
    parser.add_argument("modes", choices=MODES, nargs="+")
    parser.add_argument("--no-velocity", action="store_true",
                        help="Diagnostic only. Disable vertex deformation velocity across the test game.")
    args = parser.parse_args()
    receipt = json.loads((playtest.stage.LOCAL_PLAYTEST / "city.json").read_bytes())
    assert playtest.fingerprint() == receipt["package"]
    for mode in args.modes:
        run(mode, args.suite, sequence(args.suite), receipt["package"],
            motion=args.suite in MOVES, skip_velocity=args.no_velocity)


if __name__ == "__main__":
    main()
