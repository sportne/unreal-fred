"""Run only the far-bank boundary regression checks (fast; no greybox). python tools/phase4c/check_farbank.py"""
import common  # noqa: F401
from shapely.geometry import shape

import test_pipeline as tp
from common import OUT, read_json

bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
own = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "protect/ownership_local.geojson")["features"]}
tp.far_bank_checks(bd, bd["playable_draft"], own["pilot_ring"], read_json(OUT / "boundary/exits.json"),
                   read_json(OUT / "boundary/boundary_report.json"))
