"""Panoramax federated catalogue (api.panoramax.xyz): coverage probe and, if present, discovery.

Docs read 14 Dec 2026 (docs.panoramax.fr): STAC API; 'Abusive API usage will be blocked'; large pulls should use the
weekly dump. This tool makes a handful of anonymous read requests (1 per 2 s), records each item's own `license`,
and downloads nothing unless items with an open licence are found inside the world.

  python tools/phase4refs/panoramax.py probe
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

API = "https://api.panoramax.xyz/api"
D = rc.REFS / "panoramax"


def world_bbox():
    import shapely
    reg = rc.world_regions()
    w = shapely.union_all([reg["playable_draft"], reg["scenery_near"], reg["scenery_far"]])
    x0, y0, x1, y1 = w.bounds
    lo0, la0 = rc.to_lonlat(x0, y0)
    lo1, la1 = rc.to_lonlat(x1, y1)
    return [round(lo0, 5), round(la0, 5), round(lo1, 5), round(la1, 5)]


def probe():
    cl = rc.Polite("panoramax", min_interval=2.0, cache_dir=D / "api")
    bb = world_bbox()
    r = cl.get(f"{API}/search", params=dict(bbox=",".join(map(str, bb)), limit=100))
    rc.write_json(D / "api/probe_search.json", dict(status=r.status_code, url=r.url, body=r.json() if r.ok else r.text[:2000]))
    out = dict(checked=rc.now(), bbox=bb, status=r.status_code)
    if r.ok:
        feats = r.json().get("features", [])
        out["items_first_page"] = len(feats)
        out["licenses"] = sorted({(f.get("properties") or {}).get("license") for f in feats} - {None})
        out["dates"] = sorted({(f.get("properties") or {}).get("datetime", "")[:10] for f in feats})[:5]
    rc.write_json(D / "coverage.json", out)
    print(out)


if __name__ == "__main__":
    probe()
