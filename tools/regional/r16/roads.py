"""R16 estimated lane paint on signed, installed regional road triangles."""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh
from shapely.ops import substring

OUT = ROOT / "Saved/R16/roads"
WHITE = "/Game/MarketSquare/Streets/3M2/MI_3M_Stripe"
PLAN = "3eae4bec7ecc030e04840fd1b68eb71e89c0163b52f33dcdfe898f2851d50dd7"
INDEX = "8706cb3e05c2cfa1c141c83af6eb94da7ece0ec58a466d30ad4cab03cb14b126"
EXTENSION = "d65e08e9d97ac7abfc4e9e0a55c01f964678e7be0e32e96986bd8d6c6d3c49e8"
# Fitted lane and stall markings in Blocks02 and 03. Leave George unstriped.
# The Adams–Stafford crossing and the tapered island past Stafford
# need individual treatment. Do not infer through lanes here.
HOLD = {353133, 353192, 353432, 353538, 353117, 353324}
APPROACH = {353165, 353255, 353509, 353636}
CHATHAM = {353492, 353664}
# Two southbound through lanes in 2025 VGIN. No VDOT counts.
# Setbacks in original station order, clear of merges and the bridge split.
US1_SOUTH = {650643: (10, 16), 650644: (15, 10), 757386: (14, 32)}
UMW = 353433
CAMBRIDGE = 823755
CAMBRIDGE_SETBACK = 10.7055
SUNKEN_START = 15
# No implied third through lane past College. VGIN 2025 imagery
# shows a central yellow divider beside parking and turn lanes.
UPHILL = {353180, 353183, 353326, 353328, 353087}
# Estimated setbacks (m) from College and Moncure, High and Hanover.
# Set back from the junctions. Omit the merge and turn-lane details.
WILLIAM_LIMITS = {353328: (20, 10), 353087: (10, 16)}
LOCAL = {"Fall Hill Ave", "Kenmore Ave", "Princess Anne St"}
# VGIN 2025 imagery. Minimum end setbacks (m) in source station order.
# Keep this selection by ID. Nearby blocks on the same streets are bare.
LOCAL_PAIRS = {
    # College, William to Snowden
    353072: (13.5, 10), 353131: (16, 15), 353381: (19, 10), 353338: (10, 13),
    353405: (10, 10), 353225: (12, 10), 353146: (10, 10), 353178: (10, 10),
    353105: (12, 10), 353573: (10, 10),
    # Hanover, Jackson to College
    799183: (10, 13), 799184: (16, 10), 353314: (10, 10), 353299: (10, 10),
    353361: (10, 16),
    # Stafford, William to the ramp
    353310: (13, 10), 353074: (10, 10), 353263: (10, 10), 353526: (10, 10),
    353062: (10, 10), 353195: (15, 10), 353070: (10, 10), 736075: (10, 10),
    # Charles and Prince Edward, south of Amelia and William respectively
    353603: (12, 12), 353419: (12, 13), 353491: (13, 13),
    353460: (12, 12), 353301: (12, 13),
    # Northern Caroline. Leave the intermittent markings near Bridgewater.
    783034: (13, 12), 353712: (10, 10), 353691: (10, 11), 353847: (17, 13),
    # Washington, Amelia to Lewis and north of Maury. The latter five
    # have a visible central pair despite ONE_WAY=TF. Preserve the source
    # field and use symmetric yellow stripes in either station direction.
    353248: (12, 11), 353012: (12, 10), 353223: (10, 10),
    353655: (12, 10), 353431: (13, 14), 783032: (13, 14),
}
# Leave open the staggered turn lanes on Washington and gaps in the
# visible Caroline divider. Stations measured from the uncut VGIN start.
LOCAL_GAPS = {783032: ((72, 244),), 783034: ((118, 199), (448, 532))}
# Metres from each original VGIN end. Project the installed crosswalk
# triangles onto the uncut road center, then round outward with room for
# about two metres of bare pavement. Older Blocks and R14 add bars beyond
# the limits of the road mesh itself. Keep the existing crossings visible.
CROSSING_LIMITS = {
    353027: (0, 12), 353038: (12, 12), 353057: (0, 13), 353066: (12, 13), 353097: (13, 0),
    353122: (12, 0), 353140: (13, 0), 353159: (0, 13), 353187: (11, 12), 353211: (13, 0),
    353241: (11, 12), 353275: (13, 13), 353284: (12, 13), 353323: (13, 0), 353326: (15, 0),
    353331: (0, 12), 353334: (0, 13), 353347: (13, 13), 353369: (14, 13), 353374: (13, 0),
    353380: (12, 11), 353392: (0, 12), 353395: (12, 11), 353429: (12, 12), 353435: (0, 13),
    353490: (19, 0), 353512: (0, 12), 353532: (12, 12), 353591: (12, 0), 353606: (0, 13),
    353648: (13, 13), 353912: (15, 0), 354429: (0, 13), 354528: (0, 13), 785337: (12, 0),
    789049: (0, 12), 799182: (0, 24),
}
LIFT = .006
DASH, PITCH = 3.05, 12.10


