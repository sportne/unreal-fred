"""Reassemble and photograph the complete group in the R12C standalone game.
Use ordinary Python from the project root. No level save, cook or installation.
"""

import argparse
import hashlib
import importlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "streetscene"))
import preview
import viewpoints

ROOT = preview.ROLL / "Blocks01"
GROUPS = ("buildings", "street", "plants", "yards")


def write(path, obj):
    path.write_text(
        json.dumps(obj, allow_nan=False, separators=(",", ":")), encoding="utf8"
    )


def asset(path):
    if not path.startswith("/Game/") or ".." in path:
        raise ValueError(path)
    file = preview.CONTENT / (path[6:] + ".uasset")
    if file.resolve() != file or not file.is_file():
        raise FileNotFoundError(file)
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inputs(target, groups, views):
    import numpy as np

    rows, bodies, hide, packages = {}, {}, [], {}
    signature = preview.stage(False)
    with (target / "shapes.bin").open("xb") as stream:
        for label in groups:
            module = importlib.import_module(label)
            dynamic = module.geometry()
            for name in getattr(module, "HIDE", ()):
                if name in hide:
                    raise ValueError(name)
                hide.append(name)
            for row in module.placements():
                key = row["id"]
                path = row["mesh"]
                if (
                    not key
                    or key in rows
                    or min(row["scale"]) <= 0
                    or not all(
                        len(row[k]) == 3 and all(math.isfinite(v) for v in row[k])
                        for k in ("scale", "rotation", "xyz_cm")
                    )
                ):
                    raise ValueError(key)
                rows[key] = row
                if path in bodies or path in packages:
                    continue
                if path in preview.lowplants.SIZES_CM:
                    geometry = preview.lowplants.geometry(path)
                elif path in dynamic:
                    geometry = dynamic[path]
                else:
                    packages[path] = asset(path)
                    continue
                parts = bodies[path] = []
                for mat, faces in geometry.items():
                    if mat not in packages:
                        packages[mat] = asset(mat)
                    if not faces:
                        raise ValueError(f"Empty material slot on {path}")
                    points, uv, color = zip(*faces)
                    buffer = np.concatenate(
                        (np.asarray(points), np.asarray(uv), np.asarray(color)), axis=2
                    ).astype("<f4")
                    if (
                        buffer.shape != (len(faces), 3, 8)
                        or not np.isfinite(buffer).all()
                    ):
                        raise ValueError(f"Invalid geometry on {path}")
                    parts.append([mat, stream.tell(), len(faces)])
                    stream.write(buffer.tobytes())
    digest = hashlib.sha256((target / "shapes.bin").read_bytes()).hexdigest()
    data = {
        "input_sha": signature,
        "geometry_sha": digest,
        "hide": hide,
        "groups": groups,
        "bodies": bodies,
        "views": views,
        "placements": rows,
        "packages": packages,
    }
    write(target / "inputs.json", data)
    print(
        len(rows),
        "placements,",
        len(bodies),
        "shapes,",
        len(packages),
        "UE assets",
        flush=True,
    )
    return data


def capture(target, side, data):
    views = data["views"]
    out = target / side
    out.mkdir()
    command = preview.command(out, views)
    old = (preview.HERE / "preview_ue.py").as_posix()
    new = (HERE / "compare_ue.py").as_posix()
    command = [str(x).replace(old, new).replace("18:py ", "43:py ") for x in command]
    print("Unreal", out, flush=True)
    subprocess.run(
        command,
        cwd=preview.ENGINE.parent,
        check=True,
        timeout=720,
        env=dict(os.environ, BLOCK_TRIAL=str(target), BLOCK_VERS=side),
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    # Keep the original R16 camera and screenshot checks for every new street pose.
    preview.PLANTING_VIEWS.update(views)
    eyes = preview.check_capture(
        out, len(data["placements"]) if side == "after" else 0, views
    )
    if preview.stage(False) != data["input_sha"]:
        raise RuntimeError("The base game changed between camera runs")
    return eyes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--groups", nargs="+", choices=GROUPS, default=list(GROUPS))
    parser.add_argument(
        "--side", nargs="+", choices=["before", "after"], default=["before", "after"]
    )
    parser.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z][a-zA-Z0-9_]*", opts.name):
        raise ValueError(opts.name)
    target = ROOT / opts.name
    if target.resolve() != target:
        raise ValueError(target)
    target.mkdir(parents=True, exist_ok=False)
    views = viewpoints.cameras() | {
        k: v for k, v in preview.VIEWS.items() if k.startswith("MS")
    }
    if opts.only:
        views = {name: views[name] for name in opts.only}
    data = inputs(target, opts.groups, views)
    if not opts.check:
        pairs = [capture(target, side, data) for side in opts.side]
        if any(other != pairs[0] for other in pairs[1:]):
            raise ValueError("Mismatched views")
        print(len(pairs[0]), "verified cameras", flush=True)


if __name__ == "__main__":
    main()
