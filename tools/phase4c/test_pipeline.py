"""Phase 4C validation suite. python tools/phase4c/test_pipeline.py [--quick]

Writes Saved/phase4c/tests/report.json. Read-only on all protected sources.
"""
import json
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape
from shapely.ops import nearest_points

from common import BASE, OUT, ROOT, np, read_json, sha256, write_json

TD = OUT / "tests"
RESULTS = []
SUBSET = "+00_-01,-01_-01,+00_+00,-01_+00"


def check(name, ok, detail=""):
    RESULTS.append(dict(test=name, ok=bool(ok), detail=detail))
    print(("PASS " if ok else "FAIL ") + name, detail, flush=True)


def gb(out, *extra):
    r = subprocess.run([sys.executable, str(ROOT / "tools/phase4c/greybox.py"), "--out", str(out), "--only-tiles", SUBSET, *extra],
                       capture_output=True, text=True, timeout=3000)
    assert r.returncode == 0, r.stderr[-2000:]
    return read_json(out / "manifest.json")


def repeat_key():
    """Fingerprint just the inputs consumed by the independent subset processes."""
    import pipeline as p
    deps = {k: p.read_stamp(OUT, k) for k in p.STAGES["greybox"]["deps"]}
    if not all(deps.values()):
        raise RuntimeError("Repeat preparation requires stamped upstream stages")
    for stage, stamp in deps.items():
        if p.outputs_record(OUT, stage) != stamp["outputs"]:
            raise RuntimeError("Upstream output changed: " + stage)
    return dict(greybox=p.fingerprint("greybox", OUT, deps), tests=sha256(__file__),
                environment=p.env_versions(), tiles=SUBSET)


def repeat_hashes():
    return {str(f.relative_to(TD)): sha256(f)
            for f in [TD / "override.json", *sorted(TD.glob("run_[abcd]/**/*.json"))]}


def repeat_builds():
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(gb, (TD / "run_a", TD / "run_b")))
    for p in sorted((TD / "run_a/tiles").glob("T_*.json")):
        target = next((m["objects"][len(m["objects"]) // 2]["id"] for m in json.loads(p.read_bytes())["meshes"]
                       if m["kind"] == "building" and m["objects"]), None)
        if target:
            break
    ov = TD / "override.json"
    ov.write_text(json.dumps({target: {"height": 31.5}}))
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda path: gb(path, "--overrides", str(ov)), (TD / "run_c", TD / "run_d")))
    return dict(target=target, tfile=p.name)


def repeat_results():
    # Optional early execution alongside the world build. Consume evidence once and
    # only for the same frozen source and byte-identical artifacts. Otherwise run now.
    path = TD / "prepared.json"
    if path.exists() and OUT != BASE:
        data = read_json(path)
        path.unlink()
        if data["key"] == repeat_key() and data["files"] == repeat_hashes():
            print("Verified prepared repeat builds", flush=True)
            return data["target"], data["tfile"]
    result = repeat_builds()
    return result["target"], result["tfile"]


def tile_objects(path):
    d = json.loads(path.read_bytes())
    res = {}
    for m in d["meshes"]:
        v = np.asarray(m["vertices"]); f = np.asarray(m["faces"])
        for o in m["objects"]:
            ff = f[o["face_start"]:o["face_start"] + o["face_count"]]
            res[(m["name"], o["id"])] = np.round(v[ff].reshape(-1, 3), 3).tobytes() if len(ff) else b""
    return res


RIVER_BRIDGES = {"Kings Hwy (Chatham Br.)": ("VGIN_RCL", ["353664"]), "CSX rail": ("NTAD_NARN", ["391413", "392097"]),
                 "VA 3 Blue and Gray Pkwy": ("VGIN_RCL", ["354605", "354691"]), "US 1 Cambridge St": ("VGIN_RCL", ["823755"])}


def grid_pts(poly, step):
    x0, y0, x1, y1 = poly.bounds
    X, Y = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
    X, Y = X.ravel(), Y.ravel()
    k = sh.contains_xy(poly, X, Y)
    return X[k], Y[k]


