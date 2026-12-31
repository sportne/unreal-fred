"""Matched photographs in the local city trial. Timings come from separate GTX runs."""
from pathlib import Path
import argparse
import json
import re
import sys
import subprocess
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "trees/experiment"))
import capture as c
from capture import playtest as game

MODES = ("control", "woodland", "ground", "both")
ROOT = game.stage.REPO
OUT = ROOT / "Saved/Horizon"
VIEWS = {**c.POSES, "Glide": c.sequence("glide")["f40"],
         "Crossing": "8300 -7600 4100 -6 32 0",
         "Range": "-112500 127500 109800 -80 180 0"}
STILLS = ("LafayetteMiddle", "Glide", "Skyline", "WilliamWalk", "LongWood", "Range", "RiverBend",
          "City", "Banks", "Crossing", "Wood", *(f"MS0{i}" for i in range(1, 7)))
SUITES = ("smoke", "views", "climb", "approach")


def shots(suite):
    if suite == "climb":
        # Same stand as the low-altitude comparison. 60 steps over 150 metres.
        return {f"f{i:02}": f"-112500 127500 {95500 + 250*i} -83 180 0" for i in range(60)}
    if suite == "approach":
        return {k:v for k,v in list(c.sequence(suite).items())[10:70]}
    return {k:VIEWS[k] for k in (STILLS[:2] if suite == "smoke" else STILLS)}


def run(mode, suite, package):
    out = OUT / suite / mode
    assert out.resolve() == out
    if out.exists() and any(out.glob("*.png")):
        raise FileExistsError(f"Use a fresh comparison folder without prior pictures. Found {out}")
    out.mkdir(exist_ok=True, parents=True)
    moving = suite in ("approach", "climb")
    poses = shots(suite)
    events = ["24:FOV 78", "28:Ghost", "32:Fred.Dev noon", "34:Fred.Dev clouds", f"60:Fred.Horizon {mode}"]
    tick, frames = 80, {}
    for name, pose in poses.items():
        events.append(f"{tick}:BugItGo {pose}")
        # The timed square holds allow the same terrain to remain resident.
        # Settle between cameras, with extra room for a change of neighborhood.
        if not frames:
            tick += 160
        elif not moving:
            tick += 55 if name.startswith("MS") and name != "MS01" else 86
        events.extend([f"{tick}:shot -nosuffix filename={(out / name).as_posix()}.png", f"{tick+1}:LogLoc"])
        frames[name] = tick
        tick += 1 if moving else 4
    events.extend([f"{tick+2}:Fred.Horizon.Status", f"{tick+7}:quit"])
    commands = [*game.gtx_commands(), "t.IdleWhenNotForeground 0", "r.VSync 0",
                "csvprofile START", f"csvprofile FRAMES={tick+14}"]
    exe = game.stage.LOCAL_PLAYTEST / "Windows/Fredericksburg/Binaries/Win64/Fredericksburg.exe"
    args = [str(exe), game.CITY, "-RenderOffscreen", "-windowed", "-ResX=1920", "-ResY=1080",
            "-ForceRes", "-NoScreenMessages", "-NoVSync", "-d3d11", "-NoTraceServer", "-NoSplash",
            "-UDPMESSAGING_TRANSPORT_ENABLE=false", "-unattended", "-NoSound", "-NoWrite", "-NoSaveConfig",
            f"-UserDir={out}/user", "-UseFixedTimeStep", "-fps=60", "-ExitAfterCsvProfiling",
            "-ExecCmds="+",".join(commands), "-csvExecCmds="+",".join(events), f"-abslog={out}/capture.log"]
    assert len(subprocess.list2cmdline(args)) < 16200, len(subprocess.list2cmdline(args))
    report = dict(package=package, mode=mode, poses=poses, shots=frames, lighting="noon", weather="clouds",
                  level=game.CITY, size=[1920, 1080], commands=commands, fov=78)
    (out / "views.json").write_text(json.dumps(report, indent=2))
    t = time.monotonic()
    subprocess.run(args, check=True, cwd=exe.parent, creationflags=subprocess.CREATE_NO_WINDOW, timeout=480)
    log = (out / "capture.log").read_text(encoding="utf-8-sig", errors="replace")
    states = re.findall(r'LogFredHorizon: Display: (applied|status) ([^\r\n]+)', log)
    errors = [line[:310] for line in log.splitlines() if "Error:" in line or "Failed to compile" in line]
    if errors or states != [(k,f"mode={mode} wood=1 ground=1") for k in ("applied","status")]:
        raise RuntimeError((mode, states, errors[:4]))
    c.views.verify(out)
    print(suite, states[1][1], round(time.monotonic()-t,1), "s", flush=True)


@game.exclusive()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument("modes", choices=MODES, nargs="+")
    args = parser.parse_args()
    package = game.fingerprint()
    game.verify_city(ROOT / "Fredericksburg.uproject", package)
    for mode in args.modes:
        run(mode, args.suite, package)


if __name__ == "__main__":
    main()
