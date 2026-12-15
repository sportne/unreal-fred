"""Bridge evidence from the 2022 3DEP LiDAR samples (class 17 = bridge deck).

far/near abutment: walk along the centreline from the water edge; the deck ends where class-17 returns stop
(first gap of >= 2 empty 5 m bins). deck width: contiguous cluster of class-17 perpendicular offsets around the
centreline (P2-P98). All values are measurements from sparse EPT samples, not design drawings.
"""
from functools import lru_cache

import common  # noqa: F401
import shapely as sh

from common import SAMPLES, np

BIN = 5.0


@lru_cache(maxsize=1)
def c17():
    parts = []
    for p in sorted(SAMPLES.glob("ept_d*.npy")):
        a = np.load(p)
        parts.append(a[a[:, 3] == 17][:, :3])
    a = np.vstack(parts) if parts else np.zeros((0, 3))
    a = np.unique(np.round(a, 2), axis=0)
    return a


def near_line(line, half, pts=None):
    a = c17() if pts is None else pts
    x0, y0, x1, y1 = line.buffer(half).bounds
    a = a[(a[:, 0] > x0) & (a[:, 0] < x1) & (a[:, 1] > y0) & (a[:, 1] < y1)]
    if not len(a):
        return a, np.zeros(0), np.zeros(0)
    g = sh.points(a[:, 0], a[:, 1])
    d = sh.distance(line, g)
    k = d <= half
    a, g = a[k], g[k]
    s = sh.line_locate_point(line, g)
    # signed offset: left of travel direction positive
    p0 = sh.get_coordinates(sh.line_interpolate_point(line, np.maximum(s - 0.5, 0)))
    p1 = sh.get_coordinates(sh.line_interpolate_point(line, np.minimum(s + 0.5, line.length)))
    pc = sh.get_coordinates(sh.line_interpolate_point(line, s))
    t = p1 - p0
    p0 = pc
    n = np.column_stack([-t[:, 1], t[:, 0]]) / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9) if len(s) else t
    off = np.einsum("ij,ij->i", a[:, :2] - p0, n) if len(s) else np.zeros(0)
    return a, s, off


def abutment(line, s_water, direction, half=6.0, max_run=400.0):
    """Distance along `line` where the deck ends, starting at s_water (water edge) going in `direction` (+1/-1)."""
    a, s, _ = near_line(line, half)
    if not len(a):
        return dict(s=float(s_water), extension_m=0.0, evidence="no class-17 returns near the centreline", returns=0)
    import dem
    rel = (s - s_water) * direction
    end, gap, k, used, low, why = 0.0, 0, 0, 0, 0, "class-17 returns stop (2 empty 5 m bins)"
    lim = (line.length - s_water) if direction > 0 else s_water
    while k * BIN < min(max_run, lim):
        m = (rel >= k * BIN) & (rel < (k + 1) * BIN)
        if m.sum() >= 2:
            # deck height above bare earth at the bin centre: the abutment is where the deck meets the ground
            c = line.interpolate(s_water + direction * (k + 0.5) * BIN)
            above = float(np.median(a[m, 2]) - dem.best(np.array([[c.x, c.y]]))[0])
            if above < 1.0:
                low += 1
                if low >= 2:
                    end = max(0.0, end - BIN) if low == 2 else end
                    why = "deck meets bare-earth ground (< 1 m above DEM for 2 consecutive 5 m bins)"
                    break
            else:
                low = 0
            end = (k + 1) * BIN
            gap = 0
            used += int(m.sum())
        else:
            gap += 1
            if gap >= 2:
                break
        k += 1
    end = min(end, lim)
    return dict(s=float(s_water + direction * end), extension_m=round(float(end), 1), returns=used,
                evidence=f"deck continues {end:.0f} m beyond the water edge; end: {why}")


