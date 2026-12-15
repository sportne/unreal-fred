"""Geometry/text candidate association between geotagged photos and inventory units (never 'verified').

For each photo with a camera position inside the world:
  * rays (2 deg step) inside a 66 deg field of view around the camera heading, or 360 deg at reduced range when no
    heading is recorded; first footprint hit per ray within RANGE m = line-of-sight visibility (trees ignored)
  * a unit is a geometric candidate with >= MIN_RAYS hits; 'facade_facing' when the hit faces roughly back toward the
    camera AND that side is the unit's principal (street) side
  * object coordinates (secondary {{Object location}}) inside/near a footprint, and inventory addresses or place
    names in the title/description, add text/object evidence
Ray hits on a merged VGIN row are attributed to the storefront sub-unit they land on.

Output: Saved/phase4c/references/<source>/selection.json  (selected photos + candidate rows for the crosswalk)
"""
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

import numpy as np  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import Point, Polygon, LineString  # noqa: E402
from shapely.strtree import STRtree  # noqa: E402

RANGE, RANGE_NOHEAD, FOV, STEP, MIN_RAYS = 90.0, 45.0, 66.0, 2.0, 2
EXCLUDE_CAT = re.compile(r"\b(maps?|plans?|drawings?|diagrams?|aerial|interiors?|logos?|signs? \(|documents?|portraits?|"
                         r"artworks?|paintings?|museum objects?|exhibits?|graves?|gravestones?|tombstones?|people|animals?|birds?|"
                         r"insects?|plants?|flowers?|food|vehicles in|buses|locomotives?|trains?)\b", re.I)
EXCLUDE_TITLE = re.compile(r"(\bblooms?\b|flowers?\b|\bleaf\b|\bleaves\b|acorn|quercus|\bbark\b|fungus|mushroom|\bmoss\b|butterfly|"
                           r"\bbird\b|opossum|squirrel|\bbee\b|\binsect|\bpizza\b|\bfood\b|portrait|selfie|"
                           r"interior|inside|\bmap\b|plan of|diagram|logo|\.svg$|\.pdf$|\.tif?f$|\.ogv$|\.webm$|\.ogg$|\.mp3$|\.wav$)", re.I)


def load_units():
    inv = rc.read_json(rc.REFS / "inventory/buildings.json")["units"]
    by = {u["id"]: u for u in inv}
    polys, owners = [], []
    for u in inv:
        if u["kind"] in ("storefront", "source_replaced", "source_no_mass"):
            continue
        if len(u["footprint_local"]) < 4:
            continue
        g = Polygon(u["footprint_local"]).buffer(0)
        if g.is_empty:
            continue
        polys.append(g)
        owners.append(u["id"])
    sfront = defaultdict(list)
    for u in inv:
        if u["kind"] == "storefront":
            sfront[u["parent"]].append((u["id"], Polygon(u["footprint_local"]).buffer(0.6)))
    return inv, by, polys, owners, sfront


def target_of(by, uid):
    """parts/duplicates -> their canonical parent."""
    seen = set()
    while by[uid]["kind"] in ("part", "duplicate") and by[uid].get("parent") and uid not in seen:
        seen.add(uid)
        uid = by[uid]["parent"]
    return uid


def norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())


def address_index(inv):
    """'1001 princess anne' -> units (only distinctive street+number keys)."""
    idx = defaultdict(set)
    suf = r"(street|st|avenue|ave|road|rd|drive|dr|lane|ln|boulevard|blvd|court|ct|place|pl|circle|cir|way|parkway|pkwy|highway|hwy)"
    for u in inv:
        if not u.get("photo_target"):
            continue
        for a in u.get("addresses", []):
            a = norm(a.split(" #")[0])
            a = re.sub(rf"\s+{suf}$", "", a.strip())
            if re.match(r"^\d+ \w", a):
                idx[a].add(u["id"])
    return idx


GENERIC = re.compile(r"^(the )?(church|school|house|hall|library|station|museum|park|office|store|bank|court|post office|"
                     r"apartments?|condominiums?|fredericksburg|virginia|falmouth|stafford|united states|city|county)$")


def place_index(inv):
    """Distinctive Overture place names (>= 2 words, >= 9 chars) of photo targets -> units. Labels only."""
    idx = defaultdict(set)
    for u in inv:
        if not u.get("photo_target"):
            continue
        for p in u.get("place_names", []):
            n = norm(p.split(" [")[0]).strip()
            n = re.sub(r"\s+", " ", re.sub(r"\b(inc|llc|of fredericksburg|fredericksburg va|the)\b", " ", n)).strip()
            if len(n) >= 9 and len(n.split()) >= 2 and not GENERIC.match(n):
                idx[n].add(u["id"])
    return {k: v for k, v in idx.items() if len(v) <= 2}


def place_units(t, pidx):
    t = re.sub(r"\s+", " ", t)
    return {k: v for k, v in pidx.items() if f" {k} " in f" {t} "}


NUM_RE = re.compile(r"(?:^|\D)(\d{1,5}) ([a-z]+(?: [a-z]+){0,3})")


