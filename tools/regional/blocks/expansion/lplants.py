"""Block L planting. Local u,v coordinates are in metres."""

import json
from pathlib import Path

from . import lpublic
from .plants import Planting

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())
group = Planting(lpublic, DATA)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
