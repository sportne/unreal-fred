"""B1 step 1: persistent inventory of every building in the accepted 4C world (read only inputs).

Inputs (all read only):
  Saved/phase4c/greybox/tiles/*.json       generated masses actually emitted (id VGIN:<OBJECTID>, zone play/near/far)
  VGIN footprints via tools/phase4c/layers  (CC0) source geometry for those ids
  Saved/phase4c/protect/feature_map.json    which source footprints are replaced by the authored Market Square block
  Saved/phase2a/buildings.json              authored block roof sections (pilot local frame == 4C tmerc to < 1 mm)
  Saved/research/review/address.parquet     NAD addresses via Overture (public domain US) -> address labels
  Saved/research/review/building.parquet    Overture/OSM outlines (ODbL, REFERENCE ONLY) -> storefront splits of merged
                                            VGIN rows; never enters the game geometry
  Saved/research/review/place.parquet       Overture places (names only, reference labels)

Output (local only): Saved/phase4c/references/inventory/{buildings.json, buildings_wgs84.geojson, summary.json}

Unit kinds
  authored          a Market Square block exterior (3L/3B/3D assemblies), playable
  building          one VGIN footprint emitted as a generated mass (the mass id is the same VGIN:<OBJECTID>)
  storefront        a reference sub-unit of a merged VGIN row, from >=2 OSM outlines with their own addresses/shape;
                    photo target; the parent building keeps the generated mass
  part              a small VGIN feature attached to a larger one (porch, shed against a wall); links to its parent
  duplicate         a VGIN feature overlapping another by >50 % of the smaller; links to the canonical one
  source_replaced   a VGIN footprint suppressed in the world because the authored block replaces it
Photo targets: authored, storefront, and building units without storefront children. Parts/duplicates inherit.

Stable IDs: B:AUTH:<key>, B:VGIN:<OBJECTID>, B:VGIN:<OBJECTID>:S<k> (k ordered along the principal street).
"""
import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refcommon as rc  # noqa: E402

import numpy as np  # noqa: E402
import shapely  # noqa: E402
from shapely.geometry import Point, Polygon, MultiPoint, mapping  # noqa: E402
from shapely.strtree import STRtree  # noqa: E402

OUT = rc.REFS / "inventory"

# Authored block assemblies. Components are the 2A roof sections. Mapping from inventory.md (3J) and Art/MarketSquare/3L
# file names; George_Court/George_Rear -> George_Service is an estimate (marked).
AUTHORED = {
    "922_Caroline": dict(label="922-924 Caroline St (BP_922_Caroline_3B)", parts=["Alley_North", "Caroline_North", "William_Court"],
                         address="922-924 Caroline Street", street="Caroline Street"),
    "OldTownHall": dict(label="Old Town Hall / Fredericksburg Area Museum, 907 Princess Anne St (BP_OldTownHall_3D)",
                        parts=["Museum_North", "Museum_Center", "Museum_South", "Museum_Stack_North", "Museum_Stack_Center_N",
                               "Museum_Stack_Center_S", "Museum_Stack_South"], address="907 Princess Anne Street", street="Princess Anne Street"),
    "St_Georges": dict(label="St. George's Episcopal Church, 905 Princess Anne St", parts=["Church_Nave", "Church_East", "Church_Tower",
                       "Church_Belfry_1", "Church_Belfry_2", "Church_Belfry_3", "Church_Belfry_4", "Church_Spire"],
                       address="905 Princess Anne Street", street="Princess Anne Street"),
    "Church_Hall": dict(label="St. George's parish hall (George St side)", parts=["Church_Hall"], street="George Street", group="St_Georges"),
    "Church_Annex": dict(label="St. George's annex", parts=["Church_Annex"], street="George Street", group="St_Georges"),
    "Church_Link": dict(label="St. George's link", parts=["Church_Link"], street="George Street", group="St_Georges"),
    "Church_West": dict(label="St. George's west wing", parts=["Church_West"], street="George Street", group="St_Georges"),
    "Alley_South": dict(label="Alley south building (Caroline side)", parts=["Alley_South_Gable", "Alley_South_Low"], street="Caroline Street"),
    "Caroline_01": dict(label="Caroline_01 (918-920 Caroline lead)", parts=["Caroline_01"], street="Caroline Street"),
    "Caroline_02": dict(label="Caroline_02 (916 Caroline lead)", parts=["Caroline_02"], street="Caroline Street"),
    "Caroline_03": dict(label="Caroline_03 (912-914 Caroline lead)", parts=["Caroline_03"], street="Caroline Street"),
    "Caroline_04": dict(label="Caroline_04 (906-908 Caroline lead)", parts=["Caroline_04", "Caroline_04_Rear"], street="Caroline Street"),
    "Caroline_05": dict(label="Caroline_05 (902-904 Caroline lead)", parts=["Caroline_05"], street="Caroline Street"),
    "George_Low": dict(label="George_Low (900 Caroline / George corner)", parts=["George_Low"], street="Caroline Street"),
    "George_Service": dict(label="George_Service (George St service backs, ESTIMATED grouping)", parts=["George_Court", "George_Rear"], street="George Street"),
    "William_Corner": dict(label="William_Corner (William/Caroline corner)", parts=["William_Corner"], street="William Street"),
    "William_02": dict(label="William_02", parts=["William_02"], street="William Street"),
    "William_03": dict(label="William_03", parts=["William_03"], street="William Street"),
    "William_04": dict(label="William_04", parts=["William_04", "William_04_Rear"], street="William Street"),
    "William_05": dict(label="William_05", parts=["William_05"], street="William Street"),
    "William_06": dict(label="William_06 (216 William lead)", parts=["William_06"], street="William Street"),
    "William_West": dict(label="William_West (218 William lead)", parts=["William_West", "William_West_Rear"], street="William Street"),
}


