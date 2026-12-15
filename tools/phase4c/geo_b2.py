"""Phase 4C stream B2 diagnostics (read-only on the accepted baseline; writes only under --out's root).

python tools/phase4c/geo_b2.py probe [--world iso_a]
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def world_root(name):
    return HERE.parents[1] / "Saved/phase4c/builds" / name


def cmd_probe(a):
    import common  # noqa: F401
    from common import RAW, read_json, np
    B = world_root(a.world)
    r = read_json(B / "boundary/boundary_report.json")
    print("far_shore_uncertain", json.dumps(r.get("far_shore_uncertain"))[:800])
    inv = read_json(B / "protect/inventory.json")
    print("seam", json.dumps(inv.get("seam")))
    seam = read_json(B / "protect/seam.json")
    big = [p for p in seam["vertices"] if abs(p.get("step_to_dem", 0)) > 0.25]
    print("seam >0.25:", len(big), [{k: p[k] for k in p} for p in big][:6])
    ex = read_json(B / "boundary/exits.json")
    print(len(ex), sorted(ex[0].keys()))
    for e in ex:
        if e["kind"] not in ("road_at_grade", "trail"):
            print(e["id"], e["kind"], e.get("name"), [round(v) for v in e["local_xy"]],
                  {k: v for k, v in e.items() if k in ("level", "evidence", "confidence", "route", "note", "level_evidence")})
    f = next(iter(sorted((RAW / "nbi").glob("page_*.geojson"))))
    p = read_json(f)["features"][0]["properties"]
    print("NBI keys", [k for k in p if any(t in k for t in ("SPAN", "LEN", "WIDTH", "CLR", "VERT", "STRUCT", "DESIGN", "FEATURES", "FACILITY", "KIND", "TYPE"))])


def cmd_crossings(a):
    import common  # noqa: F401
    from common import read_json, write_json, np
    import shapely as sh
    from shapely.geometry import shape
    import bridges as brm
    B = world_root(a.world)
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "boundary/boundary_local.geojson")["features"]}
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "boundary/scenery_local.geojson")["features"]}
    import layers
    import shapely
    prof, recs, stats = brm.grade_profiles(bd["playable_draft"], sc["scenery_near"], sc["scenery_far"], bd["river_nhd"])
    nbi = layers.bridges()
    for r in recs:
        p = shapely.Point(*r["xy"])
        near_nbi = sorted(((b["geom"].distance(p), b) for b in nbi if b["geom"].distance(p) < 60), key=lambda t: t[0])
        r["nbi"] = [f"{b['id']}: {b['facility']} over {b['feature']} ({b['year']}, {d:.0f} m)" for d, b in near_nbi[:2]]
    segs = {k: [dict(s0=round(float(p["ss"][0]), 1), s1=round(float(p["ss"][-1]), 1), z_max=round(float(max(p["zz"])), 2), src=p["src"])
                for p in v] for k, v in sorted(prof.items())}
    out = world_root(a.out or "geo_b") / "b2/crossings.json"   # diagnostics never go into the source world
    write_json(out, dict(rule=brm.GRADE_RULE, stats=stats, crossings=recs, segment_decks=segs))
    from collections import Counter
    print(json.dumps(stats), Counter(r["decision"] for r in recs))
    for r in recs:
        if r["zone"] != "far" or a.verbose:
            print(r["zone"], r["decision"], r["upper"], "|", r["a"]["name"], "x", r["b"]["name"], r["xy"], "run", r["a"]["deck_run"], r["b"]["deck_run"],
                  "dip", r["a"]["dem_dip_m"], r["b"]["dem_dip_m"], "c17>", r["class17_above_dem_m"], r["nbi"][:1], r["why"][:60])
    print(len(segs), "segments with grade decks:", ", ".join(f"{k}{[(p['s0'], p['s1']) for p in v]}" for k, v in list(segs.items())[:60]))


def cmd_rail(a):
    import common  # noqa: F401
    from common import read_json, np
    from shapely.geometry import shape
    import bridges as brm
    B = world_root(a.world)
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "boundary/boundary_local.geojson")["features"]}
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "boundary/scenery_local.geojson")["features"]}
    feats = [f for f in brm.linear_features(bd["playable_draft"], sc["scenery_near"], sc["scenery_far"]) if f["kind"] == "rail"]
    for f in feats:
        if f["zone"] == "far" and not a.verbose:
            continue
        ss, sm, zc, off = brm.rail_profile(f["geom"])
        d = sm - zc
        gr = np.abs(np.diff(sm)) / np.diff(ss)
        print(f["oid"], f["zone"], f"L={f['geom'].length:.0f}", f"off p50={np.median(np.abs(off)):.1f} p90={np.percentile(np.abs(off), 90):.1f}",
              f"bed-centre p5={np.percentile(d, 5):.2f} p50={np.median(d):.2f} p95={np.percentile(d, 95):.2f}",
              f"above>2.5m: {int((d > 2.5).sum()) * 5} m, below<-2.5: {int((d < -2.5).sum()) * 5} m, grade p99={np.percentile(gr, 99) * 100:.2f}%")
        for xy in a.at:
            import shapely as sh
            p = sh.Point(*xy)
            if f["geom"].distance(p) > 3:
                continue
            sp = f["geom"].project(p)
            k = (ss > sp - 60) & (ss < sp + 60)
            c17 = brm.c17()
            near = brm.near_line(f["geom"], 6.0)
            m = np.abs(near[1] - sp) < 60
            print("  at", xy, "s", round(sp))
            for s_, z1, z2, o in zip(ss[k], sm[k], zc[k], off[k]):
                q = m & (np.abs(near[1] - s_) < 2.5)
                print(f"   s={s_:6.0f} bed={z1:6.2f} dem={z2:6.2f} off={o:+.0f} c17={np.median(near[0][q, 2]) if q.any() else float('nan'):6.2f}")


def terrain_probes(tri, ground):
    """Trace the generated walking surface rather than vertical curb or skirt faces."""
    from common import np
    import shapely as sh
    rim = max(sh.get_parts(ground), key=lambda p: p.area).exterior
    s = np.arange(.125, rim.length, .25)
    xy = sh.get_coordinates(sh.line_interpolate_point(rim, s))
    delta = sh.get_coordinates(sh.line_interpolate_point(rim, s + .01)) - sh.get_coordinates(sh.line_interpolate_point(rim, s - .01))
    normal = np.c_[delta[:, 1], -delta[:, 0]] / np.maximum(np.linalg.norm(delta, axis=1)[:, None], 1e-9)
    if not rim.is_ccw:
        normal *= -1
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    good = n[:, 2] > 1e-9
    tree = sh.STRtree(sh.polygons(tri[good, :, :2]))
    rows = []
    for offset in (.1, .5, 1.):
        pos = xy + offset * normal
        pos = pos[~sh.contains_xy(ground, pos[:, 0], pos[:, 1])]
        ip, it = tree.query(sh.points(pos), predicate="intersects")
        axis = n[good][it]
        v = tri[good][it, 0]
        z = v[:, 2] - ((pos[ip] - v[:, :2]) * axis[:, :2]).sum(1) / axis[:, 2]
        grades = np.linalg.norm(axis[:, :2], axis=1) / axis[:, 2]
        low, high = np.full(len(pos), np.inf), np.full(len(pos), -np.inf)
        np.minimum.at(low, ip, z)
        np.maximum.at(high, ip, z)
        gaps = np.where(~np.isfinite(low))[0]
        duplicates = np.where(high - low > .001)[0]
        steep = np.unique(ip[grades >= .5])
        rows.append(dict(offset_m=offset, outside_probes=len(pos), gaps=len(gaps), multi_height=len(duplicates),
                         grade_ge_50pct=len(steep), max_grade=round(float(grades.max()), 3),
                         gaps_xy=np.round(pos[gaps], 3).tolist(), duplicates_xy=np.round(pos[duplicates], 3).tolist(),
                         steep_xy=np.round(pos[steep], 3).tolist()))
    return rows


def seam_report(B):
    """Shared elevations plus outward probes on the emitted terrain."""
    from common import read_json, np
    import shapely as sh
    from shapely.geometry import shape
    from greybox import StreetTie
    tie = StreetTie()
    own = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "protect/ownership_local.geojson")["features"]}
    # Join the footprints first. Vertices between two retained surfaces do not border terrain.
    retained = own["visible_ground_authored"].union(tie.mask).buffer(0)
    # Close sub-centimetre topology slivers only for tracing a continuous outer rim.
    # Test actual occupied area against the unmodified retained geometry.
    ground = retained.buffer(.005).buffer(-.005)
    rim = max(sh.get_parts(ground), key=lambda p: p.area).exterior
    seam = read_json(B / "protect/seam.json")
    pts = seam["vertices"] + seam.get("legacy_street_vertices", [])
    sxy = np.array([[p["x"], p["y"]] for p in pts]); sz = np.array([p["z"] for p in pts])
    keys = sorted({f"{int(np.floor(x / 500)):+03d}_{int(np.floor(y / 500)):+03d}" for x, y in sxy})
    V, F, roads = [], [], []
    for k in keys:
        t = read_json(B / f"greybox/tiles/T_{k}.json")
        for m in t["meshes"]:
            if m["kind"] == "road":
                roads.extend(m["vertices"])
            if m["kind"] in ("terrain", "terrain_far"):
                off = sum(len(v) for v in V)
                V.append(np.array(m["vertices"])); F.append(np.array(m["faces"]) + off)
    V = np.vstack(V); F = np.vstack(F)
    rows = []
    for (x, y), z, p in zip(sxy, sz, pts):
        d = np.hypot(V[:, 0] - x, V[:, 1] - y)
        i = int(d.argmin())
        # steepest generated triangle touching a vertex within 0.6 m of this seam vertex
        near = np.where(d < 0.6)[0]
        grade = 0.0
        if len(near):
            tri = F[np.isin(F, near).any(1)]
            for t in tri:
                P = V[t]
                n = np.cross(P[1] - P[0], P[2] - P[0])
                if np.linalg.norm(n) > 1e-9:
                    grade = max(grade, float(np.hypot(n[0], n[1]) / abs(n[2])) if abs(n[2]) > 1e-9 else 99.0)
        rows.append(dict(x=round(x, 2), y=round(y, 2), z_authored=round(float(z), 3), dist_m=round(float(d[i]), 4),
                         exterior=rim.distance(sh.Point(x, y)) <= .002,
                         dz_m=round(float(V[i, 2] - z), 3) if d[i] < 0.6 else None, max_grade=round(grade, 3),
                         step_to_dem=p.get("step_to_dem"), mesh=p.get("mesh", "SM_RoadExtension")))
    exterior = [r for r in rows if r["exterior"]]
    shared = [r for r in exterior if r["dz_m"] is not None and r["dist_m"] <= .002]
    surfaces = sh.polygons(V[F][:, :, :2])
    inside = retained.buffer(-.005)
    overlap = sh.area(sh.intersection(surfaces[sh.intersects(surfaces, inside)], inside)).sum()
    roads = np.asarray(roads)
    (ip, ie), _ = tie.index.query_nearest(sh.points(roads[:, :2]), max_distance=.052, return_distance=True, all_matches=False)
    projected = sh.line_interpolate_point(tie.index.geometries[ie], sh.line_locate_point(tie.index.geometries[ie], sh.points(roads[ip, :2])))
    delta = roads[ip, 2] - tie.fit(sh.get_coordinates(projected), np.zeros(len(ip)))
    rep = dict(seam_vertices=len(rows), retained_internal=len(rows) - len(exterior), exterior=len(exterior),
               shared_within_2mm=len(shared), unmatched=len(exterior) - len(shared),
               interior_overlap_m2=round(float(overlap), 6), extension_road_vertices=len(ip),
               max_abs_extension_road_dz_m=round(float(np.abs(delta).max()), 3) if len(delta) else None,
               max_abs_dz_shared_m=max((abs(r["dz_m"]) for r in shared), default=None),
               grade_p50=round(float(np.median([r["max_grade"] for r in shared])), 3) if shared else None,
               grade_p99=round(float(np.percentile([r["max_grade"] for r in shared], 99)), 3) if shared else None,
               raw_dem_steps_over_0_25m=[r for r in rows if r["step_to_dem"] is not None and abs(r["step_to_dem"]) > 0.25],
               steepest=sorted(shared, key=lambda r: -r["max_grade"])[:8])
    return dict(rep, rows=rows, terrain_probes=terrain_probes(V[F], ground))


def cmd_seam(a):
    from common import write_json
    rep = seam_report(world_root(a.world))
    write_json(world_root(a.out or "geo_b") / f"b2/seam_{a.world}.json", rep)
    print(json.dumps({k: v for k, v in rep.items() if k != "rows"}, indent=0)[:3000])


NAIP = "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer"


def cmd_shore(a):
    """Far-shore uncertain samples vs USDA NAIP imagery (public domain, USGS The National Map). Downloads are serial,
    cached and logged in <geo_b>/b2/imagery/sources.jsonl (never in the baseline source log)."""
    import time
    import common  # noqa: F401
    from common import read_json, write_json, np, to_lonlat, sha256
    import shapely as sh
    from shapely.geometry import shape
    from pyproj import Transformer
    from PIL import Image, ImageDraw
    B = world_root(a.world)
    G = world_root(a.out or "geo_b") / "b2"
    img_dir = G / "imagery"; img_dir.mkdir(parents=True, exist_ok=True)
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "boundary/boundary_local.geojson")["features"]}
    unc = [g for g in sh.get_parts(bd["far_shore_uncertain"]) if g.length > 1]
    # merge touching pieces into stretches; one image per stretch centre
    merged = [p for p in sh.get_parts(sh.line_merge(sh.union_all(unc)))]
    shore = bd["far_shore_edge"]
    nhd_edge = bd["river_nhd"].boundary
    to3857 = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    import requests
    if not (img_dir / "service.json").exists():
        r = requests.get(NAIP, params=dict(f="json"), timeout=60, headers={"User-Agent": "phase4c-offline-greybox/0.1"})
        r.raise_for_status(); (img_dir / "service.json").write_bytes(r.content)
    svc = read_json(img_dir / "service.json")
    rows, thumbs = [], []
    for k, seg in enumerate(sorted(merged, key=lambda g: (round(g.centroid.x), round(g.centroid.y)))):
        c = seg.centroid
        half = max(75.0, seg.length / 2 + 40.0)
        box = np.array([[c.x - half, c.y - half], [c.x + half, c.y + half]])
        ll = to_lonlat(box)
        mx, my = to3857.transform(ll[:, 0], ll[:, 1])
        f = img_dir / f"naip_{k:02d}.jpg"
        if not f.exists():
            params = dict(bbox=f"{mx[0]},{my[0]},{mx[1]},{my[1]}", bboxSR=3857, imageSR=3857, size="600,600", format="jpg", f="image")
            r = requests.get(NAIP + "/exportImage", params=params, timeout=90, headers={"User-Agent": "phase4c-offline-greybox/0.1"})
            if r.status_code == 429:
                print("HTTP 429: stopping (resume later)"); break
            r.raise_for_status()
            f.write_bytes(r.content)
            with open(img_dir / "sources.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(url=r.url, file=f.name, retrieved=time.strftime("%Y-%m-%dT%H:%M:%S"), bytes=len(r.content),
                                         sha256=sha256(f), terms="USDA FSA NAIP via USGS The National Map: public domain")) + "\n")
            time.sleep(1.0)
        im = Image.open(f).convert("RGB")
        W, H = im.size
        dr = ImageDraw.Draw(im)

        def px(xy):
            q = to_lonlat(np.asarray(xy, float)); X, Y = to3857.transform(q[:, 0], q[:, 1])
            return list(zip((np.asarray(X) - mx[0]) / (mx[1] - mx[0]) * W, (my[1] - np.asarray(Y)) / (my[1] - my[0]) * H))
        clip = sh.box(c.x - half, c.y - half, c.x + half, c.y + half)
        for geom, col, wd in ((nhd_edge, (255, 200, 0), 2), (shore, (0, 255, 255), 2), (seg, (255, 60, 60), 4)):
            for part in sh.get_parts(geom.intersection(clip)):
                if part.geom_type == "LineString" and len(part.coords) > 1:
                    dr.line(px(np.asarray(part.coords)), fill=col, width=wd)
        dr.text((6, 6), f"#{k:02d}  ({c.x:.0f}, {c.y:.0f})  {2 * half:.0f} m", fill=(255, 255, 255))
        thumbs.append(im.resize((300, 300)))
        rows.append(dict(k=k, centre_local=[round(c.x, 1), round(c.y, 1)], length_m=round(seg.length, 1), image=f.name, view_m=round(2 * half)))
    cols = 5
    sheet = Image.new("RGB", (cols * 300, ((len(thumbs) + cols - 1) // cols) * 300), (0, 0, 0))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 300, (i // cols) * 300))
    D = HERE.parents[1] / "docs/phase4c/geography"; D.mkdir(parents=True, exist_ok=True)
    sheet.save(D / "shore_check_sheet.jpg", quality=85)
    for r_ in rows:
        Image.open(img_dir / r_["image"]).save(img_dir / r_["image"])  # keep originals local only
    write_json(G / "shore_check.json", dict(service=dict(name=svc.get("name"), description=(svc.get("description") or "")[:400],
                                                          copyright=svc.get("copyrightText")), stretches=rows,
                                           legend="red = uncertain far-shore stretch (25 m samples), cyan = modelled far shore, yellow = NHD"))
    print(len(merged), "stretches;", len(rows), "images; sheet", D / "shore_check_sheet.jpg", "| copyright:", svc.get("copyrightText"))


def cmd_reach(a):
    """Overview crops of the whole playable reach (NAIP) with modelled near/far shore, islands and the playable edge."""
    import time
    import common  # noqa: F401
    from common import read_json, write_json, np, to_lonlat, sha256
    import shapely as sh
    from shapely.geometry import shape
    from pyproj import Transformer
    from PIL import Image, ImageDraw
    import requests
    B = world_root(a.world)
    G = world_root(a.out or "geo_b") / "b2"
    img_dir = G / "imagery"; img_dir.mkdir(parents=True, exist_ok=True)
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(B / "boundary/boundary_local.geojson")["features"]}
    reach = bd["river_reach"]
    to3857 = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    # centreline proxy: sample the reach along its principal axis
    x0, y0, x1, y1 = reach.bounds
    S = 800.0
    cents = []
    for gx in np.arange(x0, x1, S * 0.9):
        for gy in np.arange(y0, y1, S * 0.9):
            cell = sh.box(gx, gy, gx + S, gy + S)
            if reach.intersection(cell).area > 0.04 * S * S:
                c = reach.intersection(cell).centroid
                cents.append((c.x, c.y))
    D = HERE.parents[1] / "docs/phase4c/geography"; D.mkdir(parents=True, exist_ok=True)
    rows = []
    exits = read_json(B / "boundary/exits.json")
    if a.centre:
        cents, S = [tuple(float(v) for v in a.centre.split(","))], float(a.size)
        import layers
    for k, (cx, cy) in enumerate(cents):
        half = S / 2
        ll = to_lonlat(np.array([[cx - half, cy - half], [cx + half, cy + half]]))
        mx, my = to3857.transform(ll[:, 0], ll[:, 1])
        f = img_dir / (f"reach_{k:02d}.jpg" if not a.centre else f"{a.name}.jpg")
        if not f.exists():
            params = dict(bbox=f"{mx[0]},{my[0]},{mx[1]},{my[1]}", bboxSR=3857, imageSR=3857, size="1000,1000", format="jpg", f="image")
            r = requests.get(NAIP + "/exportImage", params=params, timeout=90, headers={"User-Agent": "phase4c-offline-greybox/0.1"})
            if r.status_code == 429:
                print("HTTP 429: stopping"); break
            r.raise_for_status(); f.write_bytes(r.content)
            with open(img_dir / "sources.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(url=r.url, file=f.name, retrieved=time.strftime("%Y-%m-%dT%H:%M:%S"), bytes=len(r.content),
                                         sha256=sha256(f), terms="USDA FSA NAIP via USGS The National Map: public domain")) + "\n")
            time.sleep(1.0)
        im = Image.open(f).convert("RGB"); W, H = im.size; dr = ImageDraw.Draw(im)

        def px(xy):
            q = to_lonlat(np.asarray(xy, float)); X, Y = to3857.transform(q[:, 0], q[:, 1])
            return list(zip((np.asarray(X) - mx[0]) / (mx[1] - mx[0]) * W, (my[1] - np.asarray(Y)) / (my[1] - my[0]) * H))
        clip = sh.box(cx - half, cy - half, cx + half, cy + half)
        layers_ = [(bd["river_nhd"].boundary, (255, 200, 0), 1), (bd["playable_draft"].boundary, (255, 0, 255), 3),
                   (reach.boundary, (0, 255, 255), 2), (bd["far_shore_uncertain"], (255, 60, 60), 5)]
        if "islands" in bd:
            layers_.append((bd["islands"].boundary, (60, 255, 60), 3))
        for geom, col, wd in layers_:
            for part in sh.get_parts(geom.intersection(clip)):
                if part.geom_type == "LineString" and len(part.coords) > 1:
                    dr.line(px(np.asarray(part.coords)), fill=col, width=wd)
        if a.centre:
            for r in layers.roads():
                for part in sh.get_parts(r["geom"].intersection(clip)):
                    if part.geom_type == "LineString" and len(part.coords) > 1:
                        dr.line(px(np.asarray(part.coords)), fill=(255, 255, 255) if r["mtfcc"] != "S1630" else (255, 160, 0), width=1)
            for e in exits:
                if clip.contains(sh.Point(*e["local_xy"])):
                    (u, v), = px([e["local_xy"]])
                    dr.ellipse((u - 7, v - 7, u + 7, v + 7), outline=(255, 0, 255), width=3)
                    dr.text((u + 9, v - 6), e["id"].replace("X-", "").replace("-VGIN", ""), fill=(255, 255, 0))
        dr.rectangle((0, 0, 760, 22), fill=(0, 0, 0))
        dr.text((6, 5), f"{a.name or f'R{k:02d}'} centre ({cx:.0f}, {cy:.0f}) local m, {S:.0f} m square, north up. cyan=modelled shore "
                        f"magenta=playable edge/exits red=uncertain yellow=NHD white=VGIN roads orange=ramps", fill=(255, 255, 255))
        name = f"reach_R{k:02d}.jpg" if not a.centre else f"{a.name}.jpg"
        im.save(D / name, quality=85)
        rows.append(dict(k=k, centre_local=[round(cx), round(cy)], image=name))
    if a.centre:
        print("wrote", D / name)
        return
    write_json(G / "reach_views.json", dict(rows=rows, names=sorted(bd)))
    print(len(rows), "reach views", sorted(bd))


def cmd_heights(a):
    """Provisional heights, prominent outliers and foundation fit (buried uphill side / floating) per building."""
    import common  # noqa: F401
    from common import read_json, write_json, np
    import shapely as sh
    import layers
    import dem
    from collections import Counter, defaultdict
    B = world_root(a.world)
    geo = {f"VGIN:{b['id']}": b["geom"] for b in layers.buildings()}
    objs = []
    for t in sorted((B / "greybox/tiles").glob("T_*.json")):
        for m in read_json(t)["meshes"]:
            if m["kind"].startswith("building"):
                objs += [o for o in m["objects"]]
    ovt = {}
    try:
        import greybox as gb
        blds = sorted(layers.buildings(), key=lambda b: b["id"])
        for i, v in gb.overture_heights(blds).items():
            ovt[f"VGIN:{blds[i]['id']}"] = v
    except Exception as e:
        print("overture skipped", e)
    rows = []
    for o in objs:
        g = geo.get(o["id"])
        if g is None:
            continue
        area = g.area
        x0, y0, x1, y1 = g.bounds
        gx, gy = np.meshgrid(np.arange(x0, x1 + 0.1, 2.0), np.arange(y0, y1 + 0.1, 2.0))
        inside = sh.contains_xy(g, gx, gy)
        pts = np.column_stack([gx[inside], gy[inside]]) if inside.any() else np.array([[g.centroid.x, g.centroid.y]])
        bnd = np.asarray(g.exterior.coords if g.geom_type == "Polygon" else sh.get_parts(g)[0].exterior.coords)
        z = dem.best(np.vstack([pts, bnd]))
        base = o["base_m"]
        oh = ovt.get(o["id"])
        rows.append(dict(id=o["id"], zone=o["zone"], area_m2=round(area), h=o["height_m"], src=o["height_src"], n=o["lidar_returns"],
                         base=base, buried_uphill_m=round(float(np.nanmax(z) - base), 2), float_m=round(float(base - np.nanmin(z)), 2),
                         ovt_h=oh[0] if oh and oh[0] else (round(oh[1] * 3.2 + 1, 1) if oh and oh[1] else None)))
    play = [r for r in rows if r["zone"] == "play"]
    by = Counter(r["src"] for r in play)
    fb = sorted([r for r in play if r["src"].startswith("fallback")], key=lambda r: -r["area_m2"])
    mixed = sorted([r for r in play if r["src"] == "lidar_mixed_check"], key=lambda r: -r["area_m2"])
    tall = sorted([r for r in play if r["h"] > 30], key=lambda r: -r["h"])
    disagree = sorted([r for r in play if r["ovt_h"] and r["src"].startswith("lidar") and abs(r["h"] - r["ovt_h"]) > 8],
                      key=lambda r: -abs(r["h"] - r["ovt_h"]))
    buried = sorted([r for r in play if r["buried_uphill_m"] > 4], key=lambda r: -r["buried_uphill_m"])
    low = sorted([r for r in play if r["h"] < 3 and r["area_m2"] > 150], key=lambda r: -r["area_m2"])
    area_bins = Counter(("<100" if r["area_m2"] < 100 else "100-300" if r["area_m2"] < 300 else "300-1000" if r["area_m2"] < 1000 else ">=1000") for r in fb)
    rep = dict(playable=len(play), by_source=dict(by), fallback=len(fb), fallback_by_area=dict(area_bins), mixed_check=len(mixed),
               tall_over_30m=tall[:15], lidar_vs_overture_gt8m=disagree[:15], buried_uphill_gt4m=len(buried), buried_top=buried[:10],
               low_under_3m_large=low[:10], largest_fallback=fb[:25], largest_mixed=mixed[:10],
               floating_gt_0_5m=sum(r["float_m"] > 0.5 for r in play),
               floating_list=[r for r in play if r["float_m"] > 0.5],
               small_tall=dict(Counter(r["src"] for r in rows if r["area_m2"] < 60 and r["h"] - r["buried_uphill_m"] > 8)),
               small_tall_play=sorted([r for r in play if r["area_m2"] < 60 and r["h"] - r["buried_uphill_m"] > 8], key=lambda r: -r["h"])[:10])
    for r in rep["lidar_vs_overture_gt8m"][:3] + rep["small_tall_play"][:3]:
        c = geo[r["id"]].centroid
        r["centroid"] = [round(c.x), round(c.y)]
    write_json(world_root(a.out or "geo_b") / f"b2/heights_{a.world}.json", dict(rep, rows=rows))
    short = {k: (v if not isinstance(v, list) else [(r["id"], r["area_m2"], r["h"], r["src"][:12], r.get("ovt_h"), r["buried_uphill_m"]) for r in v[:8]])
             for k, v in rep.items()}
    print(json.dumps(short, indent=0)[:5000])


def _load_tiles(gdir, keys):
    from common import np, read_json
    V, F, C, K = [], [], [], []
    off = 0
    for k in keys:
        p = gdir / "tiles" / f"T_{k}.json"
        if not p.exists():
            continue
        for m in read_json(p)["meshes"]:
            if not m["visible"]:
                continue
            v = np.asarray(m["vertices"], float); f = np.asarray(m["faces"], np.int64)
            if not len(f):
                continue
            kinds = np.full(len(f), m["kind"], dtype=object)
            for o in m["objects"]:
                if o.get("bridge") or o.get("grade_deck"):
                    kinds[o["face_start"]:o["face_start"] + o["face_count"]] = m["kind"] + "_deck"
            V.append(v); F.append(f + off); C.append(np.tile(m["color"], (len(f), 1))); K.append(kinds)
            off += len(v)
    return np.vstack(V), np.vstack(F), np.vstack(C), np.concatenate(K)


CROSS_VIEWS = [   # (id, crossing names, title)
    ("interchange", ("Emancipation Hwy", "William St"), "US 1 bypass over William St / VA 3 at the interchange"),
    ("csx_princess_anne", ("CSXT rail", "Princess Anne St"), "CSX viaduct over Princess Anne St"),
    ("csx_caroline", ("CSXT rail", "Caroline St"), "CSX viaduct over Caroline St"),
    ("va3_dixon", ("Blue Gray Pkwy", "Dixon St"), "VA 3 (Blue and Gray Pkwy) over Dixon St"),
    ("va3_csx", ("Blue Gray Pkwy", "CSXT rail"), "VA 3 (Blue and Gray Pkwy) over the CSX line"),
    ("us1_riverside", ("Emancipation Hwy", "Riverside Dr"), "US 1 over Riverside Dr"),
]


def _cross_views(world):
    """Eye-level view along the lower line 40 m from each named crossing, and an elevated oblique (from diagnostics)."""
    from common import read_json, np
    import layers
    gs = read_json(world_root(world) / "greybox/diagnostics.json")["grade_separations"]["crossings"]
    rid = {f"VGIN_RCL:{r['id']}": r["geom"] for r in layers.roads()}
    rid.update({f"NTAD_NARN:{r['id']}": r["geom"] for r in layers.rail()})
    out = []
    for vid, names, title in CROSS_VIEWS:
        c = next((c for c in gs if {c["a"]["name"], c["b"]["name"]} == set(names) and c["decision"].startswith("over")), None)
        if c is None:
            continue
        low = rid.get(":".join(c["lower"].split(":")[:2])); up = rid.get(":".join(c["upper"].split(":")[:2]))
        import shapely as sh
        P = sh.Point(*c["xy"])
        sp = low.project(P)
        d = min(40., low.length - sp) if low.length - sp >= min(40., sp) else -min(40., sp)
        e = low.interpolate(sp + d); e = (e.x, e.y)
        su = up.project(P)
        t = np.subtract(up.interpolate(min(up.length, su + 5)).coords[0], up.interpolate(max(0, su - 5)).coords[0]); t = t / np.linalg.norm(t)
        n = np.array([-t[1], t[0]])
        z = c["dem_z"]
        out.append((f"{vid}_eye", f"{title}  /  lower approach, {abs(d):.0f} m from crossing", (e[0], e[1], "g1.7"), (P.x, P.y, z + 4)))
        o = np.array(c["xy"]) + n * 110 + t * 60
        out.append((f"{vid}_oblique", f"{title}: oblique (+45 m)", (o[0], o[1], z + 45), (P.x, P.y, z + 3)))
    return out


VIEWS = [
    ("ms01_east", "MS01 on William  /  looking east toward Chatham", (-2.862, -9.257, "g1.7"), (205, 94, 10)),
    ("ms06_west", "MS06 on William  /  looking west into generated streets", (-79.157, -47.405, "g1.7"), (-204, -110, 21)),
    ("william_return", "Eastern William Street approach to the retained Market Square streets", (79., 39., "g1.7"), (-20, -10, 13)),
    ("chatham_piers", "Chatham Bridge from the river (+6 m), no matched span count", (330, 40, "w6"), (330, 170, 8)),
    ("csx_river_piers", "CSX river bridge from the river (+6 m), support locations unverified", (560, -580, "w6"), (470, -460, 8)),
    ("us1_river_piers", "US 1 Falmouth bridge from downstream (+8 m), support locations estimated", (-850, 1620, "w8"), (-1010, 1800, 10)),
]


def cmd_views(a):
    """Before (iso_a) / after (geo_b) software renders of the B2 views into docs/phase4c/geography/."""
    import common  # noqa: F401
    from common import np
    from PIL import Image, ImageDraw, ImageFont
    import preview
    import dem
    D = HERE.parents[1] / "docs/phase4c/geography"
    if a.folder:
        if not a.folder.isalnum():
            raise ValueError("use an alphanumeric subfolder name")
        D /= a.folder
    D.mkdir(parents=True, exist_ok=True)
    worlds = [("before", world_root(a.before)), ("after", world_root(a.after))]
    only = set(a.only.split(",")) if a.only else None
    for vid, title, eye, tgt in _cross_views(a.after) + VIEWS:
        if only and vid not in only:
            continue
        cx, cy = tgt[0], tgt[1]
        keys = sorted({f"{i:+03d}_{j:+03d}" for i in range(int(np.floor((cx - 900) / 500)), int(np.floor((cx + 900) / 500)) + 1)
                       for j in range(int(np.floor((cy - 900) / 500)), int(np.floor((cy + 900) / 500)) + 1)})
        panels = []
        for label, root in worlds:
            if vid.startswith(("ms", "william", "chatham")):
                V, F, C, K = preview.load(root / "greybox", selected=set(keys))
            else:
                V, F, C, K = _load_tiles(root / "greybox", keys)
            e = list(eye)
            if isinstance(e[2], str):
                h = float(e[2][1:])
                if e[2][0] == "g":
                    e[2] = float(dem.best(np.array([e[:2]]))[0]) + h
                else:   # above the visible water surface near the eye
                    w = K == "water"; tri = V[F[w]]; c = tri[:, :, :2].mean(1)
                    d = np.hypot(c[:, 0] - e[0], c[:, 1] - e[1])
                    e[2] = (float(tri[d < 30][:, :, 2].mean()) if (d < 30).any() else float(dem.best(np.array([e[:2]]))[0])) + h
            col = preview.shade(V, F, C)
            hi = np.isin(K, ["road_deck", "rail_deck", "road_bridge"])
            col[hi] = np.clip(col[hi] * np.array([1.25, 1.05, 0.85]), 0, 1)   # decks slightly warm
            im, _ = preview.render(V, F, col, e, tgt, fov=66, size=(1000, 600), zbuffer=True)
            panels.append(im)
        out = Image.new("RGB", (2004, 702), (22, 29, 34))
        draw = ImageDraw.Draw(out)
        try:
            heading = ImageFont.truetype("arialbd.ttf", 25)
            small = ImageFont.truetype("arial.ttf", 19)
        except OSError:
            heading = small = ImageFont.load_default()
        draw.text((18, 10), title, font=heading, fill="white")
        for i, im in enumerate(panels):
            out.paste(im, (i * 1004, 64))
            draw.text((i * 1004 + 18, 37), f"{worlds[i][0].upper()}    /    {worlds[i][1].name}", font=small, fill=(179, 210, 226))
        draw.text((18, 671), "Offline greybox   /   Matched cameras   /   Estimated geometry   /   No live collision or lighting", font=small, fill=(205, 213, 224))
        out.save(D / f"b2_{vid}.png")
        print(vid, "ok", flush=True)


def pier_summary(pr):
    return [(d["id"], "grade", d["piers"]) if d.get("grade") else
            (d["id"], d["nbi"][-6:], d["spans"], d["mean_span_m"], d["elevated_part_m"], d["piers"])
            for d in pr.get("decks", [])]


def cmd_summary(a):
    """Short summary of a build's B2 diagnostics."""
    import common  # noqa: F401
    from common import read_json
    from collections import Counter
    g = world_root(a.world) / "greybox"
    dg = read_json(g / "diagnostics.json"); rep = read_json(g / "report.json")
    gs = dg.get("grade_separations", {})
    print("grade stats", json.dumps(gs.get("stats")))
    print("decisions", dict(Counter((c["zone"], c["decision"]) for c in gs.get("crossings", []))))
    pr = dg.get("piers", {})
    print("piers", pr.get("piers"), pier_summary(pr), "rejected", pr.get("rejected"))
    print("visible parapets", dg.get("visible_parapet_segments"), "fascia tiles", dg.get("bridge_fascia_tiles"))
    print("summary", json.dumps(rep["summary"]), "fallback share", rep.get("fallback_share_playable"), json.dumps(rep.get("height_sources", {}).get("play")))
    ramps = [k for k in gs.get("segment_decks", {}) if k.split(":")[1] in ("353546", "353673", "737152", "737154", "737158")]
    print("ramp segments with decks:", ramps)
    print("exit blockers on decks:", [b for b in dg.get("exit_blockers", []) if b["z_ref"] == "deck"])


