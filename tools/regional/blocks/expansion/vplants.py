"""Block V planting. Local u,v coordinates are in metres."""

import json
from functools import cache
from pathlib import Path

from . import vpublic
from .plants import Planting, yard_limits

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())


@cache
def clear():
    return yard_limits(vpublic)


group = Planting(vpublic, DATA, clear)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