SUFFIX = {"st", "street", "ave", "avenue", "rd", "road", "dr", "drive", "ln", "lane", "ct", "court", "blvd", "boulevard",
          "pl", "place", "cir", "circle", "way", "pkwy", "parkway", "hwy", "highway", "ter", "terrace", "sq", "square", "trl", "trail"}


def load_greybox_masses():
    masses = {}
    for p in sorted((rc.BASE / "greybox/tiles").glob("T_*.json")):
        t = json.loads(p.read_text(encoding="utf-8"))
        for m in t["meshes"]:
            if m["kind"] not in ("building", "building_provisional"):
                continue
            for o in m["objects"]:
                masses[o["id"]] = dict(tile=t["tile"], mesh=m["name"], kind=m["kind"], zone=o.get("zone"),
                                       height_m=o.get("height_m"), height_src=o.get("height_src"), source=o.get("source"))
    return masses


def wkb_points(table, col="geometry"):
    return shapely.from_wkb(np.array(table.column(col).to_pylist(), dtype=object))


def to_local_geom(g):
    return shapely.transform(g, lambda xy: np.column_stack(rc._transformer().transform(xy[:, 0], xy[:, 1])))


def to_wgs_geom(g):
    return shapely.transform(g, lambda xy: np.column_stack(rc._transformer(True).transform(xy[:, 0], xy[:, 1])))


