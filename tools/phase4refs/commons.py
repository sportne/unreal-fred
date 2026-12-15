"""B1 step 3: Wikimedia Commons geotagged photographs (CC/PD), resumable and polite.

Terms checked 14 Dec 2026 (see docs/phase4c/references/sources.md):
  * Wikimedia UA policy: descriptive non-generic User-Agent (refcommon.UA, no personal contact details).
  * API:Etiquette / Robot policy: serial requests, unauthenticated Action API < 5 req/s (we use 1 req/s), maxlag,
    back off on 429/Retry-After or slow responses; media: concurrency <= 2 and <= 25 Mbps, originals or STANDARD
    thumbnail sizes only (we fetch one 1280 px standard thumbnail at a time).
  * Each file carries its own free licence (CC0/PD/CC BY/CC BY-SA ...) recorded per photo with author and source URL.
    Local retention for private reference is compatible with all of them; nothing is redistributed.

Subcommands (each resumable; caches under Saved/phase4c/references/commons/):
  discover   geosearch every 500 m world tile (bbox, File namespace, primary+secondary coords); subdivides full tiles
  meta       imageinfo/extmetadata + wikitext (camera heading) for discovered files, 50 titles per request
  select     choose street-level candidates near photo targets (geometry only) -> selection.json
  fetch      download selected 1280 px thumbnails (serial), sha256 + metadata sidecar
  status     counts
  python tools/phase4refs/commons.py discover|meta|select|fetch [--limit N]|status
"""
import argparse
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

API = "https://commons.wikimedia.org/w/api.php"
D = rc.REFS / "commons"
TILE = 500.0
THUMB_W = 1280   # Wikimedia standard thumbnail width


def client():
    # 2 s spacing: the 1 req/s run on 14 Dec 2026 drew occasional 429s (honoured via Retry-After)
    return rc.Polite("commons", min_interval=2.0, cache_dir=D / "api")


def api(cl, params, key):
    p = dict(params, format="json", formatversion=2, maxlag=5)
    for attempt in range(8):
        data = cl.get_json(API, p, key=None)
        if "error" in data and data["error"].get("code") in ("maxlag", "cirrussearch-too-busy-error", "ratelimited"):
            wait = 20 * (attempt + 1)
            print(f"  {data['error']['code']}: waiting {wait}s", flush=True)
            time.sleep(wait)
            continue
        if "error" in data:
            raise RuntimeError(data["error"])
        rc.write_json(D / "api" / f"{key}.json", data, indent=None)
        return data
    raise RuntimeError("maxlag persisted")


def cached(key):
    return rc.read_json(D / "api" / f"{key}.json")


def world_tiles(T=2000.0):
    """Coarse 2 km tiles (aligned with the 500 m grid); discover() subdivides any tile that returns the 500 cap.
    Commons search often answers 'too busy', so fewer, larger queries finish much sooner."""
    import shapely
    reg = rc.world_regions()
    world = shapely.union_all([reg["playable_draft"], reg["scenery_near"], reg["scenery_far"]])
    x0, y0, x1, y1 = world.bounds
    out = []
    for i in range(math.floor(x0 / T), math.ceil(x1 / T)):
        for j in range(math.floor(y0 / T), math.ceil(y1 / T)):
            b = shapely.box(i * T, j * T, (i + 1) * T, (j + 1) * T)
            if b.intersects(world):
                out.append((i * T, j * T, (i + 1) * T, (j + 1) * T))
    return out


def bbox_param(x0, y0, x1, y1):
    lon0, lat0 = rc.to_lonlat(x0, y0)
    lon1, lat1 = rc.to_lonlat(x1, y1)
    lon2, lat2 = rc.to_lonlat(x0, y1)
    lon3, lat3 = rc.to_lonlat(x1, y0)
    top, bottom = max(lat1, lat2), min(lat0, lat3)
    left, right = min(lon0, lon2), max(lon1, lon3)
    return f"{top:.6f}|{left:.6f}|{bottom:.6f}|{right:.6f}"


def discover(a):
    cl = client()
    found = rc.read_json(D / "discovered.json", {})
    todo = [t for t in world_tiles()]
    n = 0
    while todo:
        x0, y0, x1, y1 = todo.pop(0)
        key = f"geo_{int(x0)}_{int(y0)}_{int(x1 - x0)}"
        data = cached(key)
        if data is None:
            data = api(cl, dict(action="query", list="geosearch", gsbbox=bbox_param(x0, y0, x1, y1), gsnamespace=6,
                                gslimit=500, gsprimary="all", gsprop="type|name|dim"), key)
            n += 1
        res = data.get("query", {}).get("geosearch", [])
        if len(res) >= 500 and (x1 - x0) > 60:
            h = (x1 - x0) / 2
            todo += [(x0, y0, x0 + h, y0 + h), (x0 + h, y0, x1, y0 + h), (x0, y0 + h, x0 + h, y1), (x0 + h, y0 + h, x1, y1)]
            continue
        for r in res:
            f = found.setdefault(r["title"], dict(pageid=r["pageid"], coords=[]))
            c = [r["lat"], r["lon"], r.get("primary", "") != "" if "primary" in r else None, r.get("type")]
            if c not in f["coords"]:
                f["coords"].append(c)
        if n and n % 25 == 0:
            rc.write_json(D / "discovered.json", found, indent=None)
            print(f"  {n} requests, {len(found)} files, {len(todo)} tiles queued", flush=True)
    rc.write_json(D / "discovered.json", found, indent=None)
    print(f"discover: {len(found)} geotagged files; {n} new requests")


