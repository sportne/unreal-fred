"""Offline traffic inventory. Local east, north, absolute NAVD88 metres."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import roads
from roads import ROOT, np, sh

OUT = ROOT / "Saved/R16Traffic/network"
BOUNDARY = "Saved/phase4c/builds/geo_b4/boundary/boundary_local.geojson"
BOUNDARY_SHA = "810813c0989491571dbe06dcfbe9025bae752267341941145fdf6edfb470aafe"
ADAMS = 353117
ADAMS_STATION, ADAMS_SKEW = 11.4, -.45
YIELD_ARMS = {"625951e", "625952s", "625956s"}
SHORT_SIGNS = {"353043e", "737164s"}
# One-way fields still describe the loop before the October 2022 conversion.
# See the city's FY 2024 CIP and aerial checks in traffic/README.md.
TWO_WAY = {353012, 353223, 353655, 353431, 783032, 353485, 353486,
           353013, 353278, 353393, 353139, 353240}
# Match westbound Blue Gray in roads.build. On Amaret the 2022 VDOT
# overview points from US 1 to Race, opposite the source vertex order.
ONE_WAY = {353123: "FT", 626146: "TF"}
# Keep both survey endpoints even where we model no vehicle connection.
# VDOT shows no Race stub to US 1. Neither end of Rocky Lane shows a
# drive through the curb/walk in the March views. See pictometry.md.
NO_DRIVE = {353710, 354624}
# Blue Gray crosses well west of the skew intersection. The north shoulder
# is on the adjacent turn lane rather than the highway's nominal outer edge.
WEST = {"353010s": 27.5, "353123s": 40.75}


def playable():
    features = json.loads(roads.checked(BOUNDARY, BOUNDARY_SHA))["features"]
    area, = [sh.geometry.shape(f["geometry"]) for f in features
             if f["properties"]["name"] == "playable_draft"]
    sh.prepare(area)
    return area


def unit(vector):
    return vector / np.linalg.norm(vector)


def arm_record(i, end, p, r):
    axis = sh.LineString(p["xy"][::1 if end == "s" else -1])
    out = unit(np.subtract(axis.interpolate(10).coords[0], axis.coords[0]))
    direction = ONE_WAY.get(i, r["ONE_WAY"])
    if i in TWO_WAY:
        direction = "B"
    elif i in NO_DRIVE:
        direction = None
    return dict(id=f"{i}{end}", rcl=i, end=end, name=p["name"], out=out.tolist(),
                length=p["length_m"], width=p["width"], one_way=r["ONE_WAY"],
                direction=direction, incoming=direction in ("B", "TF" if end == "s" else "FT"),
                outgoing=direction in ("B", "FT" if end == "s" else "TF"),
                divided=r["DUAL_CW"] == "Y", lanes=r["VDOT_LC"], speed=r["SPEED_MPH"],
                functional=r["VDOT_FC"], mtfcc=r["MTFCC"], aadt=r["VDOT_AADT"],
                ramp=r["MTFCC"] == "S1630", reason=p["reason"],
                hold="no vehicle connection" if direction is None else None,
                right=[], left=[], station=None, crossing=None)


def junctions(links, fields, area):
    # roads.sources has verified this group against the regional plan.
    geo = {}
    for page in sorted((ROOT / "Saved/phase4c/raw/vgin_rcl").glob("*.geojson")):
        for feature in json.loads(page.read_bytes())["features"]:
            geo[feature["properties"]["RCL_ID"]] = feature["geometry"]["coordinates"]
    groups = defaultdict(list)
    for i, p in sorted(links.items()):
        if p["playable_m"]:
            for end, k in (("s", 0), ("e", -1)):
                groups[tuple(p["xy"][k])].append((i, end, geo[i][k]))
    items = []
    for xy, group in groups.items():
        if len(group) < 3 or not area.covers(sh.Point(xy)):
            continue
        lonlat = group[0][-1]
        if not all(ll == lonlat for i, end, ll in group):
            raise ValueError(f"Inconsistent geographic endpoints at {xy}")
        arms = [arm_record(i, end, links[i], fields[i]) for i, end, _ in group]
        names = sorted({a["name"] for a in arms if a["name"]})
        hold = None
        if any(a["reason"] == "Market Square perimeter" for a in arms):
            hold = "Market Square"
        elif sum(a["direction"] is not None for a in arms) < 3:
            hold = "no vehicle junction"
        elif len(names) < 2:
            hold = "same street"
        items.append(dict(id="J" + arms[0]["id"], xy=xy, lonlat=lonlat,
                          names=names, hold=hold, arms=arms))
    return items


def previous(items, signals, crossings):
    xy = np.array([j["xy"] for j in items])
    for j in items:
        j["existing_signals"] = []
        for a in j["arms"]:
            a["existing_crossings"] = []
    for key, pos in signals.items():
        distance = np.linalg.norm(xy - pos, axis=1)
        if min(distance) > 16:
            raise ValueError(f"Unexpected position of {key}")
        items[distance.argmin()]["existing_signals"].append(key)
    unmatched = []
    for pos, tangent, _ in crossings:
        matches = []
        for k in np.flatnonzero(np.linalg.norm(xy - pos, axis=1) < 25):
            for arm in items[k]["arms"]:
                out = np.array(arm["out"])
                delta = pos - xy[k]
                station = out @ delta
                error = np.linalg.norm(delta - station * out)
                if 2 < station < arm["length"] and error < 3 and abs(out @ tangent) > .8:
                    matches.append((error, station, arm["id"], arm))
        if matches:
            _, station, _, arm = min(matches)
            arm["existing_crossings"].append(round(station, 3))
        else:
            unmatched.append(pos.tolist())
    return unmatched


def axes(items, links):
    """Use positive chainage away from the node, even on reverse arms."""
    rows = []
    for junction in items:
        for arm in junction["arms"]:
            p = links[arm["rcl"]]
            if arm["hold"] == "no vehicle connection":
                continue
            arm["hold"] = None if arm["id"] in YIELD_ARMS else junction["hold"]
            if not arm["hold"]:
                if not p["owners"]:
                    arm["hold"] = "unowned"
                elif arm["length"] < 12 and arm["id"] not in SHORT_SIGNS:
                    arm["hold"] = "short connector"
                elif p["reason"] == "uncertain crossing":
                    arm["hold"] = "uncertain crossing"
            if arm["hold"]:
                continue
            path = sh.LineString(p["xy"][::1 if arm["end"] == "s" else -1])
            stations = np.array([6., 7.25, 8.5, 9.75, 11., 12.25, 13.5, 15., 17., 19., 21.])
            stations = stations[stations < min(path.length - 5, path.length / 2 + 1)]
            if arm["id"] in WEST:
                extra = WEST[arm["id"]] + np.array([-4.5, -3.3, -2.4, -1.8, 1.8, 2.4, 3.3, 4.5])
                assert extra.max() < path.length - 5
                stations = np.r_[stations, extra]
            if arm["id"] in SHORT_SIGNS:
                # Both records continue without a second playable junction.
                stations = np.arange(5.5, path.length - .9, .5)
            def points(s):
                return sh.get_coordinates(sh.line_interpolate_point(path, s))

            tangent = points(stations + 1) - points(stations - 1)
            tangent /= np.linalg.norm(tangent, axis=1)[:, None]
            for s, xy, out in zip(stations, points(stations), tangent, strict=True):
                rows.append((arm, s, xy, out))
    return rows


def cross_sections(surface, xy, right, width):
    """Find where the road ends on both sides of the drivable center."""
    z, _ = surface.probe(xy)
    # Intersect an oriented normal with supporting triangle edges in bulk.
    out = np.column_stack((right[:, 1], -right[:, 0]))
    reach = right * (width * .5 + 2)[:, None]
    q, f = surface.tree.query(sh.linestrings(np.stack([xy - reach, xy + reach], axis=1)))
    tri = surface.xyz[f]
    d = tri[:, :, :2] - xy[q, None]
    x = np.sum(d * out[q, None], axis=2)
    y = np.sum(d * right[q, None], axis=2)
    x1 = np.roll(x, -1, axis=1)
    a, b = np.where((x <= 0) & (x1 >= 0) | (x >= 0) & (x1 <= 0))
    c = (b + 1) % 3
    dx = x[a, c] - x[a, b]
    t = np.divide(-x[a, b], dx, out=np.zeros_like(dx), where=dx != 0)
    lateral = y[a, b] + t * (y[a, c] - y[a, b])
    height = tri[a, b, 2] + t * (tri[a, c, 2] - tri[a, b, 2])
    row = q[a]
    ok = abs(height - z[row]) < 1
    # For each side, use the outermost intersection close to the expected
    # width. The subsequent distance test rejects roadway beyond that limit.
    edges = []
    for sign in (1, -1):
        offset = sign * lateral
        good = ok & (offset < width[row] / 2 + 1.35)
        edge = np.zeros(len(xy))
        np.maximum.at(edge, row[good], offset[good])
        edges.append(edge)
    return z, edges


def road_clearance(rows, road_z, links, mesh, ext):
    """Do not attach an underpass approach to the upper road.

    Compare the center point against the actual link owners where levels
    differ. The 8 cm tolerance allows a seam but rejects another deck.
    """
    from network_ground import Surface
    grouped = defaultdict(list)
    for i, (arm, _, _, _) in enumerate(rows):
        grouped[arm["rcl"]].append(i)
    valid = np.isfinite(road_z)
    for rcl, indices in grouped.items():
        p = links[rcl]
        if p["reason"] in ("grade separation", "bridge or elevated span") or any(
                o["elevated"] for o in p["owners"]):
            tri = roads.support(rcl, p, mesh, ext, links)
            xy = np.array([rows[i][2] for i in indices])
            world = Surface([("signed", tri)], xy)
            own, _ = world.probe(xy)
            valid[indices] &= np.isfinite(own) & (abs(own + 10 - road_z[indices]) < .08)
    return valid


def near_landing(arm, station, offset):
    if arm["rcl"] == ADAMS:
        # The skewed crossing belongs to both ends of this short connector.
        s, t = (station, offset) if arm["end"] == "s" else (arm["length"] - station, -offset)
        if abs(s - ADAMS_STATION - ADAMS_SKEW * t) < 2:
            return True
    return any(abs(station - prev) < 1.9 for prev in arm["existing_crossings"])


def survey_windows(items):
    # Long divided approaches can place both the marked crossing and its
    # push-button poles beyond the normal 26 m intersection search.
    return np.array([j["xy"] for j in items] + [
        np.asarray(j["xy"]) + np.asarray(a["out"]) * WEST[a["id"]]
        for j in items for a in j["arms"] if a["id"] in WEST])


def fit_sites(items, area, links, mesh, ext):
    from network_ground import block_data, obstacles, surfaces, Surface
    streets, signals, crossings = block_data()
    unmatched = previous(items, signals, crossings)
    rows = axes(items, links)
    centers = survey_windows(items)
    ground = Surface(surfaces(), centers)
    roads_xyz = [(name, xyz + [0, 0, 10]) for name, (xyz, _) in mesh.items()]
    road = Surface(roads_xyz + [("extension", ext + [0, 0, 10])], centers, 32)
    avoid = obstacles(streets, area) + [(road.tree, .55)]
    xy = np.asarray([r[2] for r in rows])
    right = np.asarray([[-r[3][1], r[3][0]] for r in rows])
    width = np.asarray([r[0]["width"] for r in rows])
    # At the Blue Gray ladder the turn slip extends the paved shoulder
    # by ~2.5 m. Probe the actual combined surface there. Keep the width
    # of the through lanes themselves unchanged.
    extra = np.array([5.6 if a["id"]=="353123s" and s>21 else 0 for a,s,*_ in rows])
    road_z, edges = cross_sections(road, xy, right, width + extra)
    same_floor = road_clearance(rows, road_z, links, mesh, ext)
    # All arm records keep the same unambiguous handedness. This works for
    # the far side of a junction too, where traffic can be outbound only.
    for key, sign, edge in zip(("right", "left"), (1, -1), edges, strict=True):
        for setback in (.85, 1.28):
            offset = sign * (edge + setback)
            sites = xy + offset[:, None] * right
            points = sh.points(sites)
            inside = sh.covers(area, points)
            # Hanson, Powhatan and Augustine run out of the playable area
            # close to their stop lines. The street still exists beyond it.
            for i, (arm, *_rest) in enumerate(rows):
                if arm["id"] in {"737164s", "353565s", "736954s"}:
                    inside[i] = points[i].distance(area) < 10
            keep = same_floor & inside & (edge > width / 2 - 1.0)
            for tree, margin in avoid:
                q, _ = tree.query(points, predicate="dwithin", distance=margin)
                keep[q] = False
            # Screen the central foot plus 8 probes on a 44 cm diameter.
            sample = np.arange(8) * np.pi / 4
            disk = np.vstack([[0, 0], .22 * np.column_stack((np.sin(sample), np.cos(sample)))])
            k = np.flatnonzero(keep)
            zz, labels = ground.probe((sites[k, None] + disk).reshape(-1, 2))
            zz, labels = zz.reshape(-1, 9), labels.reshape(-1, 9)
            supported = np.isfinite(zz).all(1) & ~np.isin(labels, ["Curb", "Gutter"]).any(1)
            with np.errstate(invalid="ignore"):
                slope = np.max(abs(zz - zz[:, :1]), axis=1)
            supported &= (slope < .046) & (abs(zz[:, 0] - road_z[k]) < .60)
            for idx in np.flatnonzero(supported):
                i = k[idx]
                arm, s, center, out = rows[i]
                if near_landing(arm, s, offset[i]):
                    continue
                arm[key].append(dict(station=s, xyz=[*sites[i], zz[idx, 0]],
                                     out=out.tolist(), finish=labels[idx, 0], edge=edge[i],
                                     offset=offset[i], road_z=road_z[i], foot_delta=slope[idx]))
    for j in items:
        for a in j["arms"]:
            if a["hold"]:
                continue
            target = max([10.5] + [s + 2.8 for s in a["existing_crossings"]])
            for key in ("right", "left"):
                def score(site):
                    return (abs(site["station"] - target)
                            + (2 if site["finish"] == "ground" else 0)
                            + abs(site["offset"]) - site["edge"] + 12 * site["foot_delta"])
                selected = {}
                for site in sorted(a[key], key=score):
                    selected.setdefault(site["station"], site)
                a[key] = list(selected.values())[:6]
                # Leave a separate seat downstream for speed changes.
                if selected and key == "left" and a["outgoing"] and a["length"] >= 70:
                    tail = selected[max(selected)]
                    if tail["station"] >= 17 and tail not in a[key]:
                        a[key].append(tail)
                if a["id"] in WEST:
                    a[key] += [s for s in selected.values()
                               if s["station"] > 21 and s not in a[key]]
            preferred = a["right"] or a["left"]
            if preferred:
                a["station"] = preferred[0]["station"]
            else:
                a["hold"] = "no supported site"
    return unmatched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skeleton", action="store_true", help="emit graph without site fitting")
    args = parser.parse_args()
    area = playable()
    links, fields, mesh, ext = roads.sources()
    items = junctions(links, fields, area)
    unmatched = [] if args.skeleton else fit_sites(items, area, links, mesh, ext)
    OUT.mkdir(parents=True, exist_ok=True)
    data = dict(schema=1, fitted=not args.skeleton, junctions=items, unassigned_crossings=unmatched)
    name = "skeleton" if args.skeleton else "junctions"
    (OUT / (name + ".json")).write_text(json.dumps(data, allow_nan=False))
    print(name, len(items), "junctions", sum(len(j["arms"]) for j in items), "arms")


if __name__ == "__main__":
    main()