def bearing_deg(dx, dy):
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360   # 0 = north, clockwise (local grid ~ true north)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.parse_args()
    import layers   # tools/phase4c (read only)
    sys.path.append(str(rc.ROOT / "Saved/research/review/overturelib"))
    import pyarrow.parquet as pq

    masses = load_greybox_masses()
    print("greybox building masses", len(masses), Counter(m["zone"] for m in masses.values()))
    src = {f"VGIN:{b['id']}": b for b in layers.buildings()}
    fm = {f"VGIN:{f['source_id']}": f for f in rc.read_json(rc.BASE / "protect/feature_map.json")}
    regions = rc.world_regions()
    play, near, far = regions["playable_draft"], regions["scenery_near"], regions["scenery_far"]

    def zone_of(pt):
        return "play" if play.contains(pt) else "near" if near.contains(pt) else "far" if far.contains(pt) else None

    units = {}
    # ---- generated / source buildings
    for mid, m in masses.items():
        b = src.get(mid)
        if b is None:
            print("WARN mass without source footprint", mid)
            continue
        g = b["geom"]
        units[f"B:{mid}"] = dict(id=f"B:{mid}", kind="building", zone=m["zone"], source_feature=mid, source=b["src"],
                                 mass=dict(id=mid, tile=m["tile"], provisional=m["kind"] == "building_provisional",
                                           height_m=m["height_m"], height_src=m["height_src"]),
                                 geom=g)
    # suppressed by authored block (or skipped as covered by fixed Market Square)
    for sid, f in fm.items():
        b = src.get(sid)
        if b is None or f"B:{sid}" in units:
            continue
        z = zone_of(b["geom"].centroid)
        if z is None:
            continue
        if f["rule"].startswith("SUPPRESS") or f.get("inside_pilot_ring"):
            units[f"B:{sid}"] = dict(id=f"B:{sid}", kind="source_replaced", zone=z, source_feature=sid, source=b["src"],
                                     mass=None, rule=f["rule"], geom=b["geom"])
    # VGIN features inside the world that produced no mass and are not suppressed (skipped over fixed streets etc.)
    for sid, b in src.items():
        if f"B:{sid}" in units:
            continue
        z = zone_of(b["geom"].centroid)
        if z is None:
            continue
        units[f"B:{sid}"] = dict(id=f"B:{sid}", kind="source_no_mass", zone=z, source_feature=sid, source=b["src"], mass=None,
                                 rule=fm.get(sid, {}).get("rule", "no mass emitted (covered by fixed Market Square ground/streets)"),
                                 geom=b["geom"])

    # ---- authored block
    a2 = {m["name"]: m for m in rc.read_json(rc.ROOT / "Saved/phase2a/buildings.json")["meshes"]}
    for key, a in AUTHORED.items():
        polys = []
        for part in a["parts"]:
            m = a2.get(part)
            if m is None:
                print("WARN authored part missing", part)
                continue
            polys.append(MultiPoint([(v[0], v[1]) for v in m["vertices"]]).convex_hull)
        g = shapely.union_all(polys).buffer(0)
        units[f"B:AUTH:{key}"] = dict(id=f"B:AUTH:{key}", kind="authored", zone="play", label=a["label"], components=a["parts"],
                                      group=a.get("group"), street_hint=a.get("street"), address_hint=a.get("address"),
                                      source="authored Market Square block (Art/MarketSquare, 2A roof sections)", geom=g)
    # link replaced VGIN features to authored units inside them
    auth = [u for u in units.values() if u["kind"] == "authored"]
    for u in units.values():
        if u["kind"] == "source_replaced":
            u["replaced_by"] = sorted(a["id"] for a in auth if u["geom"].buffer(1.0).contains(a["geom"].representative_point()))

    # ---- duplicates and parts among VGIN features that are in the world
    vg = [u for u in units.values() if u["kind"] in ("building", "source_no_mass")]
    geoms = [u["geom"] for u in vg]
    tree = STRtree(geoms)
    area = np.array([g.area for g in geoms])
    for i, j in zip(*tree.query(geoms, predicate="intersects")):
        if i >= j:
            continue
        inter = geoms[i].intersection(geoms[j]).area
        small, big = (i, j) if area[i] <= area[j] else (j, i)
        if inter > 0.5 * area[small]:
            vg[small]["kind"] = "duplicate"
            vg[small]["parent"] = vg[big]["id"]
            vg[small]["overlap_share"] = round(inter / area[small], 3)
    for i, j in zip(*tree.query(geoms, predicate="dwithin", distance=0.5)):
        if i == j:
            continue
        if area[i] < 30 and area[j] >= 3 * area[i] and vg[i]["kind"] == "building" and vg[j]["kind"] == "building":
            if "parent" not in vg[i] or area[j] > area[[k for k, u in enumerate(vg) if u["id"] == vg[i]["parent"]][0]]:
                vg[i]["kind"] = "part"
                vg[i]["parent"] = vg[j]["id"]

    # ---- roads: principal street and frontage
    roads = [r for r in layers.roads() if r["name"]]
    rgeoms = [r["geom"] for r in roads]
    rtree = STRtree(rgeoms)

    # ---- addresses (NAD via Overture, public domain US)
    at = pq.read_table(rc.ROOT / "Saved/research/review/address.parquet", columns=["id", "street", "number", "unit", "geometry", "sources"])
    apts = to_local_geom(wkb_points(at))
    anum, astreet, aunit = at.column("number").to_pylist(), at.column("street").to_pylist(), at.column("unit").to_pylist()
    atree = STRtree(apts)
    # ---- Overture buildings (OSM-derived, ODbL reference only)
    bt = pq.read_table(rc.ROOT / "Saved/research/review/building.parquet", columns=["id", "names", "class", "geometry", "sources"])
    og = to_local_geom(wkb_points(bt))
    og = shapely.make_valid(og)
    oids, onames, oclass = bt.column("id").to_pylist(), bt.column("names").to_pylist(), bt.column("class").to_pylist()
    osrc = [((s or [{}])[0] or {}).get("dataset") for s in bt.column("sources").to_pylist()]
    otree = STRtree(og)
    # ---- places (names only)
    pt = pq.read_table(rc.ROOT / "Saved/research/review/place.parquet", columns=["id", "names", "geometry", "basic_category", "confidence"])
    pp = to_local_geom(wkb_points(pt))
    pnames = [((n or {}).get("primary")) for n in pt.column("names").to_pylist()]
    pcat, pconf = pt.column("basic_category").to_pylist(), pt.column("confidence").to_pylist()
    ptree = STRtree(pp)

    def addresses_in(g, buf=2.0):
        out = []
        for k in atree.query(g.buffer(buf), predicate="intersects"):
            s = f"{anum[k]} {astreet[k]}" + (f" #{aunit[k]}" if aunit[k] else "")
            out.append(s)
        return sorted(set(out))

    def street_key(s):
        w = s.lower().replace(".", "").split()
        if w and w[-1] in SUFFIX:
            w = w[:-1]
        return " ".join(w)

    def frontage(g, addrs=()):
        """Nearest named centreline; prefer a street named in the building's own addresses (within 60 m)."""
        c = g.centroid
        want = {street_key(a.split(" ", 1)[1].split(" #")[0]) for a in addrs if " " in a}
        best = None
        for k in rtree.query(g.buffer(60), predicate="intersects"):
            d = rgeoms[k].distance(g)
            score = d - (1000 if street_key(roads[k]["name"]) in want else 0)
            if best is None or score < best[0]:
                best = (score, k)
        if best is None:
            return None
        k = best[1]
        d = rgeoms[k].distance(g)
        rp = rgeoms[k].interpolate(rgeoms[k].project(c))
        return dict(street=roads[k]["name"], rcl=f"VGIN_RCL:{roads[k]['id']}", dist_m=round(d, 1),
                    facing_deg=round(bearing_deg(rp.x - c.x, rp.y - c.y)), street_xy=[round(rp.x, 2), round(rp.y, 2)],
                    by_address=street_key(roads[k]["name"]) in want)

    new_units = []
    for u in units.values():
        g = u["geom"]
        u["area_m2"] = round(g.area, 1)
        c = g.centroid
        u["centroid"] = [round(c.x, 2), round(c.y, 2)]
        lon, lat = rc.to_lonlat(c.x, c.y)
        u["lonlat"] = [round(lon, 7), round(lat, 7)]
        u["addresses"] = addresses_in(g)
        u["frontage"] = frontage(g, u["addresses"])
        names = []
        for k in ptree.query(g, predicate="contains"):
            if pnames[k] and (pconf[k] or 0) >= 0.6:
                names.append(f"{pnames[k]} [{pcat[k]}]")
        u["place_names"] = sorted(set(names))[:8]
        if u["kind"] != "building":
            continue
        # storefront split of merged rows: >= 2 OSM outlines each mostly inside this footprint
        cand = []
        for k in otree.query(g, predicate="intersects"):
            if osrc[k] != "OpenStreetMap":
                continue
            ga = og[k].area
            if ga < 20:
                continue
            inter = og[k].intersection(g).area
            if inter >= 0.7 * ga and ga <= 0.9 * g.area:
                cand.append(k)
        if len(cand) >= 2 and sum(og[k].intersection(g).area for k in cand) >= 0.5 * g.area:
            fr = u["frontage"]
            sxy = np.array(fr["street_xy"]) if fr else np.array(u["centroid"])
            # order sub-units along the frontage direction (perpendicular to the facing bearing)
            ang = math.radians(fr["facing_deg"]) if fr else 0.0
            axis = np.array([math.cos(ang), -math.sin(ang)])
            cand.sort(key=lambda k: float(np.dot(np.array(og[k].centroid.coords[0]) - sxy, axis)))
            u["storefronts"] = []
            for n, k in enumerate(cand, 1):
                sg = og[k].intersection(g).buffer(0)
                sid = f"{u['id']}:S{n}"
                sc = sg.centroid
                slon, slat = rc.to_lonlat(sc.x, sc.y)
                su = dict(id=sid, kind="storefront", zone=u["zone"], parent=u["id"], source_feature=u["source_feature"],
                          split_source=dict(dataset="OpenStreetMap via Overture 2026-11-18.0", id=oids[k], license="ODbL-1.0 (reference only)",
                                            names=(onames[k] or {}).get("primary") if onames[k] else None, cls=oclass[k]),
                          geom=sg, area_m2=round(sg.area, 1), centroid=[round(sc.x, 2), round(sc.y, 2)],
                          lonlat=[round(slon, 7), round(slat, 7)], addresses=addresses_in(sg, 1.0),
                          frontage=frontage(sg, addresses_in(sg, 1.0) or u["addresses"]),
                          place_names=sorted(set(f"{pnames[q]} [{pcat[q]}]" for q in ptree.query(sg, predicate="contains")
                                                 if pnames[q] and (pconf[q] or 0) >= 0.6))[:6])
                u["storefronts"].append(sid)
                new_units.append(su)
    for su in new_units:
        units[su["id"]] = su

    # ---- target flags and priority
    for u in units.values():
        k = u["kind"]
        u["photo_target"] = k in ("authored", "storefront") or (k == "building" and not u.get("storefronts"))
        if k == "building" and u.get("storefronts"):
            u["photo_note"] = "merged VGIN row; photograph its storefront sub-units"
        fr = u.get("frontage")
        street_facing = bool(fr and fr["dist_m"] <= 35)
        u["street_facing"] = street_facing
        minor = u["area_m2"] < 40 and k == "building"
        u["minor"] = minor
        zrank = {"play": 0, "near": 1, "far": 2}.get(u["zone"], 3)
        u["priority"] = zrank * 2 + (0 if (street_facing and not minor) else 1) + (0 if k in ("authored", "storefront") else 0)
    feats, rows = [], []
    for uid in sorted(units):
        u = units[uid]
        g = u.pop("geom")
        u["footprint_local"] = [[round(x, 2), round(y, 2)] for x, y in (g.exterior.coords if g.geom_type == "Polygon" else max(shapely.get_parts(g), key=lambda p: p.area).exterior.coords)]
        rows.append(u)
        gw = to_wgs_geom(g)
        feats.append(dict(type="Feature", geometry=mapping(gw), properties={k: u[k] for k in ("id", "kind", "zone", "photo_target", "priority") if k in u}))
    rc.write_json(OUT / "buildings.json", dict(
        generated=rc.now(), world="Saved/phase4c (accepted baseline, 0ab96c5 + stream A)",
        frame="local tmerc m (tools/phase4c/common.TMERC); lonlat WGS84",
        sources=dict(footprints="VGIN 2026 Q4 CC0", masses="Saved/phase4c/greybox tiles", authored="Saved/phase2a/buildings.json + 3L assemblies",
                     addresses="NAD 20260930 via Overture 2026-11-18.0, public domain US",
                     storefront_splits="OpenStreetMap via Overture 2026-11-18.0, ODbL 1.0, reference only (local inventory, not game geometry)",
                     place_names="Overture places 2026-11-18.0, labels only"),
        units=rows), indent=None)
    rc.write_json(OUT / "buildings_wgs84.geojson", dict(type="FeatureCollection", features=feats), indent=None)
    summ = defaultdict(Counter)
    for u in rows:
        summ[u["zone"]][u["kind"]] += 1
        if u["photo_target"]:
            summ[u["zone"]]["photo_targets"] += 1
            if u["street_facing"] and not u["minor"]:
                summ[u["zone"]]["photo_targets_street_facing"] += 1
    s = {z: dict(c) for z, c in summ.items()}
    s["masses_in_greybox"] = len(masses)
    s["masses_linked"] = sum(1 for u in rows if u.get("mass"))
    rc.write_json(OUT / "summary.json", s)
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