def cmd_nbi(a):
    import common  # noqa: F401
    import shapely as sh
    import bridges as brm
    import layers
    p = sh.Point(*[float(v) for v in a.xy.split(",")])
    for b in sorted(brm.nbi_structures(), key=lambda b: b["geom"].distance(p)):
        if b["geom"].distance(p) > a.r:
            break
        print(round(b["geom"].distance(p)), b["id"], b["facility"], "|", b["feature"], b.get("main"), b.get("appr"), b.get("length_m"), b["year"])
    for r in layers.roads():
        if r["geom"].distance(p) < 15:
            print("road", r["id"], r["name"], round(r["geom"].distance(p), 1))


def contacts(B):
    """Replay the frozen C0 road probes on local face ranges, without a live editor."""
    from common import read_json, np
    from test_pipeline import point_for_point
    probes = []
    for tile in ("-04_+00", "-03_+00", "-03_+03"):
        for m in read_json(B / f"greybox/tiles/T_{tile}.json")["meshes"]:
            if m["kind"] != "road":
                continue
            tri = np.asarray(m["vertices"])[np.asarray(m["faces"])]
            parts = {o["id"]: tri[o["face_start"]:o["face_start"] + o["face_count"]] for o in m["objects"]}
            for oid, section in parts.items():
                areas = np.cross(section[:, 1] - section[:, 0], section[:, 2] - section[:, 0])[:, 2]
                p = section[areas.argmax()].mean(0)
                hits = sorted((float(d[0]), k) for k, t in parts.items()
                              if len(d := point_for_point(t, p[None])[0]) and abs(d[0]) < .05)
                probes.append(dict(tile=tile, id=oid, point=p.tolist(), hits=hits,
                                   spread_cm=round(100 * (hits[-1][0] - hits[0][0]), 4)))
    multi = [p for p in probes if len(p["hits"]) > 1]
    return dict(road_probes=len(probes), multiple=len(multi), max_spread_cm=max(p["spread_cm"] for p in probes), overlaps=multi)