def text_units(t, aidx):
    """address keys ('<number> <street words>') present in normalised text -> {key: units}."""
    out = {}
    for m in NUM_RE.finditer(t):
        words = m.group(2).split()
        for n in range(1, len(words) + 1):
            key = f"{m.group(1)} {' '.join(words[:n])}"
            if key in aidx:
                out[key] = aidx[key]
    return out


def visible(cam, heading, polys, owners, tree, by, sfront):
    rng = RANGE if heading is not None else RANGE_NOHEAD
    if heading is not None:
        angs = np.arange(heading - FOV / 2, heading + FOV / 2 + 0.01, STEP)
    else:
        angs = np.arange(0, 360, STEP * 2)
    near = tree.query(Point(cam).buffer(rng))
    if len(near) == 0:
        return {}
    cp = Point(cam)
    near = np.array([k for k in near if not polys[k].contains(cp)])
    hits = defaultdict(lambda: dict(rays=0, dist=[], facing=[]))
    if len(near) == 0:
        return hits
    rads = np.radians(angs)
    rays = shapely.linestrings(np.stack([np.stack([np.full(len(rads), cam[0]), np.full(len(rads), cam[1])], 1),
                                         np.stack([cam[0] + rng * np.sin(rads), cam[1] + rng * np.cos(rads)], 1)], 1))
    bnd = shapely.boundary(np.array([polys[k] for k in near], dtype=object))
    X = shapely.intersection(rays[:, None], bnd[None, :])          # (rays, polys)
    Dm = np.where(shapely.is_empty(X), np.inf, shapely.distance(cp, X))
    for ri, ang in enumerate(angs):
        j = int(np.argmin(Dm[ri]))
        d = float(Dm[ri, j])
        if not np.isfinite(d):
            continue
        k = int(near[j])
        r = math.radians(ang)
        p = Point(cam[0] + d * math.sin(r), cam[1] + d * math.cos(r))
        uid = target_of(by, owners[k])
        for sid, sg in sfront.get(uid, []):
            if sg.contains(p):
                uid = sid
                break
        h = hits[uid]
        h["rays"] += 1
        h["dist"].append(d)
        # wall normal at hit: compare to the ray (camera sees an outward face pointing back at it)
        h["facing"].append(ang)
    return hits


def candidates_for(cam, heading, text, objpt, polys, owners, tree, by, sfront, aidx, pidx=None):
    out = {}
    hits = visible(cam, heading, polys, owners, tree, by, sfront)
    for uid, h in hits.items():
        if h["rays"] < MIN_RAYS:
            continue
        u = by[uid]
        fr = u.get("frontage") or {}
        mean_ray = math.degrees(math.atan2(np.mean([math.sin(math.radians(a)) for a in h["facing"]]),
                                           np.mean([math.cos(math.radians(a)) for a in h["facing"]]))) % 360
        # principal facade faces fr.facing_deg (unit -> street); camera looks at it when ray ~ opposite
        ff = None
        if fr.get("facing_deg") is not None:
            diff = abs(((mean_ray + 180) - fr["facing_deg"] + 180) % 360 - 180)
            ff = bool(diff <= 60)
        out[uid] = dict(unit=uid, rays=h["rays"], dist_m=round(float(np.min(h["dist"])), 1), facade_facing=ff,
                        evidence=["line_of_sight" + ("" if heading is not None else "_no_heading")])
    if objpt is not None:
        for k in tree.query(Point(objpt).buffer(6)):
            uid = target_of(by, owners[k])
            for sid, sg in sfront.get(uid, []):
                if sg.buffer(3).contains(Point(objpt)):
                    uid = sid
            o = out.setdefault(uid, dict(unit=uid, rays=0, dist_m=round(polys[k].distance(Point(cam)), 1), facade_facing=None, evidence=[]))
            o["evidence"].append("object_location")
    t = norm(text)
    for key, uids in text_units(t, aidx).items():
        if True:
            for uid in uids:
                d = math.hypot(by[uid]["centroid"][0] - cam[0], by[uid]["centroid"][1] - cam[1])
                if d > 250:
                    continue   # same address text elsewhere / mislocated photo
                o = out.setdefault(uid, dict(unit=uid, rays=0, dist_m=round(d, 1), facade_facing=None, evidence=[]))
                o["evidence"].append(f"address_text:{key}")
    for key, uids in place_units(t, pidx or {}).items():
        for uid in uids:
            d = math.hypot(by[uid]["centroid"][0] - cam[0], by[uid]["centroid"][1] - cam[1])
            if d > 1500:
                continue   # geotags can be off by ~1 km (seen in this set); farther = different place
            o = out.setdefault(uid, dict(unit=uid, rays=0, dist_m=round(d, 1), facade_facing=None, evidence=[]))
            o["evidence"].append(f"place_text:{key}")
    for o in out.values():
        u = by[o["unit"]]
        s = o["rays"] * (1.5 if o["facade_facing"] else 1.0) + (25 if "object_location" in o["evidence"] else 0) \
            + (40 if any(e.startswith("address_text") for e in o["evidence"]) else 0) \
            + (35 if any(e.startswith("place_text") for e in o["evidence"]) else 0) - min(o["dist_m"], 150) * 0.1
        o["score"] = round(s, 1)
        o["photo_target"] = bool(u.get("photo_target"))
        o["zone"] = u["zone"]
    return sorted(out.values(), key=lambda o: -o["score"])


