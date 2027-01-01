"""HV preview and separate R17 landmark within the Chatham streaming range."""

import gzip
import json
from functools import cache
from hashlib import sha256
from pathlib import Path

from .hvfronts import c, local_group

group = local_group(2317827, 2324641)
HIDE = ()
BLOCKS = {"HV": group.ids}
sources, placements, geometry = group.sources, group.placements, group.geometry


@cache
def _export():
    """Reject stale or missing Blender exports. Neither HV house is the manor."""
    root = Path(__file__).resolve().parents[4]
    source = root / "Art/World/R17/Chatham.blend"
    with gzip.open(root / "Saved/R17Chatham/edited.json.gz", "rt") as f:
        data = json.load(f)
    if data["source"] != sha256(source.read_bytes()).hexdigest():
        raise ValueError("Export Chatham.blend with r17/chatham/scene.py")
    visual, solid = data["meshes"]
    panels = []
    for entry in data["panels"]:
        for field in ("indices", "origin", "n", "arch"):
            entry[field] = tuple(entry[field])
        panels.append(c.Panel(**entry))
    return visual, solid, panels


def manor():
    visual, _, panels = _export()
    return visual, panels


def collision():
    return _export()[1]