def checked(path, digest):
    data = (ROOT / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Changed source {path}")
    return data


def sources():
    plan = json.loads(checked("Saved/roads6/plan/region.json", PLAN))
    pages = sorted((ROOT / "Saved/phase4c/raw/vgin_rcl").glob("*"))
    lines = [f"{p.relative_to(ROOT).as_posix()} {hashlib.sha256(p.read_bytes()).hexdigest()}" for p in pages]
    if hashlib.sha256("\n".join(lines).encode()).hexdigest() != plan["sources"]["rcl"]:
        raise ValueError("VGIN inputs changed")
    fields = {r["RCL_ID"]: r for p in pages if p.suffix == ".geojson"
              for feature in json.loads(p.read_bytes())["features"] for r in [feature["properties"]]}
    links = {int(i): row for i, row in plan["links"].items()}
    meshes = json.loads(checked("Saved/regional-rollout/R2-test/mesh_map.json", INDEX))
    road = {}
    for name, m in meshes.items():
        if m["kind"] != "road":
            continue
        assert not m["prepack_drop_indices"]
        pin = m["readback"]
        a = np.frombuffer(checked(pin["path"], pin["sha256"]),
                          dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", 6)])
        road[name] = ((a["xyz"] + m["actor_origin_ue_cm"]) / [100, -100, 100],
                      np.array(m["labels"])[a["slot"]])
    ext = json.loads(checked("Saved/roads2/world/SM_RoadExtension.json", EXTENSION))
    return links, fields, road, np.array([row[1:] for row in ext]) - [0, 0, 10]


def support(i, p, road, ext, links=None):
    # Preserve the original face ranges, especially where multiple floors
    # coincide in XY. Never raycast onto a different road or the landscape.
    pieces = []
    for o in p["owners"]:
        xyz, mat = road[o["mesh"]]
        s = slice(o["start"], o["start"] + o["count"])
        assert len(xyz[s]) == o["count"]
        assert (mat[s] == ("Road" if p["treatment"] == "original" else "Asphalt")).all()
        pieces.append(xyz[s])
    if i == CAMBRIDGE and links is not None:
        # All three records own triangles in the last 17 m of the joined
        # deck. Keep the abutment paint on those signed deck faces.
        for j in (757386, 757387):
            assert links[j]["xy"][0] == p["xy"][-1]
            pieces.append(support(j, links[j], road, ext))
    if i in APPROACH:
        pieces.append(ext)
    tri = np.concatenate(pieces)
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return tri[np.linalg.norm(normals[:, :2], axis=1) < .25 * abs(normals[:, 2])]


def eligible(i, p, r):
    if not p["playable_m"] or not p["owners"] or i in HOLD or p["reason"] == "uncertain crossing":
        return False
    if i in LOCAL_PAIRS:
        return r["DUAL_CW"] == "N" and r["VDOT_LC"] in (2, 3)
    if not (r["MTFCC"].startswith("S1200") or p["name"] in LOCAL):
        return False
    if r["ONE_WAY"] == "B" and r["DUAL_CW"] == "N":
        return r["VDOT_LC"] in (2, 4) or i == UMW or i in UPHILL
    return r["ONE_WAY"] in ("FT", "TF") and r["VDOT_LC"] in (2, 4)


def setback(i, p, arms):
    # A continuation between adjacent source records is not a junction.
    if len(arms) == 2 and (len({a["name"] for a in arms}) == 1 or
                           all(a["name"] in ("William St", "Kings Hwy") for a in arms)):
        return 0
    if i in APPROACH or np.linalg.norm(p["xy"][0]) < 400:
        return 16
    return max(9, max(a["width"] or 0 for a in arms) * .5 + 4)


def dashes(axis, join=None):
    if axis.length < DASH:
        return
    if join:
        # Carry a 9.05 m clear gap across a source split without a junction.
        if join == "end":
            axis = axis.reverse()
        for s in np.arange((PITCH - DASH) / 2, axis.length - DASH, PITCH):
            yield substring(axis, s, s + DASH).buffer(.06, cap_style="flat")
        return
    n = 1 + int((axis.length - DASH) / PITCH)
    for s in (axis.length - DASH - PITCH * (n - 1)) / 2 + np.arange(n) * PITCH:
        yield substring(axis, s, s + DASH).buffer(.06, cap_style="flat")


def washington_curve(axis):
    # Round only the northern painted bend. Leave the original station
    # cuts intact, including the end of the unpainted gap at 244 m.
    xy = np.asarray(axis.coords)
    lengths = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    points = [xy[0]]
    t = np.linspace(0, 1, 9)[:, None]
    for j, station in enumerate(np.cumsum(lengths[:-1]), 1):
        p = xy[j]
        if 245 <= station <= 339:
            # Tangent quadratic with equal setbacks. The 3 m cap limits
            # displacement to under 10 cm even at the sharpest vertex.
            a, b = lengths[j - 1:j + 1]
            reach = min(3, a / 2, b / 2, station - 244.1)
            back, ahead = (xy[j - 1] - p) / a, (xy[j + 1] - p) / b
            points.extend(p + reach * ((1 - t)**2 * back + t**2 * ahead))
        else:
            points.append(p)
    return sh.LineString([*points, xy[-1]])


def marks(axis, r, width, join):
    # Coordinates are east/north. With traffic, +offset is the left.
    if r["RCL_ID"] == UMW:
        # Original stations increase west from Sunken. One uphill lane
        # passes the downhill turn pocket before widening to two.
        offset = width / 6
        def run(start, end, lateral):
            return substring(axis, start - SUNKEN_START, end - SUNKEN_START).offset_curve(lateral)

        pocket = run(15, 34, offset)
        # One downhill left arrow near the pocket entrance. The stem
        # approaches from the west and the point faces north.
        stem = run(32, 33, 0)
        mid, tail = np.array([stem.coords[0], stem.coords[-1]])
        west = tail - mid
        south = np.array([-west[1], west[0]])
        arrow = sh.Polygon([mid + x * west + y * south for x, y in (
            (1.5, .42), (.55, .42), (.35, .37), (.22, .24), (.18, .07),
            (.18, -.18), (.91, .04), (0, -1.02), (-.91, .04), (-.18, -.18),
            (-.18, .07), (-.12, .37), (.04, .59), (.27, .73), (.55, .78), (1.5, .78))])
        yield "white", [pocket.buffer(.06, cap_style="flat"), arrow]
        end = SUNKEN_START + axis.length
        yield "white", list(dashes(run(81.2, end, -offset)))

        # The two sides separate around an unhatched painted island.
        # Both tapers lie on the straight section west of station 34.
        for side, start, stop in ((-1, 56, 80), (1, 36, 52)):
            first = run(15, start, -offset + side * .112)
            last = run(stop, end, offset + side * .112)
            divider = sh.LineString(list(first.coords) + list(last.coords))
            yield "yellow", [divider.buffer(.055, cap_style="flat")]
    elif r["RCL_ID"] in (650643, 650644):
        # Hanson. Carry the dashes and outer edge through the paved
        # taper, but take the yellow only along the grass median.
        yield "white", list(dashes(axis))
        yield "white", [axis.offset_curve(-3.05).buffer(.06, cap_style="flat")]
        median = substring(axis, 0, 24) if r["RCL_ID"] == 650643 else substring(axis, 7, axis.length)
        yield "yellow", [median.offset_curve(3.05).buffer(.06, cap_style="flat")]
    elif r["RCL_ID"] == 757386:
        # Cambridge southbound deck extends 2.84 m left and 5.99 m
        # right. Its outer strip has a seam at 97 m. Use dashes only.
        yield "white", list(dashes(axis.offset_curve(-1.55)))
    elif r["RCL_ID"] in (650641, 650476, 757387):
        # Two through lanes despite the four-lane attribute. Cambridge
        # has a physical barrier and more deck to the right than left.
        assert r["VDOT_RNAM"].endswith("US00001NB")
        divider = axis.offset_curve(-1.45) if r["RCL_ID"] == 757387 else axis
        yield "white", list(dashes(divider, join))
        yield "white", [divider.offset_curve(-3.70).buffer(.06, cap_style="flat")]
        if r["DUAL_CW"] == "Y":
            yield "yellow", [divider.offset_curve(3.70).buffer(.06, cap_style="flat")]
    elif r["ONE_WAY"] != "B" and r["RCL_ID"] not in LOCAL_PAIRS:
        yield "white", list(dashes(axis, join))
        if r["VDOT_LC"] == 4:
            for side in [-1, 1]:
                yield "white", list(dashes(axis.offset_curve(side * width / 4), join))
        if r["DUAL_CW"] == "Y":
            edge = width / 2 - .40
            for side, color in [(edge, "yellow"), (-edge, "white")]:
                if r["RCL_ID"] in (353674, 736953) and color == "yellow":
                    continue  # Pavement narrows through the merge.
                yield color, [axis.offset_curve(side).buffer(.06, cap_style="flat")]
    else:
        for side in [-1, 1]:
            yield "yellow", [axis.offset_curve(side * .112).buffer(.055, cap_style="flat")]
            if r["VDOT_LC"] == 4:
                yield "white", list(dashes(axis.offset_curve(side * width / 4), join))
        if r["RCL_ID"] == 353072:
            # College stations increase away from William. Only the
            # positive half carries traffic approaching the stop bar.
            origin = np.array(axis.coords[0])
            ahead = np.array(axis.interpolate(1).coords[0]) - origin
            left = np.array([-ahead[1], ahead[0]])
            bar = sh.LineString([origin + .20 * left, origin + (width / 2 - .40) * left])
            yield "white", [bar.buffer(.275, cap_style="flat")]
        if r["RCL_ID"] == CAMBRIDGE:
            # Positive station south from the shared endpoint. Carry the
            # double yellow to within 55 cm of the repaired median tip.
            south = np.subtract(axis.coords[-2], axis.coords[-1])
            south /= np.linalg.norm(south)
            right = np.array([south[1], -south[0]])

            def point(s, t):
                return axis.coords[-1] + (s - CAMBRIDGE_SETBACK) * south + t * right

            for side in (-.112, .112):
                line = sh.LineString([point(-16.65, side - .21), point(0, side),
                                      point(CAMBRIDGE_SETBACK, side)])
                yield "yellow", [line.buffer(.055, cap_style="flat")]
            # Fit to the unchanged dash phases on both approaches.
            spans = [(-8.72, 3.81, -.057), (1.98, 3.38, -.012), (-1.08, -3.35, 0)]
            yield "white", [sh.LineString([point(s, y), point(s + DASH, y + rise * DASH)])
                            .buffer(.06, cap_style="flat") for s, y, rise in spans]


def fit(tri, surfaces, paint, lift):
    # Parent-index interpolation follows Blocks01 street._overlay.
    cuts = sh.intersection(surfaces, paint)
    polys, parents = sh.get_parts(sh.constrained_delaunay_triangles(cuts), return_index=True)
    valid = sh.area(polys) > 1e-6
    if not valid.any():
        return np.empty((0, 3, 5))
    xy = sh.get_coordinates(sh.orient_polygons(polys[valid])).reshape(-1, 4, 2)[:, :3]
    src = tri[parents[valid]]
    a = src[:, :1]
    normal = np.cross(src[:, 1] - src[:, 0], src[:, 2] - src[:, 0])
    dz = np.sum((xy - a[:, :, :2]) * normal[:, None, :2], axis=2) / normal[:, 2:]
    xyz = np.dstack([xy, a[:, :, 2] - dz + lift])
    uv = xy / 1.5
    uv -= np.floor(uv[:, :1])
    return np.dstack([xyz * [100, -100, 100], uv])


def build():
    links, fields, road, ext = sources()
    graph = defaultdict(list)
    for p in links.values():
        for pt in (p["xy"][0], p["xy"][-1]):
            graph[tuple(pt)].append(p)
    arrays = defaultdict(list)
    totals = defaultdict(int)
    rows = {}
    # Append the local pass without changing prior face ranges.
    for i, p in sorted(links.items(), key=lambda item: item[0] in LOCAL_PAIRS):
        r = fields[i]
        if i == 353123:
            # Dual WB carriageway joins 353469 and 736062 in increasing
            # station order. VDOT route contradicts ONE_WAY=B here.
            assert r["VDOT_RNAM"].endswith("SR00003WB") and r["DUAL_CW"] == "Y"
            r = dict(r, ONE_WAY="FT")
        if i in US1_SOUTH:
            assert r["VDOT_LC"] is None and r["ONE_WAY"] == ("TF" if i == 757386 else "FT")
            r = dict(r, VDOT_LC=2)
        if not eligible(i, p, r):
            continue
        line = sh.LineString(p["xy"])
        start, end = (setback(i, p, graph[tuple(pt)]) for pt in (p["xy"][0], p["xy"][-1]))
        if i == UMW:
            start, end = SUNKEN_START, 16
        if i in US1_SOUTH:
            start, end = US1_SOUTH[i]
        limits = WILLIAM_LIMITS.get(i, LOCAL_PAIRS.get(i))
        if limits:
            a, b = limits
            start, end = max(start, a), max(end, b)
        before, after = CROSSING_LIMITS.get(i, (0, 0))
        start, end = max(start, before), max(end, after)
        if i == CAMBRIDGE:
            assert abs(end - CAMBRIDGE_SETBACK) < 1e-6
        if line.length - start - end < 5:
            continue
        axis = substring(line, start, line.length - end)
        join = "start" if not start else "end" if not end else None
        if r["ONE_WAY"] == "TF":
            axis = axis.reverse()
            if join:
                join = "end" if join == "start" else "start"
        tri = support(i, p, road, ext, links)
        surfaces = sh.polygons(tri[:, :, :2])
        lift = .014 if i in APPROACH else LIFT
        rec = dict(name=p["name"], length=axis.length, start=start, end=end, lift=lift, bands=[])
        if i == 783032:
            # Preserve the original station length in the record. Both
            # setbacks fall on unchanged straights outside the curve.
            assert r["ONE_WAY"] == "TF"
            curve = washington_curve(line)
            axis = substring(curve, start, curve.length - end).reverse()
        footprint = None
        for color, pieces in marks(axis, r, p["width"], join):
            if not pieces:
                continue
            paint = sh.union_all(pieces)
            for a, b in LOCAL_GAPS.get(i, ()):
                paint = paint.difference(substring(line, a, b).buffer(6, cap_style="flat"))
            if i == 353435:
                # Fall Hill has an additional mid-block crossing at 46.5–48.7 m.
                paint = paint.difference(substring(line, 44.5, 50.75).buffer(6, cap_style="flat"))
            # End ownership changes near merges can truncate a dash or
            # leave a thin sliver of edge paint. End these bands cleanly.
            if footprint is None:
                footprint = sh.union_all(surfaces).buffer(.005)
            if not footprint.covers(paint):
                if len(pieces) > 1 or paint.area < .37:
                    paint = sh.union_all([part for part in pieces if footprint.covers(part)])
                else:
                    # Preserve supported stretches on both sides of a seam.
                    for gap in sh.get_parts(paint.difference(footprint)):
                        if gap.area < .005:
                            continue
                        stations = sh.line_locate_point(axis, sh.points(sh.get_coordinates(gap)))
                        lo, hi = max(0, stations.min() - .25), min(axis.length, stations.max() + .25)
                        cut = substring(axis, lo, hi).buffer(p["width"], cap_style="flat")
                        paint = paint.difference(cut)
                    paint = sh.union_all([part for part in sh.get_parts(paint) if part.area > .5])
                if paint.is_empty:
                    continue
            out = fit(tri, surfaces, paint, lift)
            area = sh.area(sh.polygons(out[:, :, :2])).sum() / 1e4
            if area < .05:
                continue
            rec["bands"].append(dict(color=color, offset=totals[color], count=len(out),
                                     area=area, requested=paint.area))
            totals[color] += len(out)
            arrays[color].append(out)
        if rec["bands"]:
            rows[i] = rec
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / "surfaces.npz", **{c: np.concatenate(a) for c, a in arrays.items()})
    (OUT / "materials.json").write_text(json.dumps(dict(white=WHITE, yellow="@yellow")))
    (OUT / "links.json").write_text(json.dumps(rows, indent=2))
    print(len(rows), dict(totals))


if __name__ == "__main__":
    build()
