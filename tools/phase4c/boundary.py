"""Draft playable boundary (River / US 1 / VA 3) and exit inventory.

Outputs (Saved/phase4c/boundary/):
  boundary.geojson   playable polygon, inner face, corridors, bank line, water (local m + lon/lat copy)
  exits.json         every crossing of the playable edge with stable ID, level, source and treatment
  boundary_report.json  area, perimeter, checks
All geometry here is DRAFT / PROPOSED. Nothing is an owner decision.
"""
import json

import common  # noqa: F401
import shapely as sh
from shapely.geometry import mapping

import layers
from common import OUT, np, to_lonlat, write_json

BD = OUT / "boundary"
LANE = 3.5      # m per lane (estimate)
EDGE = 3.0      # outer shoulder / far sidewalk allowance (estimate)
MEDIAN_FILL = 30  # close medians up to ~2x this (m)


def water():
    polys = [w for w in layers.water_nhd()]
    # River = NHD Area StreamRiver (460) and Rapids (431) polygons; canals (336) and ponds stay inland.
    river = [w for w in polys if "area" in w["layer"] and w["props"].get("FTYPE") in (460, 431)]
    g = sh.union_all([w["geom"] for w in river]).buffer(0)
    allw = sh.union_all([w["geom"] for w in polys]).buffer(0)
    return g, allw, river


def corridor_geom(segs):
    parts = []
    for r in segs:
        lanes = r["lanes"] or 2
        dual = (r["dual"] or "N") == "Y"
        # Divided roads carry one carriageway per line; undivided carry both directions.
        half = lanes * LANE / 2 + EDGE
        parts.append(r["geom"].buffer(half, cap_style="flat"))
    g = sh.union_all(parts)
    return g.buffer(MEDIAN_FILL, join_style="round").buffer(-MEDIAN_FILL, join_style="round")


def refine_reach(reach, other_water, inner, cell=2.0):
    """Shoreline from the 2022 3DEP hydro-flattened surface, seeded by the NHD reach.

    Water = DEM <= local water level + 0.3 m, connected to the NHD reach core, where the local level is the
    minimum DEM inside the NHD reach within ~40 m (handles stepped levels at the Falmouth rapids).
    NHD cells clearly above water (> level + 1.5 m) near the shore are removed. Result keeps islands as holes.
    """
    import dem
    from scipy import ndimage as ndi
    x0, y0, x1, y1 = reach.buffer(80).bounds
    xs = np.arange(x0, x1, cell) + cell / 2
    ys = np.arange(y1, y0, -cell) - cell / 2
    X, Y = np.meshgrid(xs, ys)
    xy = np.column_stack([X.ravel(), Y.ravel()])
    Z = dem.best(xy).reshape(X.shape)
    inr = sh.contains_xy(reach, X, Y)
    core = sh.contains_xy(reach.buffer(-6), X, Y)
    zin = np.where(inr, Z, np.inf)
    rad = int(40 / cell)
    wl = ndi.minimum_filter(np.where(np.isfinite(zin), zin, 1e9), size=2 * rad + 1)
    wl = np.where(wl > 1e8, np.nan, wl)
    water = np.isfinite(wl) & (Z <= wl + 0.3)
    lab, n = ndi.label(water)
    keep_ids = np.unique(lab[core & water])
    keep_ids = keep_ids[keep_ids > 0]
    water = np.isin(lab, keep_ids)
    up_bank = inr & np.isfinite(wl) & (Z > wl + 1.5) & ~sh.contains_xy(reach.buffer(-40), X, Y)
    final = (inr & ~up_bank) | water
    final = ndi.binary_opening(ndi.binary_closing(final, iterations=2), iterations=1)

    def vec(mask):
        boxes = []
        for r in range(mask.shape[0]):
            row = mask[r]
            if not row.any():
                continue
            d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
            st, en = np.where(d == 1)[0], np.where(d == -1)[0]
            yt = ys[r] + cell / 2
            for a, b in zip(st, en):
                boxes.append(sh.box(xs[a] - cell / 2, yt - cell, xs[b - 1] + cell / 2, yt))
        return sh.union_all(boxes).buffer(0) if boxes else sh.GeometryCollection()
    poly = vec(final).simplify(1.0)
    poly = poly.difference(other_water.buffer(1)) if not other_water.is_empty else poly
    poly = max(sh.get_parts(poly), key=lambda p: p.intersection(reach).area)
    stats = dict(cell_m=cell, nhd_reach_m2=round(reach.area), dem_reach_m2=round(poly.area),
                 added_m2=round(poly.difference(reach).area), removed_m2=round(reach.difference(poly).area),
                 water_level_range_m=[round(float(np.nanmin(wl[inr])), 2), round(float(np.nanmax(wl[inr])), 2)])
    return poly, stats


