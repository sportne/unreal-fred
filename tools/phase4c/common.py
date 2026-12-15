"""Shared paths, frames and helpers for the Phase 4C offline pipeline.

Outputs go to OUT: Saved/phase4c (the accepted baseline) unless PHASE4C_OUT names an isolated build root
(see tools/phase4c/pipeline.py and PIPELINE.md). Pinned inputs are always read from the baseline:
retrievals in Saved/phase4c/raw and the sparse EPT samples in Saved/phase4c/work/ept_*.npy. Isolated
builds are offline: a missing cached input raises instead of downloading. Existing caches are opened read-only.
Local libraries are reused from Saved/research/lidar/packages (no installs).
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "Saved/research/lidar/packages"
if str(PKG) not in sys.path:
    sys.path.insert(0, str(PKG))
SCIPY = ROOT / "Saved/phase2a/packages"
if str(SCIPY) not in sys.path:
    sys.path.append(str(SCIPY))

import numpy as np  # noqa: E402

BASE = ROOT / "Saved/phase4c"   # accepted baseline outputs + pinned inputs (never written by isolated builds)
OUT = Path(os.environ["PHASE4C_OUT"]).resolve() if os.environ.get("PHASE4C_OUT") else BASE
ISOLATED = OUT != BASE
OFFLINE = ISOLATED or os.environ.get("PHASE4C_OFFLINE") == "1"
RAW = BASE / "raw"         # public retrievals (untrusted data, never executed); pinned
SAMPLES = BASE / "work"    # pinned sparse EPT samples ept_d*.npy (bootstrap: their region came from an earlier boundary)
WORK = OUT / "work"        # derived intermediates
DOCS = Path(os.environ["PHASE4C_DOCS"]).resolve() if os.environ.get("PHASE4C_DOCS") else (
    OUT / "docs" if ISOLATED else ROOT / "docs/phase4c")
SOURCE_LOG = BASE / "sources.jsonl"
REVIEW = ROOT / "Saved/research/review"
LIDAR = ROOT / "Saved/research/lidar"
if ISOLATED and (OUT == ROOT or BASE.is_relative_to(OUT) or not OUT.is_relative_to(ROOT / "Saved")):
    raise SystemExit(f"PHASE4C_OUT must be a separate folder under Saved/ (got {OUT})")
for d in (OUT, WORK) if ISOLATED else (OUT, RAW, WORK):
    d.mkdir(parents=True, exist_ok=True)


class MissingInput(RuntimeError):
    """A pinned input is not in the local cache and this run is offline."""

# Pilot anchor (William & Caroline) and the legacy linear scales.
ORIGIN = np.array([-77.45962408, 38.30369769])
SCALE = np.array([87469.00659678514, 111002.2313198129])

# Proposed city-scale frame: transverse Mercator tangent at the anchor, k0 = 1,
# WGS 84 ellipsoid. +x east and +y true north at the anchor; meters.
TMERC = ("+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 "
         "+x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs")


def linear(lonlat):
    """Legacy pilot transform (lon, lat) -> local east/north meters."""
    return (np.asarray(lonlat, float) - ORIGIN) * SCALE


_tf = {}


def transformer(inverse=False):
    from pyproj import Transformer
    key = inverse
    if key not in _tf:
        a, b = ("EPSG:4326", TMERC) if not inverse else (TMERC, "EPSG:4326")
        _tf[key] = Transformer.from_crs(a, b, always_xy=True)
    return _tf[key]


def to_local(lonlat):
    """Proposed city transform (lon, lat) -> local east/north meters."""
    a = np.asarray(lonlat, float)
    x, y = transformer().transform(a[..., 0], a[..., 1])
    return np.stack([x, y], axis=-1)


def to_lonlat(xy):
    a = np.asarray(xy, float)
    lon, lat = transformer(True).transform(a[..., 0], a[..., 1])
    return np.stack([lon, lat], axis=-1)


def to_ue(x, y, z):
    """Local meters (east, north, NAVD88 z) -> UE centimeters."""
    return 100 * x, -100 * y, 100 * (z - 10)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, data, compact=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, separators=(",", ":")) if compact else json.dumps(data, indent=1)
    path.write_text(text + "\n", encoding="utf-8")
    return path


def read_json(path):
    return json.loads(Path(path).read_bytes())


def fetch(url, dest, max_bytes=60_000_000, timeout=60):
    """Bounded download into Saved/phase4c/raw. Returns the cached path."""
    import requests
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    if OFFLINE:
        raise MissingInput(f"offline run: {dest} is not cached (recover with the command in PIPELINE.md)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            with requests.get(url, stream=True, timeout=timeout,
                              headers={"User-Agent": "phase4c-offline-greybox/0.1"}) as r:
                r.raise_for_status()
                total = 0
                tmp = dest.with_suffix(dest.suffix + ".part")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 16):
                        total += len(chunk)
                        if total > max_bytes:
                            raise RuntimeError(f"download cap exceeded for {url}")
                        f.write(chunk)
                tmp.replace(dest)
            log_source(url, dest)
            return dest
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3)


def log_source(url, dest):
    reg = SOURCE_LOG
    rec = dict(url=url, file=str(Path(dest).relative_to(ROOT)).replace("\\", "/"),
               retrieved=time.strftime("%Y-%m-%dT%H:%M:%S"), bytes=Path(dest).stat().st_size,
               sha256=sha256(dest))
    with open(reg, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
