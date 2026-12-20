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
GERMANIA_KIT, ELM_KIT = "/Game/Germania", "/Game/Elm"
KITS = (GERMANIA_KIT, ELM_KIT)
# Installed overrides only. Keep the unpartitioned template and its receipts intact.
# Group fingerprints use the sorted group_record tuples from ue_stream.py.
CUSTOM = {
    "SM_Regional02_0122": {
        "near": 64823, "far": 2727, "collision": 9524,
        "near_sha": "3d6d1566bacd67ef546b7542bea4d4a1c99f202c4d0a9dea44f3023ecb426272",
        "far_sha": "6bbf5f778dd825584dd23b866e76222ed2efa28e10ba00db14c915e6431ce44e",
        "groups_sha": "98fb7b3a43b2a085cc4b517a1f294e7896b87b3135f98e3cc55e975cdf72096d",
        "center": [-128307.885, -125517.844, 1423.000],
        "radius": [22593.182, 24742.521, 796.700],
    },
    "SM_Regional02_0123": {
        "near": 14445, "far": 999, "collision": 82786,
        "near_sha": "2f655882f89ef094e2abbc4c23ac851b6d939154fcfe62d981bb354d5a9ed210",
        "far_sha": "84d723812906cd86fd136e8357eaeee713d67ded49b0735392bc26facf834e8c",
        "groups_sha": "a30d118e3c835a40fdcab7e5b3215d75465d23be40b3c8a05a062e99b44805a0",
        "center": [-103530.102, -126511.481, 1304.028],
        "radius": [5207.780, 24071.142, 925.628],
    },
    "SM_Regional02_0149": {
        "near": 46098, "far": 2907, "collision": 21656,
        "near_sha": "d1debeb96394b77679ca6eb4a25cfbef70adf2e8b8ba9306bd20a7ace5a62615",
        "far_sha": "f30b728cbcd56b8b0844218640c5a6aa39fa119a5ca0c0dcb6abcbeff9a882ee",
        "groups_sha": "131eb2ed2364ac75ee93d8519f746dfd93e9cfe60cdd6cebd058dec9512ec7ae",
        "center": [-88341.001, -124966.985, 1237.278],
        "radius": [12356.897, 25540.087, 992.378],
    },
}
DISTANT = {k: ELM_KIT + "/SM_Far_" + k[-4:] for k in CUSTOM}
NEIGHBORS = {k: ELM_KIT + "/SM_Neighbors_" + k[-4:] for k in CUSTOM}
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
