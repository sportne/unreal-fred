"""Matched M6 flights, a fixed synthetic neighborhood and an actual streaming crossing."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "wolfe")]
import cameras
import trial_layout as grid

ROOT = cameras.ROOT
OUT = ROOT / "M7"


def look(eye, aim, anchor=(0, 0, 0)):
    x, y, z = [round(c + d * 100) for c, d in zip(anchor, eye)]
    dx, dy, dz = [v - w for v, w in zip(aim, eye)]
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    yaw = math.degrees(math.atan2(dy, dx))
    return f"{x} {y} {z-64} {pitch:.2f} {yaw:.2f} 0"


def pad(eye, target):
    return look(eye, target, grid.CENTER)


def approach():
    """Settle the same sight line at several ranges to isolate a distance switch."""
    # Look along the outer street from the unobstructed side of the field.
    # Angle stays fixed as the projected size of each building changes.
    target = (2, -141, 4.0)
    return {
        "Near" + str(d): pad((2.0 - 0.12*d, -141.0 - 0.955*d, 4 + 0.272*d), target)
        for d in (157, 135, 116, 100, 90, 80, 70, 60, 51, 42, 33)
    }


def plan():
    sites = {n: cameras.read(ROOT / f"Transfer5/models/{n}.json")["site"]
             for n in (317, 319, 320, 324)}
    shots = cameras.cameras(sites)
    shots.update({
        "Elevated": cameras.view(sites[319], (-29,-52,24), (9,-3,2.8)),
        "Distant": cameras.view(sites[319], (-40,-111,51), (9,-4,3.5)),
        "Reverse": cameras.view(sites[320], (69,-99,55), (12,-7,3.5)),
        "FarGate": look((1840,530,160), (15,530,5)),
        "HomeAgain": shots["Odd"],
        "Field": pad((-112,-175,94),(0,-4,3)),
        "Sightline": pad((-88,-30,1.75),(-43,-29,3.6)),
        "Block": pad((-36,-26,4.6),(-5,-40,3)),
        "Row": pad((-106,-6,15),(-5,-25,2.8)),
        "Facades": pad((12,-78,21),(5,-39,3)),
        "Span": pad((12,-126,38),(5,-39,3)),
        "Long": pad((12,-196,67),(5,-39,3)),
        "Rejoin": shots["Even"],
    })
    paths = cameras.flights(sites)
    close, wide, inbound = [], [], []
    for frame in range(240):
        t = frame/239
        # Forward and oblique sight lines along a row, then above all six streets.
        x = -91+118*t
        close.append(pad((x,-30,2.1),(x+36,-25,4.2)))
        wide.append(pad((-55+73*t,-215+98*t,89-31*t), (8,-7+32*t,3)))
        # Flight toward Wolfe. Traverses several 600 m cells' loading radii.
        x = 1770-3*frame
        inbound.append(look((x,530,117),(x-420,534,11)))
    paths.extend((close, wide, inbound))
    return {"runtime": True, "poses": shots, "paths": paths}


def controls(data):
    """Keep the flight order even where the control only measures a subset."""
    poses = data["poses"]
    short = {k: poses[k] for k in ("Odd", "Field")}
    street = dict(list(poses.items())[:list(poses).index("Field")])
    return {
        "views": data,
        "approach": {"poses": approach()},
        "reference": dict(data, realOnly=True, poses=street),
        "empty": dict(data, fieldOnly=True, poses=short),
        "repeat": dict(data, poses=short),
        "settle": {"runtime": True, "settle": True,
                   "poses": {k: poses[k] for k in ("Field", "Rejoin")}},
    }


if __name__ == "__main__":
    data = plan()
    OUT.mkdir(exist_ok=True, parents=True)
    for label, control in controls(data).items():
        (OUT/(label+".json")).write_text(json.dumps(control, indent=2)+"\n")
    print(len(data["poses"]), "stills and", len(data["paths"]), "flights")
