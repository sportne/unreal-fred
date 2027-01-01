"""Pinned C3 rail decks in east, north and NAVD88 metres."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Saved/R18Rail"
GEO = ROOT / "Saved/phase4c"
sys.path[:0] = [
    str(ROOT / p)
    for p in (
        "tools/regional/r16/bridges",
        "tools/regional/r17",
        "tools/phase4c",
        "Saved/regional-rollout/R9/sites/lib",
    )
]
import numpy as np
import shapely as sh
import layers

SOURCE = {
    "C315": "d1f01b14b8c5d8a42bcaca8572a25b917c027880db7f6430672bf27f2ed2ce7e",
    "C308": "c3427c1e51fd3bc704f9a9c74ba3203512810c5193279c14966a307acabea420",
    "C314": "a466fbdbac55206a5a968e8f751aad36ba2116d4cb94a91937d2d1fe2d8d790b",
    "C321": "df6ecf8bf719a86c7c29af0c257e084a0889f145f96dc549b7ac7e845abb81d9",
}
PIVOT = {
    "C308": (-1000, -3000, 0),
    "C314": (-1000, -1000, 0),
    "C315": (1000, -1000, 0),
    "C321": (1000, 1000, 0),
}
SCALE = np.array([100, -100, 100])


@lru_cache(None)
def tile(key):
    raw = (GEO / f"c3/blender/publish/{key}/current.json").read_bytes()
    assert sha256(raw).hexdigest() == SOURCE[key]
    # Match the installed local cm float32 buffer including the pivot.
    return {
        m["kind"]: (np.asarray(m["vertices"]) * 100).astype("<f4").astype(float)[m["faces"]] / 100
        + PIVOT[key]
        for m in json.loads(raw)["meshes"]
        if m["kind"] in ("rail", "road", "terrain")
    }


def route():
    raw = (GEO / "raw/narn_rail/page_000000.geojson").read_bytes()
    assert sha256(raw).hexdigest() == "f4dd6c09d644d9a8eb199726c1c5367d7b97b19991e908864c65a211a1873ae4"
    lines = {r["id"]: r["geom"] for r in layers.rail() if r["props"]["TRACKS"] == 2}
    pieces = [
        np.array(lines[k].coords)[::step]
        for k, step in ((396179, -1), (392569, 1), (392021, 1), (392097, 1), (391413, 1))
    ]
    for a, b in zip(pieces, pieces[1:]):
        assert np.linalg.norm(a[-1] - b[0]) < 0.001
    line = sh.LineString(np.vstack([p[:-1] for p in pieces] + [pieces[-1][-1]]))
    return line, line.project(sh.Point(491.85, -480.55))


def write_json(name, data):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")