def far_ends(L, wet, reach, inner, label):
    """Far water edge of a bridge line and the far abutment found from class-17 LiDAR returns (owner rule D1)."""
    import bridges
    out = []
    # one far water edge per line: the wet-piece endpoint farthest from the inner face (> 40 m out)
    cands = []
    for w in sh.get_parts(L.intersection(wet)):
        if w.geom_type != "LineString" or w.length <= 5 or not w.intersects(reach.buffer(30)):
            continue
        for c in (w.coords[0], w.coords[-1]):
            cands.append((sh.Point(c).distance(inner), sh.Point(c), w))
    if not cands:
        return out
    dist, far, w = max(cands, key=lambda t: t[0])
    if dist <= 40:
        return out
    sf = L.project(far)
    s_first = L.project(min(cands, key=lambda t: t[0])[1])   # first (near) water edge of this crossing
    d = 1 if L.interpolate(min(L.length, sf + 10)).distance(inner) > L.interpolate(max(0, sf - 10)).distance(inner) else -1
    ab = bridges.abutment(L, sf, d)
    wd = bridges.deck_width(L, sel=w.buffer(20))
    half = (wd["width_m"] / 2 + abs(wd["centre_offset_m"]) + 0.5) if wd else 8.0
    out.append(dict(label=label, s_water=sf, s_first=s_first, dir=d, abut=ab, width=wd, half=half,
                    water_pt=far, abut_pt=L.interpolate(ab["s"])))
    return out


def clip_far(segs, wet, reach, inner, label):
    """Mask (flat-capped 60 m band) around the mainline, cut at the FAR ABUTMENT where it crosses the reach.
    Returns (mask, deck approach polygons between far water edge and far abutment, abutment records)."""
    from shapely.ops import linemerge, substring
    merged = linemerge(sh.union_all([r["geom"] for r in segs]))
    keep, approaches, recs = [], [], []
    for L in sh.get_parts(merged):
        lo, hi = 0.0, L.length
        for e in far_ends(L, wet, reach, inner, label):
            sa = e["abut"]["s"]
            if e["dir"] > 0:
                hi = min(hi, sa)
            else:
                lo = max(lo, sa)
            # whole deck from the first water edge to the far abutment (covers land crossed between channels)
            a, b = sorted((e["s_first"], sa))
            seg = substring(L, max(0, a - 5), b)
            approaches.append(seg.buffer(e["half"], cap_style="flat"))
            recs.append(e)
        if hi - lo > 1:
            keep.append(substring(L, lo, hi))
    return sh.union_all([k.buffer(60, cap_style="flat") for k in keep]), approaches, recs


def river_bridge_approaches(roads, mainline_ids, wet, reach, inner):
    """Non-mainline road bridges across the reach (Chatham): far approach from far water edge to far abutment."""
    from shapely.ops import linemerge, substring
    names = sorted({r["name"] for r in roads if r["id"] not in mainline_ids and r["name"]
                    and r["geom"].intersection(reach).length > 30})
    polys, recs = [], []
    for nm in names:
        L0 = linemerge(sh.union_all([r["geom"] for r in roads if r["name"] == nm and r["id"] not in mainline_ids]))
        for L in sh.get_parts(L0):
            if L.intersection(reach).length <= 30:
                continue
            for e in far_ends(L, wet, reach, inner, nm):
                a, b = sorted((e["s_first"], e["abut"]["s"]))
                polys.append(substring(L, max(0, a - 5), b).buffer(e["half"], cap_style="flat"))
                recs.append(e)
    return polys, recs


def shore_uncertainty(far_shore, river, nhd):
    """Flag far-shore stretches where the DEM-refined edge is doubtful or disagrees with NHD by > 10 m."""
    import dem
    segs, n_all, n_bad = [], 0, 0
    nhd_b = nhd.boundary
    reasons = {"edge_up_bank_gt2m": 0, "landward_8m_at_water_level": 0, "nhd_offset_gt10m": 0}
    for l in sh.get_parts(far_shore):
        if l.geom_type != "LineString" or l.length < 5:
            continue
        for s in np.arange(0, l.length, 25.0):
            a = np.array(l.interpolate(s).coords[0])
            t = np.subtract(l.interpolate(min(l.length, s + 2)).coords[0], l.interpolate(max(0.0, s - 2)).coords[0])
            n = np.array([-t[1], t[0]]) / (np.linalg.norm(t) + 1e-9)
            if not river.contains(sh.Point(*(a + n * 10))):
                n = -n
            zw = np.nanmin(dem.best(np.array([a + n * 15, a + n * 25])))
            ze, zl = dem.best(np.array([a, a - n * 8]))
            n_all += 1
            bad = []
            if ze - zw > 2.0:
                bad.append("edge_up_bank_gt2m")
            if zl - zw < 0.15:
                bad.append("landward_8m_at_water_level")
            if nhd_b.distance(sh.Point(*a)) > 10:
                bad.append("nhd_offset_gt10m")
            if bad:
                n_bad += 1
                for b in bad:
                    reasons[b] += 1
                segs.append(sh.LineString([l.interpolate(max(0.0, s - 12.5)).coords[0], l.interpolate(min(l.length, s + 12.5)).coords[0]]))
    g = sh.union_all(segs) if segs else sh.GeometryCollection()
    return dict(geom=g, summary=dict(samples_25m=n_all, uncertain=n_bad, share=round(n_bad / max(1, n_all), 3), reasons=reasons,
                                     rule="far-shore sample (DEM-refined) flagged if edge >2 m above water surface, ground 8 m landward still at "
                                          "water level, or > 10 m from the NHD shoreline"))


