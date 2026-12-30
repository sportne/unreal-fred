"""Block Q planting. Local u,v coordinates are in metres."""

import json
from functools import cache
from pathlib import Path

from . import qpublic
from .plants import Planting, sh, yard_limits

DATA = json.loads(Path(__file__).with_suffix(".json").read_bytes())


@cache
def clear():
    island = sh.box(*DATA["lawns"]["QDivider"]["boxes"][0])
    borders = [sh.box(*b) for b in DATA["lawns"]["QWest"]["boxes"]]
    return yard_limits(qpublic).difference(sh.union_all([island, *borders]))


group = Planting(qpublic, DATA, clear)
lawns, placements, geometry = group.lawns, group.placements, group.geometry
