"""Shared project paths and measured regional grid (centimetres)."""

import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "Saved/stream03/map"
CONTENT = ROOT / "Content"
BASE = "/Game/World/Regional"
MAP = BASE + "/L_RegionalStream"
SOURCE = BASE + "/Source/RegionalSource"
ACTORS = "/Game/__ExternalActors__/World/Regional"
OBJECTS = "/Game/__ExternalObjects__/World/Regional"
GERMANIA = "SM_Regional02_0149"
KIT = "/Game/Germania"
NEIGHBORS = KIT + "/SM_Neighbors_0149"
DISTANT = KIT + "/SM_Far_0149"
STOPS = [(12, -286, 925), (105, -140000, 0), (205, 0, 0)]


def disk(package, extension=".uasset"):
    assert package.startswith("/Game/")
    return CONTENT / (package[6:] + extension)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def write(name, value):
    (OUT / (name + ".json")).write_text(json.dumps(value, indent=2), encoding="utf8")


def cell(point):
    return tuple(math.floor(v / 60000) for v in point[:2])


def selected(actors, x, y):
    def distance(i, p):
        return max(i * 60000 - p, p - (i + 1) * 60000, 0)

    return {
        name
        for name, row in actors.items()
        if row["spatial"]
        and math.hypot(*(distance(i, p) for i, p in zip(cell(row["center"]), (x, y))))
        < 100000
    }