def in_world():
    reg = rc.world_regions()
    return shapely.union_all([reg["playable_draft"], reg["scenery_near"], reg["scenery_far"]]).buffer(50)


def select_commons():
    D = rc.REFS / "commons"
    md = rc.read_json(D / "meta.json", {})
    inv, by, polys, owners, sfront = load_units()
    tree = STRtree(polys)
    aidx = address_index(inv)
    pidx = place_index(inv)
    world = in_world()
    shapely.prepare(world)
    sel, stats = [], defaultdict(int)
    # botanical documentation series: an author whose files are mostly plant records (habit/needles/buds/Latin names)
    plant = re.compile(r"\b(habit|needles|cones|buds?|fruit|seeds?|tree \d+|magnolia|viburnum|redbud|cercis|pine|aster|spruce|"
                       r"birch|oregano|yarrow|leucoth\w*|stewartia|styrax|snowbell|horsechestnut|baldcypress|fringetree|myrtle|"
                       r"katsura|sourwood|oak|maple|holly|azalea|camellia|hydrangea)\b", re.I)
    per_art = defaultdict(lambda: [0, 0])
    for title, m in md.items():
        per_art[m.get("artist")][0] += 1
        per_art[m.get("artist")][1] += bool(plant.search(title) or EXCLUDE_TITLE.search(title))
    botanic = {a for a, (n, k) in per_art.items() if a and n >= 20 and k >= 0.6 * n}
    for title, m in sorted(md.items()):
        if m.get("artist") in botanic:
            stats["excluded_botanical_series"] += 1
            continue
        if EXCLUDE_TITLE.search(title) or not (m.get("mime") or "").startswith("image/"):
            stats["excluded_type"] += 1
            continue
        cats = " ".join(m.get("categories") or [])
        if EXCLUDE_CAT.search(cats) and not re.search(r"(houses|buildings|streets|churches|historic district|storefront|"
                                                      r"commercial buildings|street views)", cats, re.I):
            stats["excluded_category"] += 1
            continue
        if not m.get("camera") and not m.get("object"):
            # non-geotagged (category crawl): address text only, must name Fredericksburg somewhere
            text = f"{title} {m.get('description', '')}"
            if "fredericksburg" not in (text + cats).lower():
                stats["no_coords"] += 1
                continue
            t = norm(text)
            hits = sorted({uid for uids in text_units(t, aidx).values() for uid in uids} |
                          {uid for uids in place_units(t, pidx).values() for uid in uids})
            if not hits or len(hits) > 3:
                stats["no_coords"] += 1
                continue
            u0 = by[hits[0]]
            pos = (u0.get("frontage") or {}).get("street_xy") or u0["centroid"]
            cands = [dict(unit=h, rays=0, dist_m=0.0, facade_facing=None, evidence=["address_text_only_no_coords"], score=40.0,
                          photo_target=True, zone=by[h]["zone"]) for h in hits]
            stats["selected_text_only"] += 1
            sel.append(dict(photo_id=f"C{m['pageid']}", source="wikimedia_commons", title=title, camera_local=[round(pos[0], 2), round(pos[1], 2)],
                            camera_is_object_location=True, position_from_address=True, heading=None, date=m.get("date"),
                            candidates=cands, best_score=40.0))
            continue
        lat, lon = m["camera"] or m["object"]
        cam = rc.to_local(lon, lat)
        if not world.contains(Point(cam)):
            stats["outside_world"] += 1
            continue
        objpt = rc.to_local(m["object"][1], m["object"][0]) if m.get("object") else None
        heading = m.get("heading") if m.get("camera") else None
        text = f"{title} {m.get('description', '')}"
        cands = candidates_for(cam, heading, text, objpt, polys, owners, tree, by, sfront, aidx, pidx)
        tc = [c for c in cands if c["photo_target"]]
        if not tc:
            stats["no_target_candidate"] += 1
            continue
        stats["selected"] += 1
        sel.append(dict(photo_id=f"C{m['pageid']}", source="wikimedia_commons", title=title, camera_local=[round(cam[0], 2), round(cam[1], 2)],
                        camera_is_object_location=m.get("camera") is None, heading=heading, date=m.get("date"),
                        candidates=cands[:12], best_score=tc[0]["score"]))
    sel.sort(key=lambda s: -s["best_score"])
    rc.write_json(D / "selection.json", dict(generated=rc.now(), params=dict(range=RANGE, range_no_heading=RANGE_NOHEAD, fov=FOV,
                                                                             step=STEP, min_rays=MIN_RAYS), stats=dict(stats), selected=sel), indent=None)
    covered = {c["unit"] for s in sel for c in s["candidates"] if c["photo_target"]}
    print(dict(stats), "candidate target units", len(covered))


if __name__ == "__main__":
    select_commons()