def main():
    BD.mkdir(parents=True, exist_ok=True)
    roads = layers.roads()
    ring, fps = layers.pilot()
    pc = ring.centroid
    us1 = [r for r in roads if layers.route_class(r) == "US1"]
    va3 = [r for r in roads if layers.route_class(r) == "VA3"]
    river, allwater, river_recs = water()

    # 1. Inner face from mainline centerlines + river polygon edge.
    net = sh.union_all([r["geom"] for r in us1 + va3] + [river.boundary])
    faces = list(sh.get_parts(sh.polygonize(sh.get_parts(net))))
    inner = [f for f in faces if f.contains(pc)]
    assert len(inner) == 1, "no closed face around Market Square"
    inner = inner[0]

    # 2. Owner rule (13 Dec 2026): the river reach between the US 1 and VA 3 crossings, with its islands,
    #    is playable; the edge runs along the FAR shoreline. Reach = river faces split off by the mainline
    #    bridge centrelines that share the near bank with the inner face.
    river_faces = [f for f in faces if river.contains(f.representative_point())]
    reach_faces = [f for f in river_faces if f.boundary.intersection(inner.boundary.buffer(0.5)).length > 100]
    assert reach_faces, "no river reach adjoining the inner face"
    reach_raw = sh.union_all(reach_faces).buffer(0)
    reach_raw = max(sh.get_parts(reach_raw), key=lambda p: p.area)
    reach_nhd = sh.Polygon(reach_raw.exterior)
    # 2b. Refine the shoreline with the hydro-flattened 3DEP DEM; keep it between the two mainline crossings
    #     (other river faces are excluded) and away from the canal/ponds.
    other_river = river.difference(reach_nhd.buffer(0.5))
    wet, refine_stats = refine_reach(reach_raw, allwater.difference(river), inner)  # NHD islands stay land unless DEM is at water level
    wet = wet.difference(other_river.buffer(2)).buffer(0)
    wet = max(sh.get_parts(wet), key=lambda p: p.intersection(reach_nhd).area)
    reach = sh.Polygon(wet.exterior)                     # fill island holes
    islands = [sh.Polygon(h) for h in wet.interiors if sh.Polygon(h).area > 200]
    water_reach = sh.Polygon(wet.exterior, [i.exterior.coords for i in islands])

    # 3. Corridors to the outer shoulder / far sidewalk. Mainlines are cut at the far shoreline where they
    #    cross the reach, so bridge corridors stop at the far bank instead of continuing into Stafford.
    wet_all = sh.union_all([river, wet]).buffer(0)
    keep_us1, ap_us1, ab_us1 = clip_far(us1, wet_all, reach, inner, "US 1")
    keep_va3, ap_va3, ab_va3 = clip_far(va3, wet_all, reach, inner, "VA 3")
    mainline_ids = {r["id"] for r in us1 + va3}
    ap_other, ab_other = river_bridge_approaches(roads, mainline_ids, wet_all, reach, inner)
    # beyond the far shoreline only the deck footprint up to the far abutment is playable (owner rule D1)
    region = sh.union_all([inner.buffer(80), reach, *ap_us1, *ap_va3])
    cor_us1 = corridor_geom(us1).intersection(keep_us1).intersection(region)
    cor_va3 = corridor_geom(va3).intersection(keep_va3).intersection(region)
    cor_us1 = sh.union_all([cor_us1, *[a.intersection(keep_us1.buffer(1)) for a in ap_us1]]).buffer(0)
    cor_va3 = sh.union_all([cor_va3, *[a.intersection(keep_va3.buffer(1)) for a in ap_va3]]).buffer(0)
    approach_other = sh.union_all(ap_other) if ap_other else sh.GeometryCollection()
    play = sh.union_all([inner, reach, cor_us1, cor_va3, approach_other]).buffer(0)
    abuts = ab_us1 + ab_va3 + ab_other
    play = max(sh.get_parts(play), key=lambda p: p.area if p.contains(pc) else 0)
    cors = sh.union_all([cor_us1, cor_va3, approach_other])
    # fill holes (medians, ponds, gaps) EXCEPT opposite-bank land enclosed between the reach and a bridge approach
    # (e.g. the far-bank tongue beside the US 1 deck): that stays scenery, as a walled interior ring (owner D1)
    keep_holes = [h for h in play.interiors
                  if sh.Polygon(h).distance(inner) > 15 and sh.Polygon(h).difference(cors.buffer(15)).area > 200]
    play = sh.Polygon(play.exterior, [h.coords for h in keep_holes])
    assert play.contains(ring), "pilot ring not inside playable polygon"
    river_in = water_reach.intersection(play)
    edge = play.boundary   # exterior + opposite-land interior rings
    far_shore = edge.intersection(reach.boundary.buffer(0.75)).difference(cors.buffer(1))
    over_water = edge.intersection(reach.buffer(-0.75))
    edge_land = edge.difference(reach.buffer(0.75))
    near_bank = inner.boundary.intersection(river.boundary.buffer(0.75))
    inland_water = allwater.difference(river).intersection(play)
    shore = shore_uncertainty(far_shore, water_reach, river)

    # 4. Crossings (now at the far shoreline for the river bridges).
    # ground under the approach decks beyond the far water edge is scenery (only the deck is playable):
    # those ground strips are closed by under-deck walls on the far shoreline (greybox) and crossings there are not exits
    ap_all = sh.union_all([*ap_us1, *ap_va3, *ap_other]) if (ap_us1 or ap_va3 or ap_other) else sh.GeometryCollection()
    under_deck = ap_all.difference(reach.buffer(1)).difference(inner.buffer(1)).intersection(play)
    under_deck_walls = reach.boundary.intersection(ap_all).difference(inner.buffer(40))
    exits, dropped = crossings(play, roads, us1, va3, river, reach, abuts, under_deck)
    import dem
    abut_rep = []
    for e in abuts:
        p = e["abut_pt"]
        zg = float(dem.best(np.array([[p.x, p.y]]))[0])
        abut_rep.append(dict(bridge=e["label"], abut_xy=[round(p.x, 1), round(p.y, 1)], water_edge_xy=[round(e["water_pt"].x, 1), round(e["water_pt"].y, 1)],
                             extension_beyond_water_m=e["abut"]["extension_m"], class17_returns=e["abut"]["returns"], evidence=e["abut"]["evidence"],
                             ground_z_at_abutment=round(zg, 2), deck_width=e["width"], approach_half_width_m=round(e["half"], 2)))

    rep = dict(
        status="DRAFT - proposed boundary, not an owner decision",
        rule="Owner scope 13 Dec 2026: playable = land enclosed by US 1, VA 3 and the near bank, plus the whole river reach "
             "and islands between the US 1 and VA 3 crossings; edge on the far shoreline; land beyond is scenery-only.",
        frame="local tmerc (see coordinates.json)",
        area_m2=round(play.area), area_km2=round(play.area / 1e6, 3),
        land_km2=round(play.difference(river).area / 1e6, 3), river_in_playable_km2=round(river_in.area / 1e6, 3),
        islands=len(islands), islands_m2=round(sum(i.area for i in islands)),
        perimeter_m=round(play.length), far_shore_length_m=round(far_shore.length),
        bridge_edge_over_water_m=round(over_water.length),
        land_edge_length_m=round(edge_land.length), near_bank_length_m=round(near_bank.length),
        far_shore_uncertain=shore["summary"],
        shoreline_source="NHD large-scale reach refined to the 3DEP hydro-flattened water surface (+0.3 m) at 2 m; "
                         "uncertain stretches flagged; ESTIMATE pending owner/site check",
        shoreline_refinement=refine_stats,
        inner_face_area_km2=round(inner.area / 1e6, 3),
        closed=play.is_valid and play.geom_type == "Polygon",
        contains_market_square=bool(play.contains(ring)),
        min_distance_pilot_to_edge_m=round(play.exterior.distance(ring), 1),
        bounds=[round(v, 1) for v in play.bounds],
        inland_water_m2=round(inland_water.area),
        river_source="USGS NHD large-scale Area/Waterbody (retrieved 2026-12-13)",
        river_features=[w["props"] for w in river_recs][:20],
        corridor_rule=f"each mainline carriageway buffered lanes*{LANE}/2+{EDGE} m (VDOT lane count; estimate), medians < {2*MEDIAN_FILL} m closed, "
                      "limited to 80 m from the inner face on land and cut at the far shoreline on the river bridges",
        water_rule="Owner D3 (13 Dec 2026): players may walk into the river and underwater on a continuous ESTIMATED bed; the water "
                   "surface has no collision; no shore collars; islands as-is (D2); no swimming or boating yet. Outer limits unchanged.",
        opposite_land_holes=[dict(area_m2=round(sh.Polygon(h).area), xy=[round(sh.Polygon(h).representative_point().x, 1),
                                                                         round(sh.Polygon(h).representative_point().y, 1)])
                             for h in keep_holes],
        far_abutments=abut_rep,
        far_abutment_rule="Owner D1 (13 Dec 2026): road bridges (US 1, VA 3, Chatham) are playable to the FAR ABUTMENT = end of 2022 3DEP "
                          "class-17 (bridge deck) returns along the centreline; only the deck footprint beyond the far shoreline is playable.",
        dropped_exits=dropped,
        exits=len(exits),
        exits_by_kind={k: sum(e["kind"] == k for e in exits) for k in sorted({e["kind"] for e in exits})},
    )
    feats = []
    for name, g, extra in [("playable_draft", play, {}), ("inner_face", inner, {}),
                           ("corridor_us1", cor_us1, {}), ("corridor_va3", cor_va3, {}),
                           ("far_shore_edge", far_shore, {}), ("land_edge", edge_land, {}),
                           ("bridge_edge_over_water", over_water, {}), ("river_reach", water_reach, {}),
                           ("islands", sh.MultiPolygon(islands) if islands else sh.GeometryCollection(), {}),
                           ("near_bank", near_bank, {}), ("far_shore_uncertain", shore["geom"], {}),
                           ("river_nhd", river.intersection(play.buffer(4000)), {}),
                           ("inland_water", inland_water, {}), ("river_reach_nhd", reach_nhd, {}),
                           ("bridge_far_approaches", sh.union_all([*ap_us1, *ap_va3, *ap_other]).intersection(play), {}),
                           ("far_abutments", sh.MultiPoint([e["abut_pt"] for e in abuts]) if abuts else sh.GeometryCollection(), {}),
                           ("under_deck_ground", under_deck, {}), ("under_deck_walls", under_deck_walls, {})]:
        feats.append(dict(type="Feature", properties=dict(name=name, **extra), geometry=mapping(g)))
    write_json(BD / "boundary_local.geojson", dict(type="FeatureCollection", crs_note="local tmerc meters", features=feats), compact=True)
    ll = [dict(f, geometry=mapping(sh.transform(sh.geometry.shape(f["geometry"]), lambda a: to_lonlat(a))))
          for f in feats[:11]]
    write_json(BD / "boundary_wgs84.geojson", dict(type="FeatureCollection", features=ll), compact=True)
    write_json(BD / "exits.json", exits)
    write_json(BD / "boundary_report.json", rep)
    print(json.dumps(rep, indent=1)[:2500])


