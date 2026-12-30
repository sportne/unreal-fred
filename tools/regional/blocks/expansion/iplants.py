"""Block I planting. Local u,v coordinates are in metres."""

import json
from pathlib import Path

from . import ipublic
from .plants import Planting

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())
group = Planting(ipublic, DATA)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