def deck_sides(line, others=(), half=15.0, sel=None):
    """Left/right deck extent (m) from class-17 offsets; points closer to another bridge centreline
    (twin carriageway) are assigned to it. Returns None if < 200 returns."""
    a, s, off = near_line(line, half)
    if not len(a):
        return None
    k = np.ones(len(a), bool)
    if sel is not None:
        k &= sh.contains_xy(sel, a[:, 0], a[:, 1])
    g = sh.points(a[:, 0], a[:, 1])
    d_own = sh.distance(line, g)
    for o in others:
        if o.distance(line) < 2 * half:
            k &= d_own <= sh.distance(o, g)
    off = np.sort(off[k])
    if len(off) < 200:
        return None
    br = np.where(np.diff(off) > 2.5)[0]
    lo_i, hi_i = 0, len(off) - 1
    for b in br:
        if off[b + 1] <= 0:
            lo_i = b + 1
        elif off[b] >= 0:
            hi_i = min(hi_i, b)
    c = off[lo_i:hi_i + 1]
    if len(c) < 200 or c.max() <= 0 or c.min() >= 0:
        return None
    return dict(left_m=round(float(np.percentile(c, 98)), 2), right_m=round(float(-np.percentile(c, 2)), 2), returns=int(len(c)))


# ---------------------------------------------------------------- grade separations (stream B2, 14 Dec 2026)
ROAD_FAR = ("S1100", "S1100HOV", "S1200PRI", "S1200LOC", "S1630")


def linear_features(play, near, far, world=None):
    """Road and rail centrelines the greybox generates, with their greybox object IDs and zones (same selection
    rules as greybox.py: roads by midpoint zone, far zone only for the major classes; rail clipped to the world)."""
    import layers
    world = world if world is not None else sh.union_all([play, near, far])
    out = []
    for r in sorted(layers.roads(), key=lambda r: r["id"]):
        g = r["geom"]
        mid = g.interpolate(0.5, normalized=True)
        zone = "play" if play.contains(mid) else "near" if near.contains(mid) else "far" if far.contains(mid) else None
        if zone is None and r["mtfcc"] in ("S1100", "S1100HOV", "S1200PRI") and g.intersects(far):
            zone = "far"
        if zone is None or (zone == "far" and r["mtfcc"] not in ROAD_FAR):
            continue
        out.append(dict(kind="road", oid=f"VGIN_RCL:{r['id']}", name=r["name"] or r["mtfcc"], mtfcc=r["mtfcc"], geom=g, zone=zone))
    for r in sorted(layers.rail(), key=lambda r: r["id"]):
        g = r["geom"].intersection(world)
        parts = [p for p in sh.get_parts(g) if p.geom_type == "LineString" and p.length >= 5]
        for k, part in enumerate(parts):
            mid = part.interpolate(0.5, normalized=True)
            zone = "play" if play.contains(mid) else "near" if near.contains(mid) else "far"
            out.append(dict(kind="rail", oid=f"NTAD_NARN:{r['id']}" + (f":{k}" if len(parts) > 1 else ""),
                            name=f"{r['props'].get('RROWNER1')} rail", mtfcc="RAIL", geom=part, zone=zone))
    return out


def _line_evidence(line, p, window=60.0):
    """Class-17 run through p along `line` and the bare-earth DEM dip at p (both measured, sparse EPT / 3DEP)."""
    import dem
    sp = line.project(p)
    a, s, _ = near_line(line, 3.5)
    rel = s - sp if len(s) else s
    k = np.abs(rel) <= 80 if len(s) else np.zeros(0, bool)
    a, rel = a[k], rel[k]
    bins = set((np.floor(rel / BIN)).astype(int)) if len(rel) else set()
    run = []
    if bins & {-2, -1, 0, 1}:
        lo = hi = min(bins & {-1, 0}) if bins & {-1, 0} else min(bins & {-2, 1})
        while lo - 1 in bins or lo - 2 in bins:
            lo -= 1 if lo - 1 in bins else 2
        while hi + 1 in bins or hi + 2 in bins:
            hi += 1 if hi + 1 in bins else 2
        run = [lo, hi]
    ev = dict(c17_near=int((np.abs(rel) < 10).sum()), c17_run_m=(run[1] - run[0] + 1) * BIN if run else 0.0)
    if run:
        ends = []
        for b in (run[0], run[1]):
            m = (rel >= b * BIN) & (rel < (b + 1) * BIN)
            q = line.interpolate(float(np.clip(sp + (b + 0.5) * BIN, 0, line.length)))
            ends.append(float(np.median(a[m, 2]) - dem.best(np.array([[q.x, q.y]]))[0]))
        ev["run_end_above_dem_m"] = round(max(ends), 2)
        ev["run_s"] = [round(sp + run[0] * BIN, 1), round(sp + (run[1] + 1) * BIN, 1)]
    ss = np.arange(max(0.0, sp - window), min(line.length, sp + window) + 0.01, 2.0)
    xy = np.array([line.interpolate(v).coords[0] for v in ss])
    z = dem.best(xy)
    zp = float(dem.best(np.array([[p.x, p.y]]))[0])
    left, right = z[ss <= sp - 8], z[ss >= sp + 8]
    ev["dem_dip_m"] = round(float(min(left.max(), right.max()) - zp), 2) if len(left) and len(right) else None
    return ev