TREAT = {
    "river_bridge": ("Whole bridge walkable to the far abutment; road continues as scenery beyond it",
                     "Blocker across full deck width + parapet returns at the FAR ABUTMENT (owner decision D1, 13 Dec 2026; abutment from LiDAR)"),
    "mainline_bridge": ("Boundary highway bridge walkable to the far abutment; highway continues as scenery",
                        "Blocker across full deck at the FAR ABUTMENT (owner decision D1); corridor ownership ends there"),
    "mainline": ("Boundary highway continues beyond the junction as scenery", "Blocker across carriageways and shoulders at corridor end (OWNER GATE at interchange)"),
    "rail_bridge": ("Rail bridge visible across the whole reach; track continues as scenery beyond the far bank",
                    "Blocker at the far abutment; rail deck itself not walkable (blockers at both abutments, OWNER GATE)"),
    "road_at_grade": ("Road ribbon and buildings continue as scenery beyond the far sidewalk", "Blocking volume across road at outer edge; preserve travel along boundary sidewalk"),
    "road_over": ("Overpass deck visible; playable on deck only to outer parapet edge", "Blocker at outer edge of boundary corridor on the deck"),
    "road_under": ("Underpass portal visible, road continues as scenery", "Blocker at near face of overhead structure (portal); verify clearance from below"),
    "ramp": ("Ramp visible as scenery", "Blocker at ramp gore; no access to ramp beyond corridor"),
    "rail": ("Track and ballast continue as scenery", "Blocker along right-of-way at edge; no access along tracks beyond edge"),
    "trail": ("Path continues visually", "Blocker at edge with trail-end barrier; OWNER GATE whether trails extend"),
}