def far_bank_checks(bd, play, ring, exits, rep):
    """Regression checks for the owner's 13 Dec 2026 far-bank rule."""
    import layers
    reach, nhd = bd["river_reach"], bd["river_nhd"]
    inner = bd["inner_face"]
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/scenery_local.geojson")["features"]}
    scen = sh.union_all([sc["scenery_near"], sc["scenery_far"]])
    # 1. representative river positions between the joins
    X, Y = grid_pts(reach, 50.0)
    inside = sh.contains_xy(play, X, Y)
    check("far bank: river reach points (50 m grid) inside playable", len(X) > 50 and inside.all(), f"{inside.sum()}/{len(X)}")
    roads = {str(r["id"]): r["geom"] for r in layers.roads()}
    rails = {str(r["id"]): r["geom"] for r in layers.rail()}
    mids = {}
    for nm, (src, ids) in RIVER_BRIDGES.items():
        g = sh.union_all([(roads if src == "VGIN_RCL" else rails)[i] for i in ids if i in (roads if src == "VGIN_RCL" else rails)])
        wet = g.intersection(nhd)
        mids[nm] = (g, wet.interpolate(0.5, normalized=True) if not wet.is_empty else None)
    okm = {nm: bool(m is not None and play.contains(m)) for nm, (g, m) in mids.items()}
    check("far bank: mid-river point of each river bridge inside playable", all(okm.values()), json.dumps(okm))
    isl = bd["islands"]
    check("far bank: islands inside playable", isl.is_empty or all(play.contains(p.representative_point()) for p in sh.get_parts(isl)),
          f"{rep['islands']} islands, {rep['islands_m2']} m2")
    # 2. opposite land. Landward side = side that is NOT water 5 m from the edge (water = refined reach or NHD).
    #    Walk outward along that normal 15/30/45/60 m and test every sample that is still land on the straight path
    #    (where the river curves around a narrow far-bank tongue the path re-enters water; those are reported, not tested).
    wet = sh.union_all([reach, nhd])
    land_pts, reentry, n = [], [], 0
    for line in sh.get_parts(bd["far_shore_edge"]):
        if line.geom_type != "LineString" or line.length < 30:
            continue
        for s in np.arange(10, line.length - 10, 100.0):
            a = np.array(line.interpolate(s).coords[0])
            # tangent over +/-15 m: the DEM-refined shoreline is stair-stepped at 2 m, so a short chord gives false normals
            t = np.subtract(line.interpolate(min(line.length, s + 15)).coords[0], line.interpolate(max(0.0, s - 15)).coords[0])
            nv = np.array([-t[1], t[0]]) / (np.linalg.norm(t) + 1e-9)
            w_plus = sum(wet.contains(sh.Point(*(a + d * nv))) for d in (4, 8, 12))
            w_minus = sum(wet.contains(sh.Point(*(a - d * nv))) for d in (4, 8, 12))
            if w_plus > w_minus:
                nv = -nv
            n += 1
            for d in (15, 30, 45, 60):
                p = sh.Point(*(a + d * nv))
                if sh.LineString([a + 3 * nv, (p.x, p.y)]).intersects(reach):
                    reentry.append([round(a[0]), round(a[1]), d]); break
                land_pts.append((p, play.contains(p), scen.contains(p) or sc["scenery_near"].distance(p) < 1))
    # samples under a bridge corridor / far-abutment approach (deck walkable to the far abutment, owner D1) are
    # playable by rule: report, don't test
    cors = sh.union_all([bd["corridor_us1"], bd["corridor_va3"], bd["bridge_far_approaches"]])
    deck = [(round(p.x), round(p.y)) for p, c, _ in land_pts if cors.contains(p)]
    land_pts = [t for t in land_pts if not cors.contains(t[0])]
    bad = [(round(p.x), round(p.y)) for p, c, _ in land_pts if c]
    check("far bank: opposite land 15-60 m beyond the far shoreline is outside playable",
          n > 40 and len(land_pts) >= 2.5 * n and len(reentry) <= 0.15 * n and not bad,
          f"{len(land_pts)} land samples from {n} shore stations, inside: {bad[:5]}; under bridge corridors (excluded): {deck}; "
          f"path re-enters water (river curving round a far-bank tongue): {reentry}")
    in_scen = sum(s for _, c, s in land_pts)
    check("far bank: opposite land is scenery (near/far)", in_scen == len(land_pts), f"{in_scen}/{len(land_pts)}")
    # Exact decomposition: playable = inner face + reach + islands + corridors, plus near-bank pockets (land enclosed
    # between the NHD near bank and the DEM-refined water, touching the inner face). Anything else is opposite land.
    extra = play.difference(sh.union_all([inner, reach, isl, cors]).buffer(1.0))
    pockets = [p for p in sh.get_parts(extra) if p.distance(inner) < 15 and p.distance(play.exterior) > 1]
    other = [p for p in sh.get_parts(extra) if p not in pockets and p.area > 1]
    check("far bank: playable = inner face + river reach + islands + corridors/far-abutment approaches (+ near-bank pockets); no opposite land",
          sum(p.area for p in other) < 1, f"near-bank pockets {len(pockets)} / {sum(p.area for p in pockets):.0f} m2; "
          f"unexplained {[(round(p.representative_point().x), round(p.representative_point().y), round(p.area)) for p in other][:5]}")
    # 3. river outside the reach (upstream of US 1, downstream of VA 3) stays outside, apart from corridors
    other = nhd.difference(bd["river_reach_nhd"].buffer(1)).difference(sh.union_all([bd["corridor_us1"], bd["corridor_va3"]]).buffer(30))
    other = other.intersection(play.buffer(1500))
    X, Y = grid_pts(other, 40.0)
    bad = int(sh.contains_xy(play, X, Y).sum())
    check("far bank: river upstream of US 1 / downstream of VA 3 outside playable", len(X) > 20 and bad == 0, f"{bad}/{len(X)} inside")
    # 4. crossing locations: road bridges at the FAR ABUTMENT (owner D1), rail at the far shoreline; none at the near bank
    bk = [e for e in exits if e["kind"] in ("river_bridge", "mainline_bridge", "rail_bridge")]
    near_bank = bd["near_bank"]
    abuts = rep["far_abutments"]
    res = {}
    for nm, (g, m) in mids.items():
        # the bridge's exit: on its centreline, or at a far abutment whose water edge lies on this bridge
        ab_here = [sh.Point(*a["abut_xy"]) for a in abuts if g.distance(sh.Point(*a["water_edge_xy"])) < 30]
        hit = [e for e in bk if g.distance(sh.Point(*e["local_xy"])) < 30 or any(p.distance(sh.Point(*e["local_xy"])) <= 25 for p in ab_here)]
        res[nm] = [dict(id=e["id"], from_inner=round(inner.exterior.distance(sh.Point(*e["local_xy"]))),
                        from_far_water=round(reach.exterior.distance(sh.Point(*e["local_xy"]))),
                        to_abutment=round(min(sh.Point(*e["local_xy"]).distance(sh.Point(*a["abut_xy"])) for a in abuts), 1)) for e in hit]
    ok = all(len(v) == 1 and v[0]["from_inner"] > 40 and (v[0]["to_abutment"] <= 25 if "rail" not in nm else v[0]["from_far_water"] < 40)
             for nm, v in res.items())
    check("crossings: one exit per river bridge; road bridges within 25 m of their far abutment, rail at the far shoreline", ok, json.dumps(res))
    need = {"US 1", "VA 3", "Kings Hwy"}
    have = {a["bridge"] for a in abuts}
    unmatched = [a["bridge"] for a in abuts if not any(sh.Point(*e["local_xy"]).distance(sh.Point(*a["abut_xy"])) <= 25 for e in bk)]
    check("D1: far-abutment records for US 1, VA 3 (both decks) and Chatham, each with an exit <= 25 m away, LiDAR evidence and ground z",
          need <= have and len(abuts) >= 4 and not unmatched and all(a["class17_returns"] > 200 and a.get("ground_z_at_abutment") is not None for a in abuts),
          json.dumps([(a["bridge"], a["abut_xy"], a["extension_beyond_water_m"], a["ground_z_at_abutment"]) for a in abuts]) + f" unmatched {unmatched}")
    # under-deck ground (beyond the far shore beneath elevated approach decks) never hosts an exit other than the bridge's own
    ud = bd.get("under_deck_ground", sh.GeometryCollection())
    bad_ud = [e["id"] for e in exits if e["kind"] not in ("river_bridge", "mainline_bridge", "rail_bridge") and ud.buffer(2).contains(sh.Point(*e["local_xy"]))]
    check("D1: no road/trail exit inside the under-deck ground of a far approach", not ud.is_empty and not bad_ud,
          f"under-deck {ud.area:.0f} m2; bad {bad_ud}; dropped {[(d['name'], d['xy']) for d in rep.get('dropped_exits', []) if 'under' in d['reason']]}")
    # F5 spurious far-shore trail exit: every road/trail exit's inside part reaches land (not only river or a touch)
    ok_paths, rows = True, []
    if any(c3 in "".join(e["source_ids"]) for e in exits for c3 in ("c3710594",)):
        ok_paths = False; rows.append("c3710594 still an exit")
    try:
        import boundary as bmod
        paths = {p["sid"]: p for p in bmod.overture_paths(play.exterior)}
    except Exception as ex:   # noqa: BLE001
        paths = {}; rows.append(f"overture paths unavailable: {ex}")
    road_recs = layers.roads()
    roads_all = {str(r["id"]): r["geom"] for r in road_recs}
    land_in = play.difference(wet)
    for e in exits:
        if e["kind"] not in ("trail", "road_at_grade", "road_under", "ramp"):
            continue
        p = sh.Point(*e["local_xy"]).buffer(60)
        geoms = [roads_all[i] for i in e["source_ids"] if i in roads_all] + [paths[i]["geom"] for i in e["source_ids"] if i in paths]
        # include the same-named VGIN street segments connected to the source (a short stub continues as the street)
        names = {r["name"] for r in road_recs if str(r["id"]) in e["source_ids"] and r["name"]}
        geoms += [r["geom"] for r in road_recs if r["name"] in names and str(r["id"]) not in e["source_ids"]
                  and any(r["geom"].distance(g0) < 1.0 for g0 in geoms)]
        if not geoms:
            rows.append(f"{e['id']}: source geometry not found"); ok_paths = False; continue
        land = sum(g.intersection(p).intersection(land_in).length for g in geoms)
        if land < 5:
            ok_paths = False; rows.append(f"{e['id']}: inside land part {land:.1f} m")
    check("F5: no spurious far-shore path exit (c3710594 gone; every road/trail exit leads >= 5 m onto playable land)", ok_paths,
          "; ".join(rows) or f"{sum(e['kind'] in ('trail', 'road_at_grade', 'road_under', 'ramp') for e in exits)} exits checked")
    nb = [e["id"] for e in exits if near_bank.distance(sh.Point(*e["local_xy"])) < 30 and e["kind"] in ("river_bridge", "mainline_bridge", "rail_bridge")]
    check("crossings: no bridge exit at the near bank", not nb, str(nb))
    check("crossings: exactly 4 river-bridge exits", len(bk) == 4, str([e["id"] for e in bk]))
    # 5. Market Square excluded from generation / away from the edge
    check("Market Square: ring inside, >= 250 m from the edge, not on water",
          play.contains(ring) and play.exterior.distance(ring) >= 250 and not ring.intersects(reach), f"{play.exterior.distance(ring):.1f} m")
    check("far-shore uncertainty reported (< 25 % of samples)", rep["far_shore_uncertain"]["share"] < 0.25, json.dumps(rep["far_shore_uncertain"]["reasons"]))