def grade_crossings(play, near, far, river):
    """Interior crossings of generated road/rail centrelines (not shared nodes) with measured evidence of which
    line is on top. decision: over_a / over_b (class-17 deck and/or DEM dip), at_grade (no deck, no dip), or
    UNRESOLVED (conflicting or missing evidence). Bridges over the river are handled by deck_profile and skipped."""
    import dem
    import layers
    feats = linear_features(play, near, far)
    nbi = layers.bridges()
    tree = sh.STRtree([f["geom"] for f in feats])
    recs = []
    for i, fa in enumerate(feats):
        for j in tree.query(fa["geom"], predicate="intersects"):
            if j <= i:
                continue
            fb = feats[j]
            if fa["kind"] == fb["kind"] == "rail":
                continue
            inter = fa["geom"].intersection(fb["geom"])
            for p in sh.get_parts(inter):
                if p.geom_type != "Point":
                    continue
                ends = [sh.Point(c) for f in (fa, fb) for c in (f["geom"].coords[0], f["geom"].coords[-1])]
                if min(e.distance(p) for e in ends) < 1.5 or river.buffer(10).contains(p):
                    continue
                ea, eb = _line_evidence(fa["geom"], p), _line_evidence(fb["geom"], p)
                zp = float(dem.best(np.array([[p.x, p.y]]))[0])
                c17 = c17_at(p, 6.0)
                deck_above = round(float(np.median(c17[:, 2]) - zp), 2) if len(c17) >= 3 else None
                dec, why = _decide(ea, eb, deck_above)
                near_nbi = sorted(((b["geom"].distance(p), b) for b in nbi if b["geom"].distance(p) < 60), key=lambda t: t[0])
                zone = fa["zone"] if fa["zone"] == fb["zone"] else min((fa["zone"], fb["zone"]), key=["play", "near", "far"].index)
                recs.append(dict(xy=[round(p.x, 1), round(p.y, 1)], zone=zone, decision=dec, why=why,
                                 over=(fa if dec == "over_a" else fb)["oid"] if dec in ("over_a", "over_b") else None,
                                 under=(fb if dec == "over_a" else fa)["oid"] if dec in ("over_a", "over_b") else None,
                                 dem_z=round(zp, 2), deck_above_dem_m=deck_above, c17_within_6m=int(len(c17)),
                                 a=dict(oid=fa["oid"], name=fa["name"], kind=fa["kind"], mtfcc=fa["mtfcc"], **ea),
                                 b=dict(oid=fb["oid"], name=fb["name"], kind=fb["kind"], mtfcc=fb["mtfcc"], **eb),
                                 nbi=[f"{b['id']}: {b['facility']} over {b['feature']} ({b['year']}, {d:.0f} m)" for d, b in near_nbi[:2]]))
    return recs


RAIL_RULE = dict(step_m=5.0, search_m=12.0, flat_window_m=4.0, flat_tol_m=0.3, median_window_m=80.0, mean_window_m=30.0,
                 rule="track bed = nearest flat 4 m strip (< 0.3 m relief) in a +/-12 m DEM cross-section every 5 m "
                      "(NTAD centrelines are offset from the embankment crest / cut floor); 80 m rolling median then 30 m "
                      "rolling mean along the line so short gaps (street underpasses, removed bridges) are bridged. ESTIMATE")