def crossings(play, roads, us1, va3, river, reach, abuts, under_deck=None):
    edge = play.exterior
    abut_pts = [e["abut_pt"] for e in abuts]
    dropped = []
    under_deck = under_deck if under_deck is not None else sh.GeometryCollection()
    mainline_ids = {r["id"] for r in us1 + va3}
    main = sh.union_all([r["geom"] for r in us1 + va3])
    main_nodes = sh.MultiPoint([c for r in us1 + va3 for c in (r["geom"].coords[0], r["geom"].coords[-1])])
    bridges = layers.bridges()
    raw = []
    for r in roads:
        g = r["geom"]
        if not g.intersects(edge):
            continue
        for p in sh.get_parts(g.intersection(edge)):
            pt = p if p.geom_type == "Point" else p.centroid
            mt = r["mtfcc"]
            if r["id"] in mainline_ids:
                mt = "MAINLINE"
            raw.append(dict(src="VGIN_RCL", sid=r["id"], name=r["name"], mtfcc=mt, route=r["route"], pt=pt, geom=g))
    for r in layers.rail():
        if r["geom"].intersects(edge):
            for p in sh.get_parts(r["geom"].intersection(edge)):
                pt = p if p.geom_type == "Point" else p.centroid
                raw.append(dict(src="NTAD_NARN", sid=r["id"], name=f"{r['props'].get('RROWNER1')} rail", mtfcc="RAIL",
                                route="", pt=pt, geom=r["geom"]))
    # Trails/footways from the local Overture extract (ODbL; reference for crossing locations only).
    try:
        raw += overture_paths(edge)
    except Exception as e:
        print("overture paths skipped:", e)
    # Keep only real departures: path crosses the edge at > 30 deg and continues >= 15 m outside.
    play = sh.Polygon(edge)
    # VGIN splits streets into short segments (e.g. at the city line mid-river), so test departures
    # against the whole same-named network, not the single segment.
    named = {}
    for r in roads:
        if r["name"]:
            named.setdefault(r["name"], []).append(r["geom"])
    named = {k: sh.union_all(v) for k, v in named.items()}
    # same VDOT route carries renamed continuations (e.g. William St -> Kings Hwy on the Chatham Bridge)
    by_route = {}
    for r in roads:
        if r["route"]:
            by_route.setdefault(r["route"], []).append(r["geom"])
    by_route = {k: sh.union_all(v) for k, v in by_route.items()}
    rid_route = {r["id"]: r["route"] for r in roads}
    for c in raw:
        if c["src"] == "VGIN_RCL" and c["name"] in named and rid_route.get(c["sid"]) in by_route:
            c["net"] = sh.union_all([named[c["name"]], by_route[rid_route[c["sid"]]]])
    kept = []
    for c in raw:
        g, pt = c["geom"], c["pt"]
        if c["mtfcc"] != "MAINLINE" and under_deck.buffer(2).contains(pt) and all(p.distance(pt) > 25 for p in abut_pts):
            dropped.append(dict(source=c["src"], sid=str(c["sid"]), name=c["name"], xy=[round(pt.x, 1), round(pt.y, 1)],
                                reason="passes under the elevated bridge approach deck beyond the far shore (ground there is scenery; "
                                       "closed by the under-deck wall), not an exit"))
            continue
        net = c.get("net") or (named.get(c["name"], g) if c["src"] == "VGIN_RCL" else g)
        s_e, s_g = edge.project(pt), g.project(pt)
        te = np.subtract(edge.interpolate(s_e + 4).coords[0], edge.interpolate(s_e - 4).coords[0])
        tg = np.subtract(g.interpolate(min(g.length, s_g + 4)).coords[0], g.interpolate(max(0, s_g - 4)).coords[0])
        cosang = abs(np.dot(te, tg)) / (np.linalg.norm(te) * np.linalg.norm(tg) + 1e-9)
        outside = net.intersection(pt.buffer(60)).difference(play).length
        c["angle"] = round(float(np.degrees(np.arccos(min(1, cosang)))))
        if c["mtfcc"] == "MAINLINE":
            # mainline segments are short between nodes: test the whole route network near the crossing
            if main.intersection(pt.buffer(60)).difference(play).length >= 25:
                kept.append(c)
        elif c["angle"] > 30 and outside >= 15:
            # the path must also lead into playable LAND (not only touch the edge from the far bank / water)
            # A far-bank path that only touches the edge, or whose inside part is river water, does not lead
            # into the playable area and is not an exit. Rail bridges legitimately cross the water.
            inside = net.intersection(pt.buffer(60)).intersection(play.buffer(-0.5))
            wet_part = inside.intersection(reach.buffer(2)).length
            at_abut = any(p.distance(pt) < 25 for p in abut_pts)
            spurious = c["mtfcc"] != "RAIL" and not at_abut and (inside.length < 1 or wet_part > 0.8 * inside.length)
            if not spurious:
                kept.append(c)
            else:
                dropped.append(dict(source=c["src"], sid=str(c["sid"]), name=c["name"], xy=[round(pt.x, 1), round(pt.y, 1)],
                                    reason=f"inside part within 60 m: {inside.length:.1f} m, of which {wet_part:.1f} m in the river "
                                           "(touches the edge from the far bank; not an exit)"))
    raw = kept
    # group by name within 60 m
    groups = []
    for c in sorted(raw, key=lambda c: (c["name"], c["pt"].x)):
        for g in groups:
            same = g["name"] == c["name"] or (g["items"][0]["mtfcc"] == c["mtfcc"] == "MAINLINE")
            if same and min(p.distance(c["pt"]) for p in g["pts"]) < 60:
                g["items"].append(c); g["pts"].append(c["pt"]); break
        else:
            groups.append(dict(name=c["name"], items=[c], pts=[c["pt"]]))
    exits = []
    for g in groups:
        items = g["items"]
        pt = sh.MultiPoint(g["pts"]).centroid
        items.sort(key=lambda i: i["mtfcc"] != "MAINLINE")   # a group with a mainline item is a mainline exit
        mt = items[0]["mtfcc"]
        nets = [i.get("net") or (named.get(i["name"], i["geom"]) if i["src"] == "VGIN_RCL" else i["geom"]) for i in items]
        on_water = river.buffer(15).contains(pt) or any(river.intersects(n.intersection(pt.buffer(80))) for n in nets)
        near_br = [b for b in bridges if b["geom"].distance(pt) < 120]
        noded = main_nodes.distance(pt) < 25 or any(main_nodes.distance(sh.Point(i["geom"].coords[k])) < 2 and
                                                    sh.Point(i["geom"].coords[k]).distance(pt) < 120
                                                    for i in items for k in (0, -1))
        crosses_main = any(i["geom"].intersects(main) for i in items)
        at_abut = any(p.distance(pt) < 25 for p in abut_pts)
        if mt == "MAINLINE":
            kind = "mainline_bridge" if at_abut or on_water or river.intersects(items[0]["geom"]) else "mainline"
        elif mt not in ("RAIL", "FOOTWAY", "PATH", "CYCLEWAY", "STEPS", "TRACK", "S1630") and at_abut:
            kind = "river_bridge"
        elif mt == "RAIL":
            kind = "rail" if not on_water else "rail_bridge"
        elif mt in ("FOOTWAY", "PATH", "CYCLEWAY", "STEPS", "TRACK"):
            kind = "trail"
        elif mt == "S1630":
            kind = "ramp"
        elif on_water:
            kind = "river_bridge"
        elif noded or not crosses_main:
            kind = "road_at_grade"
        else:
            kind = "road_grade_separated"
        level, lev_src = "at grade", "VGIN node shared with mainline (heuristic)"
        if kind in ("river_bridge", "mainline_bridge"):
            level, lev_src = "bridge deck at far abutment", "3DEP class-17 deck returns end here; deck profile from LiDAR (greybox)"
        elif kind == "rail_bridge":
            level, lev_src = "rail bridge deck (not walkable)", "crosses the river reach; deck profile from LiDAR class 17"
        elif kind == "mainline":
            level, lev_src = "boundary road continues beyond junction", "VGIN mainline leaves the corridor"
        elif kind in ("road_grade_separated", "rail", "trail", "ramp"):
            # Evidence 1: bare-earth DEM dip (a structure leaves a gap in the upper road's ground profile).
            dipres = dem_dip(items, main, pt)
            # Evidence 2: NBI record naming the full street (never ramps: "X To Y" names mislead).
            core = street_core(g["name"]) if kind != "ramp" else ""
            over = [b for b in near_br if core and core in b["facility"].upper()]
            under = [b for b in near_br if core and core in b["feature"].upper()]
            if kind == "rail":
                over = [b for b in near_br if "RAIL" in b["facility"].upper() or "CSX" in b["facility"].upper()]
                under = [b for b in near_br if any(k in b["feature"].upper() for k in ("RAIL", "CSX", "RR", "RF&P"))]
            if dipres and dipres["result"] in ("under", "over"):
                level = f"{dipres['result']} boundary road"
                lev_src = f"3DEP bare-earth dip: boundary road {dipres['dip_main']} m, exit {dipres['dip_exit']} m"
                if (dipres["result"] == "under" and under) or (dipres["result"] == "over" and over):
                    b = (under or over)[0]
                    lev_src += f"; confirmed by NBI {b['id']} {b['facility']} over {b['feature']}"
            elif over or under:
                b = (over or under)[0]
                level = "over boundary road" if over else "under boundary road"
                lev_src = f"NBI {b['id']} {b['facility']} over {b['feature']} (no DEM dip confirmation)"
            elif dipres and dipres["result"] == "at_grade":
                level, lev_src = "at grade (DEM shows no structure)", f"3DEP dips {dipres['dip_main']} / {dipres['dip_exit']} m"
            else:
                level = "grade-separated, direction UNKNOWN" if kind == "road_grade_separated" else "UNKNOWN"
                lev_src = "no DEM dip evidence or NBI match" + (f" (dips {dipres['dip_main']} / {dipres['dip_exit']} m)" if dipres else "")
            if kind == "road_grade_separated":
                kind = "road_over" if level.startswith("over") else "road_under" if level.startswith("under") else "road_at_grade" if level.startswith("at grade") else "road_under"
        vis, col = TREAT.get(kind, ("?", "?"))
        sids = sorted({str(i["sid"]) for i in items})
        x = dict(id=f"X-{kind.split('_')[0].upper()[:4]}-{items[0]['src'].split('_')[0]}-{sids[0]}",
                 kind=kind, name=g["name"] or "(unnamed)", level=level, level_source=lev_src,
                 source=items[0]["src"], source_ids=sids, local_xy=[round(pt.x, 1), round(pt.y, 1)],
                 lonlat=[round(v, 7) for v in to_lonlat(np.array([pt.x, pt.y]))],
                 nearby_nbi=[f"{b['id']}: {b['facility']} over {b['feature']} ({b['year']})" for b in near_br][:3],
                 visual_treatment=vis, collision_treatment=col,
                 confidence="medium" if kind in ("road_at_grade", "river_bridge") else "low",
                 owner_gate=kind in ("river_bridge", "mainline_bridge", "rail_bridge", "mainline", "ramp", "trail",
                                     "road_under", "road_over", "rail") or "UNKNOWN" in level,
                 status="PROPOSED")
        exits.append(x)
    # bridge sidewalks / paths ending at a far abutment are part of that bridge exit (one blocker covers the deck)
    bridge_x = [e for e in exits if e["kind"] in ("river_bridge", "mainline_bridge")]
    for e in [e for e in exits if e["kind"] == "trail"]:
        hit = [b for b in bridge_x if np.hypot(b["local_xy"][0] - e["local_xy"][0], b["local_xy"][1] - e["local_xy"][1]) < 30]
        if hit:
            hit[0].setdefault("merged_paths", []).append(e["source_ids"][0])
            dropped.append(dict(source=e["source"], sid=e["source_ids"][0], name=e["name"], xy=e["local_xy"],
                                reason=f"bridge sidewalk/path at the far abutment, merged into {hit[0]['kind']} exit"))
            exits.remove(e)
    ids = [e["id"] for e in exits]
    for i, e in enumerate(exits):  # make IDs unique but stable
        if ids.count(e["id"]) > 1:
            e["id"] += "-" + str(sum(1 for f in exits[:i] if f["id"].startswith(e["id"])) + 1)
    return sorted(exits, key=lambda e: e["id"]), dropped