def categories(a):
    """Files in Fredericksburg categories (depth-limited BFS, only subcategories naming Fredericksburg/Falmouth/
    Stafford/Spotsylvania). Adds non-geotagged files to discovered.json (coords []); select() matches them by address text."""
    cl = client()
    found = rc.read_json(D / "discovered.json", {})
    root = ["Category:Fredericksburg, Virginia"]
    seen, files, n = set(), {}, 0
    queue = [(c, 0) for c in root]
    keep = re.compile(r"(Fredericksburg|Falmouth, Virginia|Rappahannock River)", re.I)
    while queue:
        cat, depth = queue.pop(0)
        if cat in seen:
            continue
        seen.add(cat)
        cont = {}
        page = 0
        while True:
            key = f"cat_{re.sub(r'[^A-Za-z0-9]+', '_', cat)[:80]}_{page}"
            data = cached(key) or api(cl, dict(action="query", list="categorymembers", cmtitle=cat, cmlimit=500,
                                               cmtype="file|subcat", cmprop="ids|title|type", **cont), key)
            n += 1
            for m in data.get("query", {}).get("categorymembers", []):
                if m["ns"] == 14 and depth < a.depth and keep.search(m["title"]):
                    queue.append((m["title"], depth + 1))
                elif m["ns"] == 6:
                    files[m["title"]] = dict(pageid=m["pageid"], category=cat)
            if "continue" not in data:
                break
            cont = {k: v for k, v in data["continue"].items() if k != "continue"}
            page += 1
    added = 0
    for t, f in files.items():
        if t not in found:
            found[t] = dict(pageid=f["pageid"], coords=[], category=f["category"])
            added += 1
        else:
            found[t].setdefault("category", f["category"])
    rc.write_json(D / "discovered.json", found, indent=None)
    print(f"categories: {len(seen)} categories, {len(files)} files, {added} new (non-geotagged or outside world), {n} requests")


HEADING_RE =re.compile(r"\{\{\s*(?:Location|Camera location)(?:\s+dec)?\s*\|([^}]*)\}\}", re.I)


