"""Source register: docs/phase4c/review/sources.md and Saved/phase4c/sources_summary.json.

Groups Saved/phase4c/sources.jsonl (every bounded retrieval, with sha256) by source and records
vintage, CRS, vertical datum, reuse terms and how to re-retrieve. Existing caches are listed as read-only inputs.
"""
import json
from collections import defaultdict

from common import DOCS, OUT, SOURCE_LOG, write_json

META = {
    "vgin_rcl": ("VGIN Road Centerlines (VBMP_RCL layer 5)", "2026 Q3 release; GEO_EFFDT varies", "WGS 84 lon/lat (outSR 4326)", "n/a", "CC0", "python tools/phase4c/retrieve.py vgin_rcl"),
    "vgin_bldg_outside": ("VGIN Building Footprints layer 0, FIPS <> 51630", "2026 Q4", "WGS 84", "n/a (no heights)", "CC0", "python tools/phase4c/retrieve.py vgin_bldg"),
    "narn_rail": ("NTAD North American Rail Network Lines", "last edit 10 Feb 2026", "WGS 84", "n/a", "US Government work", "python tools/phase4c/retrieve.py narn_rail"),
    "nbi": ("NTAD National Bridge Inventory (points)", "as of 20 Jun 2025", "WGS 84", "n/a (no deck elevations)", "Public", "python tools/phase4c/retrieve.py nbi"),
    "nhd": ("USGS NHD large-scale service (Area, Waterbody, Flowline)", "FDATE 2004-2021 per feature", "WGS 84", "n/a", "USGS public domain (presumed; not stated on service page)", "python tools/phase4c/retrieve.py nhd"),
    "dem": ("USGS 3DEP dynamic elevation ImageServer exportImage (4 m world, 2 m core)", "service mosaic; 1 m source VA_NorthernVA_B22 (flight 27 Dec 2022) where available", "NAD83 / UTM 18N (EPSG:26918)", "NAVD 88 m", "Public domain", "python tools/phase4c/retrieve.py dem dem_core"),
    "ept": ("USGS 3DEP EPT VA_NorthernVA_2_B22 / 3_B22, coarse octree levels only (d<=8/7 near, d<=9 per survey in the playable area incl. the river reach and far approaches; d<=10 over the I-95 river crossing; class 17 bridge decks used for deck heights, widths and far abutments)", "2022 flight", "EPSG:3857 -> lon/lat -> local", "NAVD 88 m (per survey metadata)", "Public domain", "python tools/phase4c/ept.py fetch 8,7 250 ; python tools/phase4c/ept.py fetch 9,0 250 play ; python tools/phase4c/ept.py fetch 0,9 250 play ; python tools/phase4c/ept.py fetch 10,10 250 i95"),
}
READ_ONLY = [
    ("Saved/research/review/roofs_*.json", "VGIN footprints, city (FIPS 51630), 21,714 records", "CC0"),
    ("Saved/research/review/city_0.json", "City boundary polygon (VGIN)", "CC0"),
    ("Saved/research/review/{building,segment}.parquet", "Overture Maps extracts (OSM ODbL / Microsoft ML / Esri)", "ODbL 1.0 for OSM-derived rows: REFERENCE ONLY (heights, paths) until reuse approved"),
    ("Saved/research/lidar/returns.npy, noaa_uvz.npy", "Pilot EPT crop (2022) and NOAA 2023 COPC sample", "Public domain / CC0"),
    ("Saved/research/lidar/VA_NorthernVA_*_B22.shp", "WESM work-unit outlines", "Public domain"),
    ("Art/MarketSquare-2B.json, Saved/phase3m4/site/site.json", "Authored transfers (protected, read-only)", "Project"),
]


def main():
    groups = defaultdict(lambda: dict(files=0, bytes=0, first=None, last=None, urls=set()))
    for line in SOURCE_LOG.read_text().splitlines():
        r = json.loads(line)
        parts = r["file"].split("/")
        key = parts[3] if len(parts) > 3 else "?"
        key = "nhd" if key.startswith("nhd") else key
        g = groups[key]
        g["files"] += 1; g["bytes"] += r["bytes"]
        g["first"] = min(g["first"] or r["retrieved"], r["retrieved"]); g["last"] = max(g["last"] or r["retrieved"], r["retrieved"])
        g["urls"].add(r["url"].split("?")[0].rsplit("/", 1)[0] if "ept-data" in r["url"] else r["url"].split("?")[0])
    out = {}
    md = ["# Phase 4C source register (local, not for publication)", "",
          "Every retrieval is logged with URL, time, size and SHA-256 in `Saved/phase4c/sources.jsonl`. Raw files stay under `Saved/phase4c/raw/`.", "",
          "| Source | Retrieved | Files / MB | Vintage | CRS | Vertical | Reuse | Re-retrieve |", "|---|---|---|---|---|---|---|---|"]
    for k, g in sorted(groups.items()):
        name, vint, crs, vert, terms, cmd = META.get(k, (k, "?", "?", "?", "?", "?"))
        out[k] = dict(name=name, vintage=vint, crs=crs, vertical=vert, terms=terms, retrieve=cmd, files=g["files"],
                      MB=round(g["bytes"] / 1e6, 1), retrieved=[g["first"], g["last"]], endpoints=sorted(g["urls"])[:4])
        md.append(f"| {name} | {g['first'][:10]} | {g['files']} / {g['bytes'] / 1e6:.1f} | {vint} | {crs} | {vert} | {terms} | `{cmd}` |")
    md += ["", "## Existing caches used read-only", "", "| Path | Content | Terms |", "|---|---|---|"]
    md += [f"| `{a}` | {b} | {c} |" for a, b, c in READ_ONLY]
    md += ["", "City of Fredericksburg GIS layers were **not** used (permitted use unknown).", ""]
    write_json(OUT / "sources_summary.json", out)
    (DOCS / "review").mkdir(parents=True, exist_ok=True)
    (DOCS / "review/sources.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
