"""Build a fresh review map or recheck an unchanged one, optionally capturing views."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXE = Path("C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
PILOT = ROOT / "Saved/residential"
IMPORT = HERE / "ue_import.py"
CAMERAS = {
    "street": [-180, 1420, 165, 0.85, -64, 0],
    "roof": [2420, 1120, 1450, -31, -132, 0],
    "close": [1230, 255, 145, 1, -133, 0],
    "entrance": [530, 295, 165, -5.3, -74, 0],
    "front": [835, 1950, 165, 0.85, -90, 0],
}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inputs(geo):
    transfer = geo / "transfer.json"
    paths = [IMPORT, transfer]
    for d in json.loads(transfer.read_bytes())["materials"].values():
        for k in ("texture", "normal"):
            if not d.get(k):
                continue
            path = (ROOT / d[k]).resolve()
            if path.parent != geo or path.suffix != ".png":
                raise ValueError(path)
            paths.append(path)
    for tile in (
        "3L/Surfaces/T_Turf",
        "3M4/Surfaces/T_Slab",
        "3M/Surfaces/T_Curb",
        "3M/Surfaces/T_Asphalt",
    ):
        paths.extend(ROOT / "Art/MarketSquare" / f"{tile}_{m}.png" for m in "CN")
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(set(paths))}


def packages(folder):
    return {p.relative_to(folder).as_posix(): digest(p) for p in folder.rglob("*") if p.is_file()}


def run(out, task, *args, geo=None):
    if not args:
        args = [
            "-nullRHI",
            "-ini:Engine:[/Script/Engine.RendererSettings]:r.GenerateMeshDistanceFields=False",
            "-run=PythonScript",
            "-script=" + str(IMPORT),
        ]
    log = out / (task + ".log")
    cmd = [
        EXE,
        ROOT / "Fredericksburg.uproject",
        *args,
        "-unattended",
        "-nop4",
        "-NoSound",
        "-NoSplash",
        "-nosaveconfig",
        "-NoAutoSave",
        "-abslog=" + str(log),
    ]
    print(task, log, flush=True)
    with log.with_suffix(".out").open("wb") as std:
        subprocess.run(
            cmd,
            env=dict(
                os.environ, RESIDENTIAL_REV=out.name, RESIDENTIAL_TASK=task, RESIDENTIAL_GEO=str(geo)
            ),
            stdout=std,
            stderr=subprocess.STDOUT,
            check=True,
        )
    text = log.read_text(encoding="utf8")
    if "Error:" in text or "Failed to compile" in text or "Log file closed" not in text:
        raise RuntimeError(f"Check {log}")


def render(out, level):
    # Use the comparison study's daylight, 52 degree horizontal lens and warm-up.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        timeline = ["25:FOV 52"]
        frame = 180
        for view, pose in CAMERAS.items():
            timeline.extend(
                [
                    f"{frame}:BugItGo " + " ".join(map(str, pose)),
                    f"{frame+20}:shot -nosuffix filename={Path(tmp).as_posix()}/{view}.png",
                ]
            )
            frame += 23
        timeline.append(f"{frame+5}:quit")
        run(
            out,
            "shots",
            level,
            "-game",
            "-RenderOffscreen",
            "-windowed",
            "-ResX=1920",
            "-ResY=1080",
            "-ForceRes",
            "-NoScreenMessages",
            "-NoVSync",
            "-UseFixedTimeStep",
            "-fps=30",
            "-ExitAfterCsvProfiling",
            "-csvExecCmds=" + ",".join(timeline),
            "-ExecCmds=t.IdleWhenNotForeground 0,r.ScreenPercentage 100,r.AntiAliasingMethod 2,r.Tonemapper.Sharpen 0.5,r.Shadow.MaxCSMResolution 3072,r.Shadow.MaxResolution 3072,r.MotionBlurQuality 0,csvprofile START,csvprofile FRAMES="
            + str(frame + 5),
        )
        for view in CAMERAS:
            shot = Path(tmp) / (view + ".png")
            if struct.unpack(">II", shot.read_bytes()[16:24]) != (1920, 1080):
                raise RuntimeError(shot)
            shot.replace(out / shot.name)
        (out / "cameras.json").write_text(json.dumps(CAMERAS, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--geo", choices=["geo", "geo_B"], default="geo")
    args = parser.parse_args()
    geo = PILOT / args.geo
    sources = inputs(geo)
    rev = "R_" + hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()[:16]
    out = PILOT / "ue" / rev
    folder = ROOT / "Content/Review/ResidentialPilot" / rev
    build = out / "build.json"
    receipt = out / "receipt.json"
    if receipt.exists():
        expected = json.loads(receipt.read_bytes())
        if expected != {"inputs": sources, "packages": packages(folder), "report": digest(build)}:
            raise RuntimeError(f"Modified review. Preserve and inspect {folder}")
    else:
        if folder.exists() or out.exists():
            raise RuntimeError(f"Unverified output. Archive {out} and {folder} before rebuilding.")
        out.mkdir(parents=True)
        run(out, "build", geo=geo)
        expected = dict(inputs=sources, packages=packages(folder), report=digest(build))
        if inputs(geo) != sources or "L_Residential.umap" not in expected["packages"]:
            raise RuntimeError("Inputs changed or review map missing")
        receipt.write_text(json.dumps(expected, indent=2))
    run(out, "verify", geo=geo)
    if build.read_bytes() != (out / "reload.json").read_bytes() or expected["packages"] != packages(
        folder
    ):
        raise RuntimeError(f"Reload mismatch in {out}")
    level = json.loads(build.read_bytes())["map"]
    if args.render:
        render(out, level)
    print("Verified", level)


if __name__ == "__main__":
    main()
