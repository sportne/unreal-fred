"""Block J planting. Local u,v coordinates are in metres."""

import json
from pathlib import Path

from . import jpublic
from .plants import Planting

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())
group = Planting(jpublic, DATA)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