def street_core(name):
    """'Dixon St' -> 'DIXON'; multiword cores kept ('Mary Washington Blvd' -> 'MARY WASHINGTON')."""
    words = (name or "").upper().split()
    sfx = {"ST", "AVE", "RD", "DR", "BLVD", "HWY", "PKWY", "LN", "CT", "PL", "WAY", "CIR"}
    while words and words[-1] in sfx:
        words.pop()
    return " ".join(words) if words and len(" ".join(words)) >= 4 else ""


def dem_dip(items, main, pt):
    """Compare bare-earth DEM along the boundary mainline and the exit line across their physical crossing."""
    import dem
    best = None
    for i in items:
        for p in sh.get_parts(i["geom"].intersection(main)):
            if p.geom_type == "Point" and p.distance(pt) < 150 and (best is None or p.distance(pt) < best[0].distance(pt)):
                best = (p, i["geom"])
    if best is None:
        return None
    cross, side = best
    mline = min((l for l in sh.get_parts(main)), key=lambda l: l.distance(cross))

    def dip(line):
        s0 = line.project(cross)
        ss = [s for s in (s0 - 40, s0 - 25, s0 + 25, s0 + 40) if 0 <= s <= line.length]
        lo = [s for s in ss if s < s0]; hi = [s for s in ss if s > s0]
        if not lo or not hi:
            return None
        z = dem.best(np.array([line.interpolate(s).coords[0] for s in ss]))
        zc = float(dem.best(np.array([[cross.x, cross.y]]))[0])
        return round(float(np.nanmean(z) - zc), 2)
    dm, de = dip(mline), dip(side)
    if dm is not None and dm > 2.0 and (de is None or de < 1.0):
        res = "under"
    elif de is not None and de > 2.0 and (dm is None or dm < 1.0):
        res = "over"
    elif dm is not None and de is not None and abs(dm) < 1.0 and abs(de) < 1.0:
        res = "at_grade"
    else:
        res = "ambiguous"
    return dict(result=res, dip_main=dm, dip_exit=de, crossing=[round(cross.x, 1), round(cross.y, 1)])


def overture_paths(edge):
    import overture
    from shapely import wkb
    t = overture.table("segment", ["id", "class", "subtype", "names", "geometry", "sources"])
    out = []
    cls = t.column("class").to_pylist()
    for i, c in enumerate(cls):
        if c not in ("footway", "path", "cycleway", "steps", "track"):
            continue
        g = wkb.loads(t.column("geometry")[i].as_py())
        g = sh.transform(g, lambda a: common.to_local(a))
        if not g.intersects(edge):
            continue
        nm = t.column("names")[i].as_py()
        name = (nm or {}).get("primary") or c
        for p in sh.get_parts(g.intersection(edge)):
            pt = p if p.geom_type == "Point" else p.centroid
            out.append(dict(src="OVERTURE_ODbL", sid=t.column("id")[i].as_py()[:16], name=name, mtfcc=c.upper(), route="", pt=pt, geom=g))
    return out


if __name__ == "__main__":
    main()
