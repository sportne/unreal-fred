"""Run the greybox-level checks of test_pipeline against a debug build dir (partial tiles; some checks will
fail for missing tiles). python tools/phase4c/test_dbg.py Saved/phase4c/greybox_dbg"""
import sys

import common  # noqa: F401
from shapely.geometry import shape

import test_pipeline as tp
from common import OUT, ROOT, read_json

g = ROOT / sys.argv[1]
bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
own = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "protect/ownership_local.geojson")["features"]}
tp.greybox_far_bank_checks(g, bd, own, own["pilot_ring"])