def cmd_handoff(a):
    """Reconcile every building ID with the frozen A inventory and flag C0 contact differences."""
    from collections import Counter
    from common import read_json, write_json
    builds = [world_root(a.before), world_root(a.world)]
    maps, stats = [], {}
    for B in builds:
        masses = {}
        for path in sorted((B / "greybox/tiles").glob("T_*.json")):
            for m in read_json(path)["meshes"]:
                if not m["kind"].startswith("building"):
                    continue
                for o in m["objects"]:
                    if o["id"] in masses:
                        raise ValueError(f"Duplicate ID {o['id']}")
                    masses[o["id"]] = dict(zone=o["zone"], faces=o["face_count"], tile=path.stem[2:],
                                          mesh=m["name"], collision=m["collision"], source=o["height_src"])
        maps.append(masses)
        stats[B.name] = dict(records=len(masses), zones=dict(Counter(m["zone"] for m in masses.values())),
                             empty=dict(Counter(m["zone"] for m in masses.values() if not m["faces"])),
                             misassigned=dict(Counter(m["zone"] for m in masses.values() if m["collision"] != (m["zone"] == "play"))),
                             road_contacts=contacts(B))
    old, new = maps
    excluded = {o["id"]: o for o in read_json(builds[1] / "greybox/diagnostics.json")["excluded_small_footprints"]}
    restored = [k for k in new if k in old and not old[k]["faces"] and new[k]["faces"]]
    lost = [k for k in old if old[k]["faces"] and k not in new]
    unreconciled = sorted(set(old) ^ (set(new) | set(excluded)))
    c0 = {"-04_+00", "-03_+00", "-03_+03"}
    report = dict(before=a.before, after=a.world, stats=stats, restored=len(restored), excluded=len(excluded), lost=lost,
                  c0_restored=sum(new[k]["tile"] in c0 for k in restored), c0_excluded=sum(v["tile"] in c0 for v in excluded.values()),
                  unreconciled=unreconciled)
    links = {k: dict(before=old.get(k), after=new.get(k), excluded=excluded.get(k)) for k in sorted(set(old) | set(new) | set(excluded))}
    write_json(builds[1] / "b2/handoff.json", dict(report, links=links))
    print(json.dumps({k: v for k, v in report.items() if k != "stats"}))
    for name, st in stats.items():
        st["road_contacts"].pop("overlaps")
        print(name, json.dumps(st))
    if lost or unreconciled:
        raise SystemExit("Review unresolved IDs before seeding")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe"); p.add_argument("--world", default="iso_a"); p.set_defaults(fn=cmd_probe)
    p = sub.add_parser("crossings"); p.add_argument("--world", default="iso_a"); p.add_argument("--out", default="")
    p.add_argument("-v", "--verbose", action="store_true"); p.set_defaults(fn=cmd_crossings)
    p = sub.add_parser("rail"); p.add_argument("--world", default="iso_a"); p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--at", nargs="*", default=[], type=lambda v: tuple(float(t) for t in v.split(",")))
    p.set_defaults(fn=cmd_rail)
    p = sub.add_parser("seam"); p.add_argument("--world", default="iso_a"); p.add_argument("--out", default="")
    p.set_defaults(fn=cmd_seam)
    p = sub.add_parser("shore"); p.add_argument("--world", default="iso_a"); p.add_argument("--out", default="")
    p.set_defaults(fn=cmd_shore)
    p = sub.add_parser("reach"); p.add_argument("--world", default="iso_a"); p.add_argument("--out", default="")
    p.add_argument("--centre", default=""); p.add_argument("--size", default="500"); p.add_argument("--name", default="")
    p.set_defaults(fn=cmd_reach)
    p = sub.add_parser("heights"); p.add_argument("--world", default="iso_a"); p.add_argument("--out", default="")
    p.set_defaults(fn=cmd_heights)
    p = sub.add_parser("nbi"); p.add_argument("xy"); p.add_argument("--r", type=float, default=200.0); p.set_defaults(fn=cmd_nbi, world="")
    p = sub.add_parser("summary"); p.add_argument("--world", default="geo_b"); p.set_defaults(fn=cmd_summary)
    p = sub.add_parser("handoff"); p.add_argument("--world", required=True); p.add_argument("--before", default="iso_a"); p.set_defaults(fn=cmd_handoff)
    p = sub.add_parser("views"); p.add_argument("--before", default="iso_a"); p.add_argument("--after", default="geo_b")
    p.add_argument("--only", default=""); p.add_argument("--folder", default=""); p.set_defaults(fn=cmd_views)
    a = ap.parse_args()
    if a.cmd == "views":
        a.world = a.after
    if a.cmd != "probe" and getattr(a, "world", None):
        os.environ.setdefault("PHASE4C_OUT", str(world_root(a.world)))
    sys.path.insert(0, str(HERE))
    a.fn(a)


if __name__ == "__main__":
    main()
