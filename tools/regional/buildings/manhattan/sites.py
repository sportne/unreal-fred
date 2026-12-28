"""Common R11 intake for the local transfer study. No edits to fitted buildings."""

import json
import sys
from contextlib import contextmanager
from functools import cache
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r11"))
import batch
import batch_fit
import experiment as exp
from inventory import BASE, INVENTORY, INVENTORY_SHA, ROOT, ROLLOUT, read, require

OUT = ROLLOUT / "Manhattan"
X = ROLLOUT / "R11"
np, sh = exp.np, exp.sh


def load(path):
    return json.loads(Path(path).read_bytes())


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, allow_nan=False, separators=(",", ":")), encoding="utf-8")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


@cache
def tile_data(tile):
    rec = load(ROLLOUT / "R3/grade/index.json")[f"SM_WP_{tile}_terrain_block"]["xyz"]
    path = ROOT / rec["path"]
    require(digest(path) == rec["sha256"], "Different terrain source for " + tile)
    return np.load(path, mmap_mode="r")


@contextmanager
def local_tiles(records):
    """Use existing regional ground for both arms in this process, including edges."""
    old = exp.terrain
    wanted = {v["plan"]["context"]["tile"][2:] for v in records.values()}
    wanted.update(t[2:] for t in batch.TILES)
    bounds = []
    for v in records.values():
        p = np.asarray(v["plan"]["footprint"])
        bounds.append((*p.min(0) - 28, *p.max(0) + 28))
    parts = []
    index = load(ROLLOUT / "R3/grade/index.json")
    for name, record in index.items():
        tile = name.removeprefix("SM_WP_").removesuffix("_terrain_block")
        if not name.endswith("_terrain_block") or not record.get("xyz"):
            continue
        x0,y0,x1,y1 = record["xy"]
        boxes = [(a,b,c,d) for a,b,c,d in bounds if c >= x0 and a <= x1 and d >= y0 and b <= y1]
        if not boxes:
            continue
        wanted.discard(tile)
        raw = tile_data(tile)
        lo, hi = raw[:, :, :2].min(1), raw[:, :, :2].max(1)
        mask = np.zeros(len(raw), bool)
        for a,b,c,d in boxes:
            mask |= (hi[:,0]>=a) & (lo[:,0]<=c) & (hi[:,1]>=b) & (lo[:,1]<=d)
        if mask.any():
            parts.append(np.asarray(raw[mask]))
    require(not wanted.difference(t[2:] for t in batch.TILES), "Missing terrain tile")
    tri = np.concatenate(parts)
    tree = sh.STRtree(sh.polygons(tri[:, :, :2]))
    try:
        exp.terrain = lambda: (tri,tree)
        yield
    finally:
        exp.terrain = old


def records(ids):
    """Preserve the same eligibility checks as R11, extending the tile lookup only."""
    require(ids and len(ids) == len(set(ids)), "Empty or repeated building IDs")
    inventory = read(INVENTORY, {INVENTORY: INVENTORY_SHA})
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    plans = {r["id"]: r for r in read(BASE + "plan.json", pins)["buildings"]}
    for key in ids:
        require(not batch.exclusion(inventory[key]), "Protected or ineligible " + key)
        require(bool(plans[key].get("footprint")), "Unindexed walls " + key)
        require(plans[key]["context"]["source"] == inventory[key]["source"], "Source mismatch")
        require(key not in exp.CONTROL, "Training/test overlap")
    return exp.sample_sites(plans, ids, pins, radius=exp.MAX_RADIUS)


def prescreen(ids):
    """Baseline feasibility alone. Do not call the experimental designs here."""
    sites = records(ids)
    log, ready = {}, {}
    with local_tiles(sites):
        for k,site in sites.items():
            try:
                require(bool(site["xyz"]), "No roof points")
                result = batch_fit.fit(site)
                batch.draft(site, result)
                ready[k] = dict(record=site, result=result)
                log[k] = "available"
            except batch.DATA_ERRORS as exc:
                log[k] = str(exc)
    return log,ready