def greybox_far_bank_checks(g, bd, own, ring):
    import greybox
    # Owner D4: fixed = authored 2B/3M4 ground + legacy SM_RoadExtension street + authored buildings. Nothing generated
    # (road, rail, trees, buildings, terrain) may overlap it; the old 60 m reserve is retired.
    fixed = sh.union_all([own["visible_ground_authored"], own["legacy_street_2B_kept"], own["visible_buildings_authored"]]).buffer(-0.05)
    bad = {"road": 0, "trees": 0, "rail": 0, "building": 0}
    water_col, decks, roads_obj, tree_tops = [], [], {}, []
    for p in sorted((g / "tiles").glob("T_*.json")):
        dd = json.loads(p.read_bytes())
        for m in dd["meshes"]:
            vv = np.asarray(m["vertices"]); ff = np.asarray(m["faces"])
            if not len(ff):
                continue
            c = vv[ff].mean(1)
            k = "building" if m["kind"].startswith("building") else m["kind"]
            if k in bad:
                bad[k] += int(sh.contains_xy(fixed, c[:, 0], c[:, 1]).sum())
            if m["kind"] == "water":
                water_col.append(m["collision"])
            if m["kind"] == "trees":
                for o in m["objects"]:
                    tv = vv[ff[o["face_start"]:o["face_start"] + o["face_count"]]].reshape(-1, 3)
                    top = tv[np.argmax(tv[:, 2])]
                    tree_tops.append((float(top[0]), float(top[1]), float(tv[:, 2].min())))
            if m["kind"] in ("road", "rail"):
                for o in m["objects"]:
                    f = ff[o["face_start"]:o["face_start"] + o["face_count"]]
                    if o.get("bridge"):
                        decks.append((o["id"], o.get("deck_src", ""), vv[f].reshape(-1, 3)))
                    roads_obj[o["id"]] = (o, vv[f].reshape(-1, 3))
    check("D4: no generated road/rail/tree/building over the fixed Market Square block, streets or legacy street continuation",
          sum(bad.values()) == 0, json.dumps(bad) + f"; fixed {fixed.area:.0f} m2 incl. SM_RoadExtension {own['legacy_street_2B_kept'].area:.0f} m2")
    check("D3: river water is visual-only (no collision)", water_col and not any(water_col), f"{len(water_col)} water meshes")
    # Review finding R1: no canopy crown on/over a bridge or approach deck (10 m crown radius) and no crown standing
    # > 5 m inside the river (islands are holes in the water polygon, so island trees stay)
    import greybox
    dfoot = sh.union_all([sh.Polygon(t[:, :2]) for _, _, v in decks for t in v.reshape(-1, 3, 3)]).buffer(0)
    rf, _ = greybox.river_water(bd)
    core = rf.buffer(-5.0)
    TT = np.array(tree_tops) if tree_tops else np.zeros((0, 3))
    tp = sh.points(TT[:, 0], TT[:, 1]) if len(TT) else []
    on_deck = [(round(x), round(y)) for (x, y, _), p in zip(TT, tp) if dfoot.distance(p) < 10.0]
    in_river = [(round(x), round(y)) for (x, y, _), p in zip(TT, tp) if core.contains(p)]
    check("R1: no tree crown over a bridge/approach deck or standing in the river (> 5 m from shore; island trees allowed)",
          len(TT) > 1000 and not on_deck and not in_river, f"{len(TT)} crowns; over decks {on_deck[:6]}; in river {in_river[:6]}")
    # F1: no grass where streets are. Every 5 m sample of a VGIN street centreline within 250 m of Market Square lies on a
    # generated road ribbon or on the fixed authored / legacy street surface.
    import layers
    fixed_ground = sh.union_all([own["visible_ground_authored"], own["legacy_street_2B_kept"]]).buffer(0.3)
    area = ring.buffer(250)
    rtri = [t for oid, (o, v) in roads_obj.items() if oid.startswith("VGIN_RCL") for t in v.reshape(-1, 3, 3)
            if area.buffer(30).contains(sh.Point(*t[:, :2].mean(0)))]
    rfoot = sh.union_all([sh.Polygon(t[:, :2]) for t in rtri]).buffer(0.3) if rtri else sh.Polygon()
    surf = sh.union_all([rfoot, fixed_ground])
    smp = []
    for r in layers.roads():
        gl = r["geom"].intersection(area)
        for part in sh.get_parts(gl):
            if part.geom_type == "LineString":
                smp += [part.interpolate(s) for s in np.arange(0, part.length, 5.0)]
    on = np.array([surf.contains(p) for p in smp])
    miss = [(round(p.x), round(p.y)) for p, k in zip(smp, on) if not k]
    check("F1: streets within 250 m of Market Square are paved (generated road or fixed authored/legacy street), not terrain",
          len(smp) > 200 and on.mean() >= 0.99, f"{on.sum()}/{len(smp)} centreline samples paved; missing {miss[:8]}")
    # Deck heights vs classified LiDAR bridge returns (class 17). The modelled deck surface is evaluated at each
    # LiDAR point that falls on a deck triangle over the river (barycentric z), so the comparison is point-for-point.
    # Every structure of each river bridge must have finite results, >= 200 points and >= 60 % of its wet length
    # covered by 10 m bins with >= 5 points; |median| <= 0.5 m and P90 |dz| <= 1.5 m.
    a, _ = greybox.load_ept()
    a17 = a[a[:, 3] == 17]
    river_full, _ = greybox.river_water(bd)
    roads_all = {str(r["id"]): r for r in layers.roads()}
    # F6: I-95 river decks are included (any VGIN segment named I-95 / I95 crossing the river)
    i95 = sorted(i for i, r in roads_all.items() if "95" in (r["name"] or "") and r["geom"].intersects(river_full))
    need = {i for _, ids in RIVER_BRIDGES.values() for i in ids} | set(i95)
    rows, ok_all, seen = {}, True, set()
    for oid, src, v in decks:
        sid = oid.split(":")[1]
        if sid not in need:
            continue
        tri = v.reshape(-1, 3, 3)
        cen = tri[:, :, :2].mean(1)
        wet_t = sh.contains_xy(river_full, cen[:, 0], cen[:, 1])
        if not wet_t.any():
            continue
        seen.add(sid)
        wt = tri[wet_t]
        dz, P = point_for_point(wt, a17)
        line = sh.MultiPoint(wt[:, :, :2].reshape(-1, 2)).minimum_rotated_rectangle
        # coverage along the wet span: project points onto the longer axis of the wet deck footprint
        rc = np.asarray(line.exterior.coords)[:4]
        e1, e2 = rc[1] - rc[0], rc[2] - rc[1]
        ax_v = e1 if np.linalg.norm(e1) >= np.linalg.norm(e2) else e2
        L = float(np.linalg.norm(ax_v)); u = ax_v / max(L, 1e-9)
        sp = (P[:, :2] - rc[0]) @ u
        sp = sp - min(0.0, sp.min()) if len(sp) else sp
        bins = max(1, int(np.ceil(L / 10)))
        cnt = np.bincount(np.clip((sp // 10).astype(int), 0, bins - 1), minlength=bins) if len(sp) else np.zeros(bins)
        cov = float((cnt >= 5).mean())
        r = dict(src=src[:24], points=int(len(dz)), wet_len_m=round(L), coverage=round(cov, 2),
                 median_dz=round(float(np.median(dz)), 2) if len(dz) else None,
                 p90_abs_dz=round(float(np.percentile(np.abs(dz), 90)), 2) if len(dz) else None, i95=sid in i95)
        ok = (len(dz) >= 200 and np.isfinite(dz).all() and cov >= 0.6 and abs(r["median_dz"]) <= 0.5 and r["p90_abs_dz"] <= 1.5
              and src.startswith("3DEP LiDAR"))
        r["ok"] = bool(ok); ok_all &= ok
        rows[oid] = r
    missing = sorted(need - seen)
    check("bridge decks (US 1, VA 3, Chatham, CSX and F6 I-95) match LiDAR class-17 returns point-for-point over water "
          "(LiDAR-sourced, >=200 pts, >=60 % span coverage, |median| <= 0.5 m, P90 <= 1.5 m)",
          ok_all and not missing and len(rows) >= 5 and len(i95) >= 2, json.dumps(dict(i95=i95, rows=rows, missing=missing)))
    dg = read_json(g / "diagnostics.json")
    # D1 approaches beyond the far shore: modelled deck vs class-17 returns point-for-point over the whole approach
    appr = {f"VGIN_RCL:{d['id']}": d for d in dg.get("bridge_approach_decks", [])}
    arows, a_ok = {}, True
    for oid in sorted(appr):
        if oid not in roads_obj:
            continue
        o, v = roads_obj[oid]
        dz, _ = point_for_point(v.reshape(-1, 3, 3), a17)
        r = dict(bridge=o.get("bridge"), src=o.get("deck_src", "")[:24], points=int(len(dz)),
                 median_dz=round(float(np.median(dz)), 2) if len(dz) else None,
                 p90_abs_dz=round(float(np.percentile(np.abs(dz), 90)), 2) if len(dz) else None)
        r["ok"] = bool(o.get("bridge") and len(dz) >= 100 and abs(r["median_dz"]) <= 0.5 and r["p90_abs_dz"] <= 1.5)
        a_ok &= r["ok"]; arows[oid] = r
    us1_appr = [k for k in arows if k.split(":")[1] in ("757386", "757387")]
    check("D1: far approach decks (incl. US 1 757386/757387) elevated and matching class-17 returns point-for-point (>=100 pts, |median| <= 0.5 m, P90 <= 1.5 m)",
          a_ok and len(us1_appr) == 2, json.dumps(arows))
    # Join continuity: at every endpoint shared by a bridge/approach deck and another road ribbon, the two surfaces
    # meet within 0.3 m (median z of each ribbon's vertices within 3 m of the shared centreline vertex).
    bridge_ids = {oid for oid, _, _ in decks if oid.startswith("VGIN_RCL")}
    ends = {}
    for oid, (o, v) in roads_obj.items():
        sid = oid.split(":")[1]
        if not oid.startswith("VGIN_RCL") or sid not in roads_all:
            continue
        gl = roads_all[sid]["geom"]
        for c in (gl.coords[0], gl.coords[-1]):
            ends.setdefault((round(c[0]), round(c[1])), []).append((oid, c))
    steps, worst = [], 0.0
    for key, lst in ends.items():
        if len(lst) < 2 or not any(oid in bridge_ids for oid, _ in lst):
            continue
        zs = {}
        for oid, c in lst:
            # each ribbon's own surface evaluated exactly at the shared centreline node (barycentric)
            v = roads_obj[oid][1].reshape(-1, 3, 3)
            dzn, _ = point_for_point(v, np.array([[c[0], c[1], 0.0, 0.0, 0.0]]))
            if len(dzn):
                zs[oid] = float(dzn[0])
        if len(zs) >= 2:
            d = max(zs.values()) - min(zs.values())
            worst = max(worst, d)
            if d > 0.3:
                steps.append(dict(at=list(key), z={k: round(z, 2) for k, z in zs.items()}))
    check("D1: bridge / approach / road joins step <= 0.3 m", not steps, f"worst {worst:.2f} m; steps {json.dumps(steps[:6])}")
    # F7 widths: class-17 returns over water near each road bridge lie inside its modelled deck (0.5 m tolerance)
    # and the modelled deck over water is supported by returns (2 m cells with a return within 2.5 m)
    from scipy.spatial import cKDTree
    road_bridges = sorted({i for nm, (src, ids) in RIVER_BRIDGES.items() if src == "VGIN_RCL" for i in ids} | set(i95))
    blines = {i: roads_all[i]["geom"] for i in road_bridges if i in roads_all}
    rails = {str(r["id"]): r["geom"] for r in layers.rail()}
    all_lines = list(blines.items()) + [(f"rail{i}", rails[i]) for i in RIVER_BRIDGES["CSX rail"][1] if i in rails]
    wet17 = a17[sh.contains_xy(river_full, a17[:, 0], a17[:, 1])]
    pts = sh.points(wet17[:, 0], wet17[:, 1])
    dist = np.stack([sh.distance(l, pts) for _, l in all_lines], 1)
    nearest = np.argmin(dist, 1)
    kd = cKDTree(wet17[:, :2])
    wrows, w_ok = {}, True
    for j, (sid, gl) in enumerate(all_lines):
        if sid.startswith("rail") or f"VGIN_RCL:{sid}" not in roads_obj:
            continue
        tri = roads_obj[f"VGIN_RCL:{sid}"][1].reshape(-1, 3, 3)
        foot = sh.union_all([sh.Polygon(t[:, :2]) for t in tri]).buffer(0.5)
        sel = (nearest == j) & (dist[:, j] < 15)
        inside = sh.contains_xy(foot, wet17[sel, 0], wet17[sel, 1])
        wf = foot.buffer(-0.5).intersection(river_full)
        X, Y = grid_pts(wf, 2.0) if not wf.is_empty else (np.zeros(0), np.zeros(0))
        dd, _ = kd.query(np.c_[X, Y]) if len(X) else (np.zeros(0), None)
        r = dict(returns=int(sel.sum()), inside=round(float(inside.mean()), 3) if sel.any() else None,
                 cells=int(len(X)), supported=round(float((dd <= 2.5).mean()), 3) if len(X) else None,
                 width=next((w["width_m"] for w in dg["bridge_widths"] if w["id"] == f"VGIN_RCL:{sid}"), None))
        r["ok"] = bool(sel.sum() >= 200 and r["inside"] >= 0.85 and len(X) >= 50 and r["supported"] >= 0.85)
        w_ok &= r["ok"]; wrows[f"{roads_all[sid]['name']} {sid}"] = r
    chat = any("353664" in k for k in wrows)
    check("F7: deck widths match class-17 extent over water (>= 85 % returns inside deck, >= 85 % deck cells supported; incl. Chatham, VA 3, US 1, I-95)",
          w_ok and chat and len(wrows) >= 5, json.dumps(wrows))
    # Blockers and barriers (D1/D3)
    bl = {b["id"]: b for b in dg["exit_blockers"]}
    rep = read_json(OUT / "boundary/boundary_report.json")
    exits = read_json(OUT / "boundary/exits.json")
    bk = [e for e in exits if e["kind"] in ("river_bridge", "mainline_bridge")]
    res = {}
    for e in bk:
        ab = min(rep["far_abutments"], key=lambda a_: sh.Point(*a_["abut_xy"]).distance(sh.Point(*e["local_xy"])))
        b = bl.get(e["id"], {})
        res[e["id"]] = dict(z_ref=b.get("z_ref"), z=b.get("z_blocker_base"), ground_at_abutment=ab["ground_z_at_abutment"])
    ok = bk and all(r["z_ref"] == "deck" and r["z"] is not None and abs(r["z"] - r["ground_at_abutment"]) <= 1.5 for r in res.values())
    check("D1: road-bridge exit blockers on the deck at the far abutment, within 1.5 m of abutment ground", ok, json.dumps(res))
    rb = dg.get("rail_bridge_blockers", [])
    check("D1: rail bridge deck closed by blockers at its abutments (inside playable) + far exit blocker",
          len(rb) >= 1 and any(b["id"] == "X-RAIL-NTAD-391413" for b in dg["exit_blockers"]), json.dumps(rb))
    bars = json.loads((g / "tiles/T_barriers.json").read_bytes())["meshes"]
    kinds = defaultdict(int)
    for m in bars:
        for o in m["objects"]:
            kinds[o.get("kind", "?")] += 1
    allowed = {"edge_wall", "exit_blocker", "under_deck_wall", "deck_parapet", "rail_bridge_blocker"}
    check("D3: no shore collars or near-shore/island blockers (barrier kinds limited to edge, exit, under-deck, parapet, rail)",
          set(kinds) <= allowed and not any(m["name"] == "GB_ShoreCollars" for m in bars) and kinds["under_deck_wall"] > 0 and kinds["deck_parapet"] > 0,
          json.dumps(kinds))
    # Actor plan (D4): every 2B context silhouette replaced by generated buildings with >= 50 % coverage
    plan = read_json(g / "world_map_actor_plan.json")
    b2 = read_json(ROOT / "Art/MarketSquare-2B.json")
    ctx = sorted(m["name"] for m in b2["meshes"] if m["kind"] == "context")
    rows = plan.get("replace_2B_context_with_generated", [])
    gen_ids = {o["id"] for p in sorted((g / "tiles").glob("T_*.json")) for m in json.loads(p.read_bytes())["meshes"]
               if m["kind"].startswith("building") for o in m["objects"]}
    bad = [r["asset"] for r in rows if r["covered_share"] < 0.5 or not r["generated"] or not set(r["generated"]) <= gen_ids]
    check("D4: actor plan replaces all 2B context silhouettes with generated buildings (coverage >= 0.5, IDs exist), keeps none, never lists pilot assets",
          sorted(r["asset"] for r in rows) == ctx and len(ctx) == 55 and not bad and not plan.get("context_without_adequate_generated_cover")
          and "keep_2B_context_in_reserve" not in plan and all("Context" in r["asset"] for r in rows),
          f"{len(rows)}/{len(ctx)} replaced; min coverage {min((r['covered_share'] for r in rows), default=None)}; bad {bad[:5]}")
    bed_checks(g, bd)
    sightline_checks(g, bd, decks)


def point_for_point(tri, a17):
    """Modelled surface z at each class-17 point falling on one of the triangles (barycentric) minus the point z."""
    if not len(tri):
        return np.zeros(0), np.zeros((0, 5))
    x0, y0 = tri[:, :, 0].min(), tri[:, :, 1].min()
    x1, y1 = tri[:, :, 0].max(), tri[:, :, 1].max()
    cand = a17[(a17[:, 0] >= x0) & (a17[:, 0] <= x1) & (a17[:, 1] >= y0) & (a17[:, 1] <= y1)]
    tree = sh.STRtree([sh.Polygon(t[:, :2]) for t in tri])
    ip, it = tree.query(sh.points(cand[:, 0], cand[:, 1]), predicate="intersects")
    _, first = np.unique(ip, return_index=True)
    ip, it = ip[first], it[first]
    P, T = cand[ip], tri[it]
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = T[:, 0].T, T[:, 1].T, T[:, 2].T
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    good = np.abs(den) > 1e-9
    l1 = ((by - cy) * (P[:, 0] - cx) + (cx - bx) * (P[:, 1] - cy)) / np.where(good, den, 1)
    l2 = ((cy - ay) * (P[:, 0] - cx) + (ax - cx) * (P[:, 1] - cy)) / np.where(good, den, 1)
    zm = l1 * az + l2 * bz + (1 - l1 - l2) * cz
    k = good & np.isfinite(zm)
    return (zm - P[:, 2])[k], P[k]


def bed_checks(g, bd):
    """Owner D3: walkable, continuous ESTIMATED river bed below the hydro-flattened surface; edge walls reach below it."""
    import dem
    import greybox
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/scenery_local.geojson")["features"]}
    play = bd["playable_draft"]
    world = sh.union_all([play, sc["scenery_near"], sc["scenery_far"]])
    river_full, rapids = greybox.river_water(bd)
    greybox.build_bed(river_full, rapids, world.buffer(300))
    greybox.set_water(river_full.intersection(world.buffer(200)))
    deep = river_full.buffer(-8.0).intersection(world)
    reach = bd["river_reach"]
    n_deep, shallow, tris, worst = 0, 0, [], 9.0
    wet_in = river_full.buffer(-3.0).intersection(world)
    near_reach = reach.buffer(20)
    for region in (deep, wet_in, near_reach):
        sh.prepare(region)
    n_wet_tri, n_above, stripe = 0, 0, []
    for p in sorted((g / "tiles").glob("T_*.json")):
        dd = json.loads(p.read_bytes())
        for m in dd["meshes"]:
            if m["kind"] not in ("terrain", "terrain_far", "riverbed"):
                continue
            vv = np.asarray(m["vertices"]); ff = np.asarray(m["faces"])
            k = sh.contains_xy(deep, vv[:, 0], vv[:, 1])
            if k.any():
                d = dem.best(vv[k, :2]) - vv[k, 2]
                n_deep += int(k.sum()); shallow += int((d < 0.2).sum()); worst = min(worst, float(d.min()))
            t = vv[ff]
            c = t[:, :, :2].mean(1)
            # F3 stripes: terrain triangle (centroid z) rising through the visible water surface (same rule as greybox:
            # local 3DEP minimum over +/-15 m + 0.05 m) anywhere >= 3 m inside the river
            kw = sh.contains_xy(wet_in, c[:, 0], c[:, 1])
            wt = [np.asarray(w_["vertices"])[np.asarray(w_["faces"])] for w_ in dd["meshes"] if w_["kind"] == "water" and len(w_["faces"])]
            if kw.any() and wt:
                # terrain centroid vs the visible water mesh at the same xy (barycentric on the water triangles)
                P = np.c_[c[kw], t[kw, :, 2].mean(1)]
                dz_w, Pm = point_for_point(np.vstack(wt), P)
                above = dz_w < 0   # water surface below the terrain
                n_wet_tri += int(len(dz_w)); n_above += int(above.sum())
                if above.any():
                    j = int(np.argmin(dz_w))
                    stripe.append((dd["tile"], round(float(-dz_w[j]), 2), [round(float(x)) for x in Pm[j, :2]]))
            kk = sh.contains_xy(near_reach, c[:, 0], c[:, 1])
            if kk.any():
                tris.append(t[kk])
    check("D3: terrain >= 8 m inside the water is an estimated bed >= 0.2 m below the hydro-flattened surface",
          n_deep > 1000 and shallow == 0, f"{n_deep} vertices, {shallow} shallower than 0.2 m, min depth {worst:.2f} m")
    stripe.sort(key=lambda r: -r[1])
    check("F3: no terrain triangle rises through the water surface >= 3 m inside the river (no stripes)",
          n_wet_tri > 1000 and n_above == 0, f"{n_above}/{n_wet_tri} triangles above water; worst {stripe[:5]}")
    T = np.vstack(tris) if tris else np.zeros((0, 3, 3))
    X, Y = grid_pts(reach, 20.0)
    tree = sh.STRtree([sh.Polygon(t[:, :2]) for t in T]) if len(T) else None
    hit = np.zeros(len(X), bool)
    if tree is not None:
        ip, _ = tree.query(sh.points(X, Y), predicate="intersects")
        hit[np.unique(ip)] = True
    check("D3: continuous walkable bed - terrain under every 20 m sample of the playable river reach",
          len(X) > 500 and hit.all(), f"{hit.sum()}/{len(X)} covered; holes {[(round(x), round(y)) for x, y in zip(X[~hit], Y[~hit])][:5]}")
    bars = json.loads((g / "tiles/T_barriers.json").read_bytes())["meshes"]
    n, bad = 0, []
    for m in bars:
        vv = np.asarray(m["vertices"]); ff = np.asarray(m["faces"])
        for o in m["objects"]:
            if o.get("kind") != "edge_wall":
                continue
            v = vv[ff[o["face_start"]:o["face_start"] + o["face_count"]]].reshape(-1, 3)
            # bottom of the wall at each of its two end points (lowest z per distinct xy)
            keys = {}
            for x, y, z in v:
                k = (round(float(x), 2), round(float(y), 2))
                keys[k] = min(z, keys.get(k, 1e9))
            bot = np.array([[x, y, z] for (x, y), z in keys.items()])
            gz = greybox.surface_z(bot[:, :2])
            n += 1
            if (bot[:, 2] > gz - 1.5).any():
                bad.append((o["id"], [round(float(z), 2) for z in bot[:, 2]], [round(float(z), 2) for z in gz]))
    check("D3: outer edge walls reach >= 1.5 m below the walkable ground / estimated bed", n > 100 and not bad, f"{n} walls; bad {bad[:4]}")


def sightline_checks(g, bd, decks):
    """F4: sightline-based scenery check. Viewpoints on near-bank land, bridge decks and islands (eye 1.7 m); targets
    30 / 300 / 800 m beyond the far shoreline (ground + 1 m). A target is visible when the bare-earth DEM never rises
    above the ray (buildings and trees ignored -> visibility over-estimated, i.e. the test is conservative for scenery).
    Every visible target must lie in scenery or playable AND on a generated terrain tile; >= 90 % of 30 m targets visible."""
    import dem
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/scenery_local.geojson")["features"]}
    play = bd["playable_draft"]
    scen = sh.union_all([sc["scenery_near"], sc["scenery_far"]])
    covered = sh.union_all([scen, play]).buffer(1)
    reach, inner = bd["river_reach"], bd["inner_face"]
    wet = sh.union_all([reach, bd["river_nhd"]])
    terr_tiles = set()
    for p in sorted((g / "tiles").glob("T_*.json")):
        dd = json.loads(p.read_bytes())
        if any(m["kind"] in ("terrain", "terrain_far", "riverbed") and len(m["faces"]) for m in dd["meshes"]):
            terr_tiles.add(dd["tile"])
    # far-shore stations (same smoothed normals as the far-bank check)
    targets = []
    for line in sh.get_parts(bd["far_shore_edge"]):
        if line.geom_type != "LineString" or line.length < 30:
            continue
        for s in np.arange(10, line.length - 10, 100.0):
            a = np.array(line.interpolate(s).coords[0])
            t = np.subtract(line.interpolate(min(line.length, s + 15)).coords[0], line.interpolate(max(0.0, s - 15)).coords[0])
            nv = np.array([-t[1], t[0]]) / (np.linalg.norm(t) + 1e-9)
            if sum(wet.contains(sh.Point(*(a + d * nv))) for d in (4, 8, 12)) > sum(wet.contains(sh.Point(*(a - d * nv))) for d in (4, 8, 12)):
                nv = -nv
            for d in (30, 300, 800):
                targets.append((a, d, a + d * nv))
    # viewpoints
    vps = []
    nb = bd["near_bank"]
    core = inner.buffer(-8)
    for line in sh.get_parts(nb):
        for s in np.arange(0, line.length, 100.0):
            p = nearest_points(core, line.interpolate(s))[0]
            vps.append(("near_bank", np.array(p.coords[0]), None))
    for oid, src, v in decks:
        if not oid.startswith("VGIN_RCL") or oid.split(":")[1] not in {i for s_, ids in RIVER_BRIDGES.values() for i in ids}:
            continue
        t3 = v.reshape(-1, 3, 3)
        c = t3.mean(1)
        c = c[sh.contains_xy(reach, c[:, 0], c[:, 1])]
        for q in c[:: max(1, len(c) // 6)]:
            vps.append(("bridge_deck", q[:2], float(q[2])))
    for isl in sh.get_parts(bd["islands"]):
        vps.append(("island", np.array(isl.representative_point().coords[0]), None))
    V = np.array([v[1] for v in vps])
    vz = dem.best(V)
    eye = np.array([(z if v[2] is None else v[2]) + 1.7 for v, z in zip(vps, vz)])
    kinds = np.array([v[0] for v in vps])
    res = defaultdict(lambda: [0, 0])
    bad = []
    for a, d, tp in targets:
        tz = float(dem.best(np.array([tp]))[0]) + 1.0
        dist = np.hypot(*(V - tp).T)
        cand = []
        for kd_ in ("near_bank", "bridge_deck", "island"):
            idx = np.where(kinds == kd_)[0]
            idx = idx[np.argsort(dist[idx])][:2]
            cand += [i for i in idx if dist[i] < 2500]
        vis = False
        for i in cand:
            L = dist[i]
            n = max(2, int(L / 4))
            tt = np.linspace(0, 1, n)[1:]
            tt = tt[tt * L < L - 6]
            xy = V[i] + np.outer(tt, tp - V[i])
            zr = eye[i] + (tz - eye[i]) * tt
            if (dem.best(xy) <= zr).all():
                vis = True; break
        res[d][1] += 1
        if vis:
            res[d][0] += 1
            key = f"{int(np.floor(tp[0] / 500)):+03d}_{int(np.floor(tp[1] / 500)):+03d}"
            if not covered.contains(sh.Point(*tp)) or key not in terr_tiles:
                bad.append((d, round(tp[0]), round(tp[1]), key))
    share30 = res[30][0] / max(1, res[30][1])
    check("F4: every target visible from near bank / bridge decks / islands (30, 300, 800 m beyond the far shore) is scenery on generated terrain; >= 90 % of 30 m targets visible",
          len(targets) > 100 and share30 >= 0.9 and not bad,
          f"viewpoints {dict(zip(*np.unique(kinds, return_counts=True)))}; visible/total {dict((k, v) for k, v in res.items())}; not covered {bad[:6]}")


def grade_checks(g, exits):
    """Stream B2 (14 Dec 2026): grade-separation decks, lower lines, the US 1 / VA 3 interchange and blockers on decks."""
    import greybox
    import dem
    import layers
    dg = read_json(g / "diagnostics.json")
    gs = dg["grade_separations"]
    a, _ = greybox.load_ept()
    a17 = a[a[:, 3] == 17]
    objs, bar = {}, None
    supports, buildings, wrong = [], {}, []
    fascia = []
    for p in sorted((g / "tiles").glob("T_*.json")):
        dd = json.loads(p.read_bytes())
        for m in dd["meshes"]:
            vv = np.asarray(m["vertices"]); ff = np.asarray(m["faces"])
            if m["kind"] in ("road", "rail"):
                for o in m["objects"]:
                    objs[o["id"]] = (o, vv[ff[o["face_start"]:o["face_start"] + o["face_count"]]])
            if m["kind"] == "barrier":
                bar = (m, vv, ff)
            if m["name"].startswith("GB_BridgeFascia_"):
                fascia.append((m, vv[ff]))
            if m["kind"] == "bridge_structure" and m["collision"]:
                for o in m["objects"]:
                    v = vv[ff[o["face_start"]:o["face_start"] + o["face_count"]]].reshape(-1, 3)
                    supports.append((o, sh.MultiPoint(v[:, :2]).convex_hull,
                                     np.unique(v[v[:, 2] > v[:, 2].min() + .1], axis=0)))
            if m["kind"].startswith("building"):
                for o in m["objects"]:
                    if (o["id"] in buildings or m["collision"] != (o["zone"] == "play") or o["face_count"] <= 0
                            or o["face_start"] + o["face_count"] > len(ff)):
                        wrong.append(o["id"])
                    buildings[o["id"]] = o["zone"]
    from collections import Counter
    excluded = [o["id"] for o in dg.get("excluded_small_footprints", [])]
    zones = Counter(buildings.values())
    check("B2: every emitted mass has faces and the correct collision policy, excluded small IDs are separate",
          not wrong and all(zones[z] > 0 for z in ("play", "near", "far")) and not set(excluded).intersection(buildings)
          and len(set(excluded)) == len(excluded), f"masses {dict(zones)}, excluded {len(excluded)}, bad {wrong[:8]}")
    support_checks(dg, objs, supports)
    rows, ok_all = {}, True
    for oid, (o, tri) in sorted(objs.items()):
        if not o.get("grade_deck") or o.get("bridge"):
            continue
        dz, _ = point_for_point(tri, a17)
        if len(dz) < 30:
            continue
        r = dict(points=int(len(dz)), median_dz=round(float(np.median(dz)), 2), p90_abs_dz=round(float(np.percentile(np.abs(dz), 90)), 2))
        r["ok"] = abs(r["median_dz"]) <= 0.5 and r["p90_abs_dz"] <= 1.5
        ok_all &= r["ok"]; rows[oid] = r
    check("B2: grade-separation decks (overpasses, rail viaducts) match class-17 returns point-for-point (|median| <= 0.5 m, P90 <= 1.5 m)",
          ok_all and len(rows) >= 10, json.dumps(rows)[:1500])
    lines = {f"VGIN_RCL:{r['id']}": r["geom"] for r in layers.roads()}
    lines.update({f"NTAD_NARN:{r['id']}": r["geom"] for r in layers.rail()})
    low_bad, up_bad, n_over = [], [], 0
    clearances, stacked, routes = [], [], []
    for c in gs["crossings"]:
        if c["decision"] == "UNRESOLVED" and c["a"]["deck_run"] and c["b"]["deck_run"]:
            stacked.append(c["xy"])
        if not c["decision"].startswith("over"):
            continue
        # Crossing coordinates are rounded to decimetres and can land outside a flat
        # end cap. Use the corresponding point on the lower line, 2 cm inside a joint.
        line = lines[c["lower"]]
        station = np.clip(line.project(sh.Point(*c["xy"])), .02, line.length - .02)
        p = np.asarray(line.interpolate(station).coords[0])
        zp = float(dem.best(p[None])[0])
        if c["lower"] in objs and c["upper"] in objs:
            obj, lower = objs[c["lower"]]
            w = obj["width_m"] if "width_m" in obj else 5 + 4 * obj["tracks"]
            d = np.subtract(line.interpolate(station + .01).coords[0], line.interpolate(station - .01).coords[0])
            normal = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            xy = p + np.linspace(-w/2 + .05, w/2 - .05, 41)[:, None] * normal
            sample = np.c_[xy, np.zeros(len(xy))]
            lz, lxy = point_for_point(lower, sample)
            uz, uxy = point_for_point(objs[c["upper"]][1], sample)
            lows = dict(zip(map(tuple, lxy), lz))
            ds = [z - lows[tuple(q)] for q, z in zip(uxy, uz) if tuple(q) in lows]
            clearances.append(dict(xy=c["xy"], zone=c["zone"], lower=c["lower"], upper=c["upper"],
                                   overlap_samples=len(ds), min_gap_m=round(float(min(ds)), 3) if ds else None))
            if c["zone"] != "far":
                stations = np.unique(np.clip(station + np.arange(-10., 10.01, 1.), .02, line.length - .02))
                route = sh.get_coordinates(sh.line_interpolate_point(line, stations))
                ground = dem.best(route)
                dz, q = point_for_point(lower, np.c_[route, ground])
                gap = dz + q[:, 2] - greybox.lattice_z(q[:, :2])
                routes.append(dict(xy=c["xy"], id=c["lower"], zone=c["zone"], probes=len(route), hits=len(q),
                                   max_abs_dem_m=round(float(np.abs(dz).max()), 3) if len(dz) else None,
                                   max_abs_lattice_m=round(float(np.abs(gap).max()), 3) if len(gap) else None))
        if c["zone"] == "far":
            continue
        n_over += 1
        for oid, want_up in ((c["upper"], True), (c["lower"], False)):
            dz, _ = point_for_point(objs[oid][1], np.array([[*p, zp]])) if oid in objs else ([], [])
            if not len(dz):
                (up_bad if want_up else low_bad).append((oid, c["xy"], "no surface"))
                continue
            zr = float(dz[0])
            if want_up and zr < 2.5:
                up_bad.append((oid, c["xy"], round(zr, 2)))
            if not want_up and abs(zr) > 1.0:
                low_bad.append((oid, c["xy"], round(zr, 2)))
    check("B2: at every playable/near grade separation the upper line is elevated (> 2.5 m) and the lower line stays on its ground (< 1 m)",
          n_over >= 10 and not low_bad and not up_bad, f"{n_over} crossings; upper low {up_bad[:4]}; lower lifted {low_bad[:4]}")
    active = [s for s in clearances if s["zone"] != "far"]
    check("B2: no unresolved double decks, 2 m surface separation across sampled playable/near underpasses",
          not stacked and len(active) == n_over and all(r["overlap_samples"] and r["min_gap_m"] >= 2 for r in active),
          dict(double_decks=stacked, samples=clearances))
    check("B2: lower routes covered at 1 m longitudinal intervals within 10 m of crossings (raw DEM and lattice offsets reported)",
          len(routes) == n_over and all(r["probes"] == r["hits"] >= 10 for r in routes), routes)
    us1 = [c for c in gs["crossings"] if {c["a"]["name"], c["b"]["name"]} == {"Emancipation Hwy", "William St"}]
    check("B2: interchange level resolved - US 1 (Emancipation Hwy) passes over William St / VA 3 (class-17 deck; NBI 20250)",
          us1 and all(c["decision"].startswith("over") and objs.get(c["upper"], ({},))[0].get("name") == "Emancipation Hwy" for c in us1),
          json.dumps([(c["upper"], c["why"]) for c in us1]))
    m, vv, ff = bar
    parapet_checks(objs, m, vv, ff, fascia)
    barrier_checks(dg, exits, objs, m, vv, ff)
    blk = {o["id"]: vv[ff[o["face_start"]:o["face_start"] + o["face_count"]]].reshape(-1, 3) for o in m["objects"] if o.get("kind") == "exit_blocker"}
    bad = []
    for e in exits:
        if e["id"] not in blk or e["kind"] in ("trail",):
            continue
        p = np.array(e["local_xy"])
        zs = [v[np.hypot(v[:, 0] - p[0], v[:, 1] - p[1]) < 6.0, 2] for oid, (o, t) in objs.items() for v in (t.reshape(-1, 3),)
              if str(oid.split(":")[1]) in e["source_ids"]]
        zs = np.concatenate(zs) if zs else np.zeros(0)
        if not len(zs):
            continue
        b = blk[e["id"]]
        if b[:, 2].max() < zs.max() + 2.0 or b[:, 2].min() > zs.min():
            bad.append((e["id"], round(float(zs.max()), 2), round(float(b[:, 2].min()), 2), round(float(b[:, 2].max()), 2)))
    check("B2: every road/rail exit blocker spans its ribbon (bottom below, top >= 2 m above the ribbon at the exit)", not bad, str(bad[:6]))


def parapet_checks(objs, m, vv, ff, fascia):
    """Guard against a second low copy under a deck and daylight through the beam."""
    from collections import Counter
    visible, barriers, claimed = Counter(), Counter(), set()
    bad, gaps = [], []
    for mesh, faces in fascia:
        if mesh["collision"] or not mesh["visible"] or len(faces) % 8:
            bad.append(mesh["name"])
            continue
        for section in faces.reshape(-1, 8, 3, 3):
            for i in (0, 1, 4, 5):
                if not np.array_equal(section[i], section[i + 2, [0, 2, 1]]):
                    bad.append((mesh["name"], "winding"))
            top = section[0, [0, 2]]
            base = section[4, :2]
            gaps.extend(np.linalg.norm(top - base, axis=1))
            visible[tuple(map(tuple, base))] += 1
    decks = {oid: set(map(tuple, tri.reshape(-1, 3))) for oid, (_, tri) in objs.items()}
    low, duplicate = [], []
    for o in m["objects"]:
        if o["kind"] != "deck_parapet":
            continue
        base = tuple(map(tuple, vv[ff[o["face_start"], :2]]))
        barriers[base] += 1
        oid = o.get("deck", o["id"].split(":g")[0].split(":part")[0].rsplit(":", 1)[0][len("parapet:"):])
        key = oid, tuple(sorted(p[:2] for p in base))
        if key in claimed:
            duplicate.append(o["id"])
        claimed.add(key)
        if not all(p in decks.get(oid, ()) for p in base):
            low.append(o["id"])
    check("B2: one parapet per edge on its owning ribbon, no low copies in the river",
          not low and not duplicate and len(claimed) > 1000,
          f"{len(claimed)} edges, {len(low)} off-deck {low[:3]}, {len(duplicate)} repeated {duplicate[:3]}")
    check("B2: fascia meets the visible parapet within 2 mm, both windings match, one colliding barrier per section",
          not bad and bool(gaps) and max(gaps) <= .002 and m["collision"] and not m["visible"] and barriers == visible,
          f"{visible.total()} sections, max gap {max(gaps, default=-1):.4f} m, "
          f"unpaired {(visible-barriers).total() + (barriers-visible).total()}, bad {bad[:3]}")


def support_checks(dg, objs, supports):
    import greybox
    own = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "protect/ownership_local.geojson")["features"]}
    fixed = sh.union_all([own[k] for k in ("visible_ground_authored", "visible_buildings_authored", "legacy_street_2B_kept")])
    fixed = fixed.union(greybox.trail_reserve())
    ids = list(objs)
    bounds = sh.STRtree([sh.box(*t[:, :, :2].min((0, 1)), *t[:, :, :2].max((0, 1))) for _, t in objs.values()])
    bad, used, spans = [], set(), defaultdict(int)
    minimum = float("inf")
    gaps = []
    for o, foot, head in supports:
        if o["id"] in used or foot.area < .01 or o.get("deck") not in objs:
            bad.append(o["id"])
        used.add(o["id"])
        if o.get("deck") in objs:
            dz, _ = point_for_point(objs[o["deck"]][1], head)
            if len(dz) != len(head):
                bad.append((o["id"], "head outside deck"))
            gaps.extend(np.abs(dz))
        distance = foot.distance(fixed)
        for i in bounds.query(foot, predicate="dwithin", distance=20.0):
            if ids[i] != o.get("deck"):
                tris = sh.polygons(objs[ids[i]][1][:, :, :2])
                distance = min(distance, float(sh.distance(foot, tris).min()))
        minimum = min(distance, minimum)
        if distance < 1:
            bad.append((o["id"], distance))
    pr = dg.get("piers", {})
    for d in pr.get("decks", []):
        if d.get("grade"):
            continue
        spans[d["nbi"]] += d["piers"]
        if spans[d["nbi"]] >= d["spans"]:
            bad.append((d["id"], "span count"))
    check("B2: unique support IDs, NBI span caps, every emitted footprint clears all other ribbons, buffered trails and fixed areas by 1 m",
          not bad and len(supports) == pr.get("piers") == sum(d["piers"] for d in pr.get("decks", []))
          and any("lower" in o for o, _, _ in supports) and any("nbi" in o for o, _, _ in supports),
          f"{len(supports)} supports, minimum {minimum:.3f} m, bad {bad[:8]}")
    check("B2: every support meets the deck triangles within 2 mm", bool(gaps) and max(gaps) <= .002,
          f"{len(gaps)} head vertices, max gap {max(gaps, default=-1):.5f} m")


def barrier_checks(dg, exits, objs, m, vv, ff):
    bd = read_json(OUT / "boundary/boundary_local.geojson")
    play = shape(next(f["geometry"] for f in bd["features"] if f["properties"]["name"] == "playable_draft"))
    sections, edge, rail, bad = {}, [], [], []
    for o in m["objects"]:
        if o["kind"] not in ("exit_blocker", "edge_wall", "rail_bridge_blocker"):
            continue
        tri = vv[ff[o["face_start"]:o["face_start"] + o["face_count"]]]
        # Project actual triangles. The first two vertices may lie on one vertical edge.
        lines = [sh.MultiPoint(t[:, :2]).convex_hull for t in tri]
        path = sh.union_all(lines)
        lo, hi = tri[:, :, 2].min(), tri[:, :, 2].max()
        if o["kind"] == "edge_wall":
            edge.append((path, lo, hi))
        elif o["kind"] == "rail_bridge_blocker":
            rail.append((o["id"], path, lo, hi))
        else:
            sections[o["id"]] = (path, lo, hi)
    lo, hi = max(e[1] for e in edge), min(e[2] for e in edge)
    perimeter = sh.union_all([e[0] for e in edge])
    gap = play.boundary.difference(perimeter.buffer(.002)).length
    cross_count = 0
    for oid, (_, t) in objs.items():
        if not play.boundary.intersects(sh.box(*t[:, :, :2].min((0, 1)), *t[:, :, :2].max((0, 1)))):
            continue
        cuts = t[sh.intersects(play.boundary, sh.polygons(t[:, :, :2]))]
        if len(cuts):
            cross_count += 1
            if cuts[:, :, 2].min() < lo or cuts[:, :, 2].max() > hi - 2:
                bad.append(oid)
    check("B2: continuous perimeter above every crossing ribbon and below ground",
          m["collision"] and not bad and gap < .01 and cross_count > 10,
          f"{cross_count} ribbons, uncovered perimeter {gap:.4f} m, bad {bad[:6]}")
    bad, tested = [], 0
    for e in exits:
        path, lo, hi = sections[e["id"]]
        point = sh.Point(*e["local_xy"])
        p = play.exterior.interpolate(play.exterior.project(point))
        if path.distance(p) > .002:
            bad.append((e["id"], "centre"))
        if e["kind"] == "trail":
            continue
        for src in e["source_ids"]:
            matches = [t for oid, (_, t) in objs.items() if oid.split(":")[1] == src]
            if not matches:
                bad.append((e["id"], src, "no ribbon"))
                continue
            t = np.concatenate(matches)
            hit = sh.intersects(play.exterior, sh.polygons(t[:, :, :2]))
            t = t[hit]
            if not len(t):
                bad.append((e["id"], src, "no edge intersection"))
                continue
            portion = play.exterior.intersection(sh.union_all(sh.polygons(t[:, :, :2]))).intersection(p.buffer(35))
            missing = portion.difference(path.buffer(.003)).length
            if portion.is_empty or missing > .01 or t[:, :, 2].min() < lo or t[:, :, 2].max() > hi - 2:
                bad.append((e["id"], src, round(missing, 3)))
            tested += 1
    check("B2: all exit centres and full widths of nearby source ribbons blocked at ground and deck",
          len(sections) == len(exits) and not bad and tested > 20, f"{tested} sources, bad {bad[:10]}")
    bad = []
    for oid, path, lo, hi in rail:
        key = oid.removeprefix("rail_abutment:").rsplit(":", 1)[0]
        obj, t = objs[key]
        centre = path.centroid
        z = next(b["z"] for b in dg["rail_bridge_blockers"] if b["id"] == key and centre.distance(sh.Point(*b["xy"])) < .2)
        if path.length < 5 + 4 * obj["tracks"] + 2 or lo > z - 1.9 or hi < z + 2.9:
            bad.append(oid)
    check("B2: rail abutment walls wider than track ribbons, rail deck parapets present",
          len(rail) >= 2 and not bad and any(o["id"].startswith("parapet:NTAD_NARN:391413:") for o in m["objects"]),
          f"{len(rail)} abutment lines, bad {bad}")


def main():
    TD.mkdir(parents=True, exist_ok=True)
    if "--prepare-repeats" in sys.argv:
        if OUT == BASE:
            raise SystemExit("Repeat preparation requires an isolated PHASE4C_OUT")
        key = repeat_key()
        result = repeat_builds()
        if key != repeat_key():
            raise RuntimeError("Inputs changed during repeat builds")
        write_json(TD / "prepared.json", dict(key=key, files=repeat_hashes(), **result))
        print("Prepared four fresh repeat builds", result)
        return
    quick = "--quick" in sys.argv
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    play = bd["playable_draft"]
    own = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "protect/ownership_local.geojson")["features"]}
    ring = own["pilot_ring"]
    rep = read_json(OUT / "boundary/boundary_report.json")
    check("boundary closed single polygon", play.geom_type == "Polygon" and play.is_valid)
    check("boundary contains Market Square ring", play.contains(ring), f"min edge distance {rep['min_distance_pilot_to_edge_m']} m")
    check("boundary area plausible (4-8 km2)", 4e6 < play.area < 8e6, f"{play.area / 1e6:.2f} km2")
    exits = read_json(OUT / "boundary/exits.json")
    ids = [e["id"] for e in exits]
    check("exit IDs unique", len(ids) == len(set(ids)), f"{len(ids)} exits")
    d = [play.exterior.distance(sh.Point(*e["local_xy"])) for e in exits]
    check("exits lie on the playable edge (<= 30 m, grouped centroid)", max(d) <= 30, f"max {max(d):.1f} m")
    check("every exit has level, source, visual + collision treatment",
          all(e["level"] and e["source_ids"] and e["visual_treatment"] and e["collision_treatment"] for e in exits))
    kinds = {e["kind"] for e in exits}
    check("both river joins and both mainline continuations listed",
          sum(e["kind"] == "mainline_bridge" for e in exits) >= 2 and sum(e["kind"] == "mainline" for e in exits) >= 2, str(sorted(kinds)))
    far_bank_checks(bd, play, ring, exits, rep)
    crd = read_json(OUT / "coordinates/coordinates.json")
    check("transform: pilot difference < 1 cm", crd["pilot_block"]["max_dh_m"] < 0.01, f"{crd['pilot_block']['max_dh_m'] * 1000:.2f} mm")
    check("transform: numerical round trip < 1 micron", max(crd[k]["max_roundtrip_m"] for k in ("pilot_block", "street_joins", "world_corners")) < 1e-6)
    v = crd["vertical"]
    check("vertical: authored 3M4 road/ground vs DEM median within 0.10 m",
          all(abs(v[k]["p50"]) < 0.10 for k in ("SM_3M_Road", "SM_3M_Ground", "SM_3M_Junction")), json.dumps({k: v[k]["p50"] for k in v if k[0] != "_"}))
    cov = read_json(OUT / "coverage/coverage.json")
    p50 = cov["dem_checks"]["usgs_ept_ground_2022"]["dem2m_minus_points"]["p50"]
    check("DEM vs USGS classified ground on roads |P50| < 0.10 m", abs(p50) < 0.10, f"{p50} m")
    inv = read_json(OUT / "protect/inventory.json")
    check("seam vertices extracted and max step to DEM <= 0.30 m", inv["seam"]["vertices"] > 100 and inv["seam"]["step_to_dem_max_abs"] <= 0.30,
          f"{inv['seam']}")
    check("no unresolved ownership conflicts", inv["feature_map"]["partial_conflicts"] == 0)
    # protected files unchanged since baseline
    # always against the accepted baseline record (an isolated build regenerates its own protect/hashes.json)
    base = read_json(BASE / "protect/hashes.json")["files"]
    changed = [p for p, h in base.items() if (ROOT / p).exists() and sha256(ROOT / p) != h["sha256"]]
    missing = [p for p in base if not (ROOT / p).exists()]
    check("protected files unchanged vs baseline", not changed and not missing,
          f"{len(base)} files, changed: {changed[:5]}, missing: {missing[:5]}")
    import pipeline
    bad = pipeline.workspace_changes(OUT)
    check("git: pre-existing coordination and B1 files unchanged, only permitted 4C and C0 tools added",
          not bad, "; ".join(bad[:5]))

    # full greybox checks
    g = OUT / "greybox"
    if (g / "report.json").exists():
        grep = read_json(g / "report.json")
        check("greybox covers full extent (tiles across playable+scenery)", grep["summary"]["tiles"] > 100, json.dumps(grep["summary"]))
        bad_t, apron_hits, edges = 0, 0, {}
        # fixed ground = authored 2B/3M4 ground + legacy SM_RoadExtension (owner D4); SM_Apron is replaced by terrain
        protect = sh.union_all([own["visible_ground_authored"], own["legacy_street_2B_kept"]]).buffer(-0.05)
        apron = own["legacy_apron_2B_replaced"].difference(protect.buffer(0.5))
        for p in sorted((g / "tiles").glob("T_*.json")):
            dd = json.loads(p.read_bytes())
            for m in dd["meshes"]:
                vv = np.asarray(m["vertices"]); ff = np.asarray(m["faces"])
                if not len(ff):
                    continue
                c = vv[ff].mean(1)
                if m["kind"] in ("terrain", "riverbed"):   # walkable ground incl. the ESTIMATED river bed (D3)
                    bad_t += int(sh.contains_xy(protect, c[:, 0], c[:, 1]).sum())
                    apron_hits += int(sh.contains_xy(apron, c[:, 0], c[:, 1]).sum())
                    key = dd["tile"]
                    i, j = map(int, key.split("_"))
                    x0, y0 = i * 500.0, j * 500.0
                    e = vv[np.isclose(vv[:, 0], x0 + 500)]
                    edges.setdefault((key, "E"), set()).update(tuple(r) for r in np.round(e[:, 1:], 3))
                    w = vv[np.isclose(vv[:, 0], x0)]
                    edges.setdefault((key, "W"), set()).update(tuple(r) for r in np.round(w[:, 1:], 3))
        check("no generated terrain under fixed authored ground or the legacy street continuation (D4)", bad_t == 0, f"{bad_t} faces")
        check("F1/D4: generated terrain replaces the SM_Apron plate (terrain faces inside the old apron outside fixed streets)",
              apron.area < 1 or apron_hits > 50, f"apron outside fixed {apron.area:.0f} m2, terrain faces {apron_hits}")
        mism, pairs = 0, 0
        for (key, side), s in edges.items():
            if side != "E":
                continue
            i, j = map(int, key.split("_"))
            nb = (f"{i + 1:+03d}_{j:+03d}", "W")
            if nb in edges and s and edges[nb]:
                pairs += 1
                a, b = {r[0] for r in s}, {r[0] for r in edges[nb]}
                common_y = a & b
                za, zb = {}, {}
                for dct, src in ((za, s), (zb, edges[nb])):   # skirts add lower copies; compare surface (max z)
                    for y, z in src:
                        dct[y] = max(z, dct.get(y, -1e9))
                mism += sum(abs(za[y] - zb[y]) > 0.001 for y in common_y)
        check("adjacent terrain tiles share identical edge samples", pairs > 10 and mism == 0, f"{pairs} tile pairs, {mism} mismatched samples")
        dg = read_json(g / "diagnostics.json")["terrain"]
        check("no DEM gaps in playable/near terrain", dg.get("nan_samples_fine", 0) == 0, f"fine {dg.get('nan_samples_fine', 0)}, backdrop {dg.get('nan_samples', 0)}")
        gates = [e["id"] for e in exits if e["kind"] in ("mainline_bridge", "river_bridge", "rail_bridge", "mainline") and not e["owner_gate"]]
        check("bridge and interchange exits flagged as owner gates", not gates, str(gates))
        bar = json.loads((g / "tiles/T_barriers.json").read_bytes())["meshes"][0]
        bid = {o["id"] for o in bar["objects"]}
        check("first-pass barrier for every exit", all(i in bid for i in ids), f"{len(bid)} barrier objects")
        greybox_far_bank_checks(g, bd, own, ring)
        if "grade_separations" in read_json(g / "diagnostics.json"):
            grade_checks(g, exits)
            import geo_b2
            joins = geo_b2.seam_report(OUT)
            check("B2: full protected continuation stays clear of terrain, exterior seams match, no duplicate or missing probe heights",
                  joins["exterior"] > 500 and not joins["unmatched"] and joins["max_abs_dz_shared_m"] <= .001
                  and joins["interior_overlap_m2"] == 0 and joins["extension_road_vertices"] > 100
                  and joins["max_abs_extension_road_dz_m"] < .05
                  and all(not s["gaps"] and not s["multi_height"] and s["outside_probes"] > 5000 for s in joins["terrain_probes"]),
                  {k: v for k, v in joins.items() if k not in ("rows", "steepest")})

    if quick:
        write_json(TD / "report_quick.json", dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), passed=sum(r["ok"] for r in RESULTS),
                                                  total=len(RESULTS), results=RESULTS))
        print(f"{sum(r['ok'] for r in RESULTS)}/{len(RESULTS)} passed (quick)")
        return
    # determinism + single-building replacement on a 4-tile subset
    target, tfile = repeat_results()
    a, b, c1, c2 = [read_json(TD / f"run_{run}/manifest.json") for run in "abcd"]
    same = {k: v["sha256"] for k, v in a["tiles"].items()} == {k: v["sha256"] for k, v in b["tiles"].items()}
    check("regeneration from same inputs is byte-identical", same, f"{len(a['tiles'])} tiles")
    full = read_json(g / "manifest.json")["tiles"]
    diff = [n for n, d in a["tiles"].items() if full.get(n, {}).get("sha256") != d["sha256"]]
    check("origin subset and generated global tiles match the full build", len(a["tiles"]) == 6 and not diff, diff)
    diff_tiles = [k for k in a["tiles"] if a["tiles"][k]["sha256"] != c1["tiles"][k]["sha256"]]
    oa, oc = tile_objects(TD / "run_a/tiles" / tfile), tile_objects(TD / "run_c/tiles" / tfile)
    changed_objs = [k for k in oa if oa.get(k) != oc.get(k)]
    check("replacing one building changes only its tile", diff_tiles == [tfile], f"{target} in {tfile}; changed tiles {diff_tiles}")
    check("replacing one building leaves neighbours untouched", [k[1] for k in changed_objs] == [target], f"changed objects {changed_objs[:5]}")
    check("replacement persists across regeneration", c1["tiles"][tfile]["sha256"] == c2["tiles"][tfile]["sha256"])
    check("workspace unchanged through repeat builds", not pipeline.workspace_changes(OUT))
    write_json(TD / "report.json", dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), passed=sum(r["ok"] for r in RESULTS), total=len(RESULTS), results=RESULTS))
    print(f"{sum(r['ok'] for r in RESULTS)}/{len(RESULTS)} passed")


if __name__ == "__main__":
    main()
    sys.exit(0 if "--prepare-repeats" in sys.argv or RESULTS and all(r["ok"] for r in RESULTS) else 1)
