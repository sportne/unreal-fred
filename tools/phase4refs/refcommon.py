"""Phase 4C B1 street-level reference library: shared paths, polite HTTP and geometry helpers.

Everything written by these tools is local-only:
  Saved/phase4c/references/   photos, thumbnails, raw API responses, crosswalk, attribution, private source links
  docs/phase4c/references/    local review pages (viewer, gap map, reports)
Both trees are ignored by Git (/Saved/ and /docs/ in .gitignore). Never import these images into the game.

The accepted 4C world (Saved/phase4c/greybox, boundary, protect) is read only. Nothing here writes outside the two
trees above. Run from the repository root:  python tools/phase4refs/<script>.py ...
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P4C = ROOT / "tools/phase4c"
BASE = ROOT / "Saved/phase4c"                     # accepted baseline world (read only)
REFS = BASE / "references"                        # B1 private store
DOCS = ROOT / "docs/phase4c/references"           # B1 local review pages
for _p in (ROOT / "Saved/research/lidar/packages", ROOT / "Saved/phase2a/packages", P4C):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

# Generic client name, no personal contact details (project privacy rule). Wikimedia's UA policy asks for a
# descriptive non-generic agent; this identifies the tool and its purpose without identifying the owner.
UA = "FxbgStreetRefs/0.1 (private offline reference library; serial low-rate client) python-requests"

TMERC = ("+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 "
         "+x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs")
_tf = {}


def _transformer(inverse=False):
    from pyproj import Transformer
    if inverse not in _tf:
        a, b = ("EPSG:4326", TMERC) if not inverse else (TMERC, "EPSG:4326")
        _tf[inverse] = Transformer.from_crs(a, b, always_xy=True)
    return _tf[inverse]


def to_local(lon, lat):
    return _transformer().transform(lon, lat)


def to_lonlat(x, y):
    return _transformer(True).transform(x, y)


def read_json(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p, obj, indent=1):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=indent, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def log_request(source, url, status, note=""):
    """Append-only request log (resumability + rate audit)."""
    REFS.mkdir(parents=True, exist_ok=True)
    with open(REFS / "requests.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(t=now(), source=source, url=url, status=status, note=note)) + "\n")


class Polite:
    """Serial HTTP client: one request at a time, minimum interval, honours 429/Retry-After, caches JSON by key."""

    def __init__(self, source, min_interval=1.0, cache_dir=None):
        import requests
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Encoding": "gzip"})
        self.source = source
        self.min_interval = min_interval
        self.last = 0.0
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.n = 0

    def _wait(self):
        dt = time.time() - self.last
        if dt < self.min_interval:
            time.sleep(self.min_interval - dt)

    def get(self, url, params=None, stream=False, timeout=60, tries=5):
        for attempt in range(tries):
            self._wait()
            t0 = time.time()
            r = self.s.get(url, params=params, timeout=timeout, stream=stream)
            self.last = time.time()
            self.n += 1
            log_request(self.source, r.url, r.status_code)
            if r.status_code == 429 or r.status_code >= 500:
                ra = r.headers.get("Retry-After")
                wait = float(ra) if ra and ra.isdigit() else 10.0 * (attempt + 1)
                print(f"  {r.status_code} from {self.source}; waiting {wait:.0f}s", flush=True)
                time.sleep(min(wait, 300))
                continue
            if time.time() - t0 > 1.0:
                # Wikimedia etiquette: a slow request means back off before the next one
                self.last = time.time() + 4.0
            return r
        raise RuntimeError(f"{self.source}: giving up on {url}")

    def get_json(self, url, params=None, key=None):
        if key and self.cache_dir:
            cp = self.cache_dir / f"{key}.json"
            if cp.exists():
                return json.loads(cp.read_text(encoding="utf-8"))
        r = self.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        if key and self.cache_dir:
            write_json(self.cache_dir / f"{key}.json", data, indent=None)
        return data


def world_regions():
    """Playable polygon and scenery rings (local metres) from the accepted boundary stage."""
    import shapely
    from shapely.geometry import shape
    bd = read_json(BASE / "boundary/boundary_local.geojson")
    sc = read_json(BASE / "boundary/scenery_local.geojson")
    out = {}
    for fc in (bd, sc):
        for f in fc["features"]:
            name = f["properties"].get("name") or f["properties"].get("id")
            out[name] = shapely.make_valid(shape(f["geometry"]))
    return out