def parse_heading(wikitext):
    """Camera heading from {{Location|...|heading:XX}} or {{Camera location|...|heading=XX}} (degrees or compass)."""
    comp = dict(N=0, NNE=22.5, NE=45, ENE=67.5, E=90, ESE=112.5, SE=135, SSE=157.5, S=180, SSW=202.5, SW=225, WSW=247.5,
                W=270, WNW=292.5, NW=315, NNW=337.5)
    for m in HEADING_RE.finditer(wikitext or ""):
        body = m.group(1)
        h = re.search(r"heading\s*[:=]\s*([0-9.]+|[NESW]{1,3})\b", body, re.I)
        if h:
            v = h.group(1).upper()
            try:
                return float(v) % 360
            except ValueError:
                if v in comp:
                    return float(comp[v])
    return None


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def meta(a):
    cl = client()
    found = rc.read_json(D / "discovered.json", {})
    md = rc.read_json(D / "meta.json", {})
    titles = sorted(t for t in found if t not in md)
    print(f"meta: {len(titles)} files to describe ({len(md)} cached)")
    for k in range(0, len(titles), 50):
        chunk = titles[k:k + 50]
        key = f"meta_{found[chunk[0]]['pageid']}_{len(chunk)}"
        data = cached(key) or api(cl, dict(action="query", pageids="|".join(str(found[t]["pageid"]) for t in chunk),
                                            prop="imageinfo|revisions|coordinates",
                                            iiprop="url|size|mime|extmetadata|timestamp|user", iiurlwidth=THUMB_W,
                                            iiextmetadatafilter="DateTimeOriginal|DateTime|ImageDescription|Artist|Credit|LicenseShortName|LicenseUrl|UsageTerms|AttributionRequired|Copyrighted|Restrictions|Categories|ObjectName",
                                            rvprop="content", rvslots="main", coprop="type|name|dim", coprimary="all", colimit="max"), key)
        for p in data.get("query", {}).get("pages", []):
            t = p["title"]
            ii = (p.get("imageinfo") or [{}])[0]
            em = {k2: v.get("value") for k2, v in (ii.get("extmetadata") or {}).items()}
            wt = ((p.get("revisions") or [{}])[0].get("slots", {}).get("main", {}) or {}).get("content", "")
            cams = [c for c in p.get("coordinates", []) if c.get("primary")]
            objs = [c for c in p.get("coordinates", []) if not c.get("primary")]
            md[t] = dict(pageid=p.get("pageid"), page=ii.get("descriptionurl"), url=ii.get("url"), thumb=ii.get("thumburl"),
                         thumb_w=ii.get("thumbwidth"), thumb_h=ii.get("thumbheight"), w=ii.get("width"), h=ii.get("height"),
                         mime=ii.get("mime"), uploaded=ii.get("timestamp"), uploader=ii.get("user"),
                         date=strip_html(em.get("DateTimeOriginal") or em.get("DateTime")), artist=strip_html(em.get("Artist")),
                         credit=strip_html(em.get("Credit"))[:200], license=em.get("LicenseShortName"), license_url=em.get("LicenseUrl"),
                         attribution_required=em.get("AttributionRequired"), restrictions=em.get("Restrictions"),
                         description=strip_html(em.get("ImageDescription"))[:600], categories=(em.get("Categories") or "").split("|"),
                         camera=[cams[0]["lat"], cams[0]["lon"]] if cams else None,
                         object=[objs[0]["lat"], objs[0]["lon"]] if objs else None, heading=parse_heading(wt))
        rc.write_json(D / "meta.json", md, indent=None)
        if (k // 50) % 10 == 0:
            print(f"  {min(k + 50, len(titles))}/{len(titles)}", flush=True)
    print(f"meta: {len(md)} described; with camera heading {sum(1 for v in md.values() if v.get('heading') is not None)}")


def status(a):
    found = rc.read_json(D / "discovered.json", {})
    md = rc.read_json(D / "meta.json", {})
    sel = rc.read_json(D / "selection.json", {}).get("selected", [])
    got = list((D / "img").glob("*.jpg")) if (D / "img").exists() else []
    print(f"discovered {len(found)}, described {len(md)}, selected {len(sel)}, downloaded {len(got)}")


STD_W = [3840, 2560, 1920, 1280, 960, 500, 330, 250]   # Wikimedia standard thumbnail widths (robot policy)


def thumb_url(m):
    """A real standard-size thumbnail, never the unscaled original (originals of small files drew 429s)."""
    t = (m.get("thumb") or "").split("?")[0]
    if "/thumb/" in t:
        return t
    w = m.get("w") or 0
    sizes = [s for s in STD_W if s < w and s <= THUMB_W]
    if not sizes or not m.get("url"):
        return None
    orig = m["url"].split("?")[0]
    pre, name = orig.rsplit("/", 1)
    return pre.replace("/wikipedia/commons/", "/wikipedia/commons/thumb/") + f"/{name}/{sizes[0]}px-{name}"


def fetch(a):
    # 3 s spacing after repeated 429s from upload.wikimedia.org on 14 Dec 2026 (well inside the robot-policy limits)
    cl = rc.Polite("commons-media", min_interval=3.0)
    sel = rc.read_json(D / "selection.json", {}).get("selected", [])
    md = rc.read_json(D / "meta.json", {})
    (D / "img").mkdir(parents=True, exist_ok=True)
    done, fails = 0, 0
    for s in sel[: a.limit or None]:
        m = md[s["title"]]
        out = D / "img" / f"{s['photo_id']}.jpg"
        side = out.with_suffix(".json")
        if out.exists() and side.exists():
            continue
        if not m.get("thumb") or not (m.get("mime") or "").startswith("image/"):
            continue
        url = thumb_url(m)
        if url is None:
            continue
        try:
            r = cl.get(url, timeout=120, tries=2)
        except RuntimeError:
            fails += 1
            print("  429 persisted, skipping", s["photo_id"], flush=True)
            if fails >= 5:
                print("fetch: stopping after 5 consecutive refusals (respect source limits); rerun later to resume")
                break
            continue
        if r.status_code != 200 or not r.headers.get("Content-Type", "").startswith("image/"):
            print("  skip", r.status_code, s["title"])
            continue
        fails = 0
        m = dict(m, thumb=url)
        out.write_bytes(r.content)
        rc.write_json(side, dict(photo_id=s["photo_id"], title=s["title"], page=m["page"], thumb_url=m["thumb"],
                                 sha256=rc.sha256(out), bytes=len(r.content), retrieved=rc.now(),
                                 license=m["license"], license_url=m["license_url"], artist=m["artist"], date=m["date"]))
        done += 1
        if done % 25 == 0:
            print(f"  fetched {done}", flush=True)
    print(f"fetch: {done} new thumbnails")


def probe_media(a):
    """One media request with headers/body printed (diagnose 429s)."""
    import requests
    sel = rc.read_json(D / "selection.json", {}).get("selected", [])
    md = rc.read_json(D / "meta.json", {})
    m = md[sel[a.limit or 0]["title"]]
    r = requests.get(m["thumb"], headers={"User-Agent": rc.UA}, timeout=60)
    rc.log_request("commons-media", m["thumb"], r.status_code, "probe")
    print(r.status_code, {k: v for k, v in r.headers.items() if k.lower() in ("retry-after", "content-type", "x-cache", "server", "content-length")})
    if r.status_code != 200:
        print(strip_html(re.sub(r"(?s)<style.*?</style>", "", r.text))[:800])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["discover", "categories", "meta", "select", "fetch", "status", "probe_media"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--depth", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "select":
        import select_refs
        select_refs.select_commons()
    else:
        globals()[a.cmd](a)


if __name__ == "__main__":
    main()