def rail_profile(line):
    """Smoothed track-bed profile (s, z_track, z_centreline_dem, lateral offset of the bed) along a rail line."""
    import dem
    R = RAIL_RULE
    L = line.length
    ss = np.append(np.arange(0.0, L, R["step_m"]), L)
    offs = np.arange(-R["search_m"], R["search_m"] + 0.01, 1.0)
    pc = np.array([line.interpolate(s).coords[0] for s in ss])
    p0 = np.array([line.interpolate(max(0.0, s - 2)).coords[0] for s in ss])
    p1 = np.array([line.interpolate(min(L, s + 2)).coords[0] for s in ss])
    t = p1 - p0
    n = np.column_stack([-t[:, 1], t[:, 0]]) / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9)
    xy = pc[:, None, :] + offs[None, :, None] * n[:, None, :]
    Z = dem.best(xy.reshape(-1, 2)).reshape(len(ss), len(offs))
    zc = Z[:, len(offs) // 2]
    w = int(R["flat_window_m"]) + 1
    bed, off = zc.copy(), np.zeros(len(ss))
    order = np.argsort(np.abs(offs[: len(offs) - w + 1] + (w - 1) / 2), kind="stable")
    for k in range(len(ss)):
        for c in order:
            seg = Z[k, c:c + w]
            if np.isfinite(seg).all() and seg.max() - seg.min() < R["flat_tol_m"]:
                bed[k], off[k] = float(seg.mean()), float(offs[c] + (w - 1) / 2)
                break
    hm = max(1, int(R["median_window_m"] / R["step_m"] / 2))
    med = np.array([np.median(bed[max(0, k - hm):k + hm + 1]) for k in range(len(bed))])
    ha = max(1, int(R["mean_window_m"] / R["step_m"] / 2))
    sm = np.array([med[max(0, k - ha):k + ha + 1].mean() for k in range(len(med))])
    return ss, sm, zc, off


GRADE_RULE = dict(
    assign_m=4.5, bin_m=5.0, max_gap_bins=2, min_bins=3, min_above_m=2.0, land_m=2.0, land_look_m=15.0, offset_m=0.05,
    rule="Grade-separated decks (stream B2): 3DEP 2022 class-17 returns are assigned to the nearest generated road/rail "
         "centreline within 4.5 m; 5 m bins form runs (gaps <= 10 m). A run is this line's own deck when its median "
         "stands >= 2 m above bare earth and at least one end lands on this line's own ground (deck within 2 m of the "
         "highest DEM in the next 15 m). Short high runs seen by a line passing UNDER a deck never land and are ignored. "
         "Where no class-17 returns exist, a crossing whose upper line dips > 2.5 m in the bare-earth DEM (and the other "
         "< 1 m) is bridged rim to rim (ESTIMATE).")


def _chains(feats):
    """Merge generated segments into continuous chains: roads by (name, kind), rail as one network."""
    groups = {}
    for i, f in enumerate(feats):
        groups.setdefault((f["kind"], f["name"] if f["kind"] == "road" else "rail"), []).append(i)
    chains = []   # (line, [feature indices])
    for key, idx in sorted(groups.items()):
        merged = sh.line_merge(sh.union_all([feats[i]["geom"] for i in idx]))
        parts = [p for p in sh.get_parts(merged) if p.geom_type == "LineString"]
        for p in parts:
            members = [i for i in idx if p.buffer(0.05).contains(feats[i]["geom"].interpolate(0.5, normalized=True))]
            chains.append((p, members, key))
    return chains


def grade_profiles(play, near, far, river, skip_ids=()):
    """Per generated segment: deck profile over grade separations (see GRADE_RULE). Returns
    ({oid: dict(ss, zz, runs, src)}, crossings, stats). Segments in skip_ids (river decks/approaches) still get
    profiles for their parts outside the river run; the caller combines them."""
    import dem
    R = GRADE_RULE
    feats = linear_features(play, near, far)
    chains = _chains(feats)
    lines = [c[0] for c in chains]
    tree = sh.STRtree(lines)
    a = c17()
    pts = sh.points(a[:, 0], a[:, 1])
    ip, il = tree.query_nearest(pts, max_distance=R["assign_m"], all_matches=False)
    owner = np.full(len(a), -1)
    owner[ip] = il
    wet = river.buffer(10)
    sh.prepare(wet)
    stats = dict(chains=len(chains), c17_assigned=int((owner >= 0).sum()), runs_found=0, runs_own=0,
                 runs_rejected_no_landing=0, runs_low=0, dip_bridges=0)
    chain_prof = {}   # chain index -> list of (s0, s1, ss, zz, src)
    for ci, (line, members, key) in enumerate(chains):
        k = owner == ci
        if not k.any():
            continue
        s = sh.line_locate_point(line, pts[k])
        z = a[k, 2]
        bins = np.floor(s / R["bin_m"]).astype(int)
        occ = {}
        for b in np.unique(bins):
            m = bins == b
            if m.sum() >= 2:
                occ[int(b)] = float(np.median(z[m]))
        if not occ:
            continue
        keys = sorted(occ)
        runs, cur = [], [keys[0]]
        for b in keys[1:]:
            if b - cur[-1] <= R["max_gap_bins"] + 1:
                cur.append(b)
            else:
                runs.append(cur); cur = [b]
        runs.append(cur)
        for run in runs:
            if len(run) < R["min_bins"]:
                continue
            stats["runs_found"] += 1
            bs = np.array([(b + 0.5) * R["bin_m"] for b in run])
            zs = np.array([occ[b] for b in run])
            xy = np.array([line.interpolate(v).coords[0] for v in bs])
            if sh.contains_xy(wet, xy[:, 0], xy[:, 1]).any():
                bs, zs, xy = bs[~sh.contains_xy(wet, xy[:, 0], xy[:, 1])], zs[~sh.contains_xy(wet, xy[:, 0], xy[:, 1])], xy[~sh.contains_xy(wet, xy[:, 0], xy[:, 1])]
                if len(bs) < R["min_bins"]:
                    continue
            g = dem.best(xy)
            if np.nanmax(zs - g) < R["min_above_m"]:
                stats["runs_low"] += 1
                continue
            lands = []
            for end, d in ((bs[0], -1), (bs[-1], 1)):
                look = np.arange(R["bin_m"] / 2, R["land_look_m"] + 0.01, 2.5)
                sl = np.clip(end + d * look, 0, line.length)
                gz = dem.best(np.array([line.interpolate(v).coords[0] for v in sl]))
                ze = zs[0] if d < 0 else zs[-1]
                lands.append(bool(np.isfinite(gz).any() and abs(ze - np.nanmax(gz)) < R["land_m"]))
            if not any(lands):
                stats["runs_rejected_no_landing"] += 1
                continue
            stats["runs_own"] += 1
            # light smoothing of the bin medians (3-bin median) and ground ties just beyond each end
            zsm = np.array([np.median(zs[max(0, i - 1):i + 2]) for i in range(len(zs))])
            chain_prof.setdefault(ci, []).append((float(bs[0]), float(bs[-1]), bs, zsm + R["offset_m"],
                                                  f"3DEP class-17 grade-separation deck ({len(bs)} x 5 m bins)"))
    # crossings: evidence and decision per interior crossing (report) + DEM-dip bridges where no LiDAR deck exists
    crossings = []
    for ci, (la, ma, ka) in enumerate(chains):
        for cj in tree.query(la, predicate="intersects"):
            if cj <= ci:
                continue
            lb, mb, kb = chains[cj]
            if ka[0] == kb[0] == "rail":
                continue
            for p in sh.get_parts(la.intersection(lb)):
                if p.geom_type != "Point" or wet.contains(p):
                    continue
                ends = [sh.Point(c) for ln in (la, lb) for c in (ln.coords[0], ln.coords[-1])]
                if min(e.distance(p) for e in ends) < 1.5:
                    continue
                # a node shared by segments of both chains is an ordinary junction, not a grade separation
                na = min(sh.Point(c).distance(p) for i in ma for c in (feats[i]["geom"].coords[0], feats[i]["geom"].coords[-1]))
                nb = min(sh.Point(c).distance(p) for i in mb for c in (feats[i]["geom"].coords[0], feats[i]["geom"].coords[-1]))
                if na < 1.5 and nb < 1.5:
                    continue
                sa, sb = la.project(p), lb.project(p)
                on_a = any(r0 - 5 <= sa <= r1 + 5 for r0, r1, *_ in chain_prof.get(ci, []))
                on_b = any(r0 - 5 <= sb <= r1 + 5 for r0, r1, *_ in chain_prof.get(cj, []))
                da, db = _dip(la, sa), _dip(lb, sb)
                zp = float(dem.best(np.array([[p.x, p.y]]))[0])
                c = c17_at(p, 6.0)
                above = round(float(np.median(c[:, 2]) - zp), 2) if len(c) >= 3 else None
                if on_a != on_b:
                    dec, why = ("over_a" if on_a else "over_b"), "class-17 deck run of the upper line lands on its own ground"
                    if (on_a and db is not None and db > 2.5) or (on_b and da is not None and da > 2.5):
                        why += "; CONFLICT: lower line also dips"
                elif on_a and on_b:
                    dec, why = "UNRESOLVED", "both lines carry landing deck runs (stacked or parallel structures)"
                elif da is not None and db is not None and da > 2.5 and db < 1.0:
                    dec, why = "over_a", "DEM dip only (no class-17 deck): ESTIMATE"
                elif da is not None and db is not None and db > 2.5 and da < 1.0:
                    dec, why = "over_b", "DEM dip only (no class-17 deck): ESTIMATE"
                elif (above is None or above < 1.0) and (da is None or da < 1.0) and (db is None or db < 1.0):
                    dec, why = "at_grade", "no deck returns and no DEM dip"
                else:
                    dec, why = "UNRESOLVED", f"deck above={above}, dips {da}/{db}"
                if dec in ("over_a", "over_b") and "DEM dip only" in why:
                    up_i, up_l, sp = (ci, la, sa) if dec == "over_a" else (cj, lb, sb)
                    br = _dip_bridge(up_l, sp)
                    if br:
                        chain_prof.setdefault(up_i, []).append(br)
                        stats["dip_bridges"] += 1
                fa_, fb_ = [feats[i] for i in ma], [feats[i] for i in mb]
                seg_a = min(fa_, key=lambda f: f["geom"].distance(p)); seg_b = min(fb_, key=lambda f: f["geom"].distance(p))
                zone = min((seg_a["zone"], seg_b["zone"]), key=["play", "near", "far"].index)
                crossings.append(dict(xy=[round(p.x, 1), round(p.y, 1)], zone=zone, decision=dec, why=why,
                                      upper=(seg_a if dec == "over_a" else seg_b)["oid"] if dec.startswith("over") else None,
                                      lower=(seg_b if dec == "over_a" else seg_a)["oid"] if dec.startswith("over") else None,
                                      a=dict(oid=seg_a["oid"], name=seg_a["name"], kind=seg_a["kind"], deck_run=on_a, dem_dip_m=da),
                                      b=dict(oid=seg_b["oid"], name=seg_b["name"], kind=seg_b["kind"], deck_run=on_b, dem_dip_m=db),
                                      dem_z=round(zp, 2), class17_above_dem_m=above))
    # map chain profiles onto segments
    out = {}
    for ci, profs in chain_prof.items():
        line, members, key = chains[ci]
        for fi in members:
            f = feats[fi]
            g = f["geom"]
            L = g.length
            sg = np.append(np.arange(0.0, L, 2.5), L)
            sc_ = sh.line_locate_point(line, sh.points(np.array([g.interpolate(v).coords[0] for v in sg])))
            segp = []
            for r0, r1, bs, zz, src in profs:
                inr = (sc_ >= r0 - 2.5) & (sc_ <= r1 + 2.5)
                if inr.sum() < 2:
                    continue
                segp.append(dict(ss=sg[inr], zz=np.interp(sc_[inr], bs, zz), src=src))
            if segp:
                out[f["oid"]] = segp
    stats["segments_with_decks"] = len(out)
    return out, crossings, stats


def _dip(line, sp, window=60.0):
    import dem
    ss = np.arange(max(0.0, sp - window), min(line.length, sp + window) + 0.01, 2.0)
    if len(ss) < 5:
        return None
    z = dem.best(np.array([line.interpolate(v).coords[0] for v in ss]))
    zp = float(dem.best(np.array([line.interpolate(sp).coords[0]]))[0])
    left, right = z[ss <= sp - 8], z[ss >= sp + 8]
    return round(float(min(left.max(), right.max()) - zp), 2) if len(left) and len(right) else None


def _dip_bridge(line, sp, window=50.0):
    """Rim-to-rim chord across a bare-earth dip (structure removed from the DEM): ESTIMATE."""
    import dem
    ss = np.arange(max(0.0, sp - window), min(line.length, sp + window) + 0.01, 2.5)
    z = dem.best(np.array([line.interpolate(v).coords[0] for v in ss]))
    L, Rr = ss <= sp - 5, ss >= sp + 5
    if not L.any() or not Rr.any():
        return None
    il = np.where(L)[0][np.argmax(z[L])]; ir = np.where(Rr)[0][np.argmax(z[Rr])]
    bs = ss[il:ir + 1]
    zz = np.maximum(np.interp(bs, [ss[il], ss[ir]], [z[il], z[ir]]), z[il:ir + 1])
    return (float(bs[0]), float(bs[-1]), bs, zz + GRADE_RULE["offset_m"], "rim-to-rim chord over a bare-earth DEM dip (ESTIMATE, no LiDAR deck)")


@lru_cache(maxsize=1)
def nbi_structures():
    """NBI records with span counts (items 45/46), max span (48) and structure length (49), local frame."""
    import layers
    from common import RAW, read_json
    spans = {}
    for f in sorted((RAW / "nbi").glob("page_*.geojson")):
        for ft in read_json(f)["features"]:
            p = ft["properties"]
            sid = str(p.get("STRUCTURE_NUMBER_008") or p.get("OBJECTID")).strip()
            spans[sid] = dict(main=int(p.get("MAIN_UNIT_SPANS_045") or 0), appr=int(p.get("APPR_SPANS_046") or 0),
                              max_span_m=float(p.get("MAX_SPAN_LEN_MT_048") or 0), length_m=float(p.get("STRUCTURE_LEN_MT_049") or 0))
    return [dict(b, **spans.get(b["id"], {})) for b in layers.bridges()]


def c17_at(p, r):
    a = c17()
    k = (np.abs(a[:, 0] - p.x) < r) & (np.abs(a[:, 1] - p.y) < r)
    a = a[k]
    return a[np.hypot(a[:, 0] - p.x, a[:, 1] - p.y) < r]


def _decide(ea, eb, deck_above):
    """Which line is on top. Evidence 1 (LiDAR): a class-17 deck stands > 3 m above the crossing, and along the
    upper line the deck run ends near the ground (< 2.5 m, embankment/abutment) while along the lower line it
    ends high (> 3 m, the deck edge over the lower road). Evidence 2 (bare earth): the upper line's DEM profile
    dips > 2.5 m at the crossing (the structure was removed) while the lower line's does not (< 1 m)."""
    lid = None
    if deck_above is not None and deck_above > 3.0 and ea["c17_run_m"] and eb["c17_run_m"]:
        ga, gb = ea.get("run_end_above_dem_m", 99), eb.get("run_end_above_dem_m", 99)
        if ga < 2.5 and gb > 3.0:
            lid = "over_a"
        elif gb < 2.5 and ga > 3.0:
            lid = "over_b"
    elif deck_above is not None and deck_above > 3.0 and (ea["c17_run_m"] or eb["c17_run_m"]):
        lid = "over_a" if ea["c17_run_m"] > eb["c17_run_m"] else "over_b"
    da, db = ea["dem_dip_m"], eb["dem_dip_m"]
    dip = None
    if da is not None and db is not None:
        if da > 2.5 and db < 1.0:
            dip = "over_a"
        elif db > 2.5 and da < 1.0:
            dip = "over_b"
    if lid and dip:
        return (lid, "class-17 deck + DEM dip agree") if lid == dip else ("UNRESOLVED", f"conflict: LiDAR {lid}, DEM {dip}")
    if lid:
        return lid, "class-17 deck (DEM dip inconclusive)"
    if dip:
        return dip, "DEM dip only (no usable class-17 returns): ESTIMATE"
    if (deck_above is None or deck_above < 1.0) and (da is None or da < 1.0) and (db is None or db < 1.0):
        return "at_grade", "no deck returns and no DEM dip"
    return "UNRESOLVED", f"deck_above={deck_above} dips={da}/{db}"


def deck_width(line, half=15.0, sel=None):
    """Width of the deck cluster around the centreline from class-17 offsets (None if too few returns)."""
    a, s, off = near_line(line, half)
    if sel is not None and len(a):
        k = sh.contains_xy(sel, a[:, 0], a[:, 1])
        off = off[k]
    if len(off) < 50:
        return None
    o = np.sort(off)
    # contiguous cluster containing the centreline (break at gaps > 2.5 m)
    br = np.where(np.diff(o) > 2.5)[0]
    lo_i, hi_i = 0, len(o) - 1
    for b in br:
        if o[b] < 0:
            lo_i = b + 1
        elif o[b + 1] > 0 and hi_i == len(o) - 1:
            hi_i = b
    c = o[lo_i:hi_i + 1]
    if len(c) < 50:
        return None
    lo, hi = np.percentile(c, 2), np.percentile(c, 98)
    return dict(width_m=round(float(hi - lo), 2), centre_offset_m=round(float((hi + lo) / 2), 2), returns=int(len(c)))
