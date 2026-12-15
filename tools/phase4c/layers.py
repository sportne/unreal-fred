"""Load cached/retrieved vector layers into the proposed local frame (meters)."""
import json
import re
from functools import lru_cache

import common  # noqa: F401  (sets local package path)
import shapely as sh
from shapely.geometry import shape

from common import RAW, REVIEW, ROOT, np, to_local, read_json


def _proj(geom):
    return sh.transform(geom, lambda a: to_local(a))


def _pages(name):
    for p in sorted((RAW / name).glob("page_*.geojson")):
        yield from read_json(p)["features"]


@lru_cache(None)
def roads():
    out = []
    for f in _pages("vgin_rcl"):
        if not f["geometry"]:
            continue
        p = f["properties"]
        rn = re.sub(r"\s+", " ", (p.get("VDOT_RNAM") or "")).strip()
        out.append(dict(id=int(p["RCL_ID"]), name=p.get("ST_FULL") or "", route=rn,
                        mtfcc=p.get("MTFCC"), fips=p.get("FIPS_L") or p.get("MFIPS"),
                        lanes=p.get("VDOT_LC"), pw=p.get("VDOT_PWM"), one_way=p.get("ONE_WAY"),
                        dual=p.get("DUAL_CW"), geom=_proj(shape(f["geometry"]))))
    return out


def route_class(r):
    rn = r["route"].replace(" ", "")
    if re.fullmatch(r"R-VAUS00001(NB|SB)", rn):
        return "US1"
    if re.fullmatch(r"R-VASR00003(EB|WB)", rn):
        return "VA3"
    return None


@lru_cache(None)
def rail():
    return [dict(id=int(f["properties"].get("FRAARCID") or f["properties"].get("OBJECTID")),
                 props={k: f["properties"].get(k) for k in ("RROWNER1", "TRKRGHTS1", "TRACKS", "NET", "STFIPS", "CNTYFIPS", "SUBDIV", "PASSNGR", "STRACNET", "MILES")},
                 geom=_proj(shape(f["geometry"]))) for f in _pages("narn_rail") if f["geometry"]]


@lru_cache(None)
def bridges():
    out = []
    for f in _pages("nbi"):
        if not f["geometry"]:
            continue
        p = f["properties"]
        out.append(dict(id=str(p.get("STRUCTURE_NUMBER_008") or p.get("OBJECTID")).strip(),
                        feature=(p.get("FEATURES_DESC_006A") or "").strip("' "),
                        facility=(p.get("FACILITY_CARRIED_007") or "").strip("' "),
                        year=p.get("YEAR_BUILT_027"), length_m=p.get("STRUCTURE_LEN_MT_049"),
                        deck_w=p.get("DECK_WIDTH_MT_052"), geom=_proj(shape(f["geometry"]))))
    return out


def _roof_pages():
    total = json.loads((REVIEW / "roofs_count.json").read_bytes())["count"]
    for off in range(0, total, 1000):
        yield from json.loads((REVIEW / f"roofs_{off}.json").read_bytes())["features"]


REPAIRED = []


def _valid(g, oid):
    if g.is_valid:
        return g
    REPAIRED.append(oid)
    return sh.make_valid(g).buffer(0)


@lru_cache(None)
def buildings():
    """City footprints (cached 2026 Q4 pages, read-only) + outside-city retrieval."""
    out, seen = [], set()
    for f in _roof_pages():
        if not f["geometry"]:
            continue
        oid = f["properties"]["OBJECTID"]
        seen.add(oid)
        out.append(dict(id=oid, src="vgin_city", geom=_valid(_proj(shape(f["geometry"])), oid)))
    for f in _pages("vgin_bldg_outside"):
        oid = f["properties"]["OBJECTID"]
        if oid in seen or not f["geometry"]:
            continue
        seen.add(oid)
        out.append(dict(id=oid, src="vgin_" + str(f["properties"].get("FIPS")), geom=_valid(_proj(shape(f["geometry"])), oid)))
    return out


@lru_cache(None)
def pilot():
    ring = _proj(shape(read_json(ROOT / "data/market-square.geojson")["features"][0]["geometry"]))
    fps = [_proj(shape(f["geometry"])) for f in read_json(ROOT / "data/footprints.geojson")["features"]]
    return ring, fps


@lru_cache(None)
def water_nhd():
    polys = []
    for d in RAW.glob("nhd_*"):
        if "area" in d.name or "waterbody" in d.name:
            for f in _pages(d.name):
                if f["geometry"]:
                    g = _proj(shape(f["geometry"]))
                    polys.append(dict(layer=d.name, props={k: v for k, v in f["properties"].items()
                                                           if k.lower() in ("gnis_name", "ftype", "fcode", "permanent_identifier", "fdate")}, geom=g.buffer(0)))
    return polys
