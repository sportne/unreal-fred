"""Block K planting. Local u,v coordinates are in metres."""

import json
from functools import cache
from pathlib import Path

from . import kpublic
from .plants import Planting, yard_limits
from .pool import terrace

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())


@cache
def clear():
    return yard_limits(kpublic, terrace())


group = Planting(kpublic, DATA, clear)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
