"""Matched, uncooked R12C game captures. Run with desktop Python -B.

    python -B tools/regional/streetscene/preview.py check
    python -B tools/regional/streetscene/preview.py capture --run trial1
    python -B tools/regional/streetscene/preview.py capture --planting --run garden01

Each run needs a fresh name. No install, level save or package step.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess

if __package__:
    from . import lowplants
else:
    import lowplants

HERE = Path(__file__).resolve().parent
ROLL = HERE.parents[2] / "Saved/regional-rollout"
BASE = ROLL / "R12C"
PROJECT = BASE / "region/Fredericksburg.uproject"
CONTENT = PROJECT.parent / "Content"
LEVEL = "/Game/World/Regional/L_RegionalStream"
OUT = ROLL / "R16/preview"
ENGINE = Path("C:/Program Files/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
GROUPS = ("foliage", "street")
# R12C captures/prior_Ring/views.json, BugItGo capsule coordinates in cm.
# Keep the poses in source so retiring old working captures is harmless.
VIEWS = {
    "MS01": "-268.33 916.79 328.47 0 64.032 0",
    "MS02": "1225.37 4015.98 283.75 6 153.59 0",
    "MS03": "-2710.11 5983.72 514.27 6 154.772 0",
    "MS04": "-5867.44 5617 754.81 2 157.703 0",
    "MS05": "-7200.14 5947.94 966 -6 -4.161 0",
    "MS06": "-8049.84 4695.74 811.68 -4 -26.565 0",
    "Lee": "-43777 62016 782 3.42 -4.72 0",
    "LeeWalk": "-42532 62099 714 3.63 30.08 0",
    "LeePorches": "-43695 61690 810 -0.43 -59.31 0",
    "Arc_2311729": "-42507 63512 743 6.71 -35.68 0",  # 711 Lee
    "Arc_2311747": "-42923 62636 721 7.04 -35.94 0",  # 713
    "Arc_2311760": "-43249 61841 695 6.57 -35.69 0",  # 715
    # Additional southeast view from the far edge of Lee's asphalt, 1.72 m eye
    # over 15.029 m NAVD 88 (R2). See both lamps without clipping the near arm.
    "LeeLength": "-44540 60287 611 8.50 44.64 0",
    # Append the R12C work/poses.json view of 717 so earlier shot frames stay fixed.
    "Arc_2311766": "-43978 61094 655 6.84 -34.90 0",
}
PLANTING_VIEWS = {
    **VIEWS,
    "Hedge713": "-42347.11 62458.32 692.47 -21 -63.45 0",
    "Flowers715": "-42885.00 61449.28 655.58 -19 -45.81 0",
}


def read(path):
    if path.resolve() != path:
        raise ValueError(path)
    return json.loads(path.read_bytes())


def verify_transfer(installed):
    """Pin the live survey and house triangles to the verified installation."""
    live = BASE / "live"
    receipt = read(live / "receipt.json")
    seal = receipt.pop("seal")
    # Same canonical encoding as buildings/production/receipt.seal.
    payload = json.dumps(receipt, sort_keys=True, allow_nan=False).encode()
    if seal != installed["input_sha"] or hashlib.sha256(payload).hexdigest() != seal:
        raise ValueError("R12C live transfer differs from the staged level")
    files = receipt["files"]
    for ref in VIEWS:
        if ref.startswith("Arc_") and files[f"geometry/{ref}.bin"] != installed["sites"][ref]["sha"]:
            raise ValueError(f"Different installed geometry for {ref}")
    for name, digest in files.items():
        path = live / name
        if not path.is_relative_to(live) or path.resolve() != path:
            raise ValueError(path)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Changed R12C transfer file {name}")


def stage(require_snapshot=True):
    installed = read(BASE / "install.json")
    probe = read(BASE / "probe.json")
    if (PROJECT.resolve() != PROJECT or not PROJECT.is_file()
            or installed["level"] != LEVEL or installed != read(BASE / "verify.json")
            or probe["failures"] or probe["input_sha"] != installed["input_sha"]
            or not all(k in installed["sites"] for k in VIEWS if k.startswith("Arc_"))):
        raise ValueError("Expected the verified R12C regional project with Lee fronts")
    # A desktop preflight can run while the coordinator finishes the cook.
    if require_snapshot:
        snapshot = read(BASE / "snapshot.json")
        if snapshot["profile"] != "R12C" or snapshot["input_sha"] != installed["input_sha"]:
            raise ValueError("The R12C snapshot and staged level have different inputs")
    verify_transfer(installed)
    return installed["input_sha"]


def placement(row, templates=None):
    """Pin existing assets or the trial plant geometry and its materials."""
    mesh = row["mesh"]
    if not re.fullmatch(r"/Game/(?:[A-Za-z0-9_]+/)+SM_[A-Za-z0-9_]+", mesh):
        raise ValueError(mesh)
    if mesh in lowplants.SIZES_CM:
        if templates is None:
            raise ValueError("Generated plants require --planting")
        if mesh not in templates:
            templates[mesh] = lowplants.digest(mesh, CONTENT)
        digest = templates[mesh]
    else:
        asset = CONTENT / (mesh[6:] + ".uasset")
        if asset.resolve() != asset or asset.stat().st_size <= 1024:
            raise ValueError(asset)
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()
    x, y, z = row["xyz_m"]
    sx, sy, sz = row["scale"]
    rotation = [row.get("pitch_deg", 0), row["yaw_deg"], row.get("roll_deg", 0)]
    if (not all(type(n) in (float, int) and math.isfinite(n)
                for n in (x, y, z, sx, sy, sz, *rotation))
            or min(sx, sy, sz) <= 0 or math.hypot(x + 430, y + 620) > 80 or not 0 < z < 50):
        raise ValueError(row["id"])
    return dict(mesh=mesh, xyz_cm=[100*x, -100*y, 100*(z-10)], rotation=rotation,
                scale=[sx, sy, sz], sha256=digest)


def normalize(rows, base=None):
    result = {}
    templates = {} if base is not None else None
    base = base or {}
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in result or key in base:
            raise ValueError(f"Missing or repeated placement ID {key}")
        if "host" in row or row["mesh"] in lowplants.SIZES_CM:
            host = row.get("host")
            if host not in result and host not in base:
                raise ValueError(f"Missing host for {key}")
        result[key] = placement(row, templates)
    if not result:
        raise ValueError("No trial placements")
    return result


def placements():
    return normalize(row for name in GROUPS
                     for row in read(HERE / (name + ".json"))["placements"])


def planting(base):
    # Survey and grade dependencies are desktop-only.
    if __package__:
        from . import understory
    else:
        import understory
    return normalize(understory.placements(), base)


def active_rows(inputs, side):
    if side not in ("before", "after"):
        raise ValueError(side)
    base = inputs["placements"]
    if "understory" not in inputs:
        return {} if side == "before" else base
    extra = inputs["understory"]
    if not extra or extra.keys() & base.keys():
        raise ValueError("Planting must add distinct rows")
    return base if side == "before" else base | extra


def destination(run):
    if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]{0,39}", run):
        raise ValueError(run)
    path = OUT / run
    if path.resolve() != path or path.is_reserved() or any(c in str(path) for c in ' ,"'):
        raise ValueError(path)
    return path


def command(dest, views=VIEWS):
    # Same setup and shot timing as buildings/production/views.py. PY runs
    # inside the uncooked game. No editor subsystem or saved level is involved.
    script = (HERE / "preview_ue.py").as_posix()
    commands = ["5:r.TSR.History.ScreenPercentage 100", "6:r.Shadow.CSM.MaxCascades 2",
                "7:r.Shadow.MaxCSMResolution 1024", "9:r.AntiAliasingMethod 4",
                f"18:py {script} setup", "28:FOV 78", "33:Ghost"]
    for i, (name, pose) in enumerate(views.items()):
        frame = 55 + 72*i
        commands.extend([f"{frame}:BugItGo {pose}", f"{frame+65}:py {script} {name}",
                         f"{frame+66}:shot -nosuffix filename={dest.as_posix()}/{name}.png"])
    commands.append(f"{frame+76}:quit")
    return [ENGINE, PROJECT, LEVEL, "-game", "-ForceEnablePython", "-NoTraceServer",
            "-UDPMESSAGING_TRANSPORT_ENABLE=false", "-NoSound", "-RenderOffscreen", "-windowed",
            "-NoSplash", "-unattended", "-NoWrite", "-NoSaveConfig", "-d3d11",
            "-NoAutoSave", "-NoLiveCoding", "-NoAnalytics", "-nop4", "-NoAssetRegistryCache",
            "-UserDir=" + str(dest / "user"), "-abslog=" + str(dest / "game.log"),
            "-NoScreenMessages", "-ResX=1280", "-ResY=720", "-ForceRes", "-NoVSync",
            "-UseFixedTimeStep", "-fps=30", "-ExitAfterCsvProfiling",
            "-csvExecCmds=" + ",".join(commands),
            "-ExecCmds=t.MaxFPS 0,t.IdleWhenNotForeground 0,r.ScreenPercentage 100,"
            "r.DynamicRes.OperationMode 0,csvprofile START,csvprofile FRAMES=" + str(frame+85)]


def check_camera(name, values):
    x, y, z, *angles = map(float, PLANTING_VIEWS[name].split())
    # The ArchVisCharacter camera sits 64 cm above the capsule center.
    if (len(values) != 7 or not all(map(math.isfinite, values))
            or math.dist(values[:3], [x, y, z+64]) > 0.1 or abs(values[6]-78) > 0.01
            or any(abs(math.remainder(a-b, 360)) > 0.01 for a, b in zip(angles, values[3:6]))):
        raise ValueError(f"Unexpected {name} eye pose {values}")


def check_capture(dest, expected, views=VIEWS):
    log = (dest / "game.log").read_text(encoding="utf-8", errors="replace")
    records = [json.loads(line) for line in re.findall(r"LogPython: (?:Display: )?R16DATA (.+)", log)]
    if len(records) != 1 + len(views) or records[0] != ["setup", expected]:
        raise RuntimeError(f"Incomplete preview readback. See {dest / 'game.log'}")
    eyes = {}
    for key, value in records[1:]:
        check_camera(key, value)
        eyes[key] = value
        png = dest / (key + ".png")
        if png.resolve() != png or png.stat().st_size < 8000:
            raise ValueError(png)
        with png.open("rb") as image:
            if image.read(24) != b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1280, 720):
                raise ValueError(f"Expected a 1280x720 PNG at {png}")
    if list(eyes) != list(views):
        raise ValueError("Missing or out-of-order views")
    (dest / "eyes.json").write_text(json.dumps(eyes, indent=2))
    return eyes


def capture(run, inputs):
    root = destination(run)
    root.mkdir(parents=True, exist_ok=False)
    (root / "inputs.json").write_text(json.dumps(inputs, indent=2, allow_nan=False))
    eyes = {}
    for side in ("before", "after"):
        dest = root / side
        dest.mkdir()
        print("R12C game preview", dest, flush=True)
        subprocess.run(command(dest, inputs["views"]), cwd=ENGINE.parent, check=True, timeout=420,
                       env=dict(os.environ, R16_RUN=run, R16_SIDE=side),
                       creationflags=subprocess.CREATE_NO_WINDOW)
        eyes[side] = check_capture(dest, len(active_rows(inputs, side)), inputs["views"])
        if stage() != inputs["input_sha"]:
            raise RuntimeError("R12C selection changed")
    if eyes["before"] != eyes["after"]:
        raise ValueError("Camera readbacks differ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "capture"])
    parser.add_argument("--run")
    parser.add_argument("--planting", action="store_true",
                        help="Compare trees and lamps with the same scene plus low planting")
    args = parser.parse_args()
    if args.action == "capture" and not args.run:
        parser.error("capture requires --run NAME")
    inputs = dict(views=VIEWS, placements=placements(), input_sha=stage(args.action == "capture"))
    if args.planting:
        inputs.update(views=PLANTING_VIEWS, understory=planting(inputs["placements"]))
    print(len(active_rows(inputs, "before")), "vs", len(active_rows(inputs, "after")),
          "placements,", len(inputs["views"]), "views,", inputs["input_sha"])
    if args.action == "capture":
        capture(args.run, inputs)
