"""Desktop-only pavement queries for the blocks around Market Square."""

import json
import os
import subprocess
import sys
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROLL = ROOT / "Saved/regional-rollout"
SITE = ROLL / "Blocks01/street/3m4/site.json"
SITE_SHA = "0380ed6989210c05e5cf3f11d47c3ff70c020460acbdb6c861d610a1b779fc2a"
BASE_SHA = "553967a59e3e0e6c93240f22b68c4d8db19e2e10f47c80b6791daa8368f7d72b"
sys.path.insert(0, str(HERE.parent / "buildings"))
from automatic.survey import _checked, _heights, _tile, np


@cache
def layers():
    """Return local east, north and NAVD88 triangles by finish, in metres."""
    # Protected streets are holes in the regional mesh. Reconstruct the 3M4
    # perimeter in scratch with its original validation and pinned transfer.
    if not SITE.exists():
        subprocess.run(
            [
                sys.executable,
                "-B",
                "tools/phase3m/run.py",
                "--recipe",
                "tools/phase3m/corrections.json",
                "--out",
                str(SITE.parent),
            ],
            cwd=ROOT,
            check=True,
            stdout=subprocess.DEVNULL,
            env=dict(os.environ, PYTHONPATH=str(ROLL / "R9/sites/lib")),
        )
    triangles = {k: [v] for k, (v, _, _) in _tile("C1").items()}
    base = json.loads(_checked("Art/MarketSquare-2B.json", BASE_SHA))
    extension = next(m for m in base["meshes"] if m["name"] == "SM_RoadExtension")
    triangles["Road"].append(np.asarray(extension["vertices"])[extension["faces"]])
    for mesh in json.loads(_checked(SITE, SITE_SHA))["meshes"]:
        vertices = np.asarray(mesh["vertices"]) + [0, 0, 10]
        for i, label in enumerate(mesh["materials"]):
            faces = np.asarray(mesh["faces"])[np.asarray(mesh["slots"]) == i]
            if len(faces):
                triangles.setdefault(label, []).append(vertices[faces])
    return {k: np.concatenate(v) for k, v in triangles.items()}


@cache
def _bounds():
    return {k: (v[:, :, :2].min(1), v[:, :, :2].max(1)) for k, v in layers().items()}


def patch(xy, radius=0):
    """Nearby labelled triangles, including terrain, paving, curb and road."""
    xy = np.asarray(xy)
    for label, (lo, hi) in _bounds().items():
        mask = ((lo <= xy + radius) & (hi >= xy - radius)).all(axis=1)
        if mask.any():
            yield label, layers()[label][mask]


def surface(xy):
    """Topmost modeled ground at an EN point, returning (NAVD88, finish)."""
    hits = [
        (float(z), label)
        for label, tri in patch(xy)
        if np.isfinite(z := _heights(tri, [xy])[0])
    ]
    if not hits:
        raise ValueError(f"No local grade at {xy}")
    return max(hits)


def ground(x_ue_cm, y_ue_cm):
    return 100 * (surface([x_ue_cm / 100, -y_ue_cm / 100])[0] - 10)
